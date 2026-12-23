"""L66: furnished plan and sections sliced from the finished master (production/bmtk/docs.slice_segments), over an orthographic render of
the same cut. Room names and areas come from the L61 contract. Usage: python drawings_l66.py MASTER.blend OUT_DIR
Writes A-101 plan, A-301 to A-303 sections as SVG with their underlay JPG. Print to PDF with any browser."""
from __future__ import annotations

import base64
import json
import math
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "production")]
import render_l66 as R  # noqa: E402
from bmtk import docs  # noqa: E402

KEY = "lemuria-signature-estate"
D = json.loads((HERE.parent / f"l61/production/{KEY}/production-l61.json").read_text())
NOTE = "Concept design drawn from the L66 model. Not surveyed, engineered, approved, permitted or placed. Not for construction."
MM = 10                                                                     # paper mm per metre: 1:100


def loops(segs):
    key = lambda v: (round(v[0], 4), round(v[1], 4))
    nxt = defaultdict(list)
    for a, b in segs:
        if key(a) != key(b):
            nxt[key(a)].append(key(b)), nxt[key(b)].append(key(a))
    out = []
    while nxt:
        s = next(iter(nxt))
        path, p = [s], s
        while nxt.get(p):
            q = nxt[p].pop()
            nxt[q].remove(p)
            if not nxt[p]:
                del nxt[p]
            if q in nxt and not nxt[q]:
                del nxt[q]
            p = q
            path.append(p)
            if p == s:
                break
        nxt.pop(s, None) if not nxt.get(s) else None
        out.append(path)
    return out


def underlay(cam_loc, rot, wx, hy, clip, path, hide):
    s = bpy.context.scene
    c = bpy.data.cameras.new("DRAW")
    o = bpy.data.objects.new("DRAW", c)
    s.collection.objects.link(o)
    o.location, o.rotation_euler = cam_loc, rot
    c.type, c.ortho_scale, c.clip_start, c.clip_end = "ORTHO", max(wx, hy), clip, 400
    hidden = [x for x in s.objects if x.name.startswith(hide) and not x.hide_render]
    for x in hidden:
        x.hide_render = True
    s.camera, s.render.resolution_x, s.render.resolution_y = o, int(wx * 40), int(hy * 40)
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 90
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    for x in hidden:
        x.hide_render = False


def sheet(no, title, bounds, cuts, under, extra, path, h_label):
    (x0, y0), (x1, y1) = bounds
    pad, W, H = 24, (x1 - x0) * MM + 48, (y1 - y0) * MM + 74
    X, Y = (lambda v: pad + (v - x0) * MM), (lambda v: pad + (y1 - v) * MM)
    img = base64.b64encode(Path(under).read_bytes()).decode()
    L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" font-family="Helvetica,Arial,sans-serif"><rect width="100%" height="100%" fill="#fbfaf7"/>',
         f'<image x="{pad}" y="{pad}" width="{(x1 - x0) * MM}" height="{(y1 - y0) * MM}" href="data:image/jpeg;base64,{img}" preserveAspectRatio="none"/>']
    for cls, fill in (("other", "#5b4a3a"), ("arch", "#1d1b19")):
        d = "".join("M" + "L".join(f"{X(a):.2f} {Y(b):.2f}" for a, b in p) + "Z" for p in cuts.get(cls, []) if len(p) > 3)
        L.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{fill}" stroke-width=".12"/>')
    L += extra(X, Y)
    by = H - 34
    L.append(f'<path d="M{pad} {by}h{W - 48}" stroke="#1d1b19" stroke-width=".35"/><text x="{pad}" y="{by + 9}" font-size="6.4" font-weight="700" fill="#1d1b19">{escape(title)}</text>'
             f'<text x="{pad}" y="{by + 15}" font-size="3.4" fill="#444">Lemuria Signature Estate · Black Mountain Ranch · L66 reconstruction and design development · 1:100 · {h_label}</text>'
             f'<text x="{pad}" y="{by + 20.5}" font-size="3" fill="#8a3a22">{NOTE}</text><text x="{W - pad}" y="{by + 11}" font-size="9" text-anchor="end" font-weight="700" fill="#1d1b19">{no}</text>')
    for i in range(10):
        L.append(f'<rect x="{W - pad - 100 + i * 10}" y="{by + 15}" width="10" height="1.6" fill="{"#1d1b19" if i % 2 == 0 else "#fff"}" stroke="#1d1b19" stroke-width=".15"/>')
    L.append(f'<text x="{W - pad}" y="{by + 21}" font-size="3" text-anchor="end">10 m</text></svg>')
    Path(path).write_text("\n".join(L))
    print("drawn", Path(path).name, sum(len(v) for v in cuts.values()), "cut loops", flush=True)


def cut(objs, origin, normal, to2):
    out = defaultdict(list)
    for o in objs:
        s = docs.slice_segments([o], origin, normal)
        if s:
            arch = any(c.name in ("Walls", "Roofs", "Ceilings", "Enclosed floors") for c in o.users_collection) and "SEAMS" not in o.name
            out["arch" if arch else "other"] += loops([(to2(p), to2(q)) for _, p, q in s])
    return out


def dim(X, Y, a, b, at, vert=False):
    if vert:
        return (f'<path d="M{X(at)} {Y(a)}V{Y(b)}M{X(at) - 1} {Y(a)}h2M{X(at) - 1} {Y(b)}h2" stroke="#1d1b19" stroke-width=".2" fill="none"/>'
                f'<text transform="translate({X(at) - 1.6} {(Y(a) + Y(b)) / 2}) rotate(-90)" font-size="3" text-anchor="middle">{abs(b - a):.2f}</text>')
    return (f'<path d="M{X(a)} {Y(at)}H{X(b)}M{X(a)} {Y(at) - 1}v2M{X(b)} {Y(at) - 1}v2" stroke="#1d1b19" stroke-width=".2" fill="none"/>'
            f'<text x="{(X(a) + X(b)) / 2}" y="{Y(at) - 1.4}" font-size="3" text-anchor="middle">{abs(b - a):.2f}</text>')


def main(master, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=master)
    s = bpy.context.scene
    R.setup(s, 100, 100, 12)
    for o in s.objects:
        if o.type == "LIGHT" and o.data.type != "SUN":
            o.data["l66_w"] = o.data.energy
    s.cycles.use_light_tree = False
    R.set_light(s, "noon")
    s.view_settings.exposure = .3
    names = ("Walls", "Roofs", "Ceilings", "Enclosed floors", "Openings", "Joinery")
    objs = [o for n in names for o in bpy.data.collections[n].objects if o.type == "MESH"]
    names_of = {r["id"]: r for r in D["rooms"]}
    # plan, cut 1.2 m above the finished floor
    b = ((-32, -34), (28, 27))
    zc = 1.2
    underlay(((b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2, 100 + zc), (0, 0, 0), b[1][0] - b[0][0], b[1][1] - b[0][1], 100, out / "A-101-underlay.jpg",
             ("ROOF", "CEILING", "FASCIA", "SEAMS", "SKYLIGHT", "CLERESTORY", "GLULAM", "PLANT sedum", "RINGS", "TREE", "CONTEXT"))

    def rooms(X, Y):
        L = []
        for r in D["floors"][0]["rooms"]:
            m, P = names_of[r["id"]], r["poly_m"]
            x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
            tall = (y1 - y0) > 2.2 * (x1 - x0)
            w = (y1 - y0 if tall else x1 - x0) * MM - 4
            words, lines = m["name"].replace(" (pool, sauna, treatment)", "").replace("Mechanical, water and battery room", "Mechanical").split(), [""]
            fs = 3.0
            for t in words:
                if len(lines[-1] + " " + t) * fs * .52 > w and lines[-1]:
                    lines.append(t)
                else:
                    lines[-1] = (lines[-1] + " " + t).strip()
            lines.append(f"{r['area_m2']:.1f} m²")
            n = len(lines)
            bw = max(len(q) for q in lines) * fs * .52 + 3
            g = f'<g transform="translate({X((x0 + x1) / 2):.1f} {Y((y0 + y1) / 2):.1f})' + (" rotate(-90)" if tall else "") + '">'
            g += f'<rect x="{-bw / 2:.1f}" y="{-n * 2 - .6:.1f}" width="{bw:.1f}" height="{n * 4 + 1:.1f}" rx="1" fill="#fbfaf7" fill-opacity=".86"/>'
            g += "".join(f'<text x="0" y="{-n * 2 + 3 + i * 4:.1f}" font-size="{fs}" text-anchor="middle" font-weight="{400 if i == n - 1 else 700}" fill="#1d1b19">{escape(q)}</text>' for i, q in enumerate(lines)) + "</g>"
            L.append(g)
        xs, ys = [p[0] for r in D["floors"][0]["rooms"] for p in r["poly_m"]], [p[1] for r in D["floors"][0]["rooms"] for p in r["poly_m"]]
        L += [dim(X, Y, min(xs), max(xs), 26.2), dim(X, Y, min(ys), max(ys), 26.6, True), dim(X, Y, -6, 6, -33.3)]
        for t, x, y0, y1 in (("A", 0, -33, 26), ):
            L.append(f'<path d="M{X(x)} {Y(y0)}v-6M{X(x)} {Y(y1)}v6" stroke="#8a3a22" stroke-width=".5"/><text x="{X(x) + 2}" y="{Y(y0) - 1}" font-size="4.4" fill="#8a3a22" font-weight="700">{t}</text>')
        for t, y in (("B", 9.25), ("C", 17.5)):
            L.append(f'<path d="M{X(-31.5)} {Y(y)}h6M{X(27.5)} {Y(y)}h-3" stroke="#8a3a22" stroke-width=".5"/><text x="{X(-31.5)}" y="{Y(y) - 1.4}" font-size="4.4" fill="#8a3a22" font-weight="700">{t}</text>')
        nx, ny = X(-29), Y(-31)
        L.append(f'<circle cx="{nx}" cy="{ny}" r="6" fill="#fbfaf7" stroke="#1d1b19" stroke-width=".3"/><path d="M{nx} {ny - 5.4}l2.4 8l-2.4 -1.8l-2.4 1.8z" fill="#1d1b19"/><text x="{nx}" y="{ny + 9.5}" font-size="2.6" text-anchor="middle">building +Y (no site bearing: not placed)</text>')
        return L
    sheet("A-101", "Furnished floor plan, cut 1.20 m above finished floor", b, cut(objs, (0, 0, zc), (0, 0, 1), lambda v: (v.x, v.y)), out / "A-101-underlay.jpg", rooms, out / "A-101-floor-plan.svg", "level 0")
    # sections
    R.set_light(s, "day")
    s.view_settings.exposure = 1.1
    levels = lambda X, Y: ["".join(f'<path d="M{X(xa)} {Y(z)}h6" stroke="#8a3a22" stroke-width=".3"/><text x="{X(xa)}" y="{Y(z) - 1}" font-size="2.8" fill="#8a3a22">{z:+.2f} {t}</text>'
                           for z, t in ((0, "finished floor"), (6.6, "great room roof"))) for xa in (LX,)]
    earth = lambda X, Y: [f'<rect x="{X(LX)}" y="{Y(-.30)}" width="{(LR - LX) * MM}" height="{1.7 * MM}" fill="#6b5a48" fill-opacity=".55"/>']
    for no, axis, at, title, lo, hi in (("A-301", "x", 0, "Section A: the ceremonial axis, looking to the wellness and primary wing", -30, 27), ("A-302", "y", 9.25, "Section B: great room and links, looking north", -28, 28), ("A-303", "y", 17.5, "Section C: primary suite, kitchen, dining and guest suite, looking north", -28, 28)):
        LX, LR = lo, hi
        bb = ((lo, -2), (hi, 9))
        c = (lo + hi) / 2
        hide = ("CONTEXT", "TREE")
        if axis == "x":                                                     # looking to -X, so +Y runs to the right
            loc, rot = (100 + at, c, 3.5), (math.pi / 2, 0, math.pi / 2)
            segs = cut(objs, (at, 0, 0), (1, 0, 0), lambda v: (v.y, v.z))
        else:                                                               # looking to +Y
            loc, rot = (c, at - 100, 3.5), (math.pi / 2, 0, 0)
            segs = cut(objs, (0, at, 0), (0, 1, 0), lambda v: (v.x, v.z))
        u = out / f"{no}-underlay.jpg"
        underlay(loc, rot, hi - lo, 11, 100, u, hide)
        sheet(no, title, bb, segs, u, lambda X, Y: earth(X, Y) + levels(X, Y), out / f"{no}-section.svg", f"cut at {axis} = {at:.2f} m")


if __name__ == "__main__":
    main(*sys.argv[1:])
