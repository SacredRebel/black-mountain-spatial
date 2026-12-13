"""V42-A: concept MASSING studies for the nine Founders Estate families.

Reads estate_designs_v41.json and builds one simple massing model per family from its typology,
so the founder can compare the nine identities side by side before any detailed design.
Massing only: volumes, roof forms, courts and water. No interiors, openings or landscape detail.
This is review material for the gated estate work, NOT the estate implementation (that goes
through the existing generator architecture after Oak visual acceptance and owner coordination).

    python3 models/estate-grammar/estate_massing_v42.py OUTDIR
writes OUTDIR/<slug>.obj (Z up, metres), OUTDIR/massing_v42.json (areas vs schedule) and
OUTDIR/estate_massing_sheet.png. Fails if a massing's enclosed footprint misses its schedule's
gross area by more than 15 % on any level.
"""
import json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "estate_designs_v41.json").read_text())
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "massing"); OUT.mkdir(parents=True, exist_ok=True)
F = 1.177  # Oak enclosed / named-room ratio used by the design packages

class Model:
    def __init__(s): s.parts = []           # (kind, triangles[n,3,3])
    def add(s, kind, tris): s.parts.append((kind, np.asarray(tris, float).reshape(-1, 3, 3)))

def rect(cx, cy, w, d, rot=0.):
    c, s_ = math.cos(rot), math.sin(rot)
    return np.array([[cx + x * c - y * s_, cy + x * s_ + y * c] for x, y in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))])

def prism(m, poly, z0, z1, kind="wall", top=True):
    poly = np.asarray(poly, float); n = len(poly); T = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        A0, B0, A1, B1 = [*a, z0], [*b, z0], [*a, z1], [*b, z1]
        T += [[A0, B0, B1], [A0, B1, A1]]
    m.add(kind, T)
    if top: m.add("roof" if kind == "wall" else kind, [[[*poly[0], z1], [*poly[i], z1], [*poly[i + 1], z1]] for i in range(1, n - 1)])
    return polyarea(poly)

def roofed(m, cx, cy, w, d, rot, z0, eave, ridge, kind_roof):
    """Box with a pitched roof profile along local x: gable / shed / butterfly / sawtooth(n)."""
    c, s_ = math.cos(rot), math.sin(rot)
    P = lambda x, y, z: [cx + x * c - y * s_, cy + x * s_ + y * c, z]
    prism(m, rect(cx, cy, w, d, rot), z0, eave, "wall", top=False)
    y0, y1 = -d / 2, d / 2
    if kind_roof == "gable":
        prof = [(-w / 2, eave), (0, ridge), (w / 2, eave)]
    elif kind_roof == "shed":
        prof = [(-w / 2, eave), (w / 2, ridge)]
    elif kind_roof == "butterfly":
        prof = [(-w / 2, ridge), (0, eave - .4), (w / 2, ridge)]
    elif kind_roof.startswith("sawtooth"):
        n = int(kind_roof[8:]); prof = []
        for k in range(n):
            x0 = -w / 2 + k * w / n; prof += [(x0, eave), (x0 + w / n * .8, ridge), (x0 + w / n, eave)]
    else:
        prof = [(-w / 2, eave), (w / 2, eave)]
    T = []
    for (xa, za), (xb, zb) in zip(prof[:-1], prof[1:]):
        T += [[P(xa, y0, za), P(xb, y0, zb), P(xb, y1, zb)], [P(xa, y0, za), P(xb, y1, zb), P(xa, y1, za)]]
        T += [[P(xa, y0, eave), P(xb, y0, eave), P(xb, y0, zb)], [P(xa, y0, eave), P(xb, y0, zb), P(xa, y0, za)]]
        T += [[P(xa, y1, eave), P(xb, y1, zb), P(xb, y1, eave)], [P(xa, y1, eave), P(xa, y1, za), P(xb, y1, zb)]]
    m.add("roof", T)
    return w * d

def polyarea(p): p = np.asarray(p); return .5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))

def arc_band(cx, cy, r0, r1, a0, a1, n=24):
    a = np.linspace(a0, a1, n)
    outer = np.c_[cx + r1 * np.cos(a), cy + r1 * np.sin(a)]; inner = np.c_[cx + r0 * np.cos(a[::-1]), cy + r0 * np.sin(a[::-1])]
    return np.r_[outer, inner]

def band_prism(m, cx, cy, r0, r1, a0, a1, z0, z1, kind="wall", n=24):
    a = np.linspace(a0, a1, n); T = []
    def P(r, t, z): return [cx + r * math.cos(t), cy + r * math.sin(t), z]
    for t0, t1 in zip(a[:-1], a[1:]):
        for r in (r0, r1):
            T += [[P(r, t0, z0), P(r, t1, z0), P(r, t1, z1)], [P(r, t0, z0), P(r, t1, z1), P(r, t0, z1)]]
        T += [[P(r0, t0, z1), P(r1, t0, z1), P(r1, t1, z1)], [P(r0, t0, z1), P(r1, t1, z1), P(r0, t1, z1)]]
    for t in (a0, a1):
        T += [[P(r0, t, z0), P(r1, t, z0), P(r1, t, z1)], [P(r0, t, z0), P(r1, t, z1), P(r0, t, z1)]]
    m.add(kind, T); return .5 * (a1 - a0) * (r1 ** 2 - r0 ** 2)

def flat(m, poly, z, kind):
    poly = np.asarray(poly, float); m.add(kind, [[[*poly[0], z], [*poly[i], z], [*poly[i + 1], z]] for i in range(1, len(poly) - 1)])

# ------------------------------------------------------------------ nine typologies
def aqua(g):
    m = Model(); a = {"ground": 0}
    bridges = 2 * 6.5 * 3.2; rest = g["ground"] * F - bridges
    zones = {"liv": g["public"], "sle": g["private"], "wel": g["wellness"] + g["service"]}; tot = sum(zones.values())
    liv, sle, wel = (rest * zones[k] / tot for k in ("liv", "sle", "wel"))
    for cx, area in ((-15, liv), (15, sle)):
        d = 11; w = area / d; a["ground"] += roofed(m, cx, 0, w, d, math.pi / 2, 0, 3.2, 4.6, "butterfly")
    d = 9; w = wel / d; a["ground"] += roofed(m, 0, 13, w, d, 0, 0, 3.2, 4.6, "butterfly")
    a["ground"] += prism(m, rect(-7, 0, 6.5, 3.2), 0, 3.0, "glass"); a["ground"] += prism(m, rect(7, 0, 6.5, 3.2), 0, 3.0, "glass")
    flat(m, rect(0, -2, 4, 26, math.pi / 2), .02, "water"); flat(m, rect(0, 0, .8, 40), .03, "water")
    prism(m, rect(0, 0, 58, 38), -1.2, -.02, "plinth", top=False); return m, a   # plinth sides only, so the sheet's painter sort cannot hide the pavilions

def golden(g):
    m = Model(); a = {"ground": 0}
    w = 58; d = g["ground"] * F / w
    a["ground"] += roofed(m, 0, 0, w, d, 0, 0, 3.0, 5.2, "sawtooth6")
    for x in np.linspace(-w / 2 + 1, w / 2 - 1, 14): prism(m, rect(x, -d / 2 - 3, .3, .3), 0, 3.2, "column")
    prism(m, rect(0, -d / 2 - 3, w, 6), 3.2, 3.35, "screen"); flat(m, rect(0, -d / 2 - 11, 24, 8), .01, "court")
    return m, a

def earth(g):
    m = Model(); a = {"ground": 0}
    area = g["ground"] * F; r0, r1 = 22, 31; span = 2 * area / (r1 ** 2 - r0 ** 2)
    a0, a1 = math.pi / 2 - span / 2, math.pi / 2 + span / 2
    a["ground"] += band_prism(m, 0, -26, r0, r1, a0, a1, 0, 3.4, "earth")
    band_prism(m, 0, -26, r1, r1 + 6, a0 - .05, a1 + .05, 0, 3.6, "green")
    band_prism(m, 0, -26, r0, r1 + 6, a0, a1, 3.4, 3.7, "green")
    flat(m, arc_band(0, -26, r0 - 9, r0, a0, a1), -.6, "court"); return m, a

def mountain(g):
    m = Model(); a = {"ground": 0, "upper": 0}
    dg = g["ground"] * F / 32; a["ground"] += prism(m, rect(-4, 0, 32, dg), 0, 3.4, "earth")
    du = 9.6; wu = g["upper"] * F / du
    a["upper"] += roofed(m, -4 - 16 + wu / 2, 0, wu, du, 0, 3.4, 6.2, 7.6, "shed")
    flat(m, rect(-4, 0, 32, dg), 3.41, "green"); return m, a

def sacred(g):
    m = Model(); a = {"ground": 0}; bay = math.sqrt(g["ground"] * F / 9); b = bay + .6
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            h = 7.4 if (i, j) == (0, 0) else (5.0 if i == 0 or j == 0 else 3.2)
            a["ground"] += prism(m, rect(i * b, j * b, bay, bay), 0, h, "wall")
    prism(m, rect(0, 0, bay * .66, bay * .66), 7.4, 8.6, "wall")
    for x, y in ((0, 22), (0, -22), (22, 0), (-22, 0)): flat(m, rect(x, y, 10, 10), .02, "water" if y == 22 else "court")
    return m, a

def forest(g):
    m = Model(); a = {"ground": 0, "upper": 0}
    spots = [(-18, 6, .3), (-6, -4, -.2), (6, 8, .15), (17, -3, -.35), (2, -16, .5)]
    per = g["ground"] * F / len(spots); upper_left = g["upper"] * F
    for k, (x, y, r) in enumerate(spots):
        L = per / 7.5; ridge = 6.0 if k == 0 else 7.6
        a["ground"] += roofed(m, x, y, 7.5, L, r + math.pi / 2, 0, 3.3, ridge, "gable")
        if upper_left > 1 and k in (1, 2, 3):
            take = min(upper_left, 7.5 * L * .72); a["upper"] += take; upper_left -= take
    pts = np.array([(x, y) for x, y, _ in spots])
    for p, q in zip(pts[:-1], pts[1:]):
        mid = (p + q) / 2; v = q - p; L = np.linalg.norm(v)
        prism(m, rect(*mid, L, 2.2, math.atan2(v[1], v[0])), .9, 3.4, "glass")
    for x, y in ((-12, 14), (12, -12), (-2, 3), (22, 10), (-22, -10), (10, 18)):
        prism(m, rect(x, y, .6, .6), 0, 9, "tree"); prism(m, rect(x, y, 7, 7), 9, 13, "canopy")
    return m, a

def crystal(g):
    m = Model(); a = {"ground": 0, "upper": 0}; c = 9; W = math.sqrt(g["ground"] * F + c * c); e = (W - c) / 2
    for cx, cy, w, d in ((0, (W + c) / 4, W, e), (0, -(W + c) / 4, W, e), ((W + c) / 4, 0, e, c), (-(W + c) / 4, 0, e, c)):
        a["ground"] += prism(m, rect(cx, cy, w, d), 0, 3.5, "wall")
    # upper: north wing full length, east wing trimmed to the schedule
    a["upper"] += prism(m, rect(0, (W + c) / 4, W, e), 3.5, 7.0, "wall")
    rest = g["upper"] * F - W * e; L = max(rest / e, 0)
    if L > .5: a["upper"] += prism(m, rect((W + c) / 4, (W - e) / 2 - e - L / 2, e, L), 3.5, 7.0, "wall")
    for cx, cy in ((0, (W + c) / 4), (0, -(W + c) / 4)): prism(m, rect(cx, cy, W - 4, 2.4), 7.0, 8.4, "glass")
    flat(m, rect(0, 0, c, c), .05, "water"); return m, a

def regen(g):
    m = Model(); a = {"ground": 0}; area = g["ground"] * F; d = 8.0
    side = (area - (16 + 2 * d) * d) / (2 * d)
    a["ground"] += roofed(m, 0, 7 + d / 2, 16 + 2 * d, d, 0, 0, 2.8, 5.2, "gable")
    for sx in (-1, 1): a["ground"] += roofed(m, sx * (8 + d / 2), 7 - side / 2, d, side, math.pi / 2, 0, 2.8, 5.2, "gable")
    prism(m, rect(9, -6, 6, 5), 0, 3.2, "glass")
    flat(m, rect(0, 0, 16, 14), .02, "court"); flat(m, rect(0, -18, 30, 14), .01, "green"); return m, a

def signature(g):
    m = Model(); a = {"ground": 0}; area = g["ground"] * F
    gate = 40 * F; great = 110 * F; wings = area - gate - great
    a["ground"] += prism(m, rect(0, -30, 9, gate / 9), 0, 4.2, "wall")
    a["ground"] += prism(m, rect(0, 6, 12, great / 12), 0, 6.2, "wall")
    for sx in (-1, 1):
        a["ground"] += prism(m, rect(sx * 13, 4, 8, wings / 2 / 8), 0, 3.2, "wall")
        flat(m, rect(sx * 13, 4, 6, 6), 3.21, "green")
    flat(m, rect(0, -14, 16, 22), .02, "court"); flat(m, rect(0, 24, 30, 12), .01, "green"); flat(m, rect(0, -40, 20, 10), .01, "court")
    return m, a

BUILD = {"aqua-sanctuary": aqua, "golden-solar-estate": golden, "earth-sanctuary": earth, "mountain-panorama": mountain,
         "sacred-geometry-estate": sacred, "forest-sanctuary": forest, "crystal-light-residence": crystal,
         "regenerative-garden-estate": regen, "lemuria-signature-estate": signature}
COL = {"wall": "#d9c8ad", "roof": "#8a7f72", "glass": "#a9c6c9", "water": "#5f9fa8", "plinth": "#cbbfa8", "earth": "#a7826a",
       "green": "#8ca06e", "court": "#e6dcc8", "column": "#6b5a48", "screen": "#7d6a52", "tree": "#5b4632", "canopy": "#6d8a55"}

report, models = [], {}
for p in D["estates"]:
    slug = p["id"].split("/")[1]
    sched = {"public": 0, "private": 0, "wellness": 0, "service": 0, "circulation": 0, "ground": 0, "upper": 0}
    for r in p["room_schedule"]:
        sched[r["zone"]] = sched.get(r["zone"], 0) + r["area_m2"]; sched[r["level"]] += r["area_m2"]
    m, area = BUILD[slug](sched); models[slug] = m
    target = {lvl: round(sched[lvl] * F, 1) for lvl in ("ground", "upper") if sched[lvl]}
    row = {"id": p["id"], "typology": p["design_language"]["typology"], "massing_enclosed_m2": {k: round(v, 1) for k, v in area.items() if v},
           "schedule_gross_m2": target, "deviation": {k: round(area.get(k, 0) / v - 1, 3) for k, v in target.items()}}
    report.append(row)
    with open(OUT / f"{slug}.obj", "w") as f:
        f.write(f"# {p['name']} massing study V42-A (concept, Z up, metres) from estate_designs_v41.json\n"); vi = 1
        for kind, T in m.parts:
            f.write(f"o {kind}\n"); f.write("".join("v %.3f %.3f %.3f\n" % tuple(v) for v in T.reshape(-1, 3)))
            f.write("".join("f %d %d %d\n" % (vi + 3 * k, vi + 3 * k + 1, vi + 3 * k + 2) for k in range(len(T)))); vi += 3 * len(T)
bad = [r for r in report if any(abs(d) > .15 for d in r["deviation"].values())]
(OUT / "massing_v42.json").write_text(json.dumps({"schema": "bm-estate-massing/1", "revision": "V42-A", "status": "concept massing for founder comparison; not the estate implementation", "estates": report}, indent=1) + "\n")

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig = plt.figure(figsize=(15, 15))
for k, p in enumerate(D["estates"]):
    slug = p["id"].split("/")[1]; ax = fig.add_subplot(3, 3, k + 1, projection="3d")
    light = np.array([-.4, -.6, .7]); light /= np.linalg.norm(light)
    for kind, T in models[slug].parts:
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nn = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.where(nn == 0, 1, nn)
        shade = .55 + .45 * np.abs(n @ light)
        base = np.array(matplotlib.colors.to_rgb(COL.get(kind, "#cccccc")))
        ax.add_collection3d(Poly3DCollection(T, facecolors=np.clip(base[None] * shade[:, None], 0, 1), edgecolors="none", alpha=.75 if kind in ("glass", "water") else 1))
    ax.set_xlim(-32, 32); ax.set_ylim(-32, 32); ax.set_zlim(0, 64); ax.view_init(32, -58); ax.set_axis_off()
    r = report[k]
    ax.set_title(f"{p['name']}\n{p['design_language']['typology']} · {sum(r['massing_enclosed_m2'].values()):.0f} m² massing", fontsize=10)
fig.suptitle("Founders Estate families — V42-A concept massing (same scale, 64 m frame; not designs)", fontsize=12)
fig.tight_layout(); fig.savefig(OUT / "estate_massing_sheet.png", dpi=90)
for r in report: print(r["id"], r["massing_enclosed_m2"], r["schedule_gross_m2"], r["deviation"])
if bad: print("FAIL area deviation > 15 %:", [r["id"] for r in bad]); sys.exit(1)
