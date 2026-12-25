"""Whole catalogue, in mission order, resumable.  python batch.py OUT [--workers 4] [--only REGEX] [--force]"""
import argparse, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import ir
ORDER = ["village", "sanctuary", "signature-estate", "residential", "sacred-residence", "luxury-estate", "majestic-studios", "wellness-resort", "healing", "education", "education-community", "agriculture", "botanical", "recreation", "infrastructure"]
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--workers", type=int, default=4); a.add_argument("--only", default="."); a.add_argument("--force", action="store_true"); a.add_argument("--spp", default="16"); a.add_argument("--px", default="640"); a.add_argument("--views", default="day,night,interior"); x = a.parse_args(); out = Path(x.out); out.mkdir(parents=True, exist_ok=True); (out / "logs").mkdir(exist_ok=True)
    jobs = []
    for k, r in ir.catalogue():
        q = {"l60": ir.l60, "l63": ir.l63}[k](r)
        if re.search(x.only, q["id"] + " " + q["family"]) and (x.force or not (out / q["family"] / q["id"] / (q["id"] + ".json")).exists()): jobs.append((ORDER.index(q["family"]), len(q["walls"]), k, r, q["id"], q["family"]))
    jobs.sort(); print(len(jobs), "assets", flush=True)
    def go(j):
        _, _, k, r, i, f = j; t = time.time(); size = "1k" if f in ORDER[:3] else "512"; env = {**os.environ, "L74_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "1"}
        p = subprocess.run([sys.executable, str(Path(__file__).with_name("factory.py")), k, r, str(out), "--size", size, "--spp", x.spp, "--px", x.px, "--views", x.views], capture_output=True, text=True, env=env); (out / "logs" / f"{i}.log").write_text(p.stdout[-6000:] + p.stderr[-6000:]); ok = p.returncode == 0 and "DONE" in p.stdout; print("ok  " if ok else "FAIL", i, round(time.time() - t), "" if ok else p.stderr.strip().splitlines()[-1:], flush=True); return ok
    with ThreadPoolExecutor(x.workers) as e: R = list(e.map(go, jobs))
    print("finished", sum(R), "of", len(R)); sys.exit(0 if all(R) else 1)
