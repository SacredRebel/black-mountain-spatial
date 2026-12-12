"""Report what this machine can actually run for the Lemuria ecosystem.

Every value comes from executing a command or reading a file now. A missing capability is
reported as missing, never assumed. Output: a table on stdout, JSON with --json, and the
latest report kept in LEMURIA_INFRA_HOME/doctor.json for the review page.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (INFRA, SPATIAL_ROOT, ecosystem, ecosystem_repo_paths, first_line, git, infra_home,  # noqa: E402
                    load_json, now_iso, tools_home, write_json_atomic)


def hardware() -> dict:
    mem = {}
    try:
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            if k in ("MemTotal", "MemAvailable"):
                mem[k] = round(int(v.split()[0]) / 1048576, 1)
    except OSError:
        pass
    cpu_model = None
    try:
        cpu_model = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), None)
    except OSError:
        pass
    du = shutil.disk_usage(str(Path.home()))
    gpus = []
    if shutil.which("nvidia-smi"):
        cp = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                            capture_output=True, text=True)
        gpus += [{"vendor": "nvidia", "info": l.strip()} for l in cp.stdout.splitlines() if l.strip()]
    if shutil.which("rocm-smi"):
        gpus.append({"vendor": "amd", "info": first_line(["rocm-smi", "--showproductname"])})
    dri = sorted(glob.glob("/dev/dri/renderD*"))
    try:
        cpus = len(os.sched_getaffinity(0))
    except AttributeError:
        cpus = os.cpu_count()
    return {"os": f"{platform.system()} {platform.release()}", "arch": platform.machine(), "cpu_model": cpu_model,
            "cpus_usable": cpus, "memory_gib": mem, "home_disk_free_gib": round(du.free / 2**30, 1),
            "gpus": gpus, "dri_render_nodes": dri,
            "gpu_summary": "none detected" if not gpus and not dri else "present"}


def tools() -> dict:
    th = tools_home()
    env = dict(os.environ, PATH=os.pathsep.join([str(th / "bin"), os.environ.get("PATH", "")]),
               LD_LIBRARY_PATH=str(th / "ktx" / "lib"))
    lock = load_json(INFRA / "tools.lock.json")["tools"]
    rows = {
        "git": first_line(["git", "--version"]),
        "gh": first_line(["gh", "--version"]),
        "node (default)": first_line(["node", "--version"]),
        "node24": first_line([str(th / "node24" / "bin" / "node"), "--version"]),
        "npm": first_line(["npm", "--version"]),
        "python3": first_line(["python3", "--version"]),
        "supabase": first_line(["supabase", "--version"], env=env),
        "docker client": first_line(["docker", "--version"]),
        "docker daemon": "running" if shutil.which("docker") and subprocess.run(["docker", "info"], capture_output=True).returncode == 0 else None,
        "psql": first_line(["psql", "--version"]),
        "ffmpeg": first_line(["ffmpeg", "-version"]),
        "ffprobe": first_line(["ffprobe", "-version"]),
        "ktx": first_line([str(th / "ktx" / "bin" / "ktx"), "--version"], env=env),
        "gltf-transform": first_line([str(th / "node" / "node_modules" / ".bin" / "gltf-transform"), "--version"]),
        "uv": first_line([str(th / "venv" / "bin" / "uv"), "--version"]),
        "pyyaml": first_line([str(th / "venv" / "bin" / "python"), "-c", "import yaml;print(yaml.__version__)"]),
        "pyproj/PROJ": first_line([str(th / "spatial-venv" / "bin" / "python"), "-c",
                                   "import pyproj;print(pyproj.__version__, 'PROJ', pyproj.proj_version_str)"]),
        "bpy": first_line([os.path.expanduser("~/.venv-bpy/bin/python"), "-c", "import bpy;print(bpy.app.version_string)"]),
        "blender (binary)": first_line([os.environ.get("BMPROD_BLENDER", "blender"), "--version"]),
        "playwright (global)": first_line(["node", "-e", "console.log(require('playwright/package.json').version)"]),
        "chromium (preinstalled)": ", ".join(Path(p).name for p in sorted(glob.glob("/opt/pw-browsers/chromium*-[0-9]*"))) or None,
    }
    expect = {"supabase": lock["supabase"]["version"], "node24": "v" + lock["node24"]["version"],
              "bpy": lock["bpy"]["version"]}
    out = {}
    for k, v in rows.items():
        st = "missing" if v is None else "ok"
        if v and k in expect and not v.endswith(expect[k]) and not v.startswith(expect[k]):
            st = f"mismatch (locked {expect[k]})"
        out[k] = {"version": v, "status": st}
    for k in ("blender (binary)",):
        if out[k]["status"] == "missing" and out["bpy"]["status"] == "ok":
            out[k]["status"] = "not needed (bpy module present)"
    return out


def repos() -> dict:
    out = {}
    for name, path in ecosystem_repo_paths().items():
        if not (path / ".git").exists():
            out[name] = {"present": False, "path": str(path)}
            continue
        wf = sorted(Path(p).name for p in glob.glob(str(path / ".github/workflows/*.y*ml")))
        lockfiles = [f for f in ("package-lock.json", "app/package-lock.json", "bun.lockb", "pnpm-lock.yaml") if (path / f).exists()]
        out[name] = {
            "present": True, "path": str(path),
            "branch": git(path, "rev-parse", "--abbrev-ref", "HEAD"),
            "head": git(path, "rev-parse", "HEAD"),
            "dirty": bool(git(path, "status", "--porcelain")),
            "shallow": git(path, "rev-parse", "--is-shallow-repository") == "true",
            "workflows": wf, "lockfiles": lockfiles,
        }
    for app in ecosystem()["apps"]:
        r = out.get(app["repo"], {})
        if r.get("present") and "install" in app:
            nm = Path(r["path"]) / app["cwd"] / "node_modules"
            r.setdefault("node_modules", {})[app["cwd"]] = nm.exists()
    return out


def render_caps() -> dict:
    py = os.path.expanduser("~/.venv-bpy/bin/python")
    if not os.path.exists(py):
        return {"available": False, "reason": "bpy venv missing (infra/lemuria bootstrap)"}
    cp = subprocess.run([py, "-m", "bmprod", "doctor"], cwd=SPATIAL_ROOT / "production", capture_output=True, text=True,
                        env=dict(os.environ, BMPROD_HOME=os.environ.get("BMPROD_HOME", str(Path.home() / "bm-production"))),
                        timeout=300)
    try:
        d = json.loads(cp.stdout[cp.stdout.index("{"):])
    except ValueError:
        return {"available": False, "reason": (cp.stderr or cp.stdout).strip()[-400:]}
    b = d.get("blender") or d.get("adapter") or {}
    return {"available": True, "bmprod_doctor": d,
            "summary": {"cycles": b.get("cycles"), "gpu": b.get("gpu"), "devices": b.get("devices"),
                        "gl_engines": b.get("gl_engines")}}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lemuria doctor")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-render", action="store_true", help="skip the Blender capability probe")
    a = ap.parse_args(argv)
    rep = {"schema": "lemuria-doctor/1", "at": now_iso(), "hardware": hardware(), "tools": tools(), "repos": repos()}
    if not a.no_render:
        rep["render"] = render_caps()
    write_json_atomic(infra_home() / "doctor.json", rep)
    if a.json:
        print(json.dumps(rep, indent=2))
        return 0
    h = rep["hardware"]
    print(f"machine   {h['os']} {h['arch']} | {h['cpus_usable']} CPUs ({h['cpu_model']}) | "
          f"{h['memory_gib'].get('MemTotal')} GiB RAM | {h['home_disk_free_gib']} GiB free | GPU: {h['gpu_summary']}")
    for k, v in rep["tools"].items():
        print(f"tool      {k:<24} {v['status']:<32} {v['version'] or ''}")
    for k, v in rep["repos"].items():
        if not v["present"]:
            print(f"repo      {k:<24} MISSING at {v['path']}")
            continue
        print(f"repo      {k:<24} {v['branch']}@{v['head'][:12]}{' dirty' if v['dirty'] else ''}"
              f"{' shallow' if v['shallow'] else ''} | workflows {len(v['workflows'])} | node_modules {v.get('node_modules', '-')}")
    if "render" in rep:
        r = rep["render"]
        print("render    " + (json.dumps(r["summary"]) if r.get("available") else f"unavailable: {r['reason']}"))
    missing = [k for k, v in rep["tools"].items() if v["status"] != "ok" and not v["status"].startswith("not needed")]
    print(f"summary   {len(missing)} tool(s) need attention: {', '.join(missing) or 'none'}  (details: {infra_home() / 'doctor.json'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
