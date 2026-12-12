"""Replay a repository's own GitHub Actions job locally, step for step.

The goal is one source of truth: the workflow file. Nothing here re-implements a gate.
Each `run:` step executes as GitHub would run it (bash -eo pipefail, the job's defaults,
matrix substitution, GITHUB_ENV / GITHUB_PATH / GITHUB_OUTPUT). The common `uses:`
actions are mapped to local equivalents, and anything else fails closed.

Safety, enforced before a single step runs:
  * jobs that deploy, release, publish or need secrets are refused (no override);
  * `secrets.*` anywhere in the job refuses it; `vars.*` evaluate to '' (unset);
  * every run happens in a disposable `git worktree` at an exact commit, never in the
    caller's checkout, and the worktree is removed afterwards unless --keep;
  * receipts are redacted for token patterns before they are written.

Deviations from GitHub's runner (tool substitutions such as a different browser build)
are listed in the receipt, never hidden.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (first_line, git, infra_home, now_iso, redact, sha256_file,  # noqa: E402
                    tools_home, write_json_atomic)

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: run `infra/lemuria bootstrap` (creates the infra venv)")


DENY_JOB_WORDS = re.compile(r"deploy|release|publish|production", re.I)
DENY_RUN = [
    (re.compile(r"\bvercel\b[^\n]*\b(deploy|--prod|promote|alias)\b"), "Vercel deployment"),
    (re.compile(r"\bgh\s+release\s+(create|upload|edit|delete)"), "GitHub release change"),
    (re.compile(r"\bgit\s+push\b"), "git push"),
    (re.compile(r"\bgit\s+tag\b"), "git tag"),
    (re.compile(r"\bsupabase\s+(link|db\s+push|functions\s+deploy|secrets\s+set)"), "hosted Supabase change"),
    (re.compile(r"\bnpm\s+publish\b"), "npm publish"),
    (re.compile(r"\bgh\s+(api|pr|issue)\b[^\n]*(-X\s*(POST|PATCH|PUT|DELETE)|\b(comment|merge|create|close|edit)\b)"), "GitHub write"),
]
EXPR = re.compile(r"\$\{\{\s*(.+?)\s*\}\}")


class Refused(Exception):
    pass


# ---------------------------------------------------------------- expressions

_TOKEN = re.compile(r"\s*(?:(\|\||&&|==|!=|!|\(|\)|,)|('(?:[^']|'')*')|(-?\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z0-9_\-]*(?:\.[A-Za-z0-9_\-*]+)*))")


def _lookup(ctx: dict, path: str):
    if path.startswith("secrets."):
        raise Refused(f"expression reads {path}; secrets are never available to a local replay")
    cur = ctx
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return ""
    return cur


def evaluate(expr: str, ctx: dict, status: dict):
    """Evaluate the subset of GitHub expression syntax the Lemuria workflows use."""
    tokens, pos = [], 0
    while pos < len(expr):
        m = _TOKEN.match(expr, pos)
        if not m or m.end() == pos:
            if expr[pos:].strip() == "":
                break
            raise Refused(f"unsupported expression syntax: {expr!r}")
        pos = m.end()
        op, s, num, ident = m.groups()
        if op:
            tokens.append(("op", op))
        elif s is not None:
            tokens.append(("v", s[1:-1].replace("''", "'")))
        elif num is not None:
            tokens.append(("v", float(num)))
        else:
            tokens.append(("id", ident))
    i = 0

    def peek():
        return tokens[i] if i < len(tokens) else (None, None)

    def take():
        nonlocal i
        i += 1
        return tokens[i - 1]

    def primary():
        kind, val = take()
        if kind == "op" and val == "(":
            v = orx()
            take()
            return v
        if kind == "op" and val == "!":
            return not truthy(primary())
        if kind == "v":
            return val
        if kind == "id":
            if peek() == ("op", "("):
                take()
                args = []
                while peek() != ("op", ")"):
                    args.append(orx())
                    if peek() == ("op", ","):
                        take()
                take()
                return call(val, args)
            if val in ("true", "false"):
                return val == "true"
            if val == "null":
                return None
            return _lookup(ctx, val)
        raise Refused(f"unsupported expression: {expr!r}")

    def call(name, args):
        if name == "always":
            return True
        if name == "success":
            return not status["failed"]
        if name == "failure":
            return status["failed"]
        if name == "cancelled":
            return False
        if name == "contains":
            hay, needle = args
            return (needle in hay) if isinstance(hay, (list, str)) else False
        if name in ("startsWith", "endsWith"):
            a, b = (str(x).lower() for x in args)
            return a.startswith(b) if name == "startsWith" else a.endswith(b)
        if name == "format":
            fmt, *rest = args
            return re.sub(r"\{(\d+)\}", lambda m: str(rest[int(m.group(1))]), fmt)
        raise Refused(f"unsupported expression function {name}()")

    def cmp():
        left = primary()
        while peek() in (("op", "=="), ("op", "!=")):
            op = take()[1]
            right = primary()
            eq = str(left).lower() == str(right).lower() if isinstance(left, str) or isinstance(right, str) else left == right
            left = eq if op == "==" else not eq
        return left

    def andx():
        left = cmp()
        while peek() == ("op", "&&"):
            take()
            right = cmp()
            left = right if truthy(left) else left
        return left

    def orx():
        left = andx()
        while peek() == ("op", "||"):
            take()
            right = andx()
            left = left if truthy(left) else right
        return left

    value = orx()
    if i != len(tokens):
        raise Refused(f"unsupported expression: {expr!r}")
    return value


def truthy(v) -> bool:
    return v not in (False, None, "", 0, 0.0)


def substitute(text: str, ctx: dict, status: dict) -> str:
    def rep(m):
        v = evaluate(m.group(1), ctx, status)
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        return "" if v is None else str(v)
    return EXPR.sub(rep, text)


def condition(expr, ctx, status) -> bool:
    if expr is None:
        return not status["failed"]
    expr = str(expr).strip()
    m = re.fullmatch(r"\$\{\{\s*(.+?)\s*\}\}", expr)
    expr = m.group(1) if m else expr
    uses_status = re.search(r"\b(always|success|failure|cancelled)\s*\(", expr)
    value = truthy(evaluate(expr, ctx, status))
    return value if uses_status else (value and not status["failed"])


# ---------------------------------------------------------------- safety

def safety_check(job_name: str, job: dict, workflow: dict) -> None:
    if DENY_JOB_WORDS.search(job_name):
        raise Refused(f"job '{job_name}' looks like a deploy/release/production job; local replay refuses it")
    blob = yaml.safe_dump({"job": job, "env": workflow.get("env")})
    if "secrets." in blob:
        raise Refused(f"job '{job_name}' references secrets; local replay refuses it")
    for step in job.get("steps", []):
        for pat, what in DENY_RUN:
            if pat.search(str(step.get("run", ""))):
                raise Refused(f"step '{step.get('name') or step.get('run', '')[:40]}' performs a {what}; refused")


# ---------------------------------------------------------------- runtimes

def node_for(major: str) -> Path | None:
    """Directory holding a `node` binary of the requested major version."""
    major = str(major).strip().lstrip("v").split(".")[0]
    candidates = [tools_home() / f"node{major}" / "bin", Path(f"/opt/node{major}/bin")]
    cur = shutil.which("node")
    if cur:
        candidates.append(Path(cur).resolve().parent)
    for c in candidates:
        v = first_line([str(c / "node"), "--version"])
        if v and v.lstrip("v").split(".")[0] == major:
            return c
    return None


def python_for(version: str, venv_dir: Path) -> tuple[Path | None, str | None]:
    """A venv with the requested python minor; uv supplies interpreters that are missing."""
    want = str(version).strip()
    for exe in (f"python{want}", "python3"):
        v = first_line([exe, "--version"])
        if v and v.split()[-1].startswith(want + ".") or (v and v.split()[-1] == want):
            subprocess.run([exe, "-m", "venv", str(venv_dir)], check=True)
            return venv_dir / "bin", None
    uv = shutil.which("uv") or str(tools_home() / "venv" / "bin" / "uv")
    if os.path.exists(uv):
        cp = subprocess.run([uv, "venv", "--seed", "--python", want, str(venv_dir)], capture_output=True, text=True)
        if cp.returncode == 0:
            return venv_dir / "bin", None
        return None, f"uv could not provide Python {want}: {cp.stderr.strip()[-300:]}"
    return None, f"Python {want} is not installed and uv is unavailable"


def pinned_playwright_specs(job: dict, wt: Path) -> list[Path]:
    """browsers.json of every Playwright version the job pins, fetched from the npm registry.

    Workflows install Playwright and download its browser in one step, so the revision has
    to be known before that step runs.
    """
    text = yaml.safe_dump(job)
    for pkg in glob.glob(str(wt / "package.json")) + glob.glob(str(wt / "*/package.json")):
        text += Path(pkg).read_text(errors="replace")
    versions = set(re.findall(r"playwright(?:-core)?@(\d+\.\d+\.\d+)", text))
    versions |= set(re.findall(r'"(?:@playwright/test|playwright)"\s*:\s*"[\^~]?(\d+\.\d+\.\d+)"', text))
    out = []
    for v in sorted(versions):
        meta = infra_home() / "pw-meta" / v
        spec = meta / "package" / "browsers.json"
        if not spec.exists():
            meta.mkdir(parents=True, exist_ok=True)
            cp = subprocess.run(["npm", "pack", f"playwright-core@{v}", "--pack-destination", str(meta), "--silent"],
                                capture_output=True, text=True)
            tgz = meta / (cp.stdout.strip().splitlines() or [""])[-1]
            if cp.returncode == 0 and tgz.is_file():
                subprocess.run(["tar", "xzf", str(tgz), "-C", str(meta), "package/browsers.json"], capture_output=True)
                tgz.unlink()
        if spec.exists():
            out.append(spec)
    return out


def browser_aliases(alias_root: Path, search_roots: list[Path], extra_specs: list[Path] = ()) -> list[str]:
    """Map each pinned Playwright Chromium revision onto the preinstalled build.

    Pinned browser downloads are blocked by this environment's network policy. The
    substitution is reported as a deviation in the receipt.
    """
    installed = sorted(glob.glob("/opt/pw-browsers/chromium-[0-9]*"))
    shells = sorted(glob.glob("/opt/pw-browsers/chromium_headless_shell-[0-9]*"))
    if not installed:
        return []
    full = Path(installed[-1])
    shell = Path(shells[-1]) if shells else None
    have_rev = full.name.split("-")[-1]
    notes = []
    pats = []
    for root in search_roots:
        pats += [f"{root}/node_modules/playwright-core/browsers.json",
                 f"{root}/*/node_modules/playwright-core/browsers.json",
                 f"{root}/*/*/node_modules/playwright-core/browsers.json"]
    pats.append(str(Path(shutil.which("node") or "/x").resolve().parent.parent / "lib/node_modules/playwright-core/browsers.json"))
    for f in {p for pat in pats for p in glob.glob(pat)} | {str(s) for s in extra_specs}:
        try:
            spec = json.load(open(f))
        except (OSError, ValueError):
            continue
        for b in spec.get("browsers", []):
            rev = b.get("revision")
            exact = Path("/opt/pw-browsers") / f"{b.get('name', '').replace('-', '_')}-{rev}"
            if rev and exact.exists() and b.get("name") not in ("chromium", "chromium-headless-shell"):
                link = alias_root / exact.name
                if not link.exists():
                    link.symlink_to(exact)
                continue
            if b.get("name") not in ("chromium", "chromium-headless-shell") or not rev:
                continue
            for kind, src, legacy, exe_new, exe_old in (
                ("chromium", full / "chrome-linux64", "chrome-linux", "chrome", "chrome"),
                ("chromium_headless_shell", shell and shell / "chrome-headless-shell-linux64", "chrome-linux",
                 "chrome-headless-shell", "headless_shell"),
            ):
                if src is None or not src.exists():
                    continue
                d = alias_root / f"{kind}-{rev}"
                note = (f"Playwright {kind} revision {rev} ({b.get('browserVersion', '?')}) is served by the "
                        f"preinstalled revision {have_rev}; the pinned build cannot be downloaded here")
                if (alias_root / f"{kind}-{rev}" / "INSTALLATION_COMPLETE").exists():
                    notes.append(note)
                    continue
                if rev == have_rev:
                    real = full if kind == "chromium" else shell
                    if d.is_symlink() or d.exists():
                        continue
                    d.parent.mkdir(parents=True, exist_ok=True)
                    d.symlink_to(real)
                    continue
                for layout in (legacy, src.name):
                    ld = d / layout
                    ld.mkdir(parents=True, exist_ok=True)
                    for entry in src.iterdir():
                        link = ld / entry.name
                        if not link.exists():
                            link.symlink_to(entry)
                    if exe_old != exe_new and not (ld / exe_old).exists():
                        (ld / exe_old).symlink_to(src / exe_new)
                (d / "INSTALLATION_COMPLETE").touch()
                (d / "DEPENDENCIES_VALIDATED").touch()
                notes.append(note)
    return notes


# ---------------------------------------------------------------- runner

class Replay:
    def __init__(self, repo: Path, workflow: Path, job_name: str, matrix: dict, ref: str,
                 keep: bool, out: Path, only: list[str] | None, skip: list[str] | None,
                 extra_env: dict | None = None):
        self.repo, self.workflow_path, self.job_name = repo, workflow, job_name
        self.matrix, self.ref, self.keep, self.out = matrix, ref, keep, out
        self.only, self.skip = only, skip
        self.extra_env = extra_env or {}
        self.wf = yaml.safe_load(workflow.read_text())
        jobs = self.wf.get("jobs", {})
        if job_name not in jobs:
            raise SystemExit(f"job '{job_name}' not in {workflow.name}; jobs: {', '.join(jobs)}")
        self.job = jobs[job_name]
        self.deviations: list[str] = []
        self.steps: list[dict] = []

    def plan(self) -> list[dict]:
        safety_check(self.job_name, self.job, self.wf)
        mx = (self.job.get("strategy") or {}).get("matrix") or {}
        for key, values in mx.items():
            if key in ("include", "exclude"):
                continue
            if key not in self.matrix:
                raise SystemExit(f"matrix '{key}' needs a value: --matrix {key}=<{'|'.join(map(str, values))}>")
            if str(self.matrix[key]) not in [str(v) for v in values]:
                raise SystemExit(f"matrix {key}={self.matrix[key]} is not one of {values}")
        out = []
        for n, st in enumerate(self.job.get("steps", []), 1):
            name = st.get("name") or (st.get("uses") or st.get("run", "").strip().splitlines()[0])[:80]
            out.append({"n": n, "name": name, "kind": "uses" if "uses" in st else "run", "if": st.get("if")})
        return out

    def run(self) -> dict:
        plan = self.plan()
        sha = git(self.repo, "rev-parse", self.ref)
        if not sha:
            raise SystemExit(f"cannot resolve {self.ref} in {self.repo}")
        mx_tag = "-".join(f"{k}={v}" for k, v in sorted(self.matrix.items())) or "nomatrix"
        run_id = f"{self.repo.name}-{sha[:8]}-{self.job_name}-{mx_tag}-{time.strftime('%Y%m%dT%H%M%S')}-{os.urandom(3).hex()}"
        base = infra_home() / "ci" / run_id
        wt, temp, logs = base / "work", base / "runner-temp", base / "logs"
        temp.mkdir(parents=True)
        logs.mkdir()
        alias_root = infra_home() / "pw-browser-aliases"
        alias_root.mkdir(exist_ok=True)
        add = subprocess.run(["git", "-C", str(self.repo), "worktree", "add", "--detach", str(wt), sha],
                             capture_output=True, text=True)
        if add.returncode != 0:
            raise SystemExit(f"worktree add failed: {add.stderr.strip()}")
        wf_rel = os.path.relpath(self.workflow_path.resolve(), self.repo.resolve())
        receipt = {
            "schema": "lemuria-ci-local-receipt/1",
            "repo": self.repo.name,
            "remote": git(self.repo, "remote", "get-url", "origin"),
            "ref": self.ref, "commit": sha,
            "workflow": wf_rel, "workflow_sha256": sha256_file(self.workflow_path),
            "job": self.job_name, "matrix": self.matrix,
            "started": now_iso(), "host": {"runner": "local replay (infra/lib/ci_local.py)", "os": first_line(["uname", "-sr"])},
            "deviations": self.deviations, "steps": self.steps,
        }
        path_extra: list[str] = []
        env = dict(os.environ)
        for k in list(env):
            if k.startswith(("GITHUB_", "RUNNER_", "ACTIONS_")) or k in ("GH_TOKEN", "GITHUB_TOKEN"):
                env.pop(k)
        gh_env_file, gh_path_file, gh_out_file, gh_sum = (temp / "_env", temp / "_path", temp / "_output", temp / "_summary.md")
        env.update({
            "CI": "true", "GITHUB_ACTIONS": "true", "GITHUB_WORKSPACE": str(wt), "GITHUB_SHA": sha,
            "GITHUB_REF": f"refs/heads/local-replay", "GITHUB_EVENT_NAME": "local_replay",
            "GITHUB_REPOSITORY": (receipt["remote"] or "").removeprefix("https://github.com/").removesuffix(".git"),
            "RUNNER_TEMP": str(temp), "RUNNER_OS": "Linux", "PLAYWRIGHT_BROWSERS_PATH": str(alias_root),
        })
        # GitHub runners do not sign commits; host signing helpers may live in the hidden /tmp.
        n = int(env.get("GIT_CONFIG_COUNT", "0") or 0)
        env.update({"GIT_CONFIG_COUNT": str(n + 2), f"GIT_CONFIG_KEY_{n}": "commit.gpgsign", f"GIT_CONFIG_VALUE_{n}": "false",
                    f"GIT_CONFIG_KEY_{n + 1}": "tag.gpgsign", f"GIT_CONFIG_VALUE_{n + 1}": "false"})
        env.update({k: str(v) for k, v in (self.wf.get("env") or {}).items()})
        ctx = {
            "matrix": dict(self.matrix),
            "github": {"sha": sha, "workspace": str(wt), "ref": env["GITHUB_REF"], "event_name": "local_replay",
                       "repository": env["GITHUB_REPOSITORY"], "run_id": run_id, "event": {}},
            "runner": {"temp": str(temp), "os": "Linux"},
            "env": {}, "vars": {}, "steps": {},
        }
        status = {"failed": False}
        if not condition(self.job.get("if"), ctx, status) and self.job.get("if") is not None:
            raise Refused(f"job condition is false for a local replay: {self.job.get('if')}")
        job_env = {k: substitute(str(v), ctx, status) for k, v in (self.job.get("env") or {}).items()}
        env.update(job_env)
        ctx["env"].update(job_env)
        defaults = ((self.job.get("defaults") or {}).get("run") or (self.wf.get("defaults") or {}).get("run") or {})
        env.update(self.extra_env)
        if self.extra_env:
            self.deviations.append("extra environment supplied by the caller: " + ", ".join(sorted(self.extra_env)))
        if self.job.get("services"):
            self.deviations.append("job services are not started by the replay")
        if self.job.get("container"):
            raise Refused("job runs in a container image; not supported by the local replay")
        if self.job.get("needs"):
            self.deviations.append(f"needs {self.job['needs']} not replayed; GitHub runs it on a separate runner")
        exit_code = 0
        private_tmp = self.private_tmp = None
        under_tmp = str(base.resolve()).startswith("/tmp/")
        if os.geteuid() == 0 and shutil.which("unshare") and not under_tmp:
            private_tmp = self.private_tmp = base / "tmp"
            private_tmp.mkdir(mode=0o1777)
            os.chmod(private_tmp, 0o1777)
            self.deviations.append("each replay gets a private /tmp (mount namespace) so fixed /tmp paths behave as on a fresh runner")
        else:
            self.deviations.append("shared /tmp: not root, no unshare, or LEMURIA_INFRA_HOME under /tmp; workflows that assume a fresh /tmp may collide with earlier runs")
        pw_specs = pinned_playwright_specs(self.job, wt)
        self.deviations.extend(browser_aliases(alias_root, [wt, temp], pw_specs))
        try:
            for item, st in zip(plan, self.job.get("steps", [])):
                rec = {"n": item["n"], "name": item["name"], "kind": item["kind"]}
                self.steps.append(rec)
                if self.only and not any(o.lower() in item["name"].lower() for o in self.only):
                    rec["status"] = "not-selected"
                    continue
                if self.skip and any(s.lower() in item["name"].lower() for s in self.skip):
                    rec["status"] = "skipped-by-caller"
                    self.deviations.append(f"step {item['n']} '{item['name']}' skipped by the caller")
                    continue
                if not condition(st.get("if"), ctx, status):
                    rec["status"] = "skipped-condition"
                    continue
                step_env = dict(env)
                for k, v in (st.get("env") or {}).items():
                    step_env[k] = substitute(str(v), ctx, status)
                step_env["PATH"] = os.pathsep.join(path_extra + [env["PATH"]])
                for f in (gh_env_file, gh_path_file, gh_out_file):
                    f.write_text("")
                step_env.update({"GITHUB_ENV": str(gh_env_file), "GITHUB_PATH": str(gh_path_file),
                                 "GITHUB_OUTPUT": str(gh_out_file), "GITHUB_STEP_SUMMARY": str(gh_sum)})
                t0 = time.time()
                log = logs / f"{item['n']:02d}.log"
                if "uses" in st:
                    code, note = self._uses(st, ctx, status, step_env, wt, temp, path_extra, base)
                    log.write_text(note + "\n")
                else:
                    self.deviations.extend(browser_aliases(alias_root, [wt, temp], pw_specs))
                    wd = st.get("working-directory") or defaults.get("working-directory") or "."
                    wd = substitute(str(wd), ctx, status)
                    shell = st.get("shell") or defaults.get("shell") or "bash"
                    script = substitute(str(st["run"]), ctx, status)
                    script_file = temp / f"_step{item['n']:02d}.sh"
                    script_file.write_text(script)
                    if shell not in ("bash", "sh"):
                        raise Refused(f"shell '{shell}' unsupported")
                    cmd = ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script_file)] if shell == "bash" \
                        else ["sh", "-e", str(script_file)]
                    if private_tmp:
                        # fresh-runner semantics: this run's own /tmp, shared by its steps only
                        cmd = ["unshare", "-m", "--propagation", "private", "bash", "-c",
                               'mount --bind "$0" /tmp && exec "$@"', str(private_tmp), *cmd]
                    timeout = st.get("timeout-minutes") or self.job.get("timeout-minutes")
                    with open(log, "w") as fh:
                        try:
                            p = subprocess.run(cmd, cwd=wt / wd, env=step_env, stdout=fh, stderr=subprocess.STDOUT,
                                               timeout=float(timeout) * 60 if timeout else None)
                            code = p.returncode
                        except subprocess.TimeoutExpired:
                            code = 124
                            fh.write(f"\n[ci-local] step timed out after {timeout} minutes\n")
                    note = ""
                rec["seconds"] = round(time.time() - t0, 1)
                rec["exit"] = code
                if note:
                    rec["note"] = note
                rec["log"] = str(log.relative_to(base))
                self._absorb(gh_env_file, gh_path_file, gh_out_file, env, ctx, path_extra, st)
                if code != 0 and not st.get("continue-on-error"):
                    rec["status"] = "failed"
                    status["failed"] = True
                    exit_code = exit_code or code
                    tail = redact(log.read_text(errors="replace")[-2500:])
                    rec["tail"] = tail
                else:
                    rec["status"] = "passed"
                print(f"[ci-local] {item['n']:>2} {rec['status']:<9} {rec.get('seconds', 0):>7}s  {item['name']}", flush=True)
        finally:
            receipt["finished"] = now_iso()
            receipt["result"] = "failed" if status["failed"] else "passed"
            receipt["deviations"] = sorted(set(self.deviations))
            receipt["state_dir"] = str(base)
            if not self.keep:
                subprocess.run(["git", "-C", str(self.repo), "worktree", "remove", "--force", str(wt)], capture_output=True)
                receipt["worktree"] = "removed"
            else:
                receipt["worktree"] = str(wt)
            write_json_atomic(base / "receipt.json", json.loads(redact(json.dumps(receipt))))
            if self.out:
                write_json_atomic(self.out, json.loads(redact(json.dumps(receipt))))
        return receipt

    def _absorb(self, env_file, path_file, out_file, env, ctx, path_extra, st):
        text = env_file.read_text()
        for k, v in _parse_kv(text).items():
            env[k] = v
            ctx["env"][k] = v
        for line in path_file.read_text().splitlines():
            if line.strip():
                path_extra.insert(0, line.strip())
        if st.get("id"):
            ctx["steps"][st["id"]] = {"outputs": _parse_kv(out_file.read_text())}

    def _uses(self, st, ctx, status, env, wt, temp, path_extra, base) -> tuple[int, str]:
        action = st["uses"].split("@")[0]
        w = {k: substitute(str(v), ctx, status) for k, v in (st.get("with") or {}).items()}
        if action == "actions/checkout":
            if w.get("ref") or w.get("repository"):
                return 1, f"checkout of another ref/repository ({w}) is not supported"
            return 0, f"worktree at {ctx['github']['sha']}"
        if action == "actions/setup-node":
            want = w.get("node-version") or ""
            if not want and w.get("node-version-file"):
                want = (wt / w["node-version-file"]).read_text().strip()
            d = node_for(want)
            if not d:
                return 1, f"Node {want} is not installed (run `infra/lemuria bootstrap`)"
            path_extra.insert(0, str(d))
            return 0, f"node {first_line([str(d / 'node'), '--version'])} from {d}"
        if action == "actions/setup-python":
            want = w.get("python-version", "3")
            d, err = python_for(want, temp / f"python-{want}")
            if not d:
                return 1, err
            path_extra.insert(0, str(d))
            return 0, f"{first_line([str(d / 'python'), '--version'])} venv at {d.parent}"
        if action == "supabase/setup-cli":
            want = w.get("version", "latest")
            got = first_line(["supabase", "--version"], env=env)
            if not got:
                return 1, "supabase CLI not installed (run `infra/lemuria bootstrap`)"
            if want != "latest" and got.strip() != want:
                return 1, f"supabase CLI {got} installed, workflow pins {want}"
            return 0, f"supabase {got}"
        if action == "actions/upload-artifact":
            dest = base / "artifacts" / (w.get("name") or "artifact")
            dest.mkdir(parents=True, exist_ok=True)
            copied = 0
            for pat in [p for p in w.get("path", "").splitlines() if p.strip()]:
                pat = pat.strip()
                if getattr(self, "private_tmp", None) and (pat == "/tmp" or pat.startswith("/tmp/")):
                    pat = str(self.private_tmp) + pat[4:]  # the steps' /tmp is this run's private directory
                root = Path(pat) if os.path.isabs(pat) else wt / pat
                for f in glob.glob(str(root), recursive=True):
                    fp = Path(f)
                    if fp.is_dir():
                        shutil.copytree(fp, dest / fp.name, dirs_exist_ok=True)
                    else:
                        shutil.copy2(fp, dest / fp.name)
                    copied += 1
            if copied == 0 and w.get("if-no-files-found", "warn") == "error":
                return 1, f"no files found for {w.get('path')}"
            return 0, f"{copied} path(s) kept locally in {dest}"
        if action in ("actions/cache", "actions/cache/restore", "actions/cache/save"):
            return 0, "cache is a no-op locally"
        return 1, f"action {st['uses']} has no local mapping; the replay fails closed"


def _parse_kv(text: str) -> dict:
    out, lines, i = {}, text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)<<(.+)$", line)
        if m:
            key, delim, val = m.group(1), m.group(2), []
            i += 1
            while i < len(lines) and lines[i] != delim:
                val.append(lines[i])
                i += 1
            out[key] = "\n".join(val)
        elif "=" in line:
            k, v = line.split("=", 1)
            out[k] = v
        i += 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lemuria ci", description=__doc__.split("\n\n")[0])
    ap.add_argument("repo", help="checkout path or ecosystem repo name")
    ap.add_argument("workflow", nargs="?", help="workflow file name in .github/workflows")
    ap.add_argument("job", nargs="?")
    ap.add_argument("--matrix", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--ref", default="HEAD")
    ap.add_argument("--keep", action="store_true", help="keep the worktree for inspection")
    ap.add_argument("--plan", action="store_true", help="print the steps and safety verdict only")
    ap.add_argument("--only", action="append", help="run only steps whose name contains this text")
    ap.add_argument("--skip", action="append", help="skip steps whose name contains this text (recorded as a deviation)")
    ap.add_argument("--env", action="append", default=[], metavar="KEY=VALUE", help="extra env (recorded as a deviation)")
    ap.add_argument("--out", type=Path, help="also write the receipt here")
    a = ap.parse_args(argv)
    from common import ecosystem_repo_paths
    repos = ecosystem_repo_paths()
    repo = repos.get(a.repo, Path(a.repo)).resolve()
    wfdir = repo / ".github" / "workflows"
    if not a.workflow:
        for f in sorted(wfdir.glob("*.y*ml")):
            wf = yaml.safe_load(f.read_text())
            for jn, job in (wf.get("jobs") or {}).items():
                try:
                    safety_check(jn, job, wf)
                    verdict = "replayable"
                except Refused as e:
                    verdict = f"refused: {e}"
                mx = (job.get("strategy") or {}).get("matrix")
                print(f"{f.name:40} {jn:22} {('matrix ' + json.dumps(mx)) if mx else '':40} {verdict}")
        return 0
    wf = wfdir / a.workflow if not os.path.exists(a.workflow) else Path(a.workflow)
    if not a.job:
        jobs = list((yaml.safe_load(wf.read_text()).get("jobs") or {}))
        if len(jobs) != 1:
            sys.exit(f"name a job: {', '.join(jobs)}")
        a.job = jobs[0]
    matrix = dict(kv.split("=", 1) for kv in a.matrix)
    extra = dict(kv.split("=", 1) for kv in a.env)
    r = Replay(repo, wf, a.job, matrix, a.ref, a.keep, a.out, a.only, a.skip, extra)
    try:
        if a.plan:
            for s in r.plan():
                print(f"{s['n']:>2} {s['kind']:4} {s['name']}" + (f"   [if: {s['if']}]" if s['if'] else ""))
            print("safety: replayable")
            return 0
        rec = r.run()
    except Refused as e:
        print(f"[ci-local] REFUSED: {e}", file=sys.stderr)
        return 3
    print(f"[ci-local] {rec['result'].upper()}  {rec['repo']}@{rec['commit'][:12]} {rec['workflow']}:{rec['job']} {rec['matrix'] or ''}")
    for d in rec["deviations"]:
        print(f"[ci-local] deviation: {d}")
    print(f"[ci-local] receipt: {rec['state_dir']}/receipt.json")
    return 0 if rec["result"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
