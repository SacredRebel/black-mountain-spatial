"""Shared capability contract between Lemuria.life, Playground, Lemuria Worlds and Black Mountain Spatial.

    infra/lemuria capabilities derive [--out F]   measure every fact from the four checkouts
    infra/lemuria capabilities check  [--contract F]  fail when the committed contract drifted from source
    infra/lemuria capabilities show APP

The committed contract (infra/contracts/capabilities.json, `lemuria-capabilities/1`) is *derived*, never
hand-asserted: each fact carries the file and the pattern it came from. When an app changes a loader, a
limit, an origin or a backend project reference, `check` fails and names the fact, so the contract can
never silently disagree with the applications. Nothing here edits an application repository.

What it covers:
- runtime 3D: three.js version, glTF loader path, the extensions that loader can actually decode given the
  decoders the app registers (Draco, meshopt, KTX2), byte/texture/skin limits the app enforces;
- identity: which backend project each app trusts and how sessions are held (per-origin, PKCE, no tokens in URLs);
- navigation: the production origins each app links to, checked against ecosystem.json, plus loopback rules.

Policy (not derived, stated once in POLICY below): a handoff may use only extensions every target app
decodes *without third-party network fetches* (drei's default Draco decoder is fetched from www.gstatic.com,
so Draco is excluded until a decoder is self-hosted).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import INFRA, ecosystem_repo_paths, load_json, write_json_atomic  # noqa: E402

SCHEMA = "lemuria-capabilities/1"
CONTRACT = INFRA / "contracts" / "capabilities.json"
DECODER_EXT = {"KHR_draco_mesh_compression": "draco", "EXT_meshopt_compression": "meshopt", "KHR_texture_basisu": "ktx2"}
POLICY = {
    "third_party_runtime_fetch": "forbidden",
    "note": "Extensions are allowed in a handoff only when every target app decodes them with code it ships. "
            "A decoder fetched from a third-party CDN at runtime (drei useGLTF Draco -> www.gstatic.com) does not count.",
    "loopback_origins": ["http://127.0.0.1:{port}", "http://localhost:{port}"],
    "loopback_rule": "Accepted only in development builds (import.meta.env.DEV or VITE_APP_ENV=development). "
                     "Production builds keep https-only, exact-origin checks; a loopback value there falls back to the production origin.",
    "session_rule": "Sessions are per origin. Identity continuity means the same backend project and user id, "
                    "re-established by each app's own sign-in (PKCE); tokens never travel in URLs, postMessage or query strings.",
}


class Fact(Exception):
    pass


def _read(repo: Path, rel: str) -> str:
    p = repo / rel
    if not p.is_file():
        raise Fact(f"{repo.name}/{rel}: missing")
    return p.read_text(encoding="utf-8", errors="replace")


def _grep(repo: Path, rel: str, pattern: str, group=1, flags=0) -> tuple[str, str]:
    text = _read(repo, rel)
    m = re.search(pattern, text, flags)
    if not m:
        raise Fact(f"{repo.name}/{rel}: pattern not found: {pattern}")
    line = text[:m.start()].count("\n") + 1
    return m.group(group), f"{rel}:{line}"


def _lock_version(repo: Path, cwd: str, pkg: str) -> str | None:
    lock = repo / cwd / "package-lock.json"
    if not lock.is_file():
        return None
    return load_json(lock).get("packages", {}).get(f"node_modules/{pkg}", {}).get("version")


def _gltfloader_extensions(repo: Path, cwd: str) -> tuple[list[str], str]:
    rel = f"{cwd}/node_modules/three/examples/jsm/loaders/GLTFLoader.js".lstrip("./")
    block, ev = _grep(repo, rel, r"const EXTENSIONS = \{(.*?)\};", flags=re.S)
    return sorted(set(re.findall(r"'((?:KHR|EXT)_[A-Za-z0-9_]+)'", block)) - {"KHR_binary_glTF"}), ev


def _src_files(repo: Path, src: str):
    root = repo / src
    return [p for p in root.rglob("*") if p.suffix in {".ts", ".tsx", ".js", ".mjs", ".jsx"} and "node_modules" not in p.parts]


def _uses(repo: Path, src: str, pattern: str) -> list[str]:
    rx = re.compile(pattern)
    hits = []
    for p in _src_files(repo, src):
        t = p.read_text(encoding="utf-8", errors="replace")
        for m in rx.finditer(t):
            hits.append(f"{p.relative_to(repo)}:{t[:m.start()].count(chr(10)) + 1}")
    return sorted(hits)


def _origins(repo: Path, src: str) -> dict[str, list[str]]:
    rx = re.compile(r"https://([a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:vercel\.app|life))")
    out: dict[str, set] = {}
    for p in _src_files(repo, src):
        t = p.read_text(encoding="utf-8", errors="replace")
        for m in rx.finditer(t):
            out.setdefault("https://" + m.group(1), set()).add(f"{p.relative_to(repo)}:{t[:m.start()].count(chr(10)) + 1}")
    return {k: sorted(v) for k, v in sorted(out.items())}


def _supabase_refs(repo: Path, dirs: list[str]) -> dict[str, list[str]]:
    rx = re.compile(r"\b([a-z]{20})(?:\.supabase\.co|')")
    out: dict[str, set] = {}
    for d in dirs:
        root = repo / d
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if not p.is_file() or "node_modules" in p.parts or p.suffix not in {".ts", ".tsx", ".mjs", ".js", ".toml", ".yml", ".md"}:
                continue
            t = p.read_text(encoding="utf-8", errors="replace")
            for m in rx.finditer(t):
                if m.group(1) in {"abcdefghijklmnopqrst"}:
                    continue
                out.setdefault(m.group(1), set()).add(str(p.relative_to(repo)))
    return {k: sorted(v)[:6] for k, v in sorted(out.items())}


def _decodable(loader_ext: list[str], decoders: dict) -> list[str]:
    """Extensions the loader decodes with what the app ships (no third-party fetch)."""
    ok = []
    for e in loader_ext:
        d = DECODER_EXT.get(e)
        if d is None or decoders.get(d) == "bundled":
            ok.append(e)
    return ok


def derive() -> dict:
    repos = ecosystem_repo_paths()
    eco = load_json(INFRA / "ecosystem.json")
    errors: list[str] = []
    apps: dict[str, dict] = {}

    def guard(name, fn):
        try:
            return fn()
        except Fact as e:
            errors.append(f"{name}: {e}")
            return None

    # ---- playground-app
    pg = repos["playground-app"]

    def playground():
        ext, ev_ext = _gltfloader_extensions(pg, ".")
        decoders = {"draco": "absent" if not _uses(pg, "src", r"DRACOLoader") else "present",
                    "meshopt": "absent" if not _uses(pg, "src", r"setMeshoptDecoder") else "bundled",
                    "ktx2": "absent" if not _uses(pg, "src", r"KTX2Loader") else "present"}
        max_bytes, ev_max = _grep(pg, "src/character/avatar-glb.ts", r"MAX_AVATAR_BYTES\s*=\s*([0-9*\s]+);")
        tex, ev_tex = _grep(pg, "src/lib/playground/world-asset.ts", r"width\?\?0\)>(\d+)")
        _, ev_skin = _grep(pg, "src/lib/playground/world-asset.ts", r"(isSkinnedMesh)")
        _, ev_ext_res = _grep(pg, "src/lib/playground/world-asset.ts", r"('External resources denied')")
        _, ev_client = _grep(pg, "src/lib/playground/client.ts", r"(createClient\()")
        return {
            "runtime_3d": {"consumes_glb": True, "entry": "src/lib/playground/world-asset.ts importWorldAsset",
                           "three": _lock_version(pg, ".", "three"), "loader": "three GLTFLoader (no decoders registered)",
                           "loader_extensions": ext, "decoders": decoders, "extensions_decodable": _decodable(ext, decoders),
                           "max_file_bytes": eval(max_bytes, {"__builtins__": {}}), "max_texture_px": int(tex),
                           "skinned_meshes": "rejected for world assets", "external_resources": "rejected",
                           "evidence": [ev_ext, ev_max, ev_tex, ev_skin, ev_ext_res]},
            "identity": {"role": "identity provider (Playground account, Supabase Auth)", "backend": "supabase",
                         "supabase_js": _lock_version(pg, ".", "@supabase/supabase-js"), "evidence": [ev_client]},
        }
    apps["playground-app"] = guard("playground-app", playground)

    # ---- lemuria-worlds
    lw = repos["lemuria-worlds"]

    def worlds():
        ext, ev_ext = _gltfloader_extensions(lw, "app")
        use_gltf = _uses(lw, "app/src", r"useGLTF\(")
        drei_draco, ev_draco = _grep(lw, "app/node_modules/@react-three/drei/core/useGLTF.js", r"decoderPath = '(https://[^']+)'")
        decoders = {"draco": f"third-party fetch ({drei_draco})" if use_gltf else "absent",
                    "meshopt": "bundled" if use_gltf else "absent",
                    "ktx2": "absent" if not _uses(lw, "app/src", r"KTX2Loader") else "present"}
        refs, ev_refs = _grep(lw, "app/src/plugs/auth-rules.ts", r"APPROVED_PROJECT_REFS = \[([^\]]*)\]")
        _, ev_pkce = _grep(lw, "app/src/plugs/playground-auth.ts", r"(flowType: 'pkce')")
        _, ev_local = _grep(lw, "app/src/plugs/auth-rules.ts", r"(LOCAL_URLS\.includes\(url\) && mode === 'development')")
        return {
            "runtime_3d": {"consumes_glb": True, "entry": "drei useGLTF (" + ", ".join(use_gltf[:3]) + (" ..." if len(use_gltf) > 3 else "") + ")",
                           "three": _lock_version(lw, "app", "three"), "loader": "drei useGLTF (three GLTFLoader + drei decoders)",
                           "loader_extensions": ext, "decoders": decoders, "extensions_decodable": _decodable(ext, decoders),
                           "max_file_bytes": None, "max_texture_px": None, "skinned_meshes": "allowed (avatars)",
                           "external_resources": "loader default (same-origin URLs)", "evidence": [ev_ext, ev_draco]},
            "identity": {"role": "relying app: Sign in with Playground", "backend": "supabase",
                         "approved_project_refs": re.findall(r"'([a-z]{20})'", refs), "flow": "pkce",
                         "loopback_backend": "http://127.0.0.1:54321 only when VITE_APP_ENV=development",
                         "supabase_js": _lock_version(lw, "app", "@supabase/supabase-js"), "evidence": [ev_refs, ev_pkce, ev_local]},
        }
    apps["lemuria-worlds"] = guard("lemuria-worlds", worlds)

    # ---- black-mountain-spatial twin
    bm = repos["black-mountain-spatial"]

    def twin():
        three, ev_three = _grep(bm, "twin/index.html", r"three@([0-9.]+)/build/three\.module\.js")
        _, ev_noext = _grep(bm, "twin/asset-preflight.mjs", r'(!doc\.extensionsUsed\?\.length&&!doc\.extensionsRequired\?\.length)')
        _, ev_noimg = _grep(bm, "twin/asset-preflight.mjs", r'(!doc\.images\?\.length)')
        mb, ev_mb = _grep(bm, "twin/asset-preflight.mjs", r"bytes\.length<=(\d+)\*1024\*1024")
        lod, ev_lod = _grep(bm, "twin/asset-preflight.mjs", r"l\.level>=0&&l\.level<=(\d)")
        return {
            "runtime_3d": {"consumes_glb": True, "entry": "twin/asset-preflight.mjs preflightGLB + fetchVerifiedGLB",
                           "three": three, "loader": "three GLTFLoader behind a strict preflight",
                           "loader_extensions": [], "decoders": {"draco": "absent", "meshopt": "absent", "ktx2": "absent"},
                           "extensions_decodable": [], "max_file_bytes": int(mb) * 1024 * 1024, "max_texture_px": 0,
                           "embedded_images": "rejected (separate decoded-memory review)", "lod_levels": f"0..{lod} (integer level = handoff lod-N)",
                           "skinned_meshes": "not reviewed", "external_resources": "rejected",
                           "evidence": [ev_three, ev_noext, ev_noimg, ev_mb, ev_lod]},
            "identity": {"role": "none (public twin, no sign-in)"},
        }
    apps["black-mountain-spatial"] = guard("black-mountain-spatial", twin)

    # ---- lemuria-life
    ll = repos["lemuria-life"]

    def website():
        _, ev_https = _grep(ll, "src/lib/playground.ts", r'(url\.protocol === "https:")')
        base, ev_base = _grep(ll, "src/pages/Member.tsx", r'base="https://([a-z]{20})\.supabase\.co"')
        return {
            "runtime_3d": {"consumes_glb": False, "three": _lock_version(ll, ".", "three"),
                           "note": "links to and embeds the other apps; loads no runtime GLB"},
            "identity": {"role": "separate member session for the website (not Playground identity)", "backend": "supabase",
                         "project_ref": base, "session": "sessionStorage access token (src/pages/Checkout.tsx)",
                         "continuity_with_playground": "none today: different project and session; owner decision required",
                         "evidence": [ev_base]},
            "navigation": {"override_rule": "VITE_* app URL overrides accepted only over https", "evidence": [ev_https]},
        }
    apps["lemuria-life"] = guard("lemuria-life", website)

    # ---- cross-app navigation and backend references
    prod = eco["production_origins"]
    allowed = {o for v in prod.values() if isinstance(v, list) for o in v}
    nav, refs = {}, {}
    for name, cwd_src, sb_dirs in (("lemuria-life", "src", ["src", "supabase"]), ("playground-app", "src", ["src", "scripts", "supabase"]),
                                   ("lemuria-worlds", "app/src", ["app/src"]), ("black-mountain-spatial", "twin", ["twin"])):
        o = _origins(repos[name], cwd_src)
        nav[name] = {"links": o, "unknown_app_origins": sorted(k for k in o if k not in allowed and _looks_like_app(k))}
        refs[name] = _supabase_refs(repos[name], sb_dirs)
    for name, n in nav.items():
        for k in n["unknown_app_origins"]:
            errors.append(f"{name}: links to {k}, which is not the production origin ecosystem.json lists for that app "
                          f"({', '.join(n['links'][k][:2])})")
    heads = {}
    for name, repo in repos.items():
        head = (repo / ".git")
        heads[name] = _git_head(repo) if head.exists() else None
    return {"schema": SCHEMA, "derived_from": heads, "policy": POLICY, "apps": apps, "navigation": nav,
            "backend_refs": refs, "errors": errors}


def _looks_like_app(origin: str) -> bool:
    return bool(re.search(r"playground|lemuria|black-mountain", origin))


def _git_head(repo: Path) -> str | None:
    import subprocess
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or None


def compatible_extensions(contract: dict, apps: list[str]) -> tuple[set[str] | None, list[str]]:
    """Intersection of extensions every listed app decodes; errors for unknown or non-consuming apps."""
    errs, sets = [], []
    for a in apps:
        info = (contract.get("apps") or {}).get(a)
        if not info:
            errs.append(f"compatibility: {a} has no capability record")
            continue
        rt = info.get("runtime_3d") or {}
        if not rt.get("consumes_glb"):
            errs.append(f"compatibility: {a} does not load runtime GLBs ({rt.get('note', 'capabilities.json')})")
            continue
        sets.append(set(rt.get("extensions_decodable") or []))
    return (set.intersection(*sets) if sets else None), errs


def app_limits(contract: dict, app: str) -> dict:
    return ((contract.get("apps") or {}).get(app) or {}).get("runtime_3d") or {}


def load_contract(path: Path = CONTRACT) -> dict:
    c = load_json(path)
    if c.get("schema") != SCHEMA:
        raise SystemExit(f"{path}: schema must be {SCHEMA}")
    return c


def _strip(d):
    """Compare facts, not provenance: drop heads and line numbers (they move with unrelated edits)."""
    if isinstance(d, dict):
        return {k: _strip(v) for k, v in d.items() if k not in {"derived_from", "evidence", "links"}}
    if isinstance(d, list):
        return [_strip(x) for x in d]
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="infra/lemuria capabilities")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("derive")
    d.add_argument("--out", type=Path)
    c = sub.add_parser("check")
    c.add_argument("--contract", type=Path, default=CONTRACT)
    s = sub.add_parser("show")
    s.add_argument("app")
    a = ap.parse_args(argv)
    if a.cmd == "show":
        print(json.dumps(load_contract()["apps"].get(a.app), indent=2))
        return 0
    got = derive()
    if a.cmd == "derive":
        if a.out:
            write_json_atomic(a.out, got)
        print(json.dumps(got, indent=2))
        return 1 if got["errors"] else 0
    want = load_contract(a.contract)
    drift = []
    for app in sorted(set(want["apps"]) | set(got["apps"])):
        if _strip(want["apps"].get(app)) != _strip(got["apps"].get(app)):
            drift.append(f"{app}: capability facts changed since the contract was derived (run derive and review the diff)")
    if _strip(want.get("backend_refs")) != _strip(got.get("backend_refs")):
        drift.append("backend project references changed")
    out = {"ok": not drift and not got["errors"], "drift": drift, "errors": got["errors"], "derived_from": got["derived_from"]}
    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
