"""Stage: export collections to GLB with the toolkit exporter and record source sizes."""
import json
from pathlib import Path

from bmtk import exporting, scene as sc, stagekit

p = stagekit.params()
exports = []
for item in p["exports"]:
    objs = sc.objects_in(item["collections"], types=("MESH",))
    path = Path(p["out"]) / item["file"]
    exports.append(exporting.export_glb(path, objs))
(Path(p["out"]) / "export-reference.json").write_text(json.dumps(
    [{"file": Path(e["file"]).name, "size_xyz_m": e["source_size_m_xyz_gltf"]} for e in exports], indent=2) + "\n")
stagekit.finish(p, {"exports": exports})
