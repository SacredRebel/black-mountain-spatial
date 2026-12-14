"""Automated producer -> consumer validation, and the cross-repository compatibility matrix.

    infra/lemuria pipeline handoffs ROOT [--artifacts DIR] [--out DIR]
        Every ROOT/*/handoff.json (Codex delivery layout): validate against the bytes and the capability
        contract, then for each consuming app run the app's real loader path (runtime/load-harness.mjs)
        on every runtime GLB, and write a lemuria-receipt/1 per app whose load/render tests carry hashed
        evidence. Collision, navigation and doors stay not-run: they need the application itself.
        Each receipt is re-checked by the receipt validator. Exit 1 if any handoff or receipt fails.

    infra/lemuria pipeline compat [--generate] [--out DIR] [GLB ...]
        Real artifacts across apps: by default the runtime GLBs lemuria-worlds generates from its pinned
        sources (npm run assets:worlds). Each app's loader path loads each file; the observed result is
        compared with what infra/contracts/capabilities.json predicts. A load that fails *as predicted* is
        an expected refusal; any disagreement means the contract or an app changed, and the run fails.

Receipts and evidence go under ~/.lemuria-infra/pipeline/<trace id>/. Nothing is uploaded or published.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capabilities as CAP  # noqa: E402
import handoff as H  # noqa: E402
from common import INFRA, InfraError, ecosystem_repo_paths, event, infra_home, load_json, sha256_file, trace_id, write_json_atomic  # noqa: E402
from gltf_inspect import inspect_glb  # noqa: E402

RUNTIME = INFRA / "runtime"
HARNESS_APPS = {"playground-app", "lemuria-worlds", "black-mountain-spatial"}


def ensure_runtime() -> None:
    """Install the harness from its lockfile (exact versions) when node_modules is missing."""
    if (RUNTIME / "node_modules" / "three" / "package.json").is_file():
        return
    r = subprocess.run(["npm", "ci", "--no-audit", "--no-fund", "--ignore-scripts"], cwd=RUNTIME, capture_output=True, text=True)
    if r.returncode:
        raise InfraError("runtime-install-failed", r.stderr[-800:], "pipeline", "check registry.npmjs.org egress, then rerun")


def harness(app: str, glbs: list[Path], out: Path) -> dict:
    ensure_runtime()
    out.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["node", str(RUNTIME / "load-harness.mjs"), "--app", app, "--out", str(out), *map(str, glbs)],
                       capture_output=True, text=True, timeout=1800)
    doc = out / f"{app}.harness.json"
    if not doc.is_file():
        raise InfraError("harness-crashed", (r.stderr or r.stdout)[-800:], "load-harness", "run it by hand with the same arguments")
    return load_json(doc)


# ---------------------------------------------------------------- compatibility prediction
def predict(g: dict, size: int, app: str, caps: dict) -> tuple[bool, str]:
    lim = CAP.app_limits(caps, app)
    if not lim.get("consumes_glb"):
        return False, "app loads no runtime GLB"
    bad = sorted(set(g["extensions_used"]) - set(lim.get("extensions_decodable") or []))
    if bad:
        return False, f"extensions {bad} not decodable"
    if lim.get("max_file_bytes") and size > lim["max_file_bytes"]:
        return False, f"{size} bytes > {lim['max_file_bytes']}"
    if g["images"] and lim.get("max_texture_px") == 0:
        return False, "embedded images not accepted"
    px = max([max(i.get("width", 0), i.get("height", 0)) for i in g["images"]], default=0)
    if lim.get("max_texture_px") and px > lim["max_texture_px"]:
        return False, f"texture {px}px > {lim['max_texture_px']}"
    return True, "within contract"


def compat(glbs: list[Path], out: Path, caps: dict) -> dict:
    rows, mismatches = [], 0
    inspected = {p: inspect_glb(p) for p in glbs}
    for app in sorted(HARNESS_APPS):
        doc = harness(app, glbs, out / app)
        for res in doc["results"]:
            p = Path(res["glb"]["path"])
            want, why = predict(inspected[p], res["glb"]["bytes"], app, caps)
            agree = want == bool(res["ok"])
            mismatches += not agree
            rows.append({"app": app, "glb": str(p), "sha256": res["glb"]["sha256"], "bytes": res["glb"]["bytes"],
                         "predicted_loadable": want, "prediction_reason": why, "observed_ok": res["ok"], "observed_error": res.get("error"),
                         "agrees": agree, "parse_ms": res.get("parse_ms"), "first_frame_ms": res.get("first_frame_ms"),
                         "third_party_requests": res.get("third_party_requests"), "screenshot": f"{app}/{res['screenshot']['path']}",
                         "screenshot_sha256": res["screenshot"]["sha256"]})
            event("pipeline.compat", "load", "ok" if agree else "fail", app=app, glb=p.name, predicted=want, observed=res["ok"])
    return {"schema": "lemuria-compat-matrix/1", "trace_id": trace_id(), "contract_derived_from": caps.get("derived_from"),
            "files": len(glbs), "apps": sorted(HARNESS_APPS), "loads": len(rows),
            "observed_ok": sum(r["observed_ok"] for r in rows), "expected_refusals": sum((not r["observed_ok"]) and r["agrees"] for r in rows),
            "mismatches": mismatches, "ok": mismatches == 0, "rows": rows}


def worlds_glbs(generate: bool) -> list[Path]:
    lw = ecosystem_repo_paths()["lemuria-worlds"]
    if generate:
        r = subprocess.run(["npm", "run", "-s", "assets:worlds"], cwd=lw / "app", capture_output=True, text=True, timeout=1800)
        if r.returncode:
            raise InfraError("worlds-assets-failed", r.stderr[-800:], "pipeline.compat", "run npm ci in lemuria-worlds/app first")
    files = sorted((lw / "assets" / "export" / "worlds").rglob("*.glb"))
    if not files:
        raise InfraError("no-real-artifacts", "lemuria-worlds has no generated GLBs", "pipeline.compat", "rerun with --generate")
    return files


# ---------------------------------------------------------------- handoff pipeline
def run_handoff(hfile: Path, artifacts: Path, out: Path, manifest: dict, caps: dict) -> dict:
    h = load_json(hfile)
    ident = f"{h.get('identity')}@{h.get('version')}"
    rep = H.validate_handoff(h, artifacts, manifest, {}, caps=caps)
    summary = {"handoff": str(hfile), "sha256": sha256_file(hfile), "asset": ident, "validate": rep.as_dict(), "receipts": []}
    event("pipeline.handoff", "validate", "ok" if rep.ok() else "fail", asset=ident, errors=len(rep.errors))
    if not rep.ok():
        return summary
    glbs = [f for f in h["files"] if f["role"] in {"lod-0", "lod-1", "lod-2", "ground"}]
    for app in h["compatibility"]["apps"]:
        crep, receipt = H.consume(h, artifacts, app, manifest, {})
        if receipt is None:
            summary["receipts"].append({"app": app, "ok": False, "errors": crep.errors})
            continue
        ev = out / ident.replace("/", "__") / app
        if app in HARNESS_APPS:
            doc = harness(app, [artifacts / f["path"] for f in glbs], ev)
            results = doc["results"]
            hj = ev / f"{app}.harness.json"
            evidence = [{"path": hj.name, "sha256": sha256_file(hj)}]
            shots = [{"path": r["screenshot"]["path"], "sha256": r["screenshot"]["sha256"]} for r in results]
            load_ok = all(r["ok"] or r.get("nonblank_ratio") is not None for r in results) and all("parse_ms" in r for r in results)
            render_ok = all(r["ok"] for r in results)
            tests = {t["name"]: t for t in receipt["tests"]}
            tests["load"] = {"name": "load", "status": "passed" if load_ok else "failed", "evidence": evidence,
                             "detail": "app loader path (three %s, decoders %s)" % (results[0]["three"], results[0]["decoders"])}
            tests["render"] = {"name": "render", "status": "passed" if render_ok else "failed", "evidence": evidence + shots,
                               "detail": "non-blank frame per runtime GLB (software WebGL)"}
            for n in ("collision", "navigation", H.DOOR_TEST):
                if n in tests:
                    tests[n]["reason"] = "needs the application run (walk, door cycles, routes); harness does not test it"
            receipt["tests"] = list(tests.values())
            receipt["screenshots"] = shots
            receipt["performance"] = [{"metric": m, "value": round(r[k], 2), "unit": "ms", "device": "headless Chromium, SwiftShader (CPU)",
                                       "file": Path(r["glb"]["path"]).name} for r in results for m, k in (("parse", "parse_ms"), ("first-frame", "first_frame_ms")) if r.get(k) is not None]
            receipt["acceptance_level"] = "harness"
            receipt["defects"] = [{"severity": "blocking", "summary": f"{Path(r['glb']['path']).name}: {r.get('error')}"} for r in results if not r["ok"]]
        else:
            ev.mkdir(parents=True, exist_ok=True)
        receipt["consumer"]["trace_id"] = trace_id()
        rpath = ev / "receipt.json"
        write_json_atomic(rpath, receipt)
        appdir = ecosystem_repo_paths().get(app)
        vrep = H.validate_receipt(receipt, h, artifacts, ev, appdir)
        summary["receipts"].append({"app": app, "receipt": str(rpath), "ok": vrep.ok(), "errors": vrep.errors,
                                    "tests": {t["name"]: t["status"] for t in receipt["tests"]}, "overall": receipt.get("overall")})
        event("pipeline.handoff", "receipt", "ok" if vrep.ok() else "fail", asset=ident, app=app,
              tests={t["name"]: t["status"] for t in receipt["tests"]})
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="infra/lemuria pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("handoffs")
    a1.add_argument("root", type=Path)
    a1.add_argument("--artifacts", type=Path, help="byte root for every handoff (default: the handoff's own directory)")
    a1.add_argument("--manifest", type=Path, default=H.MANIFEST)
    a1.add_argument("--out", type=Path)
    a2 = sub.add_parser("compat")
    a2.add_argument("glbs", nargs="*", type=Path)
    a2.add_argument("--generate", action="store_true", help="regenerate lemuria-worlds runtime GLBs first")
    a2.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    out = (a.out or infra_home() / "pipeline" / trace_id()).resolve()
    out.mkdir(parents=True, exist_ok=True)
    caps = CAP.load_contract()
    try:
        if a.cmd == "compat":
            glbs = [p.resolve() for p in a.glbs] or worlds_glbs(a.generate)
            doc = compat(glbs, out, caps)
            write_json_atomic(out / "compat.json", doc)
            print(json.dumps({k: v for k, v in doc.items() if k != "rows"}, indent=2))
            for r in doc["rows"]:
                if not r["agrees"] or not r["observed_ok"]:
                    print(f"{'MISMATCH' if not r['agrees'] else 'refused '} {r['app']:24s} {Path(r['glb']).name:28s} predicted={r['predicted_loadable']} ({r['prediction_reason']}) observed={r['observed_ok']} {r['observed_error'] or ''}")
            print(f"matrix: {out / 'compat.json'}")
            return 0 if doc["ok"] else 1
        manifest = H.load_manifest(a.manifest)
        hfiles = sorted(a.root.glob("*/handoff.json")) or ([a.root] if a.root.is_file() else [])
        if not hfiles:
            raise InfraError("no-handoffs", f"no */handoff.json under {a.root}", "pipeline.handoffs", "point at the delivery root")
        results = [run_handoff(f, (a.artifacts or f.parent).resolve(), out, manifest, caps) for f in hfiles]
        ok = all(r["validate"]["ok"] and r["receipts"] and all(x["ok"] for x in r["receipts"]) for r in results)
        doc = {"schema": "lemuria-handoff-pipeline/1", "trace_id": trace_id(), "ok": ok, "handoffs": results}
        write_json_atomic(out / "pipeline.json", doc)
        print(json.dumps(doc, indent=2))
        return 0 if ok else 1
    except InfraError as e:
        event(e.component, "error", "fail", **e.as_dict())
        print(json.dumps({"ok": False, "error": e.as_dict()}, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
