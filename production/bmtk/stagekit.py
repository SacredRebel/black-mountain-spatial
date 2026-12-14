"""Shared plumbing for stage scripts: params in, result.json out."""
import json
import sys
from pathlib import Path


def params():
    return json.loads(Path(sys.argv[1]).read_text())


def finish(p, result, findings=()):
    findings = list(findings)
    result.setdefault("findings", findings)
    errors = [f for f in result["findings"] if f.get("severity") == "error"]
    warnings = [f for f in result["findings"] if f.get("severity") == "warning"]
    result.setdefault("passed", not errors)
    result.setdefault("summary", f"{len(errors)} errors, {len(warnings)} warnings")
    Path(p["out"], "result.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    print("BMPROD_STAGE", p["stage"], result["summary"])


def gltf_to_blender(point):
    """navigation.json uses glTF Y-up (x, y_up, z_south); Blender is Z-up (x, y, z)."""
    x, y, z = point
    return (x, -z, y)
