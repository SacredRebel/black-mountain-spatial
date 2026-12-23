"""Exports for the live worlds, from the same model.json: one mesh per surface with small shared textures, plus a 1:50 USDZ for AR on iPhone.
  python export_game.py model.json TEXTURE_DIR OUT_DIR ID"""
import struct, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
from PIL import Image


def inject(path, d, id_):
    """Adds the walking information as an 'interaction' node, the way Lemuria Worlds reads it."""
    raw = Path(path).read_bytes(); n = struct.unpack_from("<I", raw, 12)[0]; j = json.loads(raw[20:20 + n]); rest = raw[20 + n:]
    j["nodes"].append({"name": "interaction", "extras": d["interaction"]}); j["scenes"][j.get("scene", 0)]["nodes"].append(len(j["nodes"]) - 1)
    s = d["summary"]; j["asset"]["extras"] = {"concept": id_, "name": d["brief"]["name"], "lod": 0, "status": d["status"], "units": "metre", "up": "+Y", "front": "+Z", "footprint": s["footprint"], "engine": d["engine"]}
    q = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); q += b" " * (-len(q) % 4); Path(path).write_bytes(struct.pack("<III", 0x46546C67, 2, 20 + len(q) + len(rest)) + struct.pack("<II", len(q), 0x4E4F534A) + q + rest)


def main(model, tex, out, id_):
    d = json.load(open(model)); out = Path(out); out.mkdir(parents=True, exist_ok=True); textures(tex); small = Path(tex) / "small"; small.mkdir(exist_ok=True)
    for t in set(TEXTURE.values()):
        im = Image.open(Path(tex) / f"{t}_c.jpg").convert("RGB"); names = [k for k, v in TEXTURE.items() if v == t]
        im.resize((512, 512) if t in ("rammed-earth", "limestone", "paving", "ceiling-oak", "travertine", "oak") else (256, 256), Image.LANCZOS).save(small / f"{t}_c.jpg", quality=80)
    bpy.ops.wm.read_factory_settings(use_empty=True); objs = [o for o in d["objects"] if not o["hi"]]; keys = list(dict.fromkeys(k for o in objs for k in o["mats"])); made = []
    for k in keys:
        me = mesh_of(k, [o for o in objs if k in o["mats"]], small, True, k); m = me.materials[0]
        if k in TINT: # tinted yarns and timber are flat colours here: their pictures would cost more than they show
            nt = m.node_tree; [nt.links.remove(l) for l in list(nt.links) if l.to_socket.name == "Base Color"]; principled(m).inputs["Base Color"].default_value = (*PL.hexrgb(TINT[k]), 1)
        m.use_backface_culling = k not in ("glass", "oak_leaf"); weld(me); me.validate(); ob = bpy.data.objects.new(k, me); bpy.context.scene.collection.objects.link(ob); made.append(ob)
    for o in made: o.select_set(True)
    bpy.context.view_layer.objects.active = made[0]; f = out / f"{id_}.glb"
    bpy.ops.export_scene.gltf(filepath=str(f), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_image_format="JPEG", export_image_quality=80, export_cameras=False, export_lights=False, export_extras=False, export_animations=False, export_tangents=False)
    inject(f, d, id_)
    for o in made: o.scale = (.02, .02, .02)
    bpy.context.view_layer.update(); bpy.ops.wm.usd_export(filepath=str(out / f"{id_}-tabletop.usdz"), selected_objects_only=True, export_animation=False, export_materials=True, export_lights=False, export_cameras=False)
    print(json.dumps({"glb": f.stat().st_size, "sha256": sha(f), "materials": len(keys)}))


if __name__ == "__main__": main(*sys.argv[1:])
