"""L70: ten of the L63 sacred residences as walkable buildings for Lemuria Worlds and the Black Mountain map.

Rooms, walls, doors, windows and roofs are the L63 concepts' own (concepts_l63.py). They are only turned so the way in
faces +Z, and centred on their walls. NEW here: furniture, and the check that a body can walk from outside into every
room. Method and furniture fitting come from L66-05 (export_civic.py), unchanged.

Two front doors are placed where the drawing's own rule left a tie or a mistake (DOOR_AT below); each file says so.
L63-SG-05 Vesica House is NOT exported: see HELD. Nothing is redrawn, sited or approved here.
Usage: python3 export_residences.py [--check]
"""
import json, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "l66-05"), str(HERE.parent / "l63")]
import export_civic as X  # noqa: E402
from export_civic import FLOOR, WMAT, W, W2, point_in, centroid, hull, inscribed, under, clip  # noqa: E402
from kit_l63 import offset_convex, circle, ccw  # noqa: E402
from plan_l63 import Design, plan_data, LEVEL_Z, OUTSIDE  # noqa: E402
import concepts_l63 as CO  # noqa: E402

HELD = {"L63-SG-05": "As drawn, the lens hall's two glass doors and the kitchen's outside door open into closed pockets where the two circular wings touch, so nobody can get in; none of the four outer rooms has a window to the open air. Needs a decision by Mark, because it changes the plan."}
# concept: (plan turn in degrees, front link, what a visitor finds there)
SET = {
 "L63-SG-02": (0, ("ENT", OUTSIDE), "A family home of five wings around an open pentagonal court, with five garden points that draw a star."),
 "L63-SG-03": (0, ("LIV", OUTSIDE), "Six hexagonal rooms around a hexagonal court: you walk from room to room without a corridor."),
 "L63-SG-04": (180, ("ENT", OUTSIDE), "A retreat for two that grows square by square along a golden spiral, up to a tall great room."),
 "L63-SG-06": (30, ("ENT", OUTSIDE), "A twelve-sided home around a domed atrium. The front door is inside the entry porch."),
 "L63-SG-07": (-90, ("ST", OUTSIDE), "A square home with a tall diamond hall in the middle and a room in each corner."),
 "L63-SG-08": (180, ("P2", OUTSIDE), "One household in seven small round-cornered pavilions, placed like the seeds of a sunflower."),
 "L63-SG-09": (0, ("ENT_0", OUTSIDE), "A single-storey family home that wraps around a round garden with an oak."),
 "L63-SG-10": (0, ("LIV", OUTSIDE), "A five-sided stone tower with a study at the top of the stair, and a ring of rooms around its foot."),
 "L63-SG-11": (0, ("ENT", OUTSIDE), "A compact two-bedroom home set out entirely from equal triangles."),
 "L63-SG-12": (0, ("HALL0", OUTSIDE), "A round living hall in a tower that a long, gentle ramp winds around."),
}
DOOR_AT = {"L63-SG-03": ("LIV", (0, -10.92), "The front door is on the living hall's outer wall; L63's rule had put it on the courtyard wall, on top of the court door"),
           "L63-SG-12": ("HALL0", (-.78, -5.95), "Two wall panels tie for the south door; it is in the western one, just before the ramp starts")}
NOTE = {"L63-SG-04": ["The WC is 1.5 m square as drawn, too small to show a fixture and still let a body in, so it is empty", "The planted lightwell has no door in the drawing, so it can be seen but not entered"],
        "L63-SG-06": ["The dome is closed at the top: its small round opening is not modelled"],
        "L63-SG-08": ["The studio door moved 0.4 m along its own wall: as drawn it touches the corner of the next wall", "The covered walks between the pavilions are described in L63 but not drawn, so they are not built"],
        "L63-SG-10": ["The door between the primary bedroom and the bath moved about 0.5 m along its own wall: in the middle it opens against a sharp corner", "L63 names no front door; the south glass door of the living room is used", "The stair is as drawn: 20 risers of 180 mm on a 175 mm going, which is steep"],
        "L63-SG-12": ["The upper floor is closed: L63 draws no door or window there", "The ramp is built and seen, but it cannot be walked yet: the walker only climbs straight stairs", "L63's 12 m site size leaves out the ramp; with it the building is 16.2 m across"]}
CLOSED = {"L63-SG-04": {"LW"}}            # courts nobody can enter, as drawn
SPLIT = {"L63-SG-08": True, "L63-SG-02": True}   # parts with ground between them get their own floor slab

# A list is one piece in several sizes, largest first: the first that fits without closing a way is used.
BED = [("wall", "Bed", w, d, .55, "linen", 1) for w, d in ((1.7, 2.1), (1.5, 2.0), (1.2, 2.0), (.95, 2.0))] + [("wall", "Side bed", w, d, .55, "linen", 1) for w, d in ((2.0, 1.2), (2.0, .95))]
SEAT = [("wall", "Sofa", w, .85, .75, "linen", 1) for w in (2.2, 1.6, 1.2, .9)]
COUNTER = [("wall", "Kitchen counter", w, .65, .9, "limestone", 2) for w in (2.4, 1.8)] + [("wall", "Kitchen counter", 1.2, .65, .9, "limestone", 3), ("wall", "Kitchen counter", .9, .65, .9, "limestone", 4)]
TABLE = [("table", w, d, n, 1) for w, d, n in ((2.0, .95, 6), (1.6, .85, 4), (1.2, .75, 4), (.8, .8, 2))]
ROBE = [("wall", "Wardrobe", w, .6, 2.1, "timber", 1) for w in (1.8, 1.2, .9)]
BOOKS = [("wall", "Bookshelves", w, .35, 2.0, "timber", 1) for w in (1.6, 1.2, .9)]
BATHS = [("wall", "Bathtub", 1.7, .75, .55, "plaster", 1), ("wall", "Washbasin", 1.0, .5, .85, "limestone", 1), ("wall", "WC", .45, .65, .42, "plaster", 1)]
FIT = {
 "living": [SEAT, SEAT, ("isle", "Low table", 1.2, .7, .38, "timber", 1), BOOKS, ("round", "Planter", .6, .55, "fieldstone", 1)],
 "kitchen": [COUNTER, TABLE, ("wall", "Larder", 1.0, .6, 2.1, "timber", 1)],
 "smallkitchen": [COUNTER, ("wall", "Larder", .9, .6, 2.1, "timber", 1)],
 "open plan": [COUNTER, SEAT, TABLE],
 "round": [COUNTER, TABLE, SEAT, SEAT, SEAT, ("isle", "Low table", 1.2, .7, .38, "timber", 1), BED, ROBE],
 "dining": [TABLE, ("wall", "Sideboard", 1.6, .45, .9, "timber", 1)],
 "bedroom": [BED, ROBE],
 "guest": [BED[4:], ROBE[1:]],
 "cabin": [[("wall", "Side bed", 2.0, .95, .55, "linen", 1)], ("wall", "Wardrobe", .9, .5, 2.1, "timber", 1)],
 "suite": [BED, ("wall", "Wardrobe", 1.8, .6, 2.1, "timber", 2), ("wall", "Bathtub", 1.7, .75, .55, "plaster", 1), ("wall", "Washbasin", 1.0, .5, .85, "limestone", 1)],
 "children": [("wall", "Bed", 1.0, 2.0, .5, "linen", 3), ("wall", "Wardrobe", 1.6, .6, 2.1, "timber", 2), ("table", 1.4, .7, 2, 1)],
 "bath": BATHS, "wc": [],
 "study": [("table", 1.6, .75, 1, 1), ("wall", "Bookshelves", 1.6, .35, 2.0, "timber", 2)],
 "studio": [("table", 1.8, .9, 2, 1), BOOKS, ("wall", "Day bed", 2.0, .9, .5, "linen", 1)],
 "entry": [("wall", "Bench", 1.2, .4, .45, "timber_light", 1), ("wall", "Coats", 1.2, .4, 2.0, "timber", 1)],
 "family": [("wall", "Bench", 1.6, .4, .45, "timber_light", 1), ("wall", "Coats", 1.6, .45, 2.0, "timber", 1), SEAT, ("table", 1.4, .8, 4, 1)],
 "entrystudy": [("wall", "Bench", 1.2, .4, .45, "timber_light", 1), ("table", 1.6, .75, 1, 1), BOOKS],
 "utility": [("wall", "Laundry counter", 1.6, .65, .9, "limestone", 1), ("wall", "Shelves", 1.2, .4, 2.0, "timber", 1)],
 "garden room": [("wall", "Bench", 1.4, .45, .45, "timber_light", 1), ("round", "Planter", .6, .55, "fieldstone", 1)],
 "terrace": [("isle", "Bench", 1.4, .45, .45, "timber_light", 1)],
 "atrium": [("round", "Planter", .8, .5, "fieldstone", 1)],
 "hall": [("wall", "Sofa", 2.2, .9, .75, "linen", 4), ("isle", "Low table", 1.2, .7, .38, "timber", 2), ("table", 2.6, 1.0, 8, 1), ("wall", "Bookshelves", 2.0, .35, 2.0, "timber", 2)],
 "great": [("table", 2.6, 1.0, 8, 1), ("wall", "Kitchen counter", 2.4, .65, .9, "limestone", 2), ("wall", "Sofa", 2.2, .9, .75, "linen", 2), ("isle", "Low table", 1.2, .7, .38, "timber", 1), ("wall", "Bookshelves", 2.0, .35, 2.0, "timber", 2)],
 "tower": [("wall", "Bench", 1.2, .4, .45, "timber_light", 1)],
 "court": [("isle", "Bench", 1.6, .45, .45, "timber_light", 2)], "garden": [("round", "Planter", .9, .5, "fieldstone", 2)], "basin": [],
}
USE = {
 "L63-SG-02": dict(COURT="court", ENT="family", K="kitchen", B1="suite", B2="children", LIV="living", **{f"{r}_tip": "garden" for r in ("ENT", "K", "B1", "B2", "LIV")}),
 "L63-SG-03": dict(COURT="basin", LIV="living", K="kitchen", B1="suite", B2="bedroom", B3="suite", ST="studio"),
 "L63-SG-04": dict(WC="wc", BA="bath", ENT="entry", B1="bedroom", GR="great"),
 "L63-SG-06": dict(ATR="atrium", ENT="entry", K="smallkitchen", K2="utility", DIN="dining", T4="terrace", T9="terrace", T11="terrace", B1="bedroom", BA1="bath", B2="guest", B3="bedroom", B4="bedroom"),
 "L63-SG-07": dict(HALL="hall", B1="suite", B2="suite", K="kitchen", ST="entrystudy"),
 "L63-SG-08": dict(P1="kitchen", P2="living", P3="bedroom", P4="bath", P5="bedroom", P6="bedroom", P7="studio"),
 "L63-SG-09": dict(COURT="court", ENT_0="entry", ENT_1="utility", K_2="smallkitchen", K_3="smallkitchen", LIV_4="dining", LIV_5="living", LIV_6="living", B1_7="study", B1_8="bedroom", BA_9="bath", B2_10="study", B2_11="bedroom", B3_12="study", B3_13="bedroom", UT_14="utility", T15="terrace"),
 "L63-SG-10": dict(TWR="tower", LIV="living", K="kitchen", B1="bedroom", BA="bath", B2="bedroom", TST="study"),
 "L63-SG-11": dict(CORE="open plan", ENT="entry", K2="utility", B1="cabin", BA="bath", B2="cabin", GR="garden room"),
 "L63-SG-12": dict(HALL0="round")}
WALK_USE = {"open plan": "kitchen", "round": "living", "hall": "living", "great": "living", "atrium": "living", "tower": "living", "family": "living", "entrystudy": "study", "smallkitchen": "kitchen",
            "suite": "bed", "cabin": "bed", "guest": "bed", "children": "bed", "bedroom": "bed", "wc": "bath", "court": "terrace", "garden": "terrace", "basin": "terrace", "garden room": "terrace", "studio": "study"}


def design(aid):
    c = next(c for c in CO.REG if c["aid"] == aid); o = Design(aid, c["name"], c["category"]); c["build"](o)
    if aid in DOOR_AT: next(l for l in o.links if l["a"] == DOOR_AT[aid][0] and l["b"] == OUTSIDE)["at"] = DOOR_AT[aid][1]
    if aid == "L63-SG-10": next(l for l in o.links if (l["a"], l["b"]) == ("B1", "BA"))["at"] = (0, 4.75)
    lo, hi = o.footprint_bbox(); pts = np.array([p for w in plan_data(o)["walls"] if w["level"] == 0 for p in (w["p"], w["q"])]); mid = (pts.min(0) + pts.max(0)) / 2; turn = SET[aid][0]
    shift = [round(float(v), 3) for v in mid - (lo + hi) / 2]
    a = math.radians(turn); ca, sa = math.cos(a), math.sin(a); m = (-(mid[0] * ca - mid[1] * sa), -(mid[0] * sa + mid[1] * ca))
    D = Design(aid, c["name"], c["category"]); D.merge(o, m[0], m[1], turn)
    D.t_ext, D.t_int, D.m_ext, D.m_int, D.m_ext_in = o.t_ext, o.t_int, o.m_ext, o.m_int, o.m_ext_in
    for l in D.links:
        if l.get("at"): x, y = l["at"]; l["at"] = (x * ca - y * sa + m[0], x * sa + y * ca + m[1])
    D.rooms = [r for r in D.rooms if r["id"] not in CLOSED.get(aid, ())]
    return c, D, shift, m


def strips(poly, step=1.0, hole=None):
    """A convex floor as rectangles (plan axes), never outside the outline; `hole` (x0, x1, y0, y1) is left open."""
    ys = sorted({min(p[1] for p in poly), max(p[1] for p in poly), *( [hole[2], hole[3]] if hole else [])}); cuts = []
    for a, b in zip(ys, ys[1:]): n = max(1, math.ceil((b - a) / step)); cuts += [a + (b - a) * k / n for k in range(n)]
    cuts.append(ys[-1]); out = []
    def span(y):
        xs = [a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in zip(poly, poly[1:] + poly[:1]) if (a[1] > y) != (b[1] > y)]; return (min(xs), max(xs)) if xs else None
    for y0, y1 in zip(cuts, cuts[1:]):
        s = [span(y0 + 1e-6), span(y1 - 1e-6)]
        if None in s: continue
        x0, x1 = max(q[0] for q in s), min(q[1] for q in s)
        if x1 - x0 < .3: continue
        out += [(x0, hole[0], y0, y1), (hole[1], x1, y0, y1)] if hole and hole[2] - 1e-6 <= y0 and y1 <= hole[3] + 1e-6 else [(x0, x1, y0, y1)]
    return [dict(x0=round(a, 3), x1=round(b, 3), z0=round(-d, 3), z1=round(-c, 3)) for a, b, c, d in out if b - a > .1]


def cut_out(poly, h):
    """Convex pieces of a floor around an axis-aligned stair opening h = (x0, x1, y0, y1)."""
    sw = lambda f: [(y, x) for x, y in f]; mid = clip(clip(poly, 1, h[0]), -1, h[1])
    return [p for p in (clip(poly, -1, h[0]), clip(poly, 1, h[1]), sw(clip(sw(mid), -1, h[2])), sw(clip(sw(mid), 1, h[3]))) if len(p) > 2]


def grown(poly, by): c = np.mean(poly, 0); return [(x + (x - c[0]) / math.hypot(x - c[0], y - c[1]) * by, y + (y - c[1]) / math.hypot(x - c[0], y - c[1]) * by) for x, y in poly]


def fit(P, room, spec):
    """Places each piece in the largest size that fits with 1.5 m kept clear at every door, then, in a small room, with
    1.0 m. Plan.fit takes a piece back whenever a room could no longer be reached."""
    wide = P.doors; k = 1.0 / 1.5; near = [(m, n * k, ((w / 2 + .2) / k - .2) * 2, l) for m, n, w, l in wide]
    for it in spec:
        sizes = it if isinstance(it, list) else [it]
        for doors, one in [(wide, q) for q in sizes] + [(near, q) for q in sizes]:
            n = len(P.F); P.doors = doors; P.fit(room, [one], 1)
            if len(P.F) > n: break
    P.doors = wide


def dressed(f):
    """A bed gets a headboard and pillow and a sofa gets a back, inside the space the piece already takes."""
    at = lambda v, d: dict(x=f["x"] - math.sin(f["rot"]) * v, y=f["y"] + math.cos(f["rot"]) * v, d=d); k = f["d"] / 2
    if f["name"] == "Bed": return [{**f, "mat": "timber_light", "h": .28}, {**f, "name": "Mattress", **at(.06, f["d"] - .12), "z0": f["z0"] + .28, "h": .24}, {**f, "name": "Headboard", **at(-k + .05, .1), "h": 1.05, "mat": "timber_light"}, {**f, "name": "Pillows", **at(-k + .4, .42), "w": f["w"] * .86, "z0": f["z0"] + .52, "h": .11, "mat": "plaster"}]
    if f["name"] == "Side bed":
        u = f["w"] / 2 - .22; c, s = math.cos(f["rot"]), math.sin(f["rot"]); return [{**f, "name": "Bed", "mat": "timber_light", "h": .28}, {**f, "name": "Mattress", "z0": f["z0"] + .28, "h": .24}, {**f, "name": "Pillows", "x": f["x"] + c * u, "y": f["y"] + s * u, "w": .36, "d": f["d"] * .85, "z0": f["z0"] + .52, "h": .11, "mat": "plaster"}]
    if f["name"] == "Sofa": return [{**f, "h": .42}, {**f, "name": "Sofa back", **at(-k + .11, .22), "z0": f["z0"] + .42, "h": .4}]
    return [f]


def source(aid):
    # The game's body is 0.35 m; more keeps furniture off its route grid. The way past the tower's stair is narrower.
    X.BODY = .40 if aid == "L63-SG-10" else .47
    turn, front, idea = SET[aid]; c, D, shift, moved = design(aid); PD = X.heads(plan_data(D))
    if aid == "L63-SG-08":   # the studio door touches the corner of the next wall: 0.4 m along its own wall it can be used
        for o in next(w for w in PD["walls"] if "P7" in w["rooms"] and any("link" in o for o in w["openings"]))["openings"]: o["s1"] -= .4; o["s0"] -= .4 if "link" in o else 0
    assert not PD.get("unplaced_links"), aid
    for w in PD["walls"]:
        o = sorted(w["openings"], key=lambda o: o["s0"])
        assert all(a["s1"] <= b["s0"] + 1e-6 or b["s1"] <= a["s0"] + 1e-6 or a["head"] <= b["sill"] + 1e-6 or b["head"] <= a["sill"] + 1e-6 for i, a in enumerate(o) for b in o[i + 1:]), (aid, "openings overlap", w["rooms"])
    planes, roofs = [], []
    for rf in D.roofs:
        if rf["kind"] == "dome":
            drum = .25 if aid == "L63-SG-12" else rf.get("drum", 0)
            roofs.append(dict(kind="dome", mat=WMAT[rf["m"]], c=W(rf["cx"], rf["cy"], rf["z0"]), r=rf["r"], rise=round(rf["rise"], 3), drum=drum, drumMat="bronze")); continue
        fs, t = X.facets_of(rf); t = max(.05, t); planes += [(f, t) for f in fs]; up = []
        for f in fs: a, b, e = (np.array(p, float) for p in f[:3]); up.append(f if np.cross(b - a, e - a)[2] > 0 else f[::-1])
        roofs.append(dict(kind="facets", mat=WMAT[rf["m"]], t=round(t, 3), facets=[[W(*p) for p in f] for f in up]))
    ground = [r for r in D.rooms if r["level"] == 0]; upper = [r for r in D.rooms if r["level"] == 1]
    P = X.Plan(aid, D, PD)
    m, n, w, link = min((d for d in P.doors if set(d[3]) == set(front)), key=lambda d: d[0][1]); away = m - np.array(centroid(D.R(front[0])["poly"])); n = n if n @ away > 0 else -n; P.front = (m, n, w, link)
    assert n[1] < -.9 or aid == "L63-SG-06", aid + ": the front must face south"
    # The stair is solid while the ground floor is furnished and checked: nobody may need to pass through it.
    stairs, solid = [], []
    for st in D.stairs:
        a, b = np.array(st["a"]), np.array(st["b"]); mid = (a + b) / 2; L = float(np.linalg.norm(b - a)); rot = math.atan2(*(b - a)[::-1])
        solid.append(dict(name="_stair", room="", x=mid[0], y=mid[1], z0=0, w=L, d=st["w"], h=2, rot=rot, mat="", kind="box")); foot = [tuple(a - (b - a) / L * 1.2 + np.array([-(b - a)[1], (b - a)[0]]) / L * q * st["w"] / 2) for q in (-1, 1)]
        P.blocks.append(ccw(hull(X.box_pts(mid[0], mid[1], L, st["w"], rot) + foot))); assert abs((b - a)[0]) < 1e-6 or abs((b - a)[1]) < 1e-6
        half = st["w"] / 2; x0, x1, y0, y1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
        if x1 - x0 < 1e-6: x0 -= half; x1 += half
        else: y0 -= half; y1 += half
        stairs.append(dict(name="Tower stair", **{"from": 0}, to=1, bottom=W(*a, st["z0"]), top=W(*b, st["z1"]), width=st["w"], risers=st["n"], riser=round((st["z1"] - st["z0"]) / st["n"], 4), going=round(L / st["n"], 4), rect=dict(x0=round(x0, 3), x1=round(x1, 3), z0=round(-y1, 3), z1=round(-y0, 3)), hole=(x0, x1, y0, y1)))
    P.F += solid
    if aid == "L63-SG-03":   # the court's shallow round basin
        x, y = centroid(D.R("COURT")["poly"]); court = D.R("COURT"); P.add("Reflecting basin", court, x, y, 3.2, 3.2, .32, 0, "limestone", 0, "cyl"); P.add("Water", court, x, y, 2.9, 2.9, .03, 0, "water", .32, "cyl")
        P.blocks.append(circle(1.6, x, y, n=12))
    assert P.reached(), aid + ": a room cannot be entered even unfurnished"
    for r in ground: fit(P, r, FIT[USE[aid][r["id"]]])
    spots = P.reached(); assert spots, aid + ": furniture closes a room"
    ext, inn = X.solid(aid, c), "plaster"; walls, sheets = [], []
    for w_ in PD["walls"]:
        # A wall never pokes through the roof. The roof is read a little to each side of the wall: beside a court only the
        # room side has one; between a low room and a tall one the wall goes up to the taller roof (a dome stands on it).
        a, b = np.array(w_["p"]), np.array(w_["q"]); nrm = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a); tops = []
        for q in (-.12, .12):
            hs = [h for h in (under(planes, *(a + (b - a) * t + nrm * q)) for t in np.linspace(.03, .97, 9)) if h is not None and h > w_["z0"] + 2.2]
            tops.append(min(hs) if hs else None)
        domed = any(rf["kind"] == "dome" and rf["r"] > np.linalg.norm((a + b) / 2 + nrm * q - (rf["c"][0], -rf["c"][2])) for rf in roofs for q in (-.12, .12))
        w_["seen"] = not w_["ext"] and (domed or any(o["kind"] == "clerestory" for o in w_["openings"]))   # rises above a lower roof: the far model needs it
        top = None if domed else min((h for h in tops if h is not None), default=None) if w_["ext"] else None if None in tops else max(tops)
        if top is not None and top < w_["z1"]: w_["z1"] = round(top, 3); w_["openings"] = [{**o, "head": min(o["head"], w_["z1"] - w_["z0"] - .05)} for o in w_["openings"] if o["sill"] < w_["z1"] - w_["z0"] - .3]
        L = float(np.linalg.norm(b - a)); d = (b - a) / L; mat = ext if w_["ext"] else inn
        walls.append(dict(p=W2(*a), q=W2(*b), t=w_["t"], y0=round(w_["z0"] + FLOOR, 3), y1=round(w_["z1"] + FLOOR, 3), exterior=w_["ext"], **({"seen": True} if w_["seen"] else {}), mat=mat, inner=mat, rooms=w_["rooms"], level=w_["level"],
                          openings=[dict(kind=o["kind"], s0=round(o["s0"], 3), s1=round(o["s1"], 3), sill=round(o["sill"], 3), head=round(o["head"], 3), **({"link": list(o["link"])} if "link" in o else {})) for o in sorted(w_["openings"], key=lambda o: o["s0"])]))
        if not w_["ext"] and not (upper and w_["level"] == 0) and aid not in ("L63-SG-07",): continue
        ts = np.linspace(.01, L - .01, 2 if L < 3 else int(L) + 2); hs = [under(planes, *(a + d * t)) for t in ts]
        for t0, t1, h0, h1 in zip(ts, ts[1:], hs, hs[1:]):
            if h0 is None or h1 is None or abs(h1 - h0) > 1.5 * max(1, t1 - t0) or max(h0, h1) < w_["z1"] + .03 or max(h0, h1) > w_["z1"] + 4.5 or (upper and w_["level"] == 0 and max(h0, h1) > LEVEL_Z[1] + .2): continue
            pa, pb = a + d * t0, a + d * t1; sheets.append(dict(mat=mat, pts=[W(*pa, w_["z1"]), W(*pb, w_["z1"]), W(*pb, max(h1, w_["z1"])), W(*pa, max(h0, w_["z1"]))]))
    names = {}
    def name(r): k = r["name"]; names[k] = names.get(k, 0) + 1; return k if names[k] == 1 else f"{k} {names[k]}"
    floor = lambda r: WMAT[r["floor"]] if r["kind"] == "room" else "chaparral" if r["floor"] == "meadow" else "limestone"
    use = lambda r: WALK_USE.get(USE[aid][r["id"]], USE[aid][r["id"]])
    order = sorted(ground, key=lambda r: r["id"] != link[0])
    rooms = [dict(id=r["id"], name=name(r), use=use(r), level=0, poly=[W2(*p) for p in r["poly"]], floor=floor(r), rect=inscribed(r["poly"]), spot=W(*spots[r["id"]])) for r in order]
    pieces = [f for f in P.F if f["name"] != "_stair"]; floors = []
    for r in upper:
        z = LEVEL_Z[1]; st = stairs[0] if stairs else None; h = st["hole"] if st else None; edge = offset_convex(ccw(r["poly"]), .19)
        floors.append(dict(level=1, y=round(z + FLOOR, 3), t=.3, mat="timber_light", polys=[[W2(*p) for p in q] for q in (cut_out(edge, h) if h else [edge])], **({"floors": strips(ccw(r["poly"]), .5, h)} if h else {})))
        if not h: continue
        # Furnish the upper room with the same rules: its door is the head of the stair, the stairwell is solid.
        U = Design(aid, "", ""); U.rooms = [{**r, "level": 0}]; Q = X.Plan(aid, U, dict(walls=[{**w_, "level": 0} for w_ in PD["walls"] if w_["level"] == 1]))
        top, foot = np.array(D.stairs[0]["b"]), np.array(D.stairs[0]["a"]); go = (top - foot) / np.linalg.norm(top - foot); Q.front = (top, go * .4, 1., ("", ""))
        Q.F += solid; land = top + go * .6; Q.blocks += [[(h[0] - .1, h[2] - .1), (h[1] + .1, h[2] - .1), (h[1] + .1, h[3] + .1), (h[0] - .1, h[3] + .1)], X.box_pts(*land, 2.2, 1.6, 0)]
        assert Q.reached(), aid + ": the upper room cannot be entered"; fit(Q, U.rooms[0], FIT[USE[aid][r["id"]]]); up = Q.reached(); assert up, aid + ": furniture closes the upper room"
        pieces += [{**f, "z0": f["z0"] + z} for f in Q.F if f["name"] != "_stair"]; rooms.append(dict(id=r["id"], name=name(r), use=use(r), level=1, poly=[W2(*p) for p in r["poly"]], floor=floor(r), rect=inscribed(r["poly"]), spot=W(*up[r["id"]], z)))
    pieces = [q for f in pieces for q in dressed(f)]
    furn = [dict(name=f["name"], room=f["room"], kind=f["kind"], c=W(f["x"], f["y"], f["z0"]), w=round(f["w"], 3), d=round(f["d"], 3), h=round(f["h"], 3), rot=round(-f["rot"], 4), mat=f["mat"]) for f in pieces]
    furn += [dict(name="Column", room=ground[0]["id"], kind="cyl", c=W(x, y, z0), w=round(2 * r, 3), d=round(2 * r, 3), h=round(z1 - z0, 3), rot=0, mat="timber_light") for x, y, r, z0, z1, _ in D.cols]
    # Floor slabs: 0.6 m beyond the walls, 0.5 m where 0.6 would leave the L63 site. A lightwell nobody enters is still inside the one slab, planted.
    ramps = []
    if aid == "L63-SG-08": slabs = [grown(r["poly"], .5) for r in ground] + [circle(2.2, *moved, n=16)]
    elif aid == "L63-SG-02": slabs = [grown(hull([p for r in ground if not r["id"].endswith("_tip") for p in r["poly"]]), .6)] + [ccw(r["poly"]) for r in ground if r["id"].endswith("_tip")]
    elif aid == "L63-SG-12":
        slabs = [circle(8.4, 0, 0, n=32)]
        for z0, z1, a0, a1 in ((0, 3.6, -90, 300), (3.6, 7.0, 300, 680)): ramps.append(dict(c=W2(0, 0), r0=6.6, r1=8.1, y0=round(z0 + FLOOR, 3), y1=round(z1 + FLOOR, 3), a0=-a0, a1=-a1, t=.25, mat="limestone", under="plaster", rail="bronze"))
    else: slabs = [grown(hull([p for w_ in PD["walls"] if w_["level"] == 0 for p in (w_["p"], w_["q"])] + [p for r in ground for p in r["poly"]]), .5 if aid in ("L63-SG-03", "L63-SG-10") else .6)]
    if aid == "L63-SG-04":
        o = Design(aid, "", ""); c["build"](o); x, y = centroid(o.R("LW")["poly"]); a = math.radians(turn); furn.append(dict(name="Planted lightwell", room="ENT", kind="box", c=W(x * math.cos(a) - y * math.sin(a) + moved[0], x * math.sin(a) + y * math.cos(a) + moved[1]), w=.9, d=.9, h=.9, rot=0, mat="chaparral"))
    pts = [p for s in slabs for p in s]; xs, ys = [p[0] for p in pts], [p[1] for p in pts]; e = m + n * 2.6
    if aid == "L63-SG-06": q = centroid(D.R("T11")["poly"]); e = np.array([q[0], min(ys) - 1.2])
    trees = [dict(x=round(float(x), 2), z=round(float(-y), 2), h=h) for x, y, h, k in D.trees if any(point_in((x, y), r["poly"]) for r in ground)]
    # The floor's middle and size on the map (plan axes, before the turn), for the placement row.
    a = math.radians(-turn); back = np.array([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in pts]); lo, hi = back.min(0), back.max(0); v = (lo + hi) / 2; a = -a
    floor_mid = [round(float(v[0] * math.cos(a) - v[1] * math.sin(a)), 3), round(float(-(v[0] * math.sin(a) + v[1] * math.cos(a))), 3)]
    simple = ([DOOR_AT[aid][2]] if aid in DOOR_AT else []) + NOTE.get(aid, []) + (["Pools in the garden outside the walls are left out: the map's own ground is dry there"] if D.pools and aid != "L63-SG-03" else [])
    slug = aid.lower() + "-" + c["name"].lower().replace(" ", "-"); fold = lambda s: {k: v for k, v in s.items() if k != "hole"}
    return dict(schema="lemuria.sacred-building.source.v1", id=slug, concept=aid, name=c["name"], collection="residence", idea=idea, status="conceptual design study: not approved drawings; not surveyed, engineered or entitled",
                provenance="L63-06 concept geometry (black-mountain-spatial docs/master-plan/l63/concepts_l63.py); furniture new in L70 (docs/master-plan/l70-residences/export_residences.py)", geometry=c["geometry"], simplified=simple,
                frame=f"metres; +Y up; +Z entry side; origin at grade under the middle of the walls; finished floor +0.30 m; plan turned {turn} degrees from L63", planTurn=turn, siteShift=shift, mapShift=[round(float(q), 3) for q in v], floorMiddle=floor_mid, mapFootprint=[round(float(q), 2) for q in hi - lo], finishedFloor=FLOOR, front=list(link),
                plinth=[W2(*p) for p in slabs[0]], plinths=[dict(poly=[W2(*p) for p in s], raised=strips(ccw(s))) for s in slabs], walls=walls, sheets=sheets, rooms=rooms, upperFloors=floors, stairs=[fold(s) for s in stairs], ramps=ramps, roofs=roofs, furniture=furn, pools=[], trees=trees, entry=W2(*e),
                site=dict(x0=round(float(min(xs) - 5), 1), x1=round(float(max(xs) + 5), 1), z0=round(float(-max(ys) - 5), 1), z1=round(float(-min(ys) + 9), 1)))


def main():
    out = HERE / "worlds-source"; out.mkdir(exist_ok=True); bad = []
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor() as pool: made = list(pool.map(source, SET))
    for s in made:
        text = json.dumps(s, separators=(",", ":"), ensure_ascii=False) + "\n"; f = out / (s["id"] + ".json")
        if "--check" in sys.argv:
            if not f.exists() or f.read_text("utf-8") != text: bad.append(f.name)
        else: f.write_text(text, "utf-8")
        print(f"{s['id']}: {len(s['rooms'])} rooms, {sum(1 for w in s['walls'] for o in w['openings'] if 'link' in o)} doors, {len(s['furniture'])} pieces, floor {s['mapFootprint']}, {len(text) // 1024} KB")
    if bad: raise SystemExit("Out of date: " + ", ".join(bad))


if __name__ == "__main__": main()
