"""Install the pinned Lemuria development tools in isolated locations, verified.

Idempotent: a tool already present at the locked version is left alone. Downloads are
checked against the SHA-256 recorded in infra/tools.lock.json before they are unpacked.
Nothing global is reconfigured; apt packages are installed only with --system and root.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import INFRA, SPATIAL_ROOT, ecosystem, ecosystem_repo_paths, first_line, load_json, sha256_file, tools_home  # noqa: E402

LOCK = load_json(INFRA / "tools.lock.json")["tools"]


def say(name, msg):
    print(f"[bootstrap] {name:<16} {msg}", flush=True)


def fetch_verified(url: str, sha: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and sha256_file(dest) == sha:
        return dest
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=300) as r, open(tmp, "wb") as fh:
        shutil.copyfileobj(r, fh)
    got = sha256_file(tmp)
    if got != sha:
        tmp.unlink()
        raise SystemExit(f"checksum mismatch for {url}: got {got}, locked {sha}")
    os.replace(tmp, dest)
    return dest


def node24(th: Path):
    spec = LOCK["node24"]
    exe = th / spec["dest"] / "bin" / "node"
    if first_line([str(exe), "--version"]) == "v" + spec["version"]:
        return say("node24", f"ok v{spec['version']}")
    tb = fetch_verified(spec["url"], spec["sha256"], th / "dl" / Path(spec["url"]).name)
    out = th / spec["dest"]
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    subprocess.run(["tar", "xJf", str(tb), "-C", str(out), "--strip-components=1"], check=True)
    say("node24", f"installed {first_line([str(exe), '--version'])}")


def supabase(th: Path):
    spec = LOCK["supabase"]
    exe = th / spec["dest"]
    if first_line([str(exe), "--version"]) == spec["version"]:
        return say("supabase", f"ok {spec['version']}")
    tb = fetch_verified(spec["url"], spec["sha256"], th / "dl" / f"supabase-{spec['version']}.tar.gz")
    exe.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tb) as t:
        member = t.getmember(spec["member"])
        if not member.isfile():
            raise SystemExit("unexpected supabase archive layout")
        with t.extractfile(member) as src, open(exe, "wb") as dst:
            shutil.copyfileobj(src, dst)
    exe.chmod(0o755)
    say("supabase", f"installed {first_line([str(exe), '--version'])}")


def ktx(th: Path):
    spec = LOCK["ktx"]
    exe = th / spec["dest"] / "bin" / "ktx"
    env = dict(os.environ, LD_LIBRARY_PATH=str(th / spec["dest"] / "lib"))
    if (first_line([str(exe), "--version"], env=env) or "").endswith(spec["version"]):
        return say("ktx", f"ok {spec['version']}")
    tb = fetch_verified(spec["url"], spec["sha256"], th / "dl" / Path(spec["url"]).name)
    out = th / spec["dest"]
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    subprocess.run(["tar", "xjf", str(tb), "-C", str(out), "--strip-components=1"], check=True)
    say("ktx", f"installed {first_line([str(exe), '--version'], env=env)}")


def gltf_transform(th: Path):
    spec = LOCK["gltf-transform"]
    want = spec["npm"].rsplit("@", 1)[1]
    exe = th / "node" / "node_modules" / ".bin" / "gltf-transform"
    if (first_line([str(exe), "--version"]) or "").endswith(want):
        return say("gltf-transform", f"ok {want}")
    subprocess.run(["npm", "install", "--prefix", str(th / "node"), "--no-audit", "--no-fund", spec["npm"]], check=True,
                   stdout=subprocess.DEVNULL)
    say("gltf-transform", f"installed {first_line([str(exe), '--version'])}")


def venvs(th: Path):
    v = th / "venv"
    if not (v / "bin" / "python").exists():
        subprocess.run([sys.executable, "-m", "venv", str(v)], check=True)
    subprocess.run([str(v / "bin" / "pip"), "install", "-q", "--disable-pip-version-check", "pyyaml", "pytest", "pillow", LOCK["uv"]["pip"]], check=True)
    say("infra-venv", f"ok {first_line([str(v / 'bin' / 'uv'), '--version'])}")
    s = th / LOCK["spatial-venv"]["dest"]
    if not (s / "bin" / "python").exists():
        subprocess.run([sys.executable, "-m", "venv", str(s)], check=True)
    subprocess.run([str(s / "bin" / "pip"), "install", "-q", "--disable-pip-version-check", *LOCK["spatial-venv"]["pip"]], check=True)
    say("spatial-venv", "ok " + (first_line([str(s / "bin" / "python"), "-c", "import pyproj;print('pyproj', pyproj.__version__, 'PROJ', pyproj.proj_version_str)"]) or "?"))


def bpy_venv():
    spec = LOCK["bpy"]
    v = Path(os.path.expanduser(spec["venv"]))
    py = v / "bin" / "python"
    got = first_line([str(py), "-c", "import bpy;print(bpy.app.version_string)"]) if py.exists() else None
    if got and got.startswith(spec["version"]):
        return say("bpy", f"ok {got}")
    if not py.exists():
        subprocess.run([sys.executable, "-m", "venv", str(v)], check=True)
    subprocess.run([str(v / "bin" / "pip"), "install", "-q", "--disable-pip-version-check", "-r",
                    str(SPATIAL_ROOT / spec["requirements"])], check=True)
    say("bpy", f"installed {first_line([str(py), '-c', 'import bpy;print(bpy.app.version_string)'])}")


def system(apply: bool):
    pkgs = LOCK["mesa-egl"]["apt"]
    missing = [p for p in pkgs if subprocess.run(["dpkg", "-s", p], capture_output=True).returncode != 0]
    if missing and apply and os.geteuid() == 0:
        subprocess.run(["apt-get", "update", "-qq"], check=True)
        subprocess.run(["apt-get", "install", "-y", "-qq", *missing], check=True, env=dict(os.environ, DEBIAN_FRONTEND="noninteractive"))
        say("mesa-egl", "installed " + " ".join(missing))
    elif missing:
        say("mesa-egl", "MISSING " + " ".join(missing) + " (rerun with --system as root)")
    else:
        say("mesa-egl", "ok")
    if shutil.which("docker"):
        up = subprocess.run(["docker", "info"], capture_output=True).returncode == 0
        if not up and apply and os.geteuid() == 0 and shutil.which("dockerd"):
            log = tools_home() / "logs" / "dockerd.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            subprocess.Popen(["dockerd"], stdout=open(log, "a"), stderr=subprocess.STDOUT, start_new_session=True)
            for _ in range(30):
                if subprocess.run(["docker", "info"], capture_output=True).returncode == 0:
                    up = True
                    break
                subprocess.run(["sleep", "1"])
        say("docker", "daemon running" if up else "daemon NOT running (rerun with --system as root)")
    else:
        say("docker", "MISSING")


def npm_ci(names: list[str]):
    repos = ecosystem_repo_paths()
    for app in ecosystem()["apps"]:
        if names and app["name"] not in names or "install" not in app:
            continue
        cwd = repos[app["repo"]] / app["cwd"]
        if not cwd.exists():
            say(app["name"], f"checkout missing at {cwd}")
            continue
        lock = cwd / "package-lock.json"
        stamp = cwd / "node_modules" / ".lemuria-lock-sha256"
        if lock.exists() and stamp.exists() and stamp.read_text().strip() == sha256_file(lock):
            say(app["name"], "node_modules match package-lock.json")
            continue
        cp = subprocess.run(app["install"], cwd=cwd, capture_output=True, text=True)
        if cp.returncode != 0:
            say(app["name"], "npm ci FAILED: " + cp.stderr.strip()[-400:])
            continue
        if lock.exists():
            stamp.write_text(sha256_file(lock))
        say(app["name"], "npm ci ok")


def runtime_harness():
    """infra/runtime: the load harness and asset benchmark, installed with npm ci from its own lockfile."""
    cwd = INFRA / "runtime"
    lock, stamp = cwd / "package-lock.json", cwd / "node_modules" / ".lemuria-lock-sha256"
    if stamp.exists() and stamp.read_text().strip() == sha256_file(lock):
        say("infra-runtime", "node_modules match package-lock.json")
        return
    cp = subprocess.run(["npm", "ci", "--no-audit", "--no-fund", "--ignore-scripts"], cwd=cwd, capture_output=True, text=True)
    if cp.returncode != 0:
        say("infra-runtime", "npm ci FAILED: " + cp.stderr.strip()[-400:])
        return
    stamp.write_text(sha256_file(lock))
    say("infra-runtime", "npm ci ok (three 0.176.0 + 0.170.0, glTF Transform 4.5.1, meshoptimizer 0.18.1)")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lemuria bootstrap")
    ap.add_argument("--system", action="store_true", help="also apt-install Mesa EGL and start dockerd (root only)")
    ap.add_argument("--no-apps", action="store_true", help="skip npm ci in the app checkouts")
    ap.add_argument("--apps", nargs="*", default=[], help="limit npm ci to these apps")
    ap.add_argument("--skip", nargs="*", default=[], help="tools to skip: node24 supabase ktx gltf-transform bpy venvs")
    a = ap.parse_args(argv)
    th = tools_home()
    th.mkdir(parents=True, exist_ok=True)
    steps = {"venvs": lambda: venvs(th), "node24": lambda: node24(th), "supabase": lambda: supabase(th),
             "bpy": bpy_venv, "ktx": lambda: ktx(th), "gltf-transform": lambda: gltf_transform(th), "runtime": runtime_harness}
    for name, fn in steps.items():
        if name not in a.skip:
            fn()
    system(a.system)
    if not a.no_apps:
        npm_ci(a.apps)
    print(f"[bootstrap] done. Add to PATH:  export PATH=\"{th}/bin:$PATH\"   (infra/lemuria does this itself)")


if __name__ == "__main__":
    main()
