"""L66-05: thirteen L63 civic, farm and lake concepts as walkable buildings for Lemuria Worlds.

Plans, walls, doors, windows and roofs are the L63 concepts' own (concepts_l63.py), turned so the front door faces +Z
and centred on their walls. NEW in L66-05: the furniture layout (furnish) and the reachability check. Nothing is
redrawn, sited or approved here. Output: worlds-source/<id>.json, schema lemuria.sacred-building.source.v1.

Left out on purpose, and listed in each file's `simplified`: upper floors as places to walk, seat rings, pergolas,
screens and ramps that L63 describes only as free-form detail.
Usage: python3 export_civic.py [--check]
"""
import json, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l63"))
from kit_l63 import area, centroid, ccw, point_in, circle  # noqa: E402
from plan_l63 import Design, plan_data, LEVEL_Z, OUTSIDE, transform_roof  # noqa: E402
import concepts_l63 as CO  # noqa: E402

FLOOR = .30
WMAT = dict(rammed_earth="rammed_earth", lime="plaster", cob="plaster", zinc="roof_metal", copper="bronze", steel="roof_metal", glass="glass", polycarb="glass", oak_floor="timber_light",
            travertine="limestone", limestone="limestone", cedar="timber", glulam="timber_light", bronze="bronze", linen="linen", water="water", terracotta="rammed_earth",
            gravel="fieldstone", meadow="chaparral", sedum="roof_sod", thatch_reed="timber_light", poolbed="fieldstone")
# concept: (id, plan turn in degrees so the front faces south, front link, what a visitor finds there)
SET = {
 "L63-CE-01": (0, ("ENT", OUTSIDE), "Lemuria's headquarters: reception, exhibition, café, council room, library and workshop around a ten-sided forum court with an oak. Offices fill the upper ring."),
 "L63-CE-02": (0, ("CL3", "COMM"), "An open-air school: five classrooms fanned around a half-round commons."),
 "L63-CE-03": (0, ("HALL", "PORCH"), "The village gathering hall: one big floor under a timber vault, with a kitchen, stores and a deep south porch."),
 "L63-CE-04": (90, ("ST", OUTSIDE), "Wood, clay, textile and digital studios on both sides of a working street, under north-light roofs."),
 "L63-CE-05": (0, ("READ", OUTSIDE), "A round community library under a copper dome, ringed by a colonnade."),
 "L63-CE-06": (90, ("ENT", OUTSIDE), "A teaching kitchen, preserving room and shared food hall around a courtyard."),
 "L63-AG-01": (0, ("LIB", OUTSIDE), "A public seed library in front of a cool, earth-covered seed vault."),
 "L63-AG-03": (90, ("PIT", OUTSIDE), "An earth-sheltered winter greenhouse with a grassed north roof."),
 "L63-AG-04": (-90, ("GH3", OUTSIDE), "Four glasshouse bays of 3, 5, 8 and 13 m: plants move along as they grow."),
 "L63-AG-05": (0, ("TOOL", "PORCH"), "The food forest's tool room, harvest room and teaching porch."),
 "L63-AG-06": (0, ("LAB", OUTSIDE), "Eight compost bays and a soil lab that is also a classroom."),
 "L63-LP-06": (180, ("HIDE", OUTSIDE), "A quiet timber hide for watching birds by the water."),
 "L63-WR-06": (0, ("WARM", OUTSIDE), "A small round sauna and warm room beside a plunge pond."),
}
# Furniture by room. ("wall", name, w, d, h, material, how many) stands against a wall; ("isle", ...) stands free;
# ("table", w, d, seats) is a table with stools; ("round", name, w, h, material, how many) is a free cylinder.
DESK, SHELF = ("table", 1.6, .75, 2), ("wall", "Shelves", 2.0, .4, 2.0, "timber", 4)
FIT = {
 "reception": [("isle", "Reception desk", 3.0, .7, 1.05, "limestone", 1), ("wall", "Bench", 1.8, .45, .45, "timber_light", 3), ("round", "Planter", .8, .6, "fieldstone", 2)],
 "exhibition": [("isle", "Display plinth", 1.2, 1.2, .95, "plaster", 4), ("wall", "Display wall", 2.0, .15, 2.1, "timber", 3), ("isle", "Bench", 1.6, .45, .45, "timber_light", 1)],
 "cafe": [("wall", "Café counter", 3.2, .7, 1.05, "limestone", 1), ("table", 1.0, 1.0, 4, 6)],
 "meeting": [("table", 2.6, 1.1, 6, 2), ("wall", "Shelves", 1.6, .35, 1.0, "timber", 2)],
 "council": [("table", 3.4, 1.6, 10, 1), ("wall", "Bench", 2.0, .45, .45, "timber_light", 3)],
 "core": [("isle", "Lift shaft (not in use)", 2.0, 2.0, 2.6, "limestone", 1), ("wall", "Bench", 1.6, .45, .45, "timber_light", 1)],
 "wc": [("wall", "WC cubicle", 1.0, 1.4, 2.0, "timber_light", 3), ("wall", "Basins", 1.6, .5, .85, "limestone", 1)],
 "workshop": [("isle", "Workbench", 2.2, .9, .9, "timber_light", 2), ("wall", "Tool wall", 2.0, .3, 2.0, "timber", 2)],
 "library": [("wall", "Bookshelves", 2.0, .4, 2.1, "timber", 10), ("table", 1.8, .9, 4, 5), ("wall", "Reading seat", 1.6, .7, .45, "linen", 4)],
 "rotunda": [("wall", "Bookshelves", 1.25, .4, 2.1, "timber", 14), ("table", 1.8, .9, 4, 6), ("wall", "Reading seat", 1.2, .6, .45, "linen", 4)],
 "class": [("table", 1.6, .7, 2, 8), ("wall", "Teaching wall", 2.4, .12, 2.0, "plaster", 1), ("wall", "Low shelves", 1.6, .4, .9, "timber", 2)],
 "commons": [("isle", "Seat log", 2.0, .45, .45, "timber_light", 6), ("round", "Planter", 1.2, .5, "fieldstone", 3)],
 "hall": [("table", 2.4, .9, 6, 14), ("wall", "Bench", 2.2, .45, .45, "timber_light", 6)],
 "porch": [("isle", "Bench", 2.0, .45, .45, "timber_light", 4), ("round", "Planter", .9, .6, "fieldstone", 2)],
 "kitchen": [("wall", "Cooking counter", 2.4, .7, .9, "limestone", 4), ("isle", "Work island", 2.2, 1.0, .9, "timber_light", 2)],
 "store": [("wall", "Shelves", 1.6, .5, 2.0, "timber", 5)],
 "wood": [("isle", "Joiner's bench", 2.2, .9, .9, "timber_light", 2), ("wall", "Timber rack", 2.2, .6, 1.8, "timber", 2)],
 "clay": [("round", "Potter's wheel", .7, .55, "roof_metal", 4), ("wall", "Drying shelves", 2.0, .5, 2.0, "timber", 2), ("round", "Kiln", 1.2, 1.3, "rammed_earth", 1)],
 "textile": [("isle", "Loom", 1.8, 1.5, 1.4, "timber_light", 2), ("wall", "Yarn shelves", 2.0, .4, 2.0, "linen", 2)],
 "digital": [("table", 1.6, .75, 2, 4), ("wall", "Equipment rack", 1.2, .6, 2.0, "roof_metal", 1)],
 "studio": [("isle", "Studio table", 2.4, 1.1, .85, "timber_light", 2), ("wall", "Shelves", 1.8, .4, 2.0, "timber", 2)],
 "street": [("wall", "Bench", 1.6, .4, .45, "timber_light", 3)],
 "office": [("table", 1.6, .75, 1, 2), ("wall", "Shelves", 1.6, .35, 2.0, "timber", 2)],
 "lobby": [("wall", "Hand-wash trough", 1.6, .45, .85, "limestone", 1)],
 "court": [("table", 1.8, .9, 6, 4), ("round", "Planter", 1.0, .5, "fieldstone", 2)],
 "seed": [("wall", "Seed drawers", 2.0, .45, 1.5, "timber", 4), ("table", 2.2, 1.0, 4, 2)],
 "vault": [("wall", "Seed shelving", 2.2, .5, 2.0, "timber", 6)],
 "cold": [("wall", "Cold shelves", 1.4, .4, 1.8, "roof_metal", 2)],
 "grow": [("isle", "Growing bed", 4.0, 1.1, .6, "timber", 8), ("wall", "Water barrel", .7, .7, .95, "roof_metal", 4)],
 "seedlings": [("wall", "Seedling bench", 2.4, .7, .8, "timber_light", 8)],
 "tools": [("wall", "Tool wall", 2.2, .3, 2.0, "timber", 3), ("isle", "Bench", 2.0, .8, .9, "timber_light", 1)],
 "wash": [("wall", "Wash trough", 2.0, .6, .9, "limestone", 2), ("isle", "Packing table", 2.4, 1.0, .9, "timber_light", 1)],
 "compost": [("wall", "Compost heap", 1.6, 1.1, .9, "chaparral", 1)],
 "lab": [("wall", "Lab bench", 2.4, .7, .9, "limestone", 4), ("table", 1.8, .8, 4, 5)],
 "hide": [("wall", "Watching bench", 2.0, .35, .45, "timber_light", 1)],
 "sauna": [("wall", "Tiered bench", 1.6, .6, .45, "timber_light", 3), ("round", "Stove", .6, .9, "roof_metal", 1)],
 "warm": [("wall", "Bench", 1.8, .5, .45, "timber_light", 3), ("round", "Stove", .7, 1.0, "roof_metal", 1)],
}
USE = {"L63-CE-01": dict(FORUM="commons", ENT="reception", EXH="exhibition", EXH2="exhibition", CAF="cafe", MEET="meeting", COU="council", LIFT="core", WC="wc", WS="workshop", LIB="library"),
 "L63-CE-02": dict(CL1="class", CL2="class", CL3="class", CL4="class", CL5="class", COMM="commons"),
 "L63-CE-03": dict(HALL="hall", KIT="kitchen", SRV="store", PORCH="porch"),
 "L63-CE-04": dict(W1="wood", W2="clay", W3="textile", W4="digital", W5="tools", S1="studio", S2="studio", S3="studio", S4="studio", S5="workshop", ST="street"),
 "L63-CE-05": dict(READ="rotunda"), "L63-CE-06": dict(COURT="court", KIT="kitchen", PRE="store", STO="store", HALL="hall", WC="wc", ENT="lobby", OFF="office"),
 "L63-AG-01": dict(LIB="seed", VAULT="vault", COLD="cold"), "L63-AG-03": dict(PIT="grow"), "L63-AG-04": dict(GH0="seedlings", GH1="seedlings", GH2="grow", GH3="grow"),
 "L63-AG-05": dict(TOOL="tools", HARV="wash", WC="wc", PORCH="porch"), "L63-AG-06": dict(LAB="lab", **{f"B{k}": "compost" for k in range(1, 9)}),
 "L63-LP-06": dict(HIDE="hide"), "L63-WR-06": dict(SAU="sauna", WARM="warm")}
WALK_USE = dict(rotunda="study", reception="visitor", exhibition="gallery", cafe="kitchen", kitchen="kitchen", library="study", office="study", court="terrace", commons="terrace", porch="terrace", street="gallery")
FEWER = {"L63-CE-01": .75}
BODY, STEP = .40, .125
D_SHIFT = {}


def design(aid):
    c = next(c for c in CO.REG if c["aid"] == aid); o = Design(aid, c["name"], c["category"]); c["build"](o)
    if aid == "L63-AG-06": next(l for l in o.links if l["a"] == "LAB")["at"] = (6.5, -4.5)   # two walls tie for longest: take the southern one
    if aid == "L63-CE-06":   # L63 lets these two "outside" doors fall on the courtyard side; the way in from the land needs the outer wall
        for l in o.links:
            if l["b"] == OUTSIDE: l["at"] = {"ENT": (-10.5, -4.5), "STO": (10.5, -7.0)}[l["a"]]
    lo, hi = o.footprint_bbox(); pts = np.array([p for w in plan_data(o)["walls"] if w["level"] == 0 for p in (w["p"], w["q"])]); mid = (pts.min(0) + pts.max(0)) / 2; turn = SET[aid][0]
    D_SHIFT[aid] = [round(float(v), 2) for v in mid - (lo + hi) / 2]   # from the L63 site centre to the middle of the walls
    a = math.radians(turn); m = (-(mid[0] * math.cos(a) - mid[1] * math.sin(a)), -(mid[0] * math.sin(a) + mid[1] * math.cos(a)))
    D = Design(aid, c["name"], c["category"]); D.merge(o, m[0], m[1], turn)
    D.t_ext, D.t_int, D.m_ext, D.m_int, D.m_ext_in = o.t_ext, o.t_int, o.m_ext, o.m_int, o.m_ext_in
    # `at` hints of links and per-link points do not go through merge(): turn them too.
    ca, sa = math.cos(a), math.sin(a)
    for l in D.links:
        if l.get("at"): x, y = l["at"]; l["at"] = (x * ca - y * sa + m[0], x * sa + y * ca + m[1])
    return c, D


def heads(PD):
    """A glazed door is 2.4 m high with a fixed light above it, so no eave hangs into the doorway."""
    for w in PD["walls"]:
        for o in list(w["openings"]):
            if "link" in o and o["head"] > 2.45:
                if o["head"] > 2.9: w["openings"].append(dict(kind="clerestory", s0=o["s0"], s1=o["s1"], sill=2.5, head=o["head"]))
                o["head"] = 2.4
    return PD


def solid(aid, c):  # one honest wall material per building, from the concept's own list
    first = next((m for m in c["materials"] if m in ("rammed_earth", "limestone", "lime", "cedar", "glulam")), "rammed_earth")
    return WMAT[first]


def facets_of(rf):
    """Every L63 roof form as planar polygons in plan coordinates (dome stays a dome)."""
    if rf["kind"] == "facets": return [[tuple(p) for p in f] for f in rf["facets"]], rf.get("t", .3)
    if rf["kind"] == "slab": return [[(x, y, rf["z"]) for x, y in ccw(rf["poly"])]], rf.get("t", .3)
    if rf["kind"] == "vault":
        L, W, rise, n = rf["L"], rf["W"], rf["rise"], 10; c, s = math.cos(math.radians(rf["ang"])), math.sin(math.radians(rf["ang"]))
        R = (W * W / 4 + rise * rise) / (2 * rise); zc = rf["z0"] + rise - R; a0 = math.asin(min(1, W / 2 / R)); out = []
        P = lambda u, a: (rf["cx"] + u * c - R * math.sin(a) * s, rf["cy"] + u * s + R * math.sin(a) * c, zc + R * math.cos(a))
        for k in range(n):
            a, b = -a0 + 2 * a0 * k / n, -a0 + 2 * a0 * (k + 1) / n; out.append([P(-L / 2, a), P(L / 2, a), P(L / 2, b), P(-L / 2, b)])
        return out, rf.get("t", .14)
    return [], 0


def clip(f, side, x0):
    """The part of a roof plane on one side of the line x = x0."""
    out = []
    for a, b in zip(f, f[1:] + f[:1]):
        da, db = (a[0] - x0) * side, (b[0] - x0) * side
        if da >= 0: out.append(a)
        if (da > 0) != (db > 0) and abs(da - db) > 1e-9: t = da / (da - db); out.append(tuple(p + (q - p) * t for p, q in zip(a, b)))
    return out


def under(planes, x, y):
    z = None
    for f, t in planes:
        if not point_in((x, y), [p[:2] for p in f]): continue
        a, b, c = (np.array(p, float) for p in f[:3]); n = np.cross(b - a, c - a)
        if abs(n[2]) < 1e-6: continue
        h = a[2] - (n[0] * (x - a[0]) + n[1] * (y - a[1])) / n[2] - t
        z = h if z is None else max(z, h)
    return z


def box_pts(x, y, w, d, rot):
    c, s = math.cos(rot), math.sin(rot); return [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]


def seg_d(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1))); return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def apart(P, Q, gap):
    ax = [(b[1] - a[1], a[0] - b[0]) for R in (P, Q) for a, b in zip(R, R[1:] + R[:1])]   # all convex: overlap unless some axis separates them
    dot = lambda R, u: [p[0] * u[0] + p[1] * u[1] for p in R]
    if not any(min(dot(P, u)) >= max(dot(Q, u)) - 1e-9 or min(dot(Q, u)) >= max(dot(P, u)) - 1e-9 for u in ax): return False
    e = lambda R: list(zip(R, R[1:] + R[:1]))
    return min(min(seg_d(p, a, b) for p in P for a, b in e(Q)), min(seg_d(q, a, b) for q in Q for a, b in e(P))) >= gap


class Plan:
    """Walls, doors and furniture on one floor, with the free floor a body can walk."""
    def __init__(s, aid, D, PD):
        s.D, s.F, s.blocks = D, [], []; s.walls = [w for w in PD["walls"] if w["level"] == 0]; s.doors = []
        for w in s.walls:
            p, q = np.array(w["p"]), np.array(w["q"]); L = np.linalg.norm(q - p); d = (q - p) / L
            for o in w["openings"]:
                if "link" in o: s.doors.append((p + d * (o["s0"] + o["s1"]) / 2, np.array([-d[1], d[0]]), o["s1"] - o["s0"], o["link"]))
        s.cols = [(x, y, r) for x, y, r, z0, z1, m in D.cols if z0 < 1.5]
        s.trees = [(x, y) for x, y, h, k in D.trees]

    def ok(s, P, room, gap, edge):
        poly = room["poly"]
        if not all(point_in(p, poly) for p in P): return False
        if min(seg_d(p, poly[i], poly[(i + 1) % len(poly)]) for p in P for i in range(len(poly))) < edge - 1e-6: return False
        for m, n, w, _ in s.doors:  # a clear way of door width, 1.5 m deep on both sides
            t = np.array([-n[1], n[0]]); h = w / 2 + .2; way = [tuple(m + t * u * h + n * v * 1.5) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if not apart(P, way, 0.02): return False
        if any(not apart(P, circle(r + .75, x, y, n=8), 0) for x, y, r in s.cols): return False
        if any(not apart(P, circle(1.3, x, y, n=8), 0) for x, y in s.trees): return False
        return all(apart(P, Q, gap) for Q in s.blocks)

    def add(s, name, room, x, y, w, d, h, rot, mat, z=0., kind="box"):
        s.F.append(dict(name=name, room=room["id"], x=x, y=y, z0=z, w=w, d=d, h=h, rot=rot, mat=mat, kind=kind))

    def fit(s, room, spec, share):
        poly = room["poly"]; walled = room["kind"] == "room"; n = len(poly)
        edges = sorted(((poly[i], poly[(i + 1) % n]) for i in range(n)), key=lambda e: -math.dist(*e))
        main = math.atan2(edges[0][1][1] - edges[0][0][1], edges[0][1][0] - edges[0][0][0]); c = centroid(poly)
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]; R = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2
        grid = sorted(((c[0] + u * math.cos(main) - v * math.sin(main), c[1] + u * math.sin(main) + v * math.cos(main)) for u in np.arange(-math.floor(R), R + .1, .5) for v in np.arange(-math.floor(R), R + .1, .5)), key=lambda p: math.dist(p, c))
        for it in spec:
            kind = it[0]; want = max(1, round(it[-1] * share))
            if kind == "wall":
                _, name, w, d, h, mat, _ = it; left = want; inset = (.24 if walled else .08) + d / 2
                for a, b in edges * 2:
                    L = math.dist(a, b); r = math.atan2(b[1] - a[1], b[0] - a[0]); k = w / 2 + .3
                    while k <= L - w / 2 - .3 and left:
                        x, y = a[0] + (b[0] - a[0]) * k / L - math.sin(r) * inset, a[1] + (b[1] - a[1]) * k / L + math.cos(r) * inset; P = box_pts(x, y, w, d, r)
                        if s.ok(P, room, .06, .15 if walled else .02): s.blocks.append(P); s.add(name, room, x, y, w, d, h, r, mat); left -= 1; k += w + (.1 if want > 3 else 1.2)
                        else: k += .25
                while not s.reached(only=room): s.F.pop(); s.blocks.pop()   # never let a cupboard close a way
            else:
                if kind == "table": _, w, d, seats, *_ = it; bw, bd = w + (1.1 if seats > 2 * max(1, round(w / .62)) else 0), d + (1.1 if seats > 1 else .55)
                elif kind == "round": _, name, w, h, mat, _ = it; bw = bd = w
                else: _, name, bw, bd, h, mat, _ = it
                left = want
                for x, y in grid:
                    if not left: break
                    P = box_pts(x, y, bw, bd, main)
                    if not s.ok(P, room, .95, .95 if walled else .5): continue
                    keep = len(s.F); s.blocks.append(P)
                    if kind == "table":
                        s.add("Table top", room, x, y, w, d, .05, main, "timber_light", .70); s.add("Table base", room, x, y, w * .7, d * .35, .70, main, "timber")
                        per = max(1, math.ceil(seats / 2))
                        for i in range(seats):
                            side = 1 if i % 2 else -1; u = 0 if per == 1 else (i // 2 - (per - 1) / 2) * min(.62, w / per); v = side * (d / 2 + .3)
                            s.add("Stool", room, x + u * math.cos(main) - v * math.sin(main), y + u * math.sin(main) + v * math.cos(main), .38, .38, .45, main, "timber")
                    elif kind == "round": s.add(name, room, x, y, bw, bw, h, 0, mat, kind="cyl"); name == "Planter" and s.add("Planting", room, x, y, bw * .85, bw * .85, .5, 0, "chaparral", h, "cyl")
                    else: s.add(name, room, x, y, bw, bd, h, main, mat)
                    if s.reached(only=room): left -= 1
                    else: del s.F[keep:]; s.blocks.pop()

    def reached(s, only=None):
        """Walks the floor from the front door on a 0.125 m grid; True (or the reached spots) when every room is entered."""
        rooms = [r for r in s.D.rooms if r["level"] == 0]; pts = [p for r in rooms for p in r["poly"]]
        x0, y0 = min(p[0] for p in pts) - 4, min(p[1] for p in pts) - 4; nx, ny = int((max(p[0] for p in pts) + 4 - x0) / STEP), int((max(p[1] for p in pts) + 4 - y0) / STEP)
        X, Y = np.meshgrid(x0 + np.arange(nx) * STEP, y0 + np.arange(ny) * STEP, indexing="ij"); free = np.ones((nx, ny), bool)
        def seg(a, b, half):   # a wall piece with square ends, as the generator's colliders have
            L = math.dist(a, b); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; u, v = (X - cx) * ux + (Y - cy) * uy, -(X - cx) * uy + (Y - cy) * ux
            free[np.hypot(np.maximum(np.abs(u) - L / 2, 0), np.maximum(np.abs(v) - half, 0)) < BODY] = False
        for w in s.walls:
            p, q = np.array(w["p"]), np.array(w["q"]); L = np.linalg.norm(q - p); d = (q - p) / L; at = 0
            for o in sorted((o for o in w["openings"] if "link" in o), key=lambda o: o["s0"]): m, h = (o["s0"] + o["s1"]) / 2, max(o["s1"] - o["s0"], 1.25) / 2; m - h > at and seg(p + d * at, p + d * (m - h), w["t"] / 2); at = m + h
            if at < L: seg(p + d * at, q, w["t"] / 2)
        for f in s.F:
            if f["z0"] > 1.6 or f["h"] < .06: continue
            c, n = math.cos(-f["rot"]), math.sin(-f["rot"]); u, v = (X - f["x"]) * c - (Y - f["y"]) * n, (X - f["x"]) * n + (Y - f["y"]) * c
            free[np.hypot(np.maximum(np.abs(u) - f["w"] / 2, 0), np.maximum(np.abs(v) - f["d"] / 2, 0)) < BODY] = False
        for x, y, r in s.cols: free[np.hypot(X - x, Y - y) < r + BODY] = False
        for x, y in s.trees: free[np.hypot(X - x, Y - y) < .45 + BODY] = False
        m, n, w, link = s.front; go = m + n * 1.5; i, j = int(round((go[0] - x0) / STEP)), int(round((go[1] - y0) / STEP)); seen = np.zeros_like(free)
        if not free[i, j]: return False
        q = [(i, j)]; seen[i, j] = True
        while q:
            i, j = q.pop()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < nx and 0 <= b < ny and free[a, b] and not seen[a, b]: seen[a, b] = True; q.append((a, b))
        spots = {}
        for r in rooms:
            mask = seen.copy(); idx = np.argwhere(mask); P = np.stack([x0 + idx[:, 0] * STEP, y0 + idx[:, 1] * STEP], 1); c = np.array(centroid(r["poly"])); P = P[np.argsort(np.hypot(*(P - c).T))]
            hit = next((tuple(p) for p in P if point_in(tuple(p), r["poly"]) and min(seg_d(p, r["poly"][k], r["poly"][(k + 1) % len(r["poly"])]) for k in range(len(r["poly"]))) > .55), None)
            if hit is None: return False
            spots[r["id"]] = hit
        return spots


def hull(P):
    P = sorted(set((round(x, 3), round(y, 3)) for x, y in P)); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def half(Q):
        h = []
        for p in Q:
            while len(h) > 1 and cr(h[-2], h[-1], p) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(P) + half(P[::-1])


def W(x, y, z=0.): return [round(float(x), 3), round(float(z) + FLOOR, 3), round(-float(y), 3)]
def W2(x, y): return W(x, y)[::2]


def inscribed(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]; gx, gy = np.arange(min(xs), max(xs) + 1e-9, .25), np.arange(min(ys), max(ys) + 1e-9, .25)
    hold = [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]
    ins = np.array([[point_in((x, y), poly) or min(seg_d((x, y), a, b) for a, b in hold) < 1e-6 for x in gx] for y in gy]); best = (0, None); H = np.zeros(len(gx), int)
    for j, row in enumerate(ins):
        H = np.where(row, H + 1, 0)
        for a in range(len(gx)):
            h = H[a]
            for b in range(a, len(gx)):
                h = min(h, H[b])
                if h < 2: break
                q = (b - a) * (h - 1)
                if q > best[0]: best = (q, (gx[a], gx[b], gy[j - h + 1], gy[j]))
    x0, x1, y0, y1 = best[1]; m = min(.3, (x1 - x0) / 4, (y1 - y0) / 4)
    return dict(x0=round(float(x0 + m), 3), x1=round(float(x1 - m), 3), z0=round(float(-y1 + m), 3), z1=round(float(-y0 - m), 3))


def source(aid):
    turn, front, idea = SET[aid]; c, D = design(aid); PD = heads(plan_data(D)); assert not PD.get("unplaced_links"), aid
    planes, roofs = [], []
    if aid == "L63-WR-06":   # each octagon's eave would hang inside the other room: stop both at the wall they share
        x0 = max(p[0] for p in D.R("SAU")["poly"])
        for rf, side in zip(D.roofs, (-1, 1)): rf["facets"] = [g for g in (clip([tuple(p) for p in f], side, x0) for f in rf["facets"]) if len(g) > 2]
    for rf in D.roofs:
        if rf["kind"] == "dome": roofs.append(dict(kind="dome", mat=WMAT[rf["m"]], c=W(rf["cx"], rf["cy"], rf["z0"]), r=rf["r"], rise=round(rf["rise"], 3), drum=0, drumMat="bronze")); continue
        fs, t = facets_of(rf); t = max(.05, t)
        planes += [(f, t) for f in fs if WMAT[rf["m"]] != "glass" or rf["kind"] == "facets"]
        up = []
        for f in fs:
            a, b, e = (np.array(p, float) for p in f[:3]); up.append(f if np.cross(b - a, e - a)[2] > 0 else f[::-1])
        roofs.append(dict(kind="facets", mat=WMAT[rf["m"]], t=round(t, 3), facets=[[W(*p) for p in f] for f in up]))
    upper = [r for r in D.rooms if r["level"] > 0]
    if aid == "L63-CE-01":  # the office floor, seen from below as the ceiling of the ring
        roofs.append(dict(kind="facets", mat="timber_light", t=.3, facets=[[W(x, y, LEVEL_Z[1]) for x, y in r["poly"]] for r in upper]))
    P = Plan(aid, D, PD)
    P.front = min((d for d in P.doors if set(d[3]) == set(front) and abs(d[1][1]) > .9), key=lambda d: d[0][1])   # the southern one
    m, n, w, link = P.front; away = m - np.array(centroid(D.R(front[0])["poly"])); n = n if n @ away > 0 else -n; P.front = (m, n, w, link)
    assert n[1] < -.9, aid + ": the front must face south"
    assert P.reached(), aid + ": a room cannot be entered even unfurnished"
    ground = [r for r in D.rooms if r["level"] == 0]
    for r in ground: P.fit(r, FIT[USE[aid][r["id"]]], FEWER.get(aid, 1))
    spots = P.reached(); assert spots, aid + ": furniture closes a room"
    ext, inn = solid(aid, c), "plaster"
    walls, sheets = [], []
    for w_ in PD["walls"]:   # a wall never pokes through the roof over it
        a, b = np.array(w_["p"]), np.array(w_["q"]); hs = [h for h in (under(planes, *(a + (b - a) * t)) for t in np.linspace(.01, .99, 9)) if h is not None and h > w_["z0"] + 2.2]
        if hs and min(hs) < w_["z1"] and (w_["level"] > 0 or not upper): w_["z1"] = round(min(hs), 3); w_["openings"] = [{**o, "head": min(o["head"], w_["z1"] - w_["z0"] - .05)} for o in w_["openings"] if o["sill"] < w_["z1"] - w_["z0"] - .3]
    for w_ in PD["walls"]:
        a, b = np.array(w_["p"]), np.array(w_["q"]); L = float(np.linalg.norm(b - a)); d = (b - a) / L; mat = ext if w_["ext"] else inn
        glassy = aid == "L63-AG-04"
        walls.append(dict(p=W2(*a), q=W2(*b), t=w_["t"], y0=round(w_["z0"] + FLOOR, 3), y1=round(w_["z1"] + FLOOR, 3), exterior=w_["ext"], mat=mat, inner=mat, rooms=w_["rooms"], level=w_["level"],
                          openings=[dict(kind=o["kind"], s0=round(o["s0"], 3), s1=round(o["s1"], 3), sill=round(o["sill"], 3), head=round(o["head"], 3), **({"link": list(o["link"])} if "link" in o else {})) for o in sorted(w_["openings"], key=lambda o: o["s0"])]))
        if not w_["ext"] or (upper and w_["level"] == 0): continue   # under an upper storey there is nothing to close
        # close the wall up to the roof: a gable, a vault end or a saw-tooth
        ts = np.linspace(.01, L - .01, 2 if L < 3 else int(L / 1.0) + 2); hs = [under(planes, *(a + d * t)) for t in ts]
        for t0, t1, h0, h1 in zip(ts, ts[1:], hs, hs[1:]):
            if h0 is None or h1 is None or max(h0, h1) < w_["z1"] + .03 or max(h0, h1) > w_["z1"] + 9: continue
            pa, pb = a + d * t0, a + d * t1; sheets.append(dict(mat="glass" if glassy else mat, pts=[W(*pa, w_["z1"]), W(*pb, w_["z1"]), W(*pb, max(h1, w_["z1"])), W(*pa, max(h0, w_["z1"]))]))
    names = {}
    def name(r):
        k = r["name"] if r["name"] != "Terrace" else "Terrace"; names[k] = names.get(k, 0) + 1; return k if names[k] == 1 else f"{k} {names[k]}"
    floor = {"room": lambda r: WMAT[r["floor"]], "open": lambda r: "fieldstone" if r["floor"] == "gravel" else "limestone", "court": lambda r: "limestone"}
    order = sorted(ground, key=lambda r: r["id"] != link[0])
    rooms = [dict(id=r["id"], name=name(r), use=WALK_USE.get(USE[aid][r["id"]], "terrace" if r["kind"] != "room" else USE[aid][r["id"]]), level=0, poly=[W2(*p) for p in r["poly"]], floor=floor[r["kind"]](r), rect=inscribed(r["poly"]), spot=W(*spots[r["id"]])) for r in order]
    furn = [dict(name=f["name"], room=f["room"], kind=f["kind"], c=W(f["x"], f["y"], f["z0"]), w=round(f["w"], 3), d=round(f["d"], 3), h=round(f["h"], 3), rot=round(-f["rot"], 4), mat=f["mat"]) for f in P.F]
    furn += [dict(name="Column", room=ground[0]["id"], kind="cyl", c=W(x, y, z0), w=round(2 * r, 3), d=round(2 * r, 3), h=round(z1 - z0, 3), rot=0, mat="timber_light") for x, y, r, z0, z1, _ in D.cols]
    foot = hull([p for r in ground for p in r["poly"]]); cx, cy = np.mean(foot, 0); plinth = [(x + (x - cx) / math.hypot(x - cx, y - cy) * .6, y + (y - cy) / math.hypot(x - cx, y - cy) * .6) for x, y in foot]
    e = m + n * 2.6; xs, ys = [p[0] for p in plinth], [p[1] for p in plinth]
    if any(point_in(tuple(m + n * q), r["poly"]) for q in (2.6,) for r in ground if r["kind"] == "open"): e = np.array([m[0], min(ys) - 1.6 if aid != "L63-CE-02" else m[1] - 2.6])
    near = lambda x, y: any(point_in((x, y), r["poly"]) for r in ground)
    trees = [dict(x=round(float(x), 2), z=round(float(-y), 2), h=h) for x, y, h, k in D.trees if near(x, y)]
    simple = [t for t, on in (("The front and store doors are on the outer walls; L63's rule had put them on the courtyard side", aid == "L63-CE-06"), ("The upper office ring is built and seen from outside and from the court, but its floor cannot be walked yet", aid == "L63-CE-01"), ("The reading gallery on the upper level is not built; the room is open to the dome", aid == "L63-CE-05"),
              ("The growing floor is at grade; L63 puts it 2 m down", aid == "L63-AG-03"), ("Seat rings, pergolas, screens or booths that L63 describes as free-form detail are left out", bool(D.extra)), ("The plunge pond or viewing water is left out here: the map's own ground is dry at this spot", bool(D.pools))) if on]
    slug = aid.lower() + "-" + "".join(ch if ch.isalnum() else "-" for ch in c["name"].lower().replace("'", "")).strip("-")
    while "--" in slug: slug = slug.replace("--", "-")
    return dict(schema="lemuria.sacred-building.source.v1", id=slug, concept=aid, name=c["name"], collection="civic", idea=idea, status="conceptual design study: not approved drawings; not surveyed, engineered or entitled",
                provenance="L63-06 concept geometry (black-mountain-spatial docs/master-plan/l63/concepts_l63.py); furniture new in L66-05 (docs/master-plan/l66-05/export_civic.py)", geometry=c["geometry"], simplified=simple,
                frame=f"metres; +Y up; +Z entry side; origin at grade under the middle of the walls; finished floor +0.30 m; plan turned {turn} degrees from L63", planTurn=turn, siteShift=D_SHIFT[aid], finishedFloor=FLOOR, front=list(link),
                plinth=[W2(*p) for p in plinth], walls=walls, sheets=sheets, rooms=rooms, roofs=roofs, furniture=furn, pools=[], trees=trees, entry=W2(*e),
                site=dict(x0=round(float(min(xs) - 5), 1), x1=round(float(max(xs) + 5), 1), z0=round(float(-max(ys) - 5), 1), z1=round(float(-min(ys) + 9), 1)))


def main():
    out = HERE / "worlds-source"; out.mkdir(exist_ok=True); bad = []
    for aid in SET:
        s = source(aid); text = json.dumps(s, separators=(",", ":"), ensure_ascii=False) + "\n"; f = out / (s["id"] + ".json")
        if "--check" in sys.argv:
            if not f.exists() or f.read_text() != text: bad.append(f.name)
        else: f.write_text(text)
        print(f"{s['id']}: {len(s['rooms'])} rooms, {sum(1 for w in s['walls'] for o in w['openings'] if 'link' in o)} doors, {len(s['furniture'])} pieces, {len(s['sheets'])} infill, {len(text) // 1024} KB")
    if bad: raise SystemExit("Out of date: " + ", ".join(bad))


if __name__ == "__main__": main()
