"""Cycles benchmark on an authorized review master, through the engine's own render path.

    infra/lemuria render-bench [--production majestic-studios] [--camera NAME] [--res 960x540]
                               [--configs q3-engine,q3-64,...] [--reference-samples 1024]

* The master is the one `bmprod run <production> --until master` produced (BMPROD_HOME);
  its SHA-256 is recorded and every image is rendered from it unchanged.
* Each configuration renders in its own Blender process, so peak memory (ru_maxrss) and
  wall time belong to that configuration alone. Scene load time is measured separately.
* Quality is measured against a high-sample, non-denoised reference of the same camera:
  PSNR and mean SSIM (8x8 blocks, luminance). Numbers compare settings; they do not judge
  photorealism, and nothing here marks an image accepted.
* Device detection lists every Cycles backend Blender can see. A GPU row is benchmarked
  only when a GPU device is really present.
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

PROD = Path(__file__).resolve().parents[2] / "production"
sys.path.insert(0, str(PROD))
sys.path.insert(0, str(Path(__file__).resolve().parent))

CONFIGS = {
    # name: (level, overrides, extra cycles settings) -- level 3 is the engine's Q3 path
    "q3-engine-default": (3, {"samples": 128}, {}),
    "q3-majestic-file": (3, {"samples": 64}, {}),
    "q3-32-oidn": (3, {"samples": 32}, {}),
    "q3-16-oidn": (3, {"samples": 16}, {}),
    "q3-64-thresh0.05": (3, {"samples": 64, "adaptive_threshold": 0.05}, {}),
    "q3-128-no-denoise": (3, {"samples": 128, "denoise": False}, {}),
    "q3-64-2threads": (3, {"samples": 64}, {"threads": 2}),
    "q3-64-persistent": (3, {"samples": 64}, {"persistent_data": True}),
}
DEFAULT = ["q3-engine-default", "q3-majestic-file", "q3-32-oidn", "q3-16-oidn", "q3-64-thresh0.05", "q3-128-no-denoise", "q3-64-2threads"]


def child(spec: dict) -> None:
    """Runs inside a fresh process: open the master, configure via bmtk.render, render once."""
    import bpy
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=spec["blend"])
    load_s = time.time() - t0
    from bmtk import render as R
    scene = bpy.context.scene
    cam = bpy.data.objects.get(spec["camera"])
    if cam is None or cam.type != "CAMERA":
        raise SystemExit(f"camera {spec['camera']!r} not in master")
    scene.camera = cam
    ov = dict(spec["overrides"])
    ov["resolution"] = tuple(spec["res"])
    if spec.get("reference"):
        ov.update({"samples": spec["reference"], "denoise": False})
    q = R.configure(spec["level"], scene, ov)
    c = scene.cycles
    if spec.get("reference"):
        c.use_adaptive_sampling = False
    extra = spec.get("extra", {})
    if "threads" in extra:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = extra["threads"]
    if extra.get("persistent_data"):
        scene.render.use_persistent_data = True
    scene.render.filepath = spec["out"]
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    render_s = time.time() - t1
    rec = {"load_s": round(load_s, 2), "render_s": round(render_s, 2),
           "peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
           "engine": scene.render.engine, "device": q["device"], "samples": c.samples,
           "adaptive": c.use_adaptive_sampling, "adaptive_threshold": round(c.adaptive_threshold, 4),
           "denoiser": c.denoiser if c.use_denoising else None,
           "threads": scene.render.threads if scene.render.threads_mode == "FIXED" else f"auto({os.cpu_count()})",
           "persistent_data": scene.render.use_persistent_data,
           "resolution": [scene.render.resolution_x, scene.render.resolution_y],
           "blender": bpy.app.version_string}
    print("BENCH-RESULT " + json.dumps(rec), flush=True)


def devices() -> dict:
    code = r"""
import bpy, json
p = bpy.context.preferences.addons['cycles'].preferences
out = {}
for t in ('CUDA','OPTIX','HIP','ONEAPI','METAL'):
    try:
        out[t] = [d.name for d in p.get_devices_for_type(t) if d.type != 'CPU']
    except Exception as e:
        out[t] = 'unsupported in this build: ' + str(e)[:80]
try:
    out['CPU'] = [d.name for d in p.get_devices_for_type('CPU')]
except Exception:
    out['CPU'] = []
print('DEVICES ' + json.dumps(out))
"""
    cp = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
    line = next((l for l in cp.stdout.splitlines() if l.startswith("DEVICES ")), None)
    return json.loads(line[8:]) if line else {"error": (cp.stderr or cp.stdout)[-300:]}


def quality(img: Path, ref: Path) -> dict:
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(img).convert("RGB"), dtype=np.float64)
    b = np.asarray(Image.open(ref).convert("RGB"), dtype=np.float64)
    mse = float(((a - b) ** 2).mean())
    psnr = float("inf") if mse == 0 else 10 * np.log10(255 ** 2 / mse)
    la = a @ [0.2126, 0.7152, 0.0722]
    lb = b @ [0.2126, 0.7152, 0.0722]
    h, w = (la.shape[0] // 8) * 8, (la.shape[1] // 8) * 8
    A = la[:h, :w].reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 64)
    B = lb[:h, :w].reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = A.mean(1), B.mean(1)
    va, vb = A.var(1), B.var(1)
    cov = ((A - ma[:, None]) * (B - mb[:, None])).mean(1)
    ssim = ((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2))
    return {"psnr_db": round(psnr, 2), "ssim": round(float(ssim.mean()), 4)}


def run_one(spec: dict, log: Path) -> dict:
    t0 = time.time()
    cp = subprocess.run([sys.executable, __file__, "--child", json.dumps(spec)], cwd=PROD,
                        capture_output=True, text=True, env=dict(os.environ, BMPROD_GL_ENGINES=""))
    log.write_text(cp.stdout[-20000:] + "\n--- stderr ---\n" + cp.stderr[-20000:])
    line = next((l for l in cp.stdout.splitlines() if l.startswith("BENCH-RESULT ")), None)
    if cp.returncode != 0 or not line:
        return {"error": f"exit {cp.returncode}; see {log}"}
    rec = json.loads(line[len("BENCH-RESULT "):])
    rec["process_wall_s"] = round(time.time() - t0, 2)
    return rec


def main(argv=None):
    if argv is None and len(sys.argv) > 2 and sys.argv[1] == "--child":
        return child(json.loads(sys.argv[2]))
    from common import git, infra_home, now_iso, sha256_file, write_json_atomic
    ap = argparse.ArgumentParser(prog="lemuria render-bench")
    ap.add_argument("--production", default="majestic-studios")
    ap.add_argument("--camera", default="Arrival | Limestone and bronze")
    ap.add_argument("--res", default="960x540")
    ap.add_argument("--configs", default=",".join(DEFAULT))
    ap.add_argument("--reference-samples", type=int, default=1024)
    a = ap.parse_args(argv)
    prod = json.loads((PROD / "productions" / f"{a.production}.json").read_text())
    ident = prod["id"].replace("/", "__")
    home = Path(os.environ.get("BMPROD_HOME", Path.home() / "bm-production"))
    blends = sorted((home / "runs" / ident / "ws").glob("*/*.blend"))
    if not blends:
        raise SystemExit(f"no master under {home}/runs/{ident}; run: infra/lemuria render {a.production} --until master")
    blend = blends[0]
    res = [int(x) for x in a.res.lower().split("x")]
    out = infra_home() / "bench" / f"{a.production}-{time.strftime('%Y%m%dT%H%M%S')}"
    out.mkdir(parents=True)
    report = {"schema": "lemuria-render-bench/1", "at": now_iso(), "production": prod["id"], "version": prod.get("version"),
              "master": {"file": blend.name, "sha256": sha256_file(blend), "bytes": blend.stat().st_size},
              "engine_commit": git(PROD.parent, "rev-parse", "HEAD"),
              "engine_dirty": bool(git(PROD.parent, "status", "--porcelain", "--", "production")),
              "camera": a.camera, "resolution": res, "devices": devices(), "cpu_count": os.cpu_count(), "runs": {}}
    gpu = any(isinstance(v, list) and v for k, v in report["devices"].items() if k != "CPU")
    report["gpu_benchmarked"] = gpu
    if not gpu:
        report["gpu_note"] = "No GPU device visible to Cycles; CPU-only results. No GPU acceleration is claimed."
    print(f"[bench] master {blend.name} sha256 {report['master']['sha256'][:16]} | devices {report['devices']}", flush=True)
    ref_img = out / "reference.png"
    spec = {"blend": str(blend), "camera": a.camera, "res": res, "level": 3, "overrides": {}, "extra": {},
            "reference": a.reference_samples, "out": str(ref_img)}
    print(f"[bench] reference {a.reference_samples} spp, no adaptive, no denoise ...", flush=True)
    report["reference"] = run_one(spec, out / "reference.log")
    if "error" in report["reference"]:
        write_json_atomic(out / "bench.json", report)
        raise SystemExit(f"reference failed: {report['reference']['error']}")
    report["reference"]["sha256"] = sha256_file(ref_img)
    print(f"[bench] reference {report['reference']['render_s']}s", flush=True)
    names = [c for c in a.configs.split(",") if c]
    if gpu:
        names += [n + "@gpu" for n in names[:2]]
    for name in names:
        base = name.split("@")[0]
        level, ov, extra = CONFIGS[base]
        img = out / f"{name}.png"
        spec = {"blend": str(blend), "camera": a.camera, "res": res, "level": level, "overrides": ov, "extra": extra,
                "out": str(img)}
        env_dev = None
        if name.endswith("@gpu"):
            env_dev = next(k for k, v in report["devices"].items() if k != "CPU" and isinstance(v, list) and v)
            os.environ["BMPROD_CYCLES_DEVICE"] = env_dev
        rec = run_one(spec, out / f"{name}.log")
        os.environ.pop("BMPROD_CYCLES_DEVICE", None)
        if "error" not in rec:
            rec.update(quality(img, ref_img))
            rec["sha256"] = sha256_file(img)
        report["runs"][name] = rec
        print(f"[bench] {name:<22} " + (f"{rec['render_s']:>7}s  {rec['peak_rss_mib']:>7} MiB  "
              f"PSNR {rec['psnr_db']:>6} dB  SSIM {rec['ssim']}" if "error" not in rec else rec["error"]), flush=True)
    write_json_atomic(out / "bench.json", report)
    md = [f"# Render benchmark: {prod['id']} {prod.get('version')}", "",
          f"- When: {report['at']}; engine commit `{report['engine_commit']}`{' (production/ dirty)' if report['engine_dirty'] else ''}",
          f"- Master `{blend.name}` {report['master']['bytes']:,} B, SHA-256 `{report['master']['sha256']}`",
          f"- Camera `{a.camera}`, {res[0]}x{res[1]}, Blender {report['reference'].get('blender')}, {os.cpu_count()} CPUs",
          f"- Devices: {json.dumps(report['devices'])}",
          f"- Reference: {a.reference_samples} spp, no adaptive sampling, no denoising, {report['reference']['render_s']} s",
          "", "| config | samples | adaptive thr | denoiser | threads | render s | peak MiB | PSNR dB | SSIM |",
          "|---|---:|---:|---|---|---:|---:|---:|---:|"]
    for n, r in report["runs"].items():
        if "error" in r:
            md.append(f"| {n} | error | | | | | | | |")
            continue
        md.append(f"| {n} | {r['samples']} | {r['adaptive_threshold']} | {r['denoiser'] or 'none'} | {r['threads']} | "
                  f"{r['render_s']} | {r['peak_rss_mib']} | {r['psnr_db']} | {r['ssim']} |")
    md += ["", report.get("gpu_note", ""), "", "Images are study renders for settings comparison only; none is accepted."]
    (out / "bench.md").write_text("\n".join(md) + "\n")
    print(f"[bench] report {out / 'bench.md'}")


if __name__ == "__main__":
    main()
