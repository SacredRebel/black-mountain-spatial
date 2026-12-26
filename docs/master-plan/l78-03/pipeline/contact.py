"""Contact sheet of GLB files, each framed on its own.  python contact.py OUT.png COLS FILE..."""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "l74-03/factory")); import bl, bpy
def shot(p, w, px=(480, 360), spp=12, hide_ground=False, az=None):
    s = bl.reset(); bpy.ops.import_scene.gltf(filepath=str(p)); P = []; bpy.context.view_layer.update()
    for a in bpy.data.actions: pass
    for o in s.objects:
        if o.type == "MESH" and len(o.data.vertices): V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); M = np.array(o.matrix_world); P.append(V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    P = np.vstack(P); lo, hi = np.percentile(P, .5, 0), np.percentile(P, 99.5, 0); c = (lo + hi) / 2; r = max(np.linalg.norm(hi - lo) / 2, .05); az = math.radians(-58 if az is None else az); d = r * 3.1; e = c + d * np.array([math.cos(az) * .94, math.sin(az) * .94, .34]); s.world = bl.world(True)
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 2.6; l.angle = .02; l.color = (1, .94, .84); o = bpy.data.objects.new("sun", l); o.rotation_euler = (math.radians(50), 0, az + math.pi / 2 - .7); s.collection.objects.link(o)
    if not hide_ground: bpy.ops.mesh.primitive_plane_add(size=r * 60, location=(c[0], c[1], lo[2] - .002)); g = bpy.context.object; m = bpy.data.materials.new("floor"); m.use_nodes = True; next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.42, .39, .33, 1); g.data.materials.append(m)
    cam = bl.camera("c", e, c, 50); cam.data.clip_end = d * 20; cam.data.clip_start = d / 200; bl.render(cam, w, *px, spp); return P
def sheet(files, out, cols):
    from PIL import Image
    L = [Image.open(f).convert("RGB") for f in files]; w, h = L[0].size; S = Image.new("RGB", (cols * w, h * -(-len(L) // cols)))
    for i, x in enumerate(L): S.paste(x, (i % cols * w, i // cols * h))
    S.save(out)
if __name__ == "__main__":
    out, n = sys.argv[1], int(sys.argv[2]); T = []
    for i, f in enumerate(sys.argv[3:]): t = f"{out}.{i}.png"; shot(f, t, (320, 240), 8); T.append(t)
    sheet(T, out, n); [Path(t).unlink() for t in T]
