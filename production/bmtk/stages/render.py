"""Stage: render presets x quality levels with provenance sidecars. The master is
reopened before each preset so lighting and overrides never leak between presets,
and it is never saved."""
from pathlib import Path

import bpy

from bmtk import render, stagekit

p = stagekit.params()
master = bpy.data.filepath
records, findings = [], []
for job in p["renders"]:
    bpy.ops.wm.open_mainfile(filepath=master)
    try:
        records += render.render(job["preset"], int(job.get("level", p.get("level", 1))), Path(p["out"]),
                                 {**p, **job, "prefix": p.get("prefix", "render")})
    except Exception as exc:
        findings.append({"check": "render-failed", "severity": "error", "object": job["preset"], "detail": str(exc)})
stagekit.finish(p, {"master": master, "images": records}, findings)
