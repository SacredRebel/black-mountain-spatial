"""Locate a usable Blender and run scripts in it.

Two adapters, chosen by what is genuinely installed:
  * executable: a `blender` binary (env BMPROD_BLENDER or PATH), run with -b -P.
  * module: a Python interpreter that can `import bpy` (env BMPROD_BPY_PYTHON,
    else the current interpreter), e.g. `pip install bpy==5.3.1`.

Existing model generators were written for Blender 4.3. They are never edited in
place: `stage_sources` copies them into a job workspace and applies the recorded
API substitutions in COMPAT, and the job state keeps the list of what changed.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .util import PRODUCTION_ROOT, sha256_bytes

RUNNER = PRODUCTION_ROOT / "bmtk" / "_runner.py"

# (minimum Blender major.minor, regex, replacement, reason). Applied to copies only.
COMPAT = [
    ((4, 2), r"(['\"])BLENDER_EEVEE_NEXT\1", r"\1BLENDER_EEVEE\1",
     "EEVEE Next became the only EEVEE engine and took the BLENDER_EEVEE identifier"),
    ((4, 5), r"(['\"])NISHITA\1", r"\1MULTIPLE_SCATTERING\1",
     "Sky texture 'Nishita' model renamed to 'Multiple Scattering'"),
    ((4, 5), r"\.dust_density\b", r".aerosol_density",
     "Sky texture dust_density renamed to aerosol_density"),
]


class BlenderUnavailable(RuntimeError):
    pass


def _probe_code() -> str:
    return ("import bpy, json, addon_utils\n"
            "try:\n    addon_utils.enable('cycles', default_set=True)\nexcept Exception:\n    pass\n"
            "engines = []\n"
            "for e in ('CYCLES', 'BLENDER_EEVEE', 'BLENDER_WORKBENCH'):\n"
            "    try:\n        bpy.context.scene.render.engine = e\n        engines.append(e)\n"
            "    except TypeError:\n        pass\n"
            "devices = []\n"
            "try:\n    import _cycles\n"
            "    for kind in ('CPU','CUDA','OPTIX','HIP','METAL','ONEAPI'):\n"
            "        try:\n            found = _cycles.available_devices(kind)\n        except Exception:\n            found = ()\n"
            "        for d in found:\n"
            "            item = {'name': d[0], 'type': d[1]}\n"
            "            if item not in devices:\n                devices.append(item)\n"
            "except ImportError:\n    pass\n"
            "print('BMPROD_PROBE ' + json.dumps({'version': bpy.app.version_string, 'version_tuple': list(bpy.app.version),"
            " 'build_hash': bpy.app.build_hash.decode() if isinstance(bpy.app.build_hash, bytes) else str(bpy.app.build_hash),"
            " 'engines': engines, 'cycles': 'CYCLES' in engines, 'devices': devices}))\n")


def detect() -> dict:
    """Return the adapter that actually runs here, with the probed Blender version and devices."""
    candidates = []
    exe = os.environ.get("BMPROD_BLENDER") or shutil.which("blender")
    if exe:
        candidates.append(("executable", exe))
    candidates.append(("module", os.environ.get("BMPROD_BPY_PYTHON") or sys.executable))
    errors = []
    for mode, path in candidates:
        if mode == "executable":
            cmd = [path, "-b", "--factory-startup", "--python-expr", _probe_code()]
        else:
            cmd = [path, "-I", "-c", _probe_code()]
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"{mode} {path}: {exc}")
            continue
        for line in out.stdout.splitlines():
            if line.startswith("BMPROD_PROBE "):
                info = json.loads(line[len("BMPROD_PROBE "):])
                info.update(adapter=mode, path=path)
                devices = {d["type"] for d in info["devices"]}
                info["gpu"] = bool(devices - {"CPU"})
                if os.environ.get("BMPROD_SKIP_GL_PROBE") != "1":
                    info["gl_engines"] = probe_gl_engines(info)
                return info
        errors.append(f"{mode} {path}: exit {out.returncode}: {out.stderr.strip()[-300:]}")
    raise BlenderUnavailable("No usable Blender found. Tried: " + "; ".join(errors) +
                             ". Install with `pip install bpy==5.3.1` or set BMPROD_BLENDER.")


def probe_gl_engines(info: dict) -> dict:
    """Workbench and EEVEE need an OpenGL/EGL context; without one Blender aborts the whole
    process, so each engine is tried in its own subprocess. Returns {engine: bool}."""
    out = {}
    for engine in ("BLENDER_WORKBENCH", "BLENDER_EEVEE"):
        code = ("import bpy, tempfile, os\n"
                "s = bpy.context.scene\n"
                f"s.render.engine = '{engine}'\n"
                "s.render.resolution_x, s.render.resolution_y = 32, 18\n"
                "s.render.filepath = os.path.join(tempfile.mkdtemp(), 'probe.png')\n"
                "bpy.ops.render.render(write_still=True)\n"
                "print('BMPROD_GL_OK', os.path.getsize(s.render.filepath) > 0)\n")
        cmd = ([info["path"], "-b", "--factory-startup", "--python-expr", code] if info["adapter"] == "executable"
               else [info["path"], "-I", "-c", code])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            out[engine] = "BMPROD_GL_OK True" in proc.stdout
        except (OSError, subprocess.TimeoutExpired):
            out[engine] = False
    return out


def compat_rules(version: tuple[int, int]):
    return [rule for rule in COMPAT if tuple(version[:2]) >= rule[0]]


def stage_sources(source_dir: Path, workspace: Path, version, patterns=("*.py", "*.json")) -> list[dict]:
    """Copy generator sources into a workspace, applying version substitutions to the copies.

    Returns one record per copied file: original and staged SHA-256 plus the substitutions made.
    """
    workspace.mkdir(parents=True, exist_ok=True)
    rules = compat_rules(tuple(version))
    records = []
    for pattern in patterns:
        for src in sorted(Path(source_dir).glob(pattern)):
            raw = src.read_bytes()
            text = raw.decode()
            applied = []
            if src.suffix == ".py":
                for _, regex, repl, reason in rules:
                    text, count = re.subn(regex, repl, text)
                    if count:
                        applied.append({"rule": regex, "replacement": repl, "count": count, "reason": reason})
            data = text.encode()
            dest = workspace / src.name
            if not dest.exists() or dest.read_bytes() != data:
                dest.write_bytes(data)
            records.append({"file": src.name, "source_sha256": sha256_bytes(raw),
                            "staged_sha256": sha256_bytes(data), "substitutions": applied})
    return records


def command(info: dict, script: Path, blend: Path | None = None, args=()) -> list[str]:
    """Build the command that opens `blend` (optional) and runs `script` with `args`."""
    tail = [str(blend) if blend else "-", str(script), *map(str, args)]
    if info["adapter"] == "executable":
        threads = os.environ.get("BMPROD_THREADS", "0")
        return [info["path"], "-b", "--factory-startup", "-t", threads, "--python-exit-code", "1",
                "-P", str(RUNNER), "--", *tail]
    return [info["path"], "-I", str(RUNNER), *tail]


def run(info: dict, script: Path, *, blend: Path | None = None, args=(), env=None, cwd=None,
        log: Path | None = None, timeout: float | None = None) -> int:
    cmd = command(info, script, blend, args)
    full_env = dict(os.environ)
    full_env.update({k: str(v) for k, v in (env or {}).items()})
    full_env["BMPROD_TOOLKIT"] = str(PRODUCTION_ROOT)
    full_env["BMPROD_GL_ENGINES"] = ",".join(k for k, ok in info.get("gl_engines", {}).items() if ok)
    handle = open(log, "a") if log else None
    try:
        if handle:
            handle.write("$ " + " ".join(cmd) + "\n")
            handle.flush()
        proc = subprocess.run(cmd, cwd=cwd, env=full_env, stdout=handle or None,
                              stderr=subprocess.STDOUT if handle else None, timeout=timeout)
        return proc.returncode
    finally:
        if handle:
            handle.close()
