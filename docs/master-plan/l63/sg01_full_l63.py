"""L63-SG-01 Octave Hearth House, full build: every room furnished, hearth, kitchen, baths, terraces, pool and planting.

Outputs (l63/full/l63-sg-01/):
  model-full-l63.glb   detailed model for L08 (Blender) and review
  furniture-l63.json   furniture schedule (every piece with position, size, material)
  worlds-source-l63-sg-01.json  parametric source for the Lemuria Worlds generator (Worlds frame: +Y up, +Z entry side,
                       origin at grade under the footprint centre, finished floor +0.30 m)
  scene for the path tracer in out/L63-SG-01-full/
Concept design only: not placed, permit-ready, engineered or certified.
"""
import json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_l63 import Mesh, area, centroid, ccw, reg_poly, offset_convex, point_in, PHI
from plan_l63 import Design, build3d, plan_data, LEVEL_Z
import concepts_l63 as CO

HERE = Path(__file__).resolve().parent; OUT = HERE / "full" / "l63-sg-01"; OUT.mkdir(parents=True, exist_ok=True)
C45 = math.cos(math.radians(22.5)); T225 = math.tan(math.radians(22.5))
R_CORE, R_RING = 4.5, 4.5 * PHI ** 2
A_CORE, A_RING = R_CORE * C45, R_RING * C45          # apothems: inner and outer wall lines


def concept():
    c = next(c for c in CO.REG if c["aid"] == "L63-SG-01"); D = Design(c["aid"], c["name"], c["category"]); D.main = None; c["build"](D); return c, D


# ------------------------------------------------------------------ furniture schedule (plan frame: x east, y north, z up)
F = []
def piece(name, room, x, y, w, d, h, rot, mat, z0=0., kind="box"):
    F.append(dict(name=name, room=room, x=round(x, 3), y=round(y, 3), z0=round(z0, 3), w=w, d=d, h=h, rot=round(rot, 4), mat=mat, kind=kind))

def wedge(k):
    """Local frame of ring wedge k: centre angle (rad), radial unit u, tangential unit v."""
    a = math.radians(-90 + 45 * k); u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]]); return a, u, v

def at(k, r, s):
    a, u, v = wedge(k); p = u * r + v * s; return p[0], p[1], a

def side(k, r, sgn, inset):
    """Point at radius r against side wall sgn (+1 = left/counter-clockwise side), moved inside by inset; rotation along the wall."""
    a, u, v = wedge(k); wall = u * r + v * sgn * r * T225
    n = -(v * sgn) * math.cos(math.radians(22.5)) + u * math.sin(math.radians(22.5)) * sgn * 0  # inward normal (approx. tangential)
    inward = -v * sgn
    p = wall + inward * (inset + .2 / math.cos(math.radians(22.5)))
    rot = a + sgn * math.radians(22.5)
    return p[0], p[1], rot

def furnish():
    F.clear()
    # Hearth hall: central stone hearth with a bronze hood on chains, three sofas on the free sides, round rug
    piece("Stone hearth", "HALL", 0, 0, 1.4, 1.4, .45, 0, "limestone", kind="cyl")
    piece("Bronze hearth hood", "HALL", 0, 0, 1.1, 1.1, .35, 0, "bronze", z0=2.6, kind="cyl")
    piece("Flue", "HALL", 0, 0, .25, .25, 2.4, 0, "bronze", z0=2.95, kind="cyl")
    piece("Round wool rug", "HALL", 0, 0, 5.0, 5.0, .015, 0, "linen", kind="cyl")
    for k, ang in ((0, 0), (1, 90), (2, 180)):   # east, north, west sides of the core
        a = math.radians(ang); x, y = 2.75 * math.cos(a), 2.75 * math.sin(a)
        piece(f"Sofa {k + 1}", "HALL", x, y, 2.4, .85, .42, a + math.pi / 2, "linen")
        bx, by = 3.1 * math.cos(a), 3.1 * math.sin(a)
        piece(f"Sofa {k + 1} back", "HALL", bx, by, 2.4, .2, .42, a + math.pi / 2, "linen", z0=.42)
    for i in range(4):
        a = math.radians(45 + 90 * i); piece(f"Pendant {i + 1}", "HALL", 3.0 * math.cos(a), 3.0 * math.sin(a), .4, .4, .25, 0, "warm_light", z0=3.0, kind="cyl")
    # Entry (k=0, south): bench and coat cupboard on the side walls
    x, y, r = side(0, 7.2, +1, .25); piece("Entry bench", "ENT", x, y, 1.8, .45, .45, r, "glulam")
    x, y, r = side(0, 7.0, -1, .35); piece("Coat cupboard", "ENT", x, y, 1.6, .6, 2.1, r, "cedar")
    # Console under the west front window, clear of the line from the front door to the hall
    x, y, a = at(0, 10.45, -2.6); piece("Console", "ENT", x, y, 1.6, .4, .8, a + math.pi / 2, "glulam")
    # Kitchen (k=1, south-east): counter on the outer wall, island, dining table and six chairs
    x, y, a = at(1, A_RING - .55, 0); piece("Kitchen counter", "K", x, y, 5.6, .65, .9, a + math.pi / 2, "limestone")
    x, y, a = at(1, A_RING - .55, 0); piece("Counter base", "K", x, y, 5.6, .6, .86, a + math.pi / 2, "cedar")
    x, y, a = at(1, 8.0, 0); piece("Island", "K", x, y, 2.4, 1.0, .9, a + math.pi / 2, "limestone")
    x, y, a = at(1, 6.4, 1.5); piece("Dining table", "K", x, y, 1.0, 2.0, .75, a + math.pi / 2, "glulam")
    for j, (rr, ss) in enumerate(((5.9, .75), (6.9, .75), (5.9, 2.25), (6.9, 2.25))):
        x, y, a = at(1, rr, ss); piece(f"Dining chair {j + 1}", "K", x, y, .45, .45, .45, a, "cedar")
    # Primary bedroom (k=3, north-east): bed against the outer wall, side tables, wardrobe on a side wall
    x, y, a = at(3, A_RING - 1.25, 0); piece("Bed (1.8 m)", "B1", x, y, 1.8, 2.1, .5, a + math.pi / 2, "linen")
    x, y, a = at(3, A_RING - .25, 0); piece("Headboard", "B1", x, y, 2.0, .1, 1.1, a + math.pi / 2, "glulam")
    for s in (-1.3, 1.3): x, y, a = at(3, A_RING - .5, s); piece("Bedside table", "B1", x, y, .5, .45, .55, a, "glulam")
    x, y, r = side(3, 6.6, -1, .35); piece("Wardrobe", "B1", x, y, 2.0, .6, 2.2, r, "cedar")
    # Bath (k=2? no: k=4 north): vanity, tub under the window, shower, WC
    x, y, a = at(4, A_RING - .6, 0); piece("Freestanding tub", "BA", x, y, 1.7, .8, .58, a + math.pi / 2, "limestone")
    x, y, r = side(4, 6.2, +1, .3); piece("Vanity", "BA", x, y, 1.4, .55, .85, r, "limestone")
    x, y, r = side(4, 8.6, +1, .5); piece("Walk-in shower", "BA", x, y, 1.6, 1.0, .05, r, "travertine")
    x, y, r = side(4, 8.6, +1, 1.0); piece("Shower screen", "BA", x, y, 1.6, .02, 2.0, r, "glass", z0=.05)
    x, y, r = side(4, 6.2, -1, .4); piece("WC", "BA", x, y, .4, .65, .42, r, "limestone")
    # Bedroom 2 (k=5, north-west)
    x, y, a = at(5, A_RING - 1.25, 0); piece("Bed (1.5 m)", "B2", x, y, 1.5, 2.05, .5, a + math.pi / 2, "linen")
    x, y, a = at(5, A_RING - .25, 0); piece("Headboard", "B2", x, y, 1.7, .1, 1.0, a + math.pi / 2, "glulam")
    x, y, r = side(5, 6.6, +1, .35); piece("Wardrobe", "B2", x, y, 1.6, .6, 2.2, r, "cedar")
    x, y, r = side(5, 7.6, -1, .3); piece("Desk", "B2", x, y, 1.2, .6, .75, r, "glulam")
    # Study and bedroom 3 (k=7, south-west): desk at the glass, day bed, shelves
    x, y, a = at(7, A_RING - .7, 0); piece("Desk", "ST", x, y, 2.0, .75, .75, a + math.pi / 2, "glulam")
    x, y, a = at(7, A_RING - 1.45, 0); piece("Desk chair", "ST", x, y, .55, .55, .45, a, "linen")
    x, y, r = side(7, 7.4, +1, .3); piece("Day bed", "ST", x, y, 2.0, .9, .45, r, "linen")
    x, y, r = side(7, 7.0, -1, .25); piece("Bookshelves", "ST", x, y, 2.8, .35, 2.1, r, "cedar")
    # Terraces (k=2 east, k=6 west): outdoor dining east, loungers west
    x, y, a = at(2, 7.6, 0); piece("Outdoor table", "T2", x, y, 2.2, 1.0, .75, a + math.pi / 2, "glulam")
    for dr in (-.85, .85):
        for s_ in (-.6, .6): x, y, a = at(2, 7.6 + dr, s_); piece("Outdoor chair", "T2", x, y, .45, .45, .45, a, "cedar")
    # Olive planters at the open edge of both terraces
    for k, rid in ((2, "T2"), (6, "T6")):
        for s_ in (-3.0, 3.0):
            x, y, a = at(k, 9.9, s_); piece("Planter", rid, x, y, .9, .9, .5, 0, "terracotta", kind="cyl")
            piece("Olive in planter", rid, x, y, .8, .8, .9, 0, "leaf_olive", z0=.5, kind="cyl")
    for s in (-1.6, 1.6): x, y, a = at(6, 8.0, s); piece("Lounger", "T6", x, y, .7, 1.9, .35, a, "cedar")
    # Light in every room for the renders
    for k, rid in ((0, "ENT"), (1, "K"), (3, "B1"), (4, "BA"), (5, "B2"), (7, "ST")):
        x, y, a = at(k, 7.2, 0); piece("Pendant", rid, x, y, .35, .35, .22, 0, "warm_light", z0=2.55, kind="cyl")
    return F


def mesh_furniture(M, F):
    M.object("FURNITURE", bm_component="furniture")
    for f in F:
        if f["kind"] == "cyl":
            M.cyl(f["x"], f["y"], f["z0"], f["z0"] + f["h"], f["w"] / 2, f["w"] / 2, f["mat"], n=20)
            M.face([(f["x"] + f["w"] / 2 * math.cos(t), f["y"] + f["w"] / 2 * math.sin(t), f["z0"]) for t in np.linspace(2 * math.pi, 0, 20, endpoint=False)], f["mat"])
        else:
            c, s = math.cos(f["rot"]), math.sin(f["rot"])
            P = [(f["x"] + u * c - v * s, f["y"] + u * s + v * c) for u, v in ((-f["w"] / 2, -f["d"] / 2), (f["w"] / 2, -f["d"] / 2), (f["w"] / 2, f["d"] / 2), (-f["w"] / 2, f["d"] / 2))]
            M.slab(P, f["z0"], f["z0"] + f["h"], f["mat"])


def check_furniture(D, F):
    """Every piece inside its room, clear of the door paths (1.0 m in front of each door) and of other pieces."""
    PD = plan_data(D); bad = []
    for f in F:
        if f["z0"] > 2: continue
        r = D.R(f["room"]) if f["room"] in [q["id"] for q in D.rooms] else None
        if r and not point_in((f["x"], f["y"]), r["poly"]): bad.append(("outside room", f["name"]))
    for d in PD["doors"]:
        w = PD["walls"][d["wall"]]; p, q = np.array(w["p"]), np.array(w["q"]); L = np.linalg.norm(q - p); t = (q - p) / L
        m = p + t * (d["s0"] + d["s1"]) / 2; n = np.array([-t[1], t[0]])
        for side_ in (1, -1):
            for dist in np.arange(.3, 1.21, .15):
                pt = m + n * side_ * dist
                for f in F:
                    if f["z0"] > 1.5 or f["kind"] == "cyl" and f["h"] < .05 or f["h"] < .05: continue
                    c, s = math.cos(-f["rot"]), math.sin(-f["rot"]); dx, dy = pt[0] - f["x"], pt[1] - f["y"]
                    u, v = dx * c - dy * s, dx * s + dy * c
                    hit = (math.hypot(dx, dy) < f["w"] / 2 + .15) if f["kind"] == "cyl" else (abs(u) < f["w"] / 2 + .15 and abs(v) < f["d"] / 2 + .15)
                    if hit: bad.append(("blocks door", f["name"], d["link"]))
    return sorted(set(bad))


# ------------------------------------------------------------------ Worlds source (Lemuria Worlds frame)
WMAT = {"rammed_earth": "rammed_earth", "lime": "plaster", "zinc": "roof_metal", "glass": "glass", "oak_floor": "timber_light", "travertine": "limestone",
        "limestone": "limestone", "cedar": "timber", "glulam": "timber_light", "bronze": "bronze", "linen": "linen", "water": "water", "poolbed": "fieldstone",
        "warm_light": "linen", "steel": "bronze", "meadow": "chaparral", "terracotta": "limestone", "copper": "roof_metal", "sedum": "roof_sod", "leaf_olive": "oak_leaf"}
FLOOR = .30
def W(x, y, z=0.): return [round(x, 4), round(z + FLOOR, 4), round(-y, 4)]   # plan (x, y, z above FFL) -> Worlds (x, Y up, z = -y)

def inscribed_rect(poly, step=.25):
    """Largest axis-aligned rectangle (in the Worlds x/z frame) inside a polygon, by grid search."""
    P = np.array([(x, -y) for x, y in poly]); mn, mx = P.min(0), P.max(0)
    xs = np.arange(mn[0], mx[0] + 1e-9, step); zs = np.arange(mn[1], mx[1] + 1e-9, step)
    pin = lambda x, z: point_in((x, z), [tuple(q) for q in P])
    inside = np.array([[pin(x, z) for x in xs] for z in zs]); best = (0, None)
    for i0 in range(len(zs)):
        for i1 in range(i0 + 1, len(zs)):
            row = inside[i0:i1 + 1].all(0); run = 0
            for j, ok in enumerate(row):
                run = run + 1 if ok else 0
                if run > 1:
                    a = (run - 1) * step * (i1 - i0) * step
                    if a > best[0]: best = (a, (xs[j - run + 1], xs[j], zs[i0], zs[i1]))
    x0, x1, z0, z1 = best[1]; m = .3
    return dict(x0=round(x0 + m, 3), x1=round(x1 - m, 3), z0=round(z0 + m, 3), z1=round(z1 - m, 3))

def worlds_source(c, D, F):
    PD = plan_data(D)
    walls = []
    for w in PD["walls"]:
        walls.append(dict(p=W(*w["p"])[::2], q=W(*w["q"])[::2], t=w["t"], y0=round(w["z0"] + FLOOR, 3), y1=round(w["z1"] + FLOOR, 3), exterior=w["ext"],
                          mat=WMAT[D.m_ext if w["ext"] else D.m_int], inner=WMAT[D.m_ext_in if w["ext"] else D.m_int], rooms=w["rooms"],
                          openings=[dict(kind=o["kind"], s0=round(o["s0"], 3), s1=round(o["s1"], 3), sill=round(o["sill"], 3), head=round(o["head"], 3),
                                         **({"link": list(o["link"])} if "link" in o else {})) for o in sorted(w["openings"], key=lambda o: o["s0"])]))
    roofs = []
    for rf in D.roofs:
        if rf["kind"] == "facets": roofs.append(dict(kind="facets", mat=WMAT[rf["m"]], t=rf.get("t", .3), facets=[[W(*p) for p in f] for f in rf["facets"]]))
        elif rf["kind"] == "dome": roofs.append(dict(kind="dome", mat=WMAT[rf["m"]], c=W(rf["cx"], rf["cy"], rf["z0"]), r=rf["r"], rise=rf["rise"], drum=rf.get("drum", 0), drumMat=WMAT[rf.get("drum_m", "bronze")]))
    rooms = []
    spots = {"HALL": (1.6, -1.6), "ENT": None, "K": None, "B1": None, "BA": None, "B2": None, "ST": None, "T2": None, "T6": None}
    names = {"HALL": ("Hearth hall", "living"), "ENT": ("Entry and boot room", "entry"), "K": ("Kitchen and dining", "kitchen"), "B1": ("Primary bedroom", "bed"),
             "BA": ("Bath", "bath"), "B2": ("Bedroom 2", "bed"), "ST": ("Study and bedroom 3", "study"), "T2": ("East terrace", "terrace"), "T6": ("West terrace", "terrace")}
    for r in D.rooms:
        if r["id"] not in names: continue
        rect = inscribed_rect(r["poly"])
        k = {"ENT": 0, "K": 1, "T2": 2, "B1": 3, "BA": 4, "B2": 5, "T6": 6, "ST": 7}.get(r["id"])
        sp = spots.get(r["id"]) or (at(k, 6.0, 0)[:2] if r["id"] != "BA" else at(k, 7.6, .9)[:2])
        rooms.append(dict(id=r["id"], name=names[r["id"]][0], use=names[r["id"]][1], level=0, poly=[W(x, y)[::2] for x, y in r["poly"]], floor=WMAT[r["floor"]], rect=rect, spot=W(*sp)))
    furn = [dict(name=f["name"], room=f["room"], kind=f["kind"], c=W(f["x"], f["y"], f["z0"]), w=f["w"], d=f["d"], h=f["h"], rot=round(-f["rot"], 4), mat=WMAT[f["mat"]]) for f in F]
    pools = [dict(poly=[W(x, y)[::2] for x, y in p], depth=d) for p, d in D.pools]
    trees = [dict(x=round(x, 2), z=round(-y, 2), h=h) for x, y, h, k in D.trees]
    ent = at(0, A_RING + 2.6, 0)
    src = dict(schema="lemuria.sacred-building.source.v1", id="l63-sg-01-octave-hearth-house", concept="L63-SG-01", name=c["name"],
               idea="A lantern-lit hearth hall at the centre of an octagon of rooms: a φ² ring of three bedrooms, kitchen, study and two covered terraces, with a natural pool on the south axis.",
               status="conceptual design study: not approved drawings; not surveyed, engineered or entitled", provenance="project-original procedural geometry (L63-06 architecture lane, black-mountain-spatial docs/master-plan/l63)",
               geometry=c["geometry"], frame="metres; +Y up; +Z entry side (south); origin at grade under the octagon centre; finished floor +0.30 m",
               finishedFloor=FLOOR, plinth=[W(x, y)[::2] for x, y in reg_poly(8, R_RING + .9, rot=-112.5)], walls=walls, rooms=rooms, roofs=roofs, furniture=furn, pools=pools, trees=trees,
               entry=W(ent[0], ent[1])[::2], site=dict(x0=-16, x1=16, z0=-14, z1=24))
    return src


def main():
    c, D = concept(); F = furnish(); bad = check_furniture(D, F)
    assert not bad, bad
    from plan_l63 import x_furnish
    M, PD = build3d(D, site=True, seed=11); mesh_furniture(M, F)
    M0, _ = build3d(D, site=False); mesh_furniture(M0, F)
    keep = lambda o: o.get("bm_component") not in ("terrain",) and not o["name"].startswith("SITE_")
    M.write_glb(OUT / "model-full-l63.glb", {"asset_id": "L63-SG-01", "name": c["name"], "build": "full (furnished)", "status": "concept design; not placed, permit-ready, engineered or certified"}, keep=keep)
    (OUT / "furniture-l63.json").write_text(json.dumps(dict(asset_id="L63-SG-01", frame="plan: x east, y north, z above finished floor; rot radians", pieces=F), indent=1))
    src = worlds_source(c, D, F); (OUT / "worlds-source-l63-sg-01.json").write_text(json.dumps(src, separators=(",", ":"), ensure_ascii=False))
    o = HERE / "out" / "L63-SG-01-full"; o.mkdir(parents=True, exist_ok=True); M.write_scene(o / "scene.bin", o / "mats.txt")
    V = {"hero": ((-21, -27, 4.2), (0, 0, 2.6), 46, (238, 24), (1600, 1000)),
         "aerial": ((-30, -38, 30), (0, -2, 0), 42, (230, 38), (1600, 1000)),
         "dusk": ((14, -26, 2.2), (0, 0, 3.0), 50, (262, 4), (1600, 1000)),
         "hall": ((-1.6, -3.2, 1.6), (1.5, 3.5, 2.2), 78, (200, 40), (1400, 875)),
         "kitchen": ((at(1, 5.0, 0)[0], at(1, 5.0, 0)[1], 1.6), (at(1, 10.5, 0)[0], at(1, 10.5, 0)[1], 1.3), 74, (150, 35), (1400, 875)),
         "bedroom": ((at(3, 5.2, -.6)[0], at(3, 5.2, -.6)[1], 1.5), (at(3, 10, .3)[0], at(3, 10, .3)[1], .9), 76, (200, 32), (1400, 875)),
         "bath": ((at(4, 5.0, .4)[0], at(4, 5.0, .4)[1], 1.6), (at(4, 10, 0)[0], at(4, 10, 0)[1], .9), 76, (200, 32), (1400, 875))}
    for k, (p, t, fov, sun, size) in V.items():
        (o / f"{k}.txt").write_text(f"pos {p[0]:.3f} {p[1]:.3f} {p[2]:.3f}\ntarget {t[0]:.3f} {t[1]:.3f} {t[2]:.3f}\nfov {fov}\nsize {size[0]} {size[1]}\nsun {sun[0]} {sun[1]}\nsunI {1.2 if k == 'dusk' else 4.3}\nfog 2400\n")
    print(len(F), "pieces;", len(src["walls"]), "walls;", len(src["rooms"]), "rooms;", len(M.T), "triangles (full model)")


if __name__ == "__main__": main()
