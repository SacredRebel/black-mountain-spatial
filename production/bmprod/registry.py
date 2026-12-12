"""Private production inventory: every architectural master, export, render, film and
document with identity, provenance, checksums, storage locations and review status.

The inventory is additive. It does not replace any runtime manifest (Worlds residence
manifest, Spatial navigation.json / oak-sanctuary.json) and it is not loaded by any app.
Detailed estates (namespace `bm-estate/`) and compact Worlds residences (namespace
`worlds-residence/`) are separate identities; the registry refuses to treat one as the
other, and a crosswalk between them can only be recorded with an explicit approval.
"""
from __future__ import annotations

import fcntl
import fnmatch
import json
from contextlib import contextmanager
import re
from collections import defaultdict
from pathlib import Path

from . import storage
from .util import git_info, inside, production_home, read_json, sha256_file, utc_now, write_json

SCHEMA = "bm-production-inventory/1"
NAMESPACES = {
    "bm-estate": "Detailed Black Mountain estate studies (Spatial). Never resized into Worlds residences.",
    "worlds-residence": "Compact Lemuria Worlds runtime residences (canonical ids residence-NN-*).",
    "bm-fixture": "Synthetic test fixtures. Never an estate or a residence.",
}
CATEGORIES = {"blender-master", "geometry-export", "geometry-render", "collision-export", "navigation-metadata", "texture", "render",
              "clay-render", "wireframe-evidence", "architectural-cutaway", "walkthrough-film", "walkthrough-still",
              "contact-sheet", "documentation", "schedule", "qa-report", "review-report", "concept-illustration",
              "gameplay-capture", "source-script"}
REVIEW = {"pending", "accepted", "rejected", "superseded"}


class RegistryError(RuntimeError):
    pass


@contextmanager
def locked():
    """Serialise inventory read-modify-write across concurrent production runs."""
    path = inventory_path().with_suffix(".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def inventory_path() -> Path:
    return production_home() / "inventory" / "inventory.json"


def load(path: Path | None = None) -> dict:
    inv = read_json(path or inventory_path())
    if inv is None:
        inv = {"schema": SCHEMA, "created_at": utc_now(), "namespaces": NAMESPACES, "identities": {}, "assets": {},
               "crosswalks": [],
               "note": "Additive private production inventory; not a runtime manifest. Keep out of public repositories."}
    if inv.get("schema") != SCHEMA:
        raise RegistryError(f"unsupported inventory schema {inv.get('schema')}")
    return inv


def save(inv: dict, path: Path | None = None):
    inv["updated_at"] = utc_now()
    write_json(path or inventory_path(), inv)


def define_identity(inv, identity: str, name: str, **meta):
    ns = identity.split("/", 1)[0]
    if ns not in NAMESPACES:
        raise RegistryError(f"unknown namespace {ns!r}; allowed: {sorted(NAMESPACES)}")
    existing = inv["identities"].get(identity)
    record = {"identity": identity, "namespace": ns, "name": name, **meta}
    if existing and existing.get("name") != name:
        raise RegistryError(f"{identity} already defined as {existing['name']!r}")
    inv["identities"][identity] = {**(existing or {}), **record}
    return inv["identities"][identity]


def asset_id(identity, role, version):
    return f"{identity}#{role}@{version}"


def register(inv, *, identity, role, version, category, path, source=None, dependencies=(), master=None,
             geometry=None, materials=None, renders=(), walkthroughs=(), rights=None, responsible_agent,
             issues=(), provenance=None, store_local=True, review="pending") -> dict:
    if identity not in inv["identities"]:
        raise RegistryError(f"identity {identity} is not defined; run `bmprod registry identity` first")
    if category not in CATEGORIES:
        raise RegistryError(f"unknown category {category!r}")
    path = Path(path)
    if not path.is_file():
        raise RegistryError(f"cannot register missing file {path}")
    sha = sha256_file(path)
    aid = asset_id(identity, role, version)
    old = inv["assets"].get(aid)
    if old:
        if old["file"]["sha256"] == sha:
            return old  # idempotent
        if old["review"]["status"] == "accepted":
            raise RegistryError(f"{aid} is accepted and immutable; register a new version instead")
    locations = list(old["locations"]) if old and old["file"]["sha256"] == sha else []
    if store_local:
        loc = storage.put_local(path, sha)
        if loc not in locations:
            locations.append(loc)
    record = {
        "asset_id": aid, "identity": identity, "role": role, "version": version, "category": category,
        "file": {"name": path.name, "bytes": path.stat().st_size, "sha256": sha},
        "source": source or git_info(), "dependencies": list(dependencies), "master": master,
        "geometry": geometry, "materials": materials, "renders": list(renders), "walkthroughs": list(walkthroughs),
        "provenance": provenance or {},
        "rights": rights or {"status": "owner-review-required", "basis": "original procedural work; publication not approved"},
        "review": {"status": review, "at": utc_now() if review != "pending" else None},
        "responsible_agent": responsible_agent, "issues": list(issues), "locations": locations,
        "registered_at": utc_now(), "origin_path": str(path),
    }
    inv["assets"][aid] = record
    return record


def set_review(inv, aid, status, by, note=""):
    if status not in REVIEW:
        raise RegistryError(f"review status must be one of {sorted(REVIEW)}")
    rec = inv["assets"][aid]
    if rec["review"]["status"] == "accepted" and status != "superseded":
        raise RegistryError(f"{aid} is accepted; it can only be superseded")
    rec["review"] = {"status": status, "by": by, "at": utc_now(), "note": note}
    return rec


def add_crosswalk(inv, estate, residence, approved_by, approval_url):
    if not estate.startswith("bm-estate/") or not residence.startswith("worlds-residence/"):
        raise RegistryError("a crosswalk links one bm-estate identity to one worlds-residence identity")
    if not approval_url.startswith("https://github.com/"):
        raise RegistryError("a crosswalk needs the URL of the owner's recorded approval")
    inv["crosswalks"].append({"estate": estate, "residence": residence, "approved_by": approved_by,
                              "approval": approval_url, "recorded_at": utc_now(),
                              "meaning": "related concepts; no resizing or substitution implied"})


# -- queries -------------------------------------------------------------------------------
def select(inv, pattern="*"):
    return [a for k, a in sorted(inv["assets"].items()) if fnmatch.fnmatch(k, pattern)]


def verify(inv, pattern="*", remote=True) -> list[dict]:
    """Re-check every location of every matching asset; a record is retrievable only if a
    durable, shared location verifies. Local-only records are reported, never accepted."""
    out = []
    for rec in select(inv, pattern):
        sha = rec["file"]["sha256"]
        results = []
        for loc in rec["locations"]:
            if loc["backend"] != "local-cas" and not remote:
                continue
            res = storage.verify(loc, sha)
            loc["last_check"] = res
            results.append({**loc, **res})
        durable = any(r["retrievable"] and r.get("durable") for r in results)
        local = any(r["retrievable"] and r["backend"] == "local-cas" for r in results)
        state = "durable" if durable else ("local-only" if local else "unretrievable")
        rec["retrieval"] = {"state": state, "checked_at": utc_now()}
        out.append({"asset_id": rec["asset_id"], "state": state, "locations": results})
    return out


def locate(inv, query):
    hits = []
    for rec in inv["assets"].values():
        if query in (rec["asset_id"], rec["file"]["sha256"], rec["file"]["name"]) or rec["file"]["sha256"].startswith(query):
            hits.append({"asset_id": rec["asset_id"], "source": rec["source"], "master": rec["master"],
                         "locations": rec["locations"], "origin_path": rec.get("origin_path"),
                         "generator": rec.get("provenance", {}).get("generator")})
    return hits


def compare(inv, identity, role, v1, v2):
    a = inv["assets"].get(asset_id(identity, role, v1))
    b = inv["assets"].get(asset_id(identity, role, v2))
    if not a or not b:
        raise RegistryError("both versions must be registered")
    diff = {}
    for key in ("file", "source", "geometry", "materials", "dependencies", "review"):
        if a.get(key) != b.get(key):
            diff[key] = {"from": a.get(key), "to": b.get(key)}
    return {"identity": identity, "role": role, "from": v1, "to": v2, "identical_bytes": a["file"]["sha256"] == b["file"]["sha256"],
            "changes": diff}


def missing(inv):
    out = []
    for rec in inv["assets"].values():
        origin_ok = Path(rec.get("origin_path", "")).is_file() and sha256_file(rec["origin_path"]) == rec["file"]["sha256"]
        stored = any(storage.verify(l, rec["file"]["sha256"])["retrievable"] for l in rec["locations"] if l["backend"] == "local-cas")
        if not origin_ok and not stored and not any(l.get("durable") for l in rec["locations"]):
            out.append({"asset_id": rec["asset_id"], "detail": "no copy found at origin, local store or durable location"})
    return out


def stale(inv):
    """Renders/films/docs whose recorded master is not the latest registered master for
    that identity, or whose render sidecar names a different master hash."""
    latest = {}
    for rec in inv["assets"].values():
        if rec["category"] == "blender-master" and rec["review"]["status"] != "superseded":
            cur = latest.get(rec["identity"])
            if cur is None or rec["registered_at"] > cur["registered_at"]:
                latest[rec["identity"]] = rec
    out = []
    for rec in inv["assets"].values():
        if rec["category"] in ("blender-master", "source-script"):
            continue
        master_sha = (rec.get("provenance") or {}).get("master_sha256")
        head = latest.get(rec["identity"])
        if head and master_sha and master_sha != head["file"]["sha256"]:
            out.append({"asset_id": rec["asset_id"], "rendered_from": master_sha[:12],
                        "current_master": head["asset_id"], "current_sha": head["file"]["sha256"][:12]})
    return out


def duplicates(inv):
    by_sha = defaultdict(list)
    for rec in inv["assets"].values():
        by_sha[rec["file"]["sha256"]].append(rec["asset_id"])
    return [{"sha256": k, "assets": v} for k, v in by_sha.items() if len(v) > 1]


def dependency_check(inv):
    problems = []
    for rec in inv["assets"].values():
        for dep in rec["dependencies"] + ([rec["master"]] if rec.get("master") else []):
            if dep not in inv["assets"]:
                problems.append({"asset_id": rec["asset_id"], "dependency": dep, "detail": "not registered"})
        if rec["identity"].startswith("bm-estate/") and any(d.startswith("worlds-residence/") for d in rec["dependencies"]):
            problems.append({"asset_id": rec["asset_id"], "detail": "estate asset depends on a Worlds residence asset"})
    return problems


def report(inv) -> tuple[dict, str]:
    assets = list(inv["assets"].values())
    by_identity = defaultdict(list)
    for a in assets:
        by_identity[a["identity"]].append(a)
    summary = {
        "generated_at": utc_now(), "schema": SCHEMA, "identities": len(inv["identities"]), "assets": len(assets),
        "bytes": sum(a["file"]["bytes"] for a in assets),
        "retrieval": {s: sum(1 for a in assets if a.get("retrieval", {}).get("state") == s)
                      for s in ("durable", "local-only", "unretrievable")},
        "unverified": sum(1 for a in assets if "retrieval" not in a),
        "review": {s: sum(1 for a in assets if a["review"]["status"] == s) for s in sorted(REVIEW)},
        "stale": stale(inv), "duplicates": duplicates(inv), "dependency_problems": dependency_check(inv),
    }
    md = [f"# Production inventory report — {summary['generated_at']}", "",
          f"{summary['assets']} assets, {summary['bytes'] / 1e6:.1f} MB across {summary['identities']} identities. "
          f"Retrieval: {summary['retrieval']['durable']} durable, {summary['retrieval']['local-only']} local-only, "
          f"{summary['retrieval']['unretrievable']} unretrievable, {summary['unverified']} not yet verified.", ""]
    for identity, rows in sorted(by_identity.items()):
        ident = inv["identities"].get(identity, {})
        md += [f"## {identity} — {ident.get('name', '')}", "",
               "| Asset | Category | Bytes | SHA-256 | Retrieval | Review |", "|---|---|---:|---|---|---|"]
        for a in sorted(rows, key=lambda r: (r["category"], r["role"])):
            md.append(f"| `{a['role']}@{a['version']}` | {a['category']} | {a['file']['bytes']:,} | `{a['file']['sha256'][:16]}` | "
                      f"{a.get('retrieval', {}).get('state', 'unverified')} | {a['review']['status']} |")
        md.append("")
    for key, title in (("stale", "Stale outputs"), ("duplicates", "Duplicate bytes"), ("dependency_problems", "Dependency problems")):
        md += [f"## {title}", ""] + ([f"- `{json.dumps(x)}`" for x in summary[key]] or ["None."]) + [""]
    return summary, "\n".join(md)


# -- registering a production run ------------------------------------------------------------
def register_run(params: dict) -> dict:
    """Host stage: register the outputs of a production run according to its `register` rules.

    params: identity, name, version, agent, rules [{glob, category, role}], master_glob,
            run (run dir), source, identity_meta.
    """
    with locked():
        return _register_run(params)


def _register_run(params: dict) -> dict:
    run = Path(params["run"])
    inv = load()
    define_identity(inv, params["identity"], params["name"], **params.get("identity_meta", {}))
    version = params["version"]
    master_id = None
    registered, issues = [], []
    rules = params["rules"]
    files = sorted(p for p in run.rglob("*") if p.is_file() and "logs" not in p.parts and p.name not in ("state.json", ".lock"))
    # masters first, so other records can point at them
    ordered = sorted(rules, key=lambda r: r["category"] != "blender-master")
    seen = set()
    for rule in ordered:
        for path in files:
            rel = str(path.relative_to(run))
            if rel in seen or not fnmatch.fnmatch(rel, rule["glob"]):
                continue
            seen.add(rel)
            sidecar = path.with_suffix(".json")
            meta = read_json(sidecar, {}) if path.suffix in (".png", ".jpg") and sidecar.is_file() else {}
            role = rule["role"].format(stem=path.stem, name=path.name, parent=path.parent.name)
            category = meta.get("category") if rule.get("category") == "from-sidecar" else rule["category"]
            category = category or "render"
            rec = register(inv, identity=params["identity"], role=role, version=version, category=category, path=path,
                           source=params.get("source"), master=master_id if category != "blender-master" else None,
                           geometry=rule.get("geometry"), provenance={**meta, "generator": rule.get("generator")},
                           responsible_agent=params["agent"], issues=rule.get("issues", []))
            if category == "blender-master" and rule.get("primary"):
                master_id = rec["asset_id"]
            registered.append(rec["asset_id"])
    # Records of this identity and version that came from this run directory but are no longer
    # produced by it (a removed camera or preset) are retired, never left looking current.
    retired = []
    for aid, rec in inv["assets"].items():
        origin = rec.get("origin_path", "")
        if (rec.get("identity") == params["identity"] and rec.get("version") == version and aid not in registered
                and origin and inside(Path(origin), run) and not Path(origin).is_file()
                and rec["review"]["status"] in ("pending", "rejected")):
            set_review(inv, aid, "superseded", params["agent"], "no longer produced by the production run")
            retired.append(aid)
    save(inv)
    missing_rules = [r["glob"] for r in rules if r.get("required") and not any(fnmatch.fnmatch(s, r["glob"]) for s in seen)]
    findings = [{"check": "missing-required-output", "severity": "error", "object": g, "detail": "no file matched"}
                for g in missing_rules]
    return {"registered": len(registered), "assets": registered, "master": master_id, "inventory": str(inventory_path()),
            "findings": findings, "passed": not findings, "retired": retired,
            "summary": f"{len(registered)} assets registered, {len(retired)} retired"}
