"""Cross-agent GitHub coordination report (read-only by default).

Reads the repositories, pull requests and issues listed in production/coordination.json
(plus an optional private claims file) and writes one Markdown and one JSON report with
exact links and timestamps. Publishing to the coordination issue needs BOTH --publish and
--write. It never merges, deploys, approves, changes permissions or touches money.
"""
from __future__ import annotations

import json
import os
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path

from . import registry
from .util import PRODUCTION_ROOT, production_home, read_json, utc_now, write_json

API = "https://api.github.com"
SECRET_PATTERNS = [r"gh[pousr]_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"sk-[A-Za-z0-9]{20,}",
                   r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.",
                   r"(?i)service_role", r"AKIA[0-9A-Z]{16}"]
FLAG_WORDS = {
    "blocked": r"(?i)\bblock(ed|er|ing)\b",
    "owner-approval": r"(?i)\b(owner|founder)\b.{0,40}\b(approv|accept|gate|decid)",
    "local-only": r"(?i)\blocal (package|review package|delivery|files?|disk|work)\b|not recovered|not recoverable",
    "handoff": r"(?i)\bhand-?off\b|ready for review|readback",
}


class GitHub:
    def __init__(self, token=None):
        self.token = token if token is not None else (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
        cafile = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
        self.ctx = ssl.create_default_context(cafile=cafile) if cafile and Path(cafile).is_file() else ssl.create_default_context()
        self.calls = 0

    def request(self, method, path, body=None):
        url = path if path.startswith("http") else f"{API}/{path.lstrip('/')}"
        data = json.dumps(body).encode() if body is not None else None
        for use_token in ([True, False] if self.token else [False]):
            req = urllib.request.Request(url, data=data, method=method)
            req.add_header("Accept", "application/vnd.github+json")
            req.add_header("User-Agent", "bm-production-sync")
            req.add_header("X-GitHub-Api-Version", "2022-11-28")
            if use_token:
                req.add_header("Authorization", f"Bearer {self.token}")
            if data:
                req.add_header("Content-Type", "application/json")
            try:
                self.calls += 1
                with urllib.request.urlopen(req, timeout=60, context=self.ctx) as resp:
                    return json.loads(resp.read() or b"null")
            except urllib.error.HTTPError as exc:
                if exc.code == 401 and use_token:
                    continue  # stale token: retry with the environment's own credentials
                raise
        raise RuntimeError("unreachable")

    def get(self, path):
        return self.request("GET", path)


def _first_line(text, n=160):
    for line in (text or "").splitlines():
        line = line.strip("# *_").strip()
        if line:
            return line[:n]
    return ""


def _flags(text):
    return sorted(k for k, pattern in FLAG_WORDS.items() if re.search(pattern, text or ""))


def scan_secrets(text):
    return [p for p in SECRET_PATTERNS if re.search(p, text)]


def collect(config: dict, gh: GitHub, comments_per_thread=3) -> dict:
    data = {"generated_at": utc_now(), "repos": [], "errors": []}
    for entry in config["repos"]:
        repo = entry["repo"]
        item = {"repo": repo, "lane": entry.get("lane"), "url": f"https://github.com/{repo}"}
        try:
            meta = gh.get(f"repos/{repo}")
            item.update(private=meta["private"], default_branch=meta["default_branch"], pushed_at=meta.get("pushed_at"),
                        push_permission=(meta.get("permissions") or {}).get("push"))
            commits = gh.get(f"repos/{repo}/commits?sha={meta['default_branch']}&per_page=5")
            item["recent_commits"] = [{"sha": c["sha"], "date": c["commit"]["committer"]["date"],
                                       "message": c["commit"]["message"].splitlines()[0][:120], "url": c["html_url"]} for c in commits]
            branches = gh.get(f"repos/{repo}/branches?per_page=100")
            item["branch_heads"] = {b["name"]: b["commit"]["sha"] for b in branches}
            pulls = gh.get(f"repos/{repo}/pulls?state=open&per_page=50")
            tracked = set(entry.get("prs", []))
            item["pulls"] = []
            for pr in pulls:
                if tracked and pr["number"] not in tracked:
                    continue
                item["pulls"].append(pull_detail(gh, repo, pr["number"], comments_per_thread))
            for number in tracked - {p["number"] for p in item["pulls"]}:
                item["pulls"].append(pull_detail(gh, repo, number, comments_per_thread))
            item["issues"] = [issue_detail(gh, repo, n, comments_per_thread) for n in entry.get("issues", [])]
            arts = gh.get(f"repos/{repo}/actions/artifacts?per_page=20").get("artifacts", [])
            item["artifacts"] = [{"name": a["name"], "bytes": a["size_in_bytes"], "expired": a["expired"],
                                  "expires_at": a.get("expires_at"), "created_at": a.get("created_at"),
                                  "head_sha": (a.get("workflow_run") or {}).get("head_sha")} for a in arts]
        except urllib.error.HTTPError as exc:
            data["errors"].append({"repo": repo, "status": exc.code, "detail": exc.reason})
        data["repos"].append(item)
    return data


def pull_detail(gh, repo, number, n):
    pr = gh.get(f"repos/{repo}/pulls/{number}")
    sha = pr["head"]["sha"]
    try:
        runs = gh.get(f"repos/{repo}/commits/{sha}/check-runs?per_page=50").get("check_runs", [])
    except urllib.error.HTTPError:
        runs = []
    comments = gh.get(f"repos/{repo}/issues/{number}/comments?per_page=100")
    return {"number": number, "title": pr["title"], "url": pr["html_url"], "state": pr["state"], "merged": pr.get("merged"),
            "draft": pr["draft"], "head_ref": pr["head"]["ref"], "head_sha": sha, "base_ref": pr["base"]["ref"],
            "mergeable_state": pr.get("mergeable_state"), "updated_at": pr["updated_at"],
            "checks": [{"name": r["name"], "status": r["status"], "conclusion": r["conclusion"], "url": r["html_url"]} for r in runs],
            "latest_comments": [_comment(c) for c in comments[-n:]]}


def issue_detail(gh, repo, number, n):
    issue = gh.get(f"repos/{repo}/issues/{number}")
    comments = gh.get(f"repos/{repo}/issues/{number}/comments?per_page=100")
    if len(comments) == 100:
        last_page = gh.get(f"repos/{repo}/issues/{number}/comments?per_page=100&page={(issue['comments'] - 1) // 100 + 1}")
        comments = (comments + last_page)[-100:]
    return {"number": number, "title": issue["title"], "url": issue["html_url"], "state": issue["state"],
            "comments": issue["comments"], "latest_comments": [_comment(c) for c in comments[-n:]]}


def _comment(c):
    return {"id": c["id"], "author": c["user"]["login"], "created_at": c["created_at"], "url": c["html_url"],
            "headline": _first_line(c["body"]), "flags": _flags(c["body"])}


def classify(data: dict, inventory: dict | None, claims: list) -> dict:
    """Sort work into the categories every coordination report must distinguish."""
    buckets = {k: [] for k in ("verified-completed", "ci-evidence", "reported-unverified", "local-awaiting-transfer", "partial",
                               "blocked", "owner-approval-required", "next-executable")}
    for repo in data["repos"]:
        for pr in repo.get("pulls", []):
            conclusions = [c["conclusion"] for c in pr["checks"] if c["status"] == "completed"]
            failing = [c["name"] for c in pr["checks"] if c["conclusion"] in ("failure", "timed_out", "cancelled")]
            ref = f"[{repo['repo']}#{pr['number']}]({pr['url']}) `{pr['head_ref']}` @ `{pr['head_sha'][:12]}`"
            if pr.get("merged"):
                buckets["verified-completed"].append(f"{ref} merged")
                continue
            if failing:
                buckets["blocked"].append(f"{ref}: failing checks {', '.join(failing)}")
            if pr["mergeable_state"] in ("dirty",):
                buckets["blocked"].append(f"{ref}: merge conflicts with `{pr['base_ref']}`")
            if pr["draft"] or not conclusions:
                buckets["partial"].append(f"{ref}: {'draft' if pr['draft'] else 'open'}, "
                                          f"{len(conclusions)} completed checks ({', '.join(sorted(set(filter(None, conclusions)))) or 'none'})")
            elif not failing:
                buckets["owner-approval-required"].append(f"{ref}: checks pass; merge is an owner decision")
            for c in pr["latest_comments"]:
                if "local-only" in c["flags"]:
                    buckets["reported-unverified"].append(f"{ref}: comment [{c['created_at']}]({c['url']}) mentions local-only material: {c['headline']}")
    for repo in data["repos"]:
        for issue in repo.get("issues", []):
            for c in issue["latest_comments"]:
                link = f"[{repo['repo']}#{issue['number']} {c['created_at']}]({c['url']})"
                if "local-only" in c["flags"]:
                    buckets["reported-unverified"].append(f"{link} by {c['author']}: {c['headline']}")
                if "blocked" in c["flags"]:
                    buckets["blocked"].append(f"{link}: {c['headline']} (keyword flag; read the comment)")
                if "owner-approval" in c["flags"]:
                    buckets["owner-approval-required"].append(f"{link}: {c['headline']} (keyword flag)")
        heads = {pr["head_sha"]: pr["number"] for pr in repo.get("pulls", [])}
        for art in repo.get("artifacts", []):
            if not art["expired"] and (art.get("head_sha") in heads or any(h[:12] in art["name"] for h in heads)):
                number = heads.get(art.get("head_sha")) or next(n for h, n in heads.items() if h[:12] in art["name"])
                buckets["ci-evidence"].append(f"{repo['repo']}#{number} head artifact `{art['name']}` ({art['bytes']:,} B) "
                                              f"until {art['expires_at']} — expiring CI evidence, not permanent storage")
    if inventory:
        fixtures = sum(1 for r in inventory["assets"].values() if r.get("identity", "").startswith("bm-fixture/"))
        if fixtures:
            buckets["next-executable"].append(f"{fixtures} synthetic fixture assets in the inventory are test output only (not listed)")
        for rec in inventory["assets"].values():
            if rec.get("identity", "").startswith("bm-fixture/"):
                continue
            state = rec.get("retrieval", {}).get("state", "unverified")
            label = f"`{rec['asset_id']}` ({rec['category']}, {rec['file']['bytes']:,} B, sha256 `{rec['file']['sha256'][:12]}`)"
            if state == "durable":
                buckets["verified-completed"].append(f"{label}: retrievable from durable storage")
            elif state in ("local-only", "unverified"):
                buckets["local-awaiting-transfer"].append(f"{label}: {state}")
            else:
                buckets["blocked"].append(f"{label}: unretrievable")
    for claim in claims:
        buckets[claim.get("bucket", "next-executable")].append(f"{claim['text']} ({claim.get('owner', 'unassigned')}; {claim.get('source', '')})")
    # collapse identical asset lines to keep reports readable
    for key in buckets:
        if len(buckets[key]) > 40:
            extra = len(buckets[key]) - 30
            buckets[key] = buckets[key][:30] + [f"… and {extra} more (see JSON report)"]
    return buckets


TITLES = {"verified-completed": "Verified completed", "ci-evidence": "CI evidence for tracked heads (expiring)",
          "reported-unverified": "Reported but unverified",
          "local-awaiting-transfer": "Local work awaiting transfer", "partial": "Partially completed",
          "blocked": "Blocked", "owner-approval-required": "Owner approval required",
          "next-executable": "Next executable tasks"}


def render_markdown(data, buckets, agent):
    md = [f"## Production coordination report — {data['generated_at']}", "",
          f"Generated by `bmprod sync` ({agent}), read-only GitHub REST snapshot. Keyword flags are prompts to read the linked comment, not conclusions.", "",
          "### Heads", "", "| Repository | Default branch head | Open tracked PRs |", "|---|---|---|"]
    for repo in data["repos"]:
        head = repo.get("recent_commits", [{}])[0] if repo.get("recent_commits") else {}
        prs = ", ".join(f"[#{p['number']}]({p['url']}) `{p['head_sha'][:10]}`{' draft' if p['draft'] else ''}"
                        for p in repo.get("pulls", [])) or "—"
        md.append(f"| [{repo['repo']}]({repo['url']}){' (private)' if repo.get('private') else ''} | "
                  f"`{repo.get('default_branch', '?')}` @ [`{head.get('sha', '')[:10]}`]({head.get('url', '')}) {head.get('date', '')} | {prs} |")
    for key, title in TITLES.items():
        md += ["", f"### {title}", ""] + ([f"- {x}" for x in buckets[key]] or ["- none found"])
    if data["errors"]:
        md += ["", "### Read errors", ""] + [f"- {e['repo']}: HTTP {e['status']} {e['detail']}" for e in data["errors"]]
    return "\n".join(md) + "\n"


def run(publish=False, write=False, issue=None, config_path=None, agent="Claude (production automation)", token=None):
    config = json.loads(Path(config_path or PRODUCTION_ROOT / "coordination.json").read_text())
    gh = GitHub(token)
    data = collect(config, gh)
    inv_path = registry.inventory_path()
    inventory = read_json(inv_path)
    claims = read_json(production_home() / "coordination-claims.json", [])
    buckets = classify(data, inventory, claims)
    md = render_markdown(data, buckets, agent)
    stamp = data["generated_at"].replace(":", "").replace("-", "")
    out_dir = production_home() / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / f"coordination-{stamp}.json", {**data, "buckets": buckets, "api_calls": gh.calls})
    (out_dir / f"coordination-{stamp}.md").write_text(md)
    result = {"markdown": str(out_dir / f"coordination-{stamp}.md"), "json": str(out_dir / f"coordination-{stamp}.json"),
              "api_calls": gh.calls, "published": None}
    if publish:
        if not write:
            raise SystemExit("refusing to publish without --write (read-only by default)")
        target = issue or config["coordination_issue"]
        leaks = scan_secrets(md)
        if leaks:
            raise SystemExit(f"refusing to publish: report matches secret patterns {leaks}")
        repo, number = target.split("#")
        posted = gh.request("POST", f"repos/{repo}/issues/{number}/comments", {"body": md + "\n---\n_Generated by `bmprod sync`_\n"})
        result["published"] = posted["html_url"]
    return result
