"""Automated asset consumption: authorized retrieval, verified cache, device selection,
acceptance gate, promotion and rollback (V44-C). Extends handoff.py; adds no registry.

    infra/lemuria asset fetch    HANDOFF.json [--consumer LOGIN]          retrieve + verify into the cache
    infra/lemuria asset select   HANDOFF.json --device desktop|mobile|xr   which file an app loads
    infra/lemuria asset gate     HANDOFF.json --app <repo> [--artifacts DIR] [--browser] [--out DIR]
    infra/lemuria asset promote  HANDOFF.json --app <repo> --gate DIR/gate.json
    infra/lemuria asset rollback <identity> --app <repo>
    infra/lemuria asset status   [<identity>] [--app <repo>]

Rules (every one fails closed):
  * Immutable references. A private-release file is addressed by its numeric GitHub
    release-asset id plus its SHA-256 and size. Tags and file names are mutable and are
    never used to locate bytes. Bytes are accepted only when size and SHA-256 match.
  * Authorized retrieval. artifact_location.authorized_by must be a #33 comment URL; the
    comment must quote the handoff's content digest (sha256 over identity, version, source
    and the file list, see content_digest) so an approval binds to these exact bytes.
    artifact_location.receivers lists the GitHub logins allowed to fetch. A consumer not in
    that list is refused before any request is made (cross-user isolation); storage that
    answers 401/403/404 is never retried.
  * Cache. Content-addressed (cas/sha256/ab/<hash>). Interrupted transfers resume with a
    Range request and are re-hashed end to end; a server that ignores Range restarts the
    file. Transient failures (connection reset, timeout, 5xx, 429) retry with backoff.
  * Promotion. Only a gate.json whose every check passed, for exactly this handoff digest,
    can move an app channel. A channel keeps its history; rollback returns to the previous
    promoted release atomically. A failed gate never changes the live channel.

Credentials come only from the environment variable named by LEMURIA_ASSET_TOKEN_ENV
(default GITHUB_TOKEN) and are never written to receipts, logs or the cache.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import handoff as H  # noqa: E402
from common import INFRA, infra_home, load_json, now_iso, redact, sha256_file, write_json_atomic  # noqa: E402

PROFILES = INFRA / "contracts" / "device-profiles.json"
AUTH_URL = re.compile(r"^https://github\.com/SacredRebel/lemuria-life/issues/33#issuecomment-(\d+)$")
APPS = ["lemuria-worlds", "lemuria-life", "playground-app", "black-mountain-spatial"]
GATE_SCHEMA = "lemuria-asset-gate/1"
CHANNEL_SCHEMA = "lemuria-asset-channel/1"


class Refused(Exception):
    """Storage or policy refused the request: never retried."""


class Transient(Exception):
    """Network or server failure: retried with backoff, resumed where possible."""


# ---------------------------------------------------------------- digests
def content_digest(h: dict) -> str:
    """sha256 over what the bytes are, independent of where they are stored or who approved."""
    core = {"identity": h.get("identity"), "version": h.get("version"), "source": h.get("source"),
            "files": sorted(({"role": f.get("role"), "path": f.get("path"), "sha256": f.get("sha256"), "bytes": f.get("bytes")}
                             for f in h.get("files", [])), key=lambda f: (f["path"] or "", f["role"] or ""))}
    return hashlib.sha256(json.dumps(core, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def runtime_files(h: dict) -> list[dict]:
    """Files an application loads. Masters are provenance only and are never fetched."""
    return [f for f in h["files"] if f.get("role") != "master"]


# ---------------------------------------------------------------- storage access
def api_base() -> str:
    base = os.environ.get("LEMURIA_ASSET_API", "https://api.github.com").rstrip("/")
    u = urllib.parse.urlparse(base)
    if u.scheme != "https" and u.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise Refused(f"asset API {base} must be https (plain http only for loopback test servers)")
    return base


def _token() -> str | None:
    return os.environ.get(os.environ.get("LEMURIA_ASSET_TOKEN_ENV", "GITHUB_TOKEN")) or None


def _ctx():
    ca = os.environ.get("SSL_CERT_FILE") or ("/root/.ccr/ca-bundle.crt" if Path("/root/.ccr/ca-bundle.crt").exists() else None)
    return ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()


def _request(url, headers, timeout):
    req = urllib.request.Request(url, headers=headers)
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=_ctx() if url.startswith("https") else None)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404):
            raise Refused(f"storage refused ({e.code}); not retried") from None
        if e.code == 416:
            raise Transient("range not satisfiable") from None
        if e.code == 429 or e.code >= 500:
            raise Transient(f"HTTP {e.code}") from None
        raise Refused(f"HTTP {e.code}") from None
    except (urllib.error.URLError, socket.timeout, ConnectionError, http.client.HTTPException, TimeoutError) as e:
        raise Transient(f"{type(e).__name__}: {redact(str(e))}") from None


def api_json(path: str, timeout=30):
    hdr = {"Accept": "application/vnd.github+json", "User-Agent": "lemuria-asset-consumer"}
    tok = _token()
    if tok:
        hdr["Authorization"] = f"Bearer {tok}"
    with _request(api_base() + path, hdr, timeout) as r:
        return json.loads(r.read().decode())


def download(url: str, dest_part: Path, expect_bytes: int, timeout=60, log=None) -> None:
    """One attempt: resume from dest_part if present. Raises Transient on a cut transfer."""
    have = dest_part.stat().st_size if dest_part.exists() else 0
    if have > expect_bytes:
        dest_part.unlink()
        have = 0
    hdr = {"Accept": "application/octet-stream", "User-Agent": "lemuria-asset-consumer"}
    tok = _token()
    if tok:
        hdr["Authorization"] = f"Bearer {tok}"
    if have:
        hdr["Range"] = f"bytes={have}-"
    resp = _request(url, hdr, timeout)
    with resp:
        status = getattr(resp, "status", 200)
        mode = "ab"
        if have and status != 206:
            mode, have = "wb", 0  # server ignored Range: restart the file
            if log:
                log("server ignored Range; restarting from byte 0")
        elif have and log:
            log(f"resuming at byte {have}")
        with open(dest_part, mode) as fh:
            try:
                while True:
                    chunk = resp.read(1 << 16)
                    if not chunk:
                        break
                    fh.write(chunk)
            except (ConnectionError, socket.timeout, http.client.HTTPException, TimeoutError) as e:
                raise Transient(f"transfer cut: {type(e).__name__}") from None
    got = dest_part.stat().st_size
    if got < expect_bytes:
        raise Transient(f"transfer cut at {got}/{expect_bytes} bytes")


class Cache:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root else infra_home() / "assets"
        (self.root / "cas" / "sha256").mkdir(parents=True, exist_ok=True)
        (self.root / "partial").mkdir(parents=True, exist_ok=True)

    def path(self, sha: str) -> Path:
        return self.root / "cas" / "sha256" / sha[:2] / sha

    def has(self, sha: str, size: int) -> bool:
        p = self.path(sha)
        if not p.is_file():
            return False
        if p.stat().st_size == size and sha256_file(p) == sha:
            return True
        p.unlink()  # corrupted cache entry: drop it, never serve it
        return False

    def put_file(self, src: Path, sha: str, size: int) -> Path:
        if src.stat().st_size != size:
            raise Refused(f"{src.name}: size {src.stat().st_size} != declared {size}")
        if sha256_file(src) != sha:
            raise Refused(f"{src.name}: sha256 mismatch")
        dst = self.path(sha)
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_suffix(".tmp")
        shutil.copyfile(src, tmp)
        os.replace(tmp, dst)
        os.chmod(dst, 0o444)
        return dst

    def fetch_remote(self, url: str, sha: str, size: int, attempts=5, backoff=0.5, log=None) -> Path:
        if self.has(sha, size):
            return self.path(sha)
        part = self.root / "partial" / f"{sha}.part"
        last = None
        for i in range(attempts):
            try:
                download(url, part, size, log=log)
                if part.stat().st_size != size or sha256_file(part) != sha:
                    part.unlink(missing_ok=True)
                    raise Refused(f"downloaded bytes do not match sha256/size for {sha[:12]} (deleted, not cached)")
                dst = self.path(sha)
                dst.parent.mkdir(parents=True, exist_ok=True)
                os.replace(part, dst)
                os.chmod(dst, 0o444)
                return dst
            except Transient as e:
                last = e
                if log:
                    log(f"attempt {i + 1}/{attempts}: {e}")
                time.sleep(backoff * (2 ** i))
        raise Refused(f"gave up after {attempts} attempts: {last}")


# ---------------------------------------------------------------- authorization
def check_authorization(h: dict, consumer: str | None, comment: dict | None = None) -> list[str]:
    """Policy check before any byte is requested. comment: pre-fetched #33 comment JSON (tests)."""
    errs = []
    loc = h.get("artifact_location") or {}
    m = AUTH_URL.match(str(loc.get("authorized_by", "")))
    if not m:
        return ["artifact_location.authorized_by must be a #33 comment URL (…/issues/33#issuecomment-<id>)"]
    receivers = loc.get("receivers") or []
    if loc.get("kind") != "local-only":
        if not receivers:
            errs.append("artifact_location.receivers: name the GitHub logins allowed to fetch (none named)")
        elif not consumer:
            errs.append("consumer login unknown; refusing to fetch on behalf of an unnamed account")
        elif consumer not in receivers:
            errs.append(f"consumer {consumer} is not a named receiver (cross-user isolation)")
    if errs:
        return errs  # refused before any request is made
    if comment is None:
        try:
            comment = api_json(f"/repos/SacredRebel/lemuria-life/issues/comments/{m.group(1)}")
        except (Refused, Transient) as e:
            errs.append(f"authorization comment unavailable: {e}")
            return errs
    if str(comment.get("id")) != m.group(1):
        errs.append("authorization comment id does not match authorized_by")
    if content_digest(h) not in (comment.get("body") or ""):
        errs.append(f"authorization comment does not quote this handoff's content digest {content_digest(h)} "
                    "(approval is not bound to these bytes)")
    return errs


def consumer_login() -> str | None:
    if os.environ.get("LEMURIA_ASSET_CONSUMER"):
        return os.environ["LEMURIA_ASSET_CONSUMER"]
    try:
        return api_json("/user").get("login")
    except (Refused, Transient):
        return None


# ---------------------------------------------------------------- retrieval
def fetch(h: dict, cache: Cache, artifacts: Path | None = None, consumer: str | None = None,
          comment: dict | None = None, log=None) -> tuple[list[str], dict]:
    """Bring every runtime file into the cache, verified. Returns (errors, {path: cache path})."""
    loc = h.get("artifact_location") or {}
    errs = check_authorization(h, consumer, comment)
    if errs:
        return errs, {}
    out = {}
    kind = loc.get("kind")
    for f in runtime_files(h):
        try:
            if kind == "local-only":
                if artifacts is None:
                    raise Refused("local-only handoff: give --artifacts (the producer's delivery directory)")
                src = artifacts / f["path"]
                if not src.is_file():
                    raise Refused(f"{f['path']}: unavailable in {artifacts}")
                out[f["path"]] = cache.path(f["sha256"]) if cache.has(f["sha256"], f["bytes"]) else cache.put_file(src, f["sha256"], f["bytes"])
            elif kind == "private-release":
                rid = (f.get("remote") or {}).get("asset_id")
                repo = loc.get("repo", "")
                if not (isinstance(rid, int) and rid > 0):
                    raise Refused(f"{f['path']}: private-release files need remote.asset_id (immutable numeric id)")
                if not re.fullmatch(r"SacredRebel/[A-Za-z0-9_.-]+", repo):
                    raise Refused("artifact_location.repo must be a SacredRebel repository")
                url = f"{api_base()}/repos/{repo}/releases/assets/{rid}"
                out[f["path"]] = cache.fetch_remote(url, f["sha256"], f["bytes"], log=log)
            else:
                raise Refused(f"artifact_location.kind {kind!r}: no authorized retrieval path from this runtime "
                              "(private-drive needs a Drive connector; none is configured)")
        except Refused as e:
            errs.append(str(e))
    return errs, out


def materialize(h: dict, files: dict, dest: Path) -> Path:
    """Lay cached bytes out under their handoff paths (hard links, read-only)."""
    dest.mkdir(parents=True, exist_ok=True)
    for f in runtime_files(h):
        p = dest / f["path"]
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            p.unlink()
        try:
            os.link(files[f["path"]], p)
        except OSError:
            shutil.copyfile(files[f["path"]], p)
    return dest


# ---------------------------------------------------------------- device selection
def load_profiles(path: Path = PROFILES) -> dict:
    return load_json(path)["profiles"]


def select(h: dict, device: str, measured: dict, profiles: dict) -> dict:
    """Pick the file a device loads: the first role in the profile's preference order whose
    measured triangles, bytes and texture size fit its budget. Fails closed when none fits."""
    prof = profiles.get(device)
    if prof is None:
        return {"device": device, "status": "failed", "reason": f"unknown device profile {device!r}"}
    if device in (h.get("variants") or {}):
        pref = [h["variants"][device]]
    else:
        pref = prof["prefer"]
    by_role = {f["role"]: f for f in h["files"]}
    tried = []
    for role in pref:
        f = by_role.get(role)
        if f is None:
            tried.append(f"{role}: not delivered")
            continue
        m = measured.get(f["path"])
        if m is None:
            tried.append(f"{role}: not measured")
            continue
        over = [k for k, lim, v in (("triangles", prof["max_triangles"], m["triangles"]), ("bytes", prof["max_bytes"], f["bytes"]),
                                    ("texture_px", prof["max_texture_px"], m.get("max_image_px", 0))) if v > lim]
        if over:
            tried.append(f"{role}: over budget ({', '.join(over)})")
            continue
        return {"device": device, "status": "passed", "role": role, "path": f["path"], "sha256": f["sha256"],
                "triangles": m["triangles"], "bytes": f["bytes"]}
    return {"device": device, "status": "failed", "reason": "no delivered variant fits the budget", "tried": tried}


# ---------------------------------------------------------------- gate (the regression suite)
def gate(h: dict, app: str, cache: Cache, artifacts: Path | None, out: Path, *, consumer=None, comment=None,
         manifest=None, mappings=None, purpose="internal-review", browser=False, log=None) -> dict:
    """Every check a handoff must pass before an application may promote it."""
    from gltf_integrity import GLB
    import walk_accept

    manifest = manifest if manifest is not None else H.load_manifest(H.MANIFEST)
    checks = []

    def add(name, status, **detail):
        checks.append({"name": name, "status": status, **detail})
        if log:
            log(f"{status:7s} {name}")

    digest = content_digest(h)
    result = {"schema": GATE_SCHEMA, "identity": h.get("identity"), "version": h.get("version"),
              "content_digest": digest, "app": app, "started_at": now_iso(), "checks": checks}

    def finish():
        result["finished_at"] = now_iso()
        result["status"] = "passed" if checks and all(c["status"] == "passed" for c in checks) else "rejected"
        write_json_atomic(out / "gate.json", result)
        return result

    if app not in ((h.get("compatibility") or {}).get("apps") or []):
        add("compatibility.app", "failed", reason=f"{app} is not a declared consuming app")
        return finish()
    add("compatibility.app", "passed")

    errs, files = fetch(h, cache, artifacts, consumer, comment, log)
    add("retrieval", "failed" if errs else "passed", errors=errs, files=len(files))
    if errs:
        return finish()
    stage = materialize(h, files, out / "bytes")

    rep = H.validate_handoff(h, stage, manifest, mappings or {}, purpose)
    add("handoff-contract", "passed" if rep.ok() else "failed", errors=rep.errors, notes=rep.notes)
    if not rep.ok():
        return finish()

    maxpx = (h.get("compatibility") or {}).get("max_texture_px")
    measured, integ = {}, []
    for f in runtime_files(h):
        if f["role"] not in H.GLB_ROLES:
            continue
        try:
            g = GLB(stage / f["path"])
            e = g.integrity(maxpx)
            measured[f["path"]] = {"triangles": H.read_glb(stage / f["path"])["triangles"], "max_image_px": g.max_image_px(),
                                   "world_bounds": g.world_bounds(), "images": len(g.json.get("images", []))}
        except (ValueError, KeyError, IndexError, json.JSONDecodeError) as ex:
            e = [f"unreadable: {ex}"]
        integ.extend(f"{f['path']}: {x}" for x in e)
    add("glb-integrity", "failed" if integ else "passed", errors=integ, measured=measured)
    if integ:
        return finish()

    # anchors inside world-space lod-0 bounds (covers transformed exports handoff.py defers)
    lod0 = next(f for f in h["files"] if f["role"] == "lod-0")
    wb = measured[lod0["path"]]["world_bounds"]
    tol = float(h.get("anchor_tolerance_m", 2.0))
    outside = [a["id"] for a in h["anchors"] if wb and not all(wb["min"][k] - tol <= a["position"][k] <= wb["max"][k] + tol for k in range(3))]
    add("anchors-in-world-bounds", "failed" if outside or not wb else "passed", outside=outside, bounds=wb)

    profiles = load_profiles()
    sel = [select(h, d, measured, profiles) for d in (h.get("compatibility") or {}).get("devices", ["desktop", "mobile", "xr"])]
    add("device-selection", "passed" if all(s["status"] == "passed" for s in sel) else "failed", selections=sel)

    nav_f = next((f for f in h["files"] if f["role"] == "navigation"), None)
    coll = next(f for f in h["files"] if f["role"] == "collision")
    routes = {}
    if nav_f:
        sys.path.insert(0, str(INFRA.parent / "production"))
        from bmprod import navigation as N
        try:
            routes = N.routes(load_json(stage / nav_f["path"]), h.get("navigation_paths"))
        except (ValueError, KeyError) as ex:
            add("navigation-file", "failed", reason=str(ex))
    if not routes:
        add("navigation-file", "failed", reason="no navigation role or no routes in it")
    wa = walk_accept.accept(stage / coll["path"], h["anchors"], routes, h.get("walk"))
    write_json_atomic(out / "walk.json", wa)
    for k in ("collision", "navigation", "dynamic_doors"):
        add(f"walk.{k}", wa[k], summary=wa["summary"], evidence={"path": "walk.json", "sha256": sha256_file(out / "walk.json")})

    if browser:
        import browser_probe
        browser_probe.write_release(stage, sel, digest, h["identity"], h["version"])
        for s in sel:
            if s["status"] != "passed":
                continue
            br = browser_probe.probe(stage, s["device"], out / "evidence")
            add(f"browser.{s['device']}", br["status"], **{k: v for k, v in br.items() if k != "status"})
    else:
        add("browser", "not-run", reason="run with --browser for the Three.js load/render probe")
    return finish()


# ---------------------------------------------------------------- channels (promotion / rollback)
def channel_dir(app: str, identity: str) -> Path:
    return infra_home() / "assets" / "channels" / app / identity.replace("/", "__")


def promote(h: dict, app: str, gate_result: dict, cache: Cache) -> dict:
    if gate_result.get("schema") != GATE_SCHEMA or gate_result.get("status") != "passed":
        raise Refused("gate did not pass; promotion refused (live channel unchanged)")
    if gate_result.get("content_digest") != content_digest(h) or gate_result.get("app") != app:
        raise Refused("gate result is for a different handoff or app; promotion refused")
    if any(c["status"] != "passed" for c in gate_result["checks"]):
        raise Refused("gate contains a check that is not passed (including not-run); promotion refused")
    ch = channel_dir(app, h["identity"])
    rel = ch / "releases" / content_digest(h)
    files = {}
    for f in runtime_files(h):
        if not cache.has(f["sha256"], f["bytes"]):
            raise Refused(f"{f['path']}: no longer in the verified cache; re-run the gate")
        files[f["path"]] = cache.path(f["sha256"])
    materialize(h, files, rel / "files")
    write_json_atomic(rel / "handoff.json", h)
    write_json_atomic(rel / "gate.json", gate_result)
    sel = next(c for c in gate_result["checks"] if c["name"] == "device-selection")["selections"]
    import browser_probe
    browser_probe.write_release(rel, sel, content_digest(h), h["identity"], h["version"], files_base="./files/")
    state = load_json(ch / "channel.json") if (ch / "channel.json").exists() else {"schema": CHANNEL_SCHEMA, "history": []}
    if state.get("current") == content_digest(h):
        return state
    if state.get("current"):
        state["history"].append(state["current"])
    state.update(current=content_digest(h), identity=h["identity"], version=h["version"], promoted_at=now_iso())
    write_json_atomic(ch / "channel.json", state)
    return state


def rollback(app: str, identity: str) -> dict:
    ch = channel_dir(app, identity)
    if not (ch / "channel.json").exists():
        raise Refused(f"{app}:{identity} has no promoted release")
    state = load_json(ch / "channel.json")
    if not state.get("history"):
        raise Refused("no previous release to roll back to")
    prev = state["history"].pop()
    h = load_json(ch / "releases" / prev / "handoff.json")
    state.setdefault("rolled_back", []).append({"from": state["current"], "to": prev, "at": now_iso()})
    state.update(current=prev, version=h["version"], promoted_at=now_iso())
    write_json_atomic(ch / "channel.json", state)
    return state


def current_release(app: str, identity: str) -> dict | None:
    """What an application should load now: handoff + file paths of the live release."""
    ch = channel_dir(app, identity)
    if not (ch / "channel.json").exists():
        return None
    st = load_json(ch / "channel.json")
    rel = ch / "releases" / st["current"]
    return {"channel": st, "handoff": load_json(rel / "handoff.json"), "files": str(rel / "files")}


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="infra/lemuria asset")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("fetch", "select", "gate", "promote"):
        p = sub.add_parser(name)
        p.add_argument("handoff", type=Path)
        p.add_argument("--artifacts", type=Path)
        p.add_argument("--consumer")
        if name in ("gate", "promote"):
            p.add_argument("--app", required=True, choices=APPS)
        if name == "select":
            p.add_argument("--device", required=True)
        if name == "gate":
            p.add_argument("--manifest", type=Path, default=H.MANIFEST, help="bmprod manifest (default: the committed one)")
            p.add_argument("--authorization", type=Path, help="saved #33 comment JSON, for offline replays of a recorded approval")
            p.add_argument("--out", type=Path)
            p.add_argument("--browser", action="store_true")
            p.add_argument("--purpose", choices=sorted(H.PURPOSES), default="internal-review")
            p.add_argument("--mappings", type=Path)
        if name == "promote":
            p.add_argument("--gate", type=Path, required=True)
    rb = sub.add_parser("rollback")
    rb.add_argument("identity")
    rb.add_argument("--app", required=True, choices=APPS)
    st = sub.add_parser("status")
    st.add_argument("identity", nargs="?")
    st.add_argument("--app", choices=APPS)
    a = ap.parse_args(argv)
    log = lambda m: print(f"[asset] {redact(m)}", file=sys.stderr)  # noqa: E731
    cache = Cache()
    try:
        if a.cmd == "rollback":
            print(json.dumps(rollback(a.app, a.identity), indent=2))
            return 0
        if a.cmd == "status":
            root = infra_home() / "assets" / "channels"
            rows = []
            for f in sorted(root.glob("*/*/channel.json")):
                s = load_json(f)
                if (a.app and f.parent.parent.name != a.app) or (a.identity and s.get("identity") != a.identity):
                    continue
                rows.append({"app": f.parent.parent.name, **{k: s.get(k) for k in ("identity", "version", "current", "promoted_at")},
                             "history": len(s.get("history", []))})
            print(json.dumps(rows, indent=2))
            return 0
        h = load_json(a.handoff)
        who = a.consumer or (None if (h.get("artifact_location") or {}).get("kind") == "local-only" else consumer_login())
        if a.cmd == "fetch":
            errs, files = fetch(h, cache, a.artifacts, who, log=log)
            print(json.dumps({"ok": not errs, "errors": errs, "files": {k: str(v) for k, v in files.items()}}, indent=2))
            return 0 if not errs else 1
        if a.cmd == "select":
            from gltf_integrity import GLB
            errs, files = fetch(h, cache, a.artifacts, who, log=log)
            if errs:
                print(json.dumps({"ok": False, "errors": errs}, indent=2))
                return 1
            measured = {p: {"triangles": H.read_glb(c)["triangles"], "max_image_px": GLB(c).max_image_px()}
                        for p, c in files.items() if next(f for f in h["files"] if f["path"] == p)["role"] in H.GLB_ROLES}
            s = select(h, a.device, measured, load_profiles())
            print(json.dumps(s, indent=2))
            return 0 if s["status"] == "passed" else 1
        if a.cmd == "gate":
            out = a.out or (infra_home() / "assets" / "gates" / f"{h.get('identity', 'x').replace('/', '__')}@{h.get('version')}-{content_digest(h)[:12]}")
            maps = H._load_mappings(a.mappings)
            r = gate(h, a.app, cache, a.artifacts, out, consumer=who, mappings=maps, purpose=a.purpose, browser=a.browser, log=log,
                     manifest=H.load_manifest(a.manifest), comment=load_json(a.authorization) if a.authorization else None)
            print(json.dumps({"status": r["status"], "gate": str(out / "gate.json"),
                              "failed": [c["name"] for c in r["checks"] if c["status"] != "passed"]}, indent=2))
            return 0 if r["status"] == "passed" else 1
        if a.cmd == "promote":
            print(json.dumps(promote(h, a.app, load_json(a.gate), cache), indent=2))
            return 0
    except Refused as e:
        print(json.dumps({"ok": False, "error": str(e)}, indent=2))
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
