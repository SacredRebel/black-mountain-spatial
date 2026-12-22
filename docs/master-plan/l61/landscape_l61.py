"""L61 landscape engine: gardens, courtyards, farmyards and community grounds as dimensioned geometry.

Buildings are read from production-l60.json and never changed. Each Garden holds its own elements in the package
(or estate) local frame: metres, X right, Y back (front = -Y), Z up, z = 0 at FFL L0 of the main building.
Nothing is georeferenced, no slope is assumed, and no placement is claimed.

Outputs per garden: production-landscape-l61.json (bm-arch-landscape/1), L-102 garden plan, L-103 planting and
materials plan with schedules, L-401 garden section, landscape.dxf, schedule CSVs.

Checks (raster at 0.1 m, so tolerances are about one cell):
  * solids never overlap a building, each other, or the 1.5 m landing outside a ground-floor exterior door;
  * nothing planted or combustible within 1.5 m of a wall (Zone 0 design rule);
  * tree crowns stay 3.0 m from buildings unless declared a court tree, which becomes a review item;
  * a 0.915 m wide body reaches every ground-floor exterior door and every destination from the arrival point on
    firm surfaces.
These are concept design rules, not a code determination; VCFD and a landscape architect decide at placement.
"""
from __future__ import annotations
import csv, heapq, json, math, sys
from pathlib import Path
import numpy as np, cv2

HERE = Path(__file__).resolve().parent; MP = HERE.parent; ROOT = MP.parents[1]
for p in (MP / "l58", ROOT / "models" / "lemuria-language"): sys.path.insert(0, str(p))
import drawing_engine as E  # noqa: E402
import lemuria_geometry as G  # noqa: E402

REV = "L61"; CELL = 0.1; BODY_R = 0.4575; ZONE0 = 1.5; PHI = (1 + 5 ** .5) / 2
FIB = [0.6, 1.2, 1.8, 3.0, 4.8, 7.8, 12.6, 20.4]          # the 0.6 m Fibonacci module of models/lemuria-language

# species: common name, botanical name, form, crown radius m, height m, origin, indicative water use, note
SPECIES = {
 "coast-live-oak": ("Coast live oak", "Quercus agrifolia", "tree", 5.0, 9.0, "California native", "low", "keep the root zone unirrigated in summer"),
 "western-sycamore": ("Western sycamore", "Platanus racemosa", "tree", 5.0, 14.0, "California native", "medium", "wet ground and swales only"),
 "toyon": ("Toyon", "Heteromeles arbutifolia", "tree", 1.8, 3.5, "California native", "low", ""),
 "western-redbud": ("Western redbud", "Cercis occidentalis", "tree", 1.8, 4.0, "California native", "low", ""),
 "desert-willow": ("Desert willow", "Chilopsis linearis", "tree", 2.4, 6.0, "California native (desert)", "low", ""),
 "olive": ("Fruitless olive", "Olea europaea (fruitless cultivar)", "tree", 2.4, 5.0, "Mediterranean", "low", "prune up 1.8 m; remove dead wood yearly"),
 "citrus": ("Citrus", "Citrus cultivars", "tree", 1.6, 3.2, "cultivated", "medium", ""),
 "fig": ("Fig", "Ficus carica", "tree", 2.2, 4.0, "cultivated", "low", ""),
 "pomegranate": ("Pomegranate", "Punica granatum", "tree", 1.6, 3.2, "cultivated", "low", ""),
 "apple": ("Low-chill apple", "Malus domestica cultivars", "tree", 1.8, 3.6, "cultivated", "medium", ""),
 "stone-fruit": ("Apricot, plum and peach", "Prunus cultivars", "tree", 1.8, 3.6, "cultivated", "medium", ""),
 "avocado": ("Avocado", "Persea americana", "tree", 3.0, 6.0, "cultivated", "high", "frost-free sites only"),
 "lavender": ("Lavender", "Lavandula x intermedia", "sub-shrub", 0.4, 0.6, "Mediterranean", "low", "shear after flower"),
 "rosemary": ("Prostrate rosemary", "Salvia rosmarinus (prostrate)", "sub-shrub", 0.5, 0.4, "Mediterranean", "low", "keep outside Zone 1 beds next to walls"),
 "cleveland-sage": ("Cleveland sage", "Salvia clevelandii", "shrub", 0.7, 1.1, "California native", "low", ""),
 "white-sage-relative": ("Hummingbird sage", "Salvia spathacea", "perennial", 0.4, 0.4, "California native", "low", "shade"),
 "california-fuchsia": ("California fuchsia", "Epilobium canum", "perennial", 0.4, 0.4, "California native", "low", ""),
 "yarrow": ("Yarrow", "Achillea millefolium", "perennial", 0.3, 0.4, "California native", "low", ""),
 "buckwheat": ("California buckwheat", "Eriogonum fasciculatum", "shrub", 0.5, 0.6, "California native", "low", ""),
 "ceanothus": ("Groundcover ceanothus", "Ceanothus griseus var. horizontalis", "shrub", 0.9, 0.7, "California native", "low", ""),
 "coffeeberry": ("Coffeeberry", "Frangula californica", "shrub", 0.8, 1.4, "California native", "low", "hedge"),
 "deergrass": ("Deergrass", "Muhlenbergia rigens", "grass", 0.5, 0.9, "California native", "low", "cut back yearly"),
 "purple-needlegrass": ("Purple needlegrass", "Stipa pulchra", "grass", 0.2, 0.5, "California native", "low", ""),
 "native-meadow": ("Native meadow mix", "Stipa, Achillea, Eschscholzia, Sisyrinchium", "meadow", 0.15, 0.4, "California native", "low", "mow to 0.10 m before fire season"),
 "carex-lawn": ("Clustered field sedge", "Carex praegracilis", "meadow", 0.15, 0.15, "California native", "medium", "walkable, low mow"),
 "juncus": ("Rushes", "Juncus patens", "wetland", 0.3, 0.6, "California native", "medium", "swale and pond edge"),
 "yerba-mansa": ("Yerba mansa", "Anemopsis californica", "wetland", 0.3, 0.3, "California native", "medium", ""),
 "culinary-herbs": ("Culinary herbs", "thyme, oregano, chive, parsley, basil", "herb", 0.2, 0.3, "cultivated", "medium", ""),
 "calming-herbs": ("Scent garden herbs", "chamomile, lemon balm, mint (contained)", "herb", 0.2, 0.3, "cultivated", "medium", "for scent and tea; no medical claim"),
 "annual-vegetables": ("Annual vegetables", "seasonal rotation", "crop", 0.3, 0.8, "cultivated", "medium", ""),
 "cover-crop": ("Cover crop", "bell bean, vetch, oats", "crop", 0.2, 0.7, "cultivated", "low", "winter rain-fed where possible"),
 "vine": ("Grape and wisteria-free vine", "Vitis californica / table grape", "vine", 0.5, 2.6, "native / cultivated", "low", "deciduous summer shade"),
 "succulents": ("Dudleya and low succulents", "Dudleya, Sedum", "succulent", 0.2, 0.2, "California native / cultivated", "low", ""),
}
FIRM = {"limestone-paving", "stabilised-dg", "brick", "permeable-paver", "stone-setts", "timber-deck", "concrete-broom", "resin-gravel"}
MATERIAL = {"limestone-paving": "Local limestone paving 40 mm on compacted base, slip-resistant finish", "stabilised-dg": "Stabilised decomposed granite 75 mm on 100 mm base, firm and level",
 "brick": "Reclaimed brick on sand bed", "permeable-paver": "Permeable interlocking pavers on open-graded base (vehicle rated)", "stone-setts": "Limestone setts in circular courses",
 "timber-deck": "Thermally modified ash deck, ignition-resistant listing to be confirmed", "concrete-broom": "Broom-finished concrete 125 mm, low-cement mix", "resin-gravel": "Resin-bound gravel 25 mm",
 "gravel": "Loose washed gravel 75 mm (not an accessible surface)", "sand": "Riding or play sand", "mulch": "Composted mulch 75 mm (not within 1.5 m of buildings)",
 "limestone-wall": "Dry-laid limestone wall on footing", "rammed-earth": "Stabilised rammed earth on concrete footing, stone cap", "corten": "Weathering steel edge or planter 6 mm",
 "stone-seat": "Solid limestone bench", "oak-seat": "Oak bench on stone feet", "water": "Water, recirculated", "steel-mesh": "Galvanised steel post and mesh", "timber-rail": "Split timber post and rail",
 "heavy-timber": "Heavy timber frame on steel shoes", "steel-frame": "Weathering steel frame", "soil": "Imported or site soil with compost", "block": "Concrete block bays", "stone": "Limestone"}
SOLID = {"raised-bed", "hedge", "wall", "seat", "water", "rill", "fire", "trough", "compost", "fence", "structure", "screen", "boulder"}
PLANTED = {"bed", "raised-bed", "hedge", "meadow", "crop", "tree"}
COMBUSTIBLE_KIND = PLANTED | {"compost"}


# ------------------------------------------------------------------ geometry helpers (all return point lists)
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def disc(c, r, n=48): return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
def arc_pts(c, r, a0, a1, n=24): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
def sector(c, r0, r1, a0, a1, n=24): return arc_pts(c, r1, a0, a1, n) + arc_pts(c, r0, a1, a0, n)
def ngon(c, r, n, rot=0.0): return [(c[0] + r * math.cos(math.radians(rot + 360 * k / n)), c[1] + r * math.sin(math.radians(rot + 360 * k / n))) for k in range(n)]
def vesica_pts(c, r, axis_deg=0.0, n=20):
    """Vesica piscis of two circles of radius r whose centres are r apart; long axis at axis_deg; length r*sqrt(3), width r."""
    h = r / 2; a = 60.0
    pts = arc_pts((-h, 0), r, -a, a, n) + arc_pts((h, 0), r, 180 - a, 180 + a, n)
    t = math.radians(axis_deg - 90); return [(c[0] + x * math.cos(t) - y * math.sin(t), c[1] + x * math.sin(t) + y * math.cos(t)) for x, y in pts]
def spiral_band(c, r_in, r_out, width, turns=1.5, rot=0.0, n=72):
    """Band along a golden (logarithmic) spiral between two radii."""
    th = turns * 2 * math.pi; k = math.log(r_out / r_in) / th; o, i = [], []
    for j in range(n + 1):
        t = th * j / n; r = r_in * math.exp(k * t); a = t + math.radians(rot); u = (math.cos(a), math.sin(a))
        o.append((c[0] + (r + width / 2) * u[0], c[1] + (r + width / 2) * u[1])); i.append((c[0] + (r - width / 2) * u[0], c[1] + (r - width / 2) * u[1]))
    return o + i[::-1]
def band(pts, width):
    """Polygon of constant width along a polyline (mitred joins)."""
    L, R = [], []; h = width / 2; n = len(pts)
    for i, p in enumerate(pts):
        d = []
        if i > 0: d.append((p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]))
        if i < n - 1: d.append((pts[i + 1][0] - p[0], pts[i + 1][1] - p[1]))
        u = [(x / math.hypot(x, y), y / math.hypot(x, y)) for x, y in d]
        nx, ny = -sum(v[1] for v in u), sum(v[0] for v in u); s = math.hypot(nx, ny) or 1; nx, ny = nx / s, ny / s
        cosv = max(0.35, nx * -u[0][1] + ny * u[0][0]); L.append((p[0] + nx * h / cosv, p[1] + ny * h / cosv)); R.append((p[0] - nx * h / cosv, p[1] - ny * h / cosv))
    return L + R[::-1]
def rot(pts, c, deg):
    a = math.radians(deg); return [(c[0] + (x - c[0]) * math.cos(a) - (y - c[1]) * math.sin(a), c[1] + (x - c[0]) * math.sin(a) + (y - c[1]) * math.cos(a)) for x, y in pts]
def bb(pts): return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
def parea(p): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2
def centroid(p): return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)


class Building:
    def __init__(s, path, dx=0.0, dy=0.0, bid=None):
        s.path = Path(path); s.p = json.loads(s.path.read_text()); s.dx, s.dy = dx, dy; s.id = bid or s.p["id"]; s.name = s.id.split("/")[-1]
        T = lambda q: (q[0] + dx, q[1] + dy)
        s.rooms = [[T(q) for q in r["poly_m"]] for r in s.p["floors"][0]["rooms"] if r["kind"] != "void"]
        s.room_ids = [r["id"] for r in s.p["floors"][0]["rooms"] if r["kind"] != "void"]
        s.doors = [{"id": o["id"], "at": T(o["at_xy"]), "n": o["normal"], "w": o["width_m"], "level": o["level"], "room": o["between"][0]} for o in s.p["openings"] if o["type"] == "door" and str(o["between"][1]).startswith("ext:")]
        s.roof = [[(q[0] + dx, q[1] + dy, q[2]) for q in f["pts3"]] for f in s.p["roof_faces"]]
        s.walls = [{**w, "a": T(w["a"]), "b": T(w["b"])} for w in s.p["walls"]]


class Garden:
    """gid: 'bm-l61/landscape/<slug>'. extent: (x0, y0, x1, y1) drawn area. arrival: a point on a firm surface."""
    def __init__(s, gid, name, buildings, extent, arrival, intent, authority, court_doors_ok=()):
        s.id, s.name, s.buildings, s.extent, s.arrival, s.intent, s.authority = gid, name, buildings, extent, arrival, intent, authority
        s.el, s.dest, s.review, s.geometry, s.inlays = [], [], [], [], []
        for b in buildings:
            for r_i, d in enumerate([d for d in b.doors if d["level"] == 0]):
                nx, ny = d["n"]; tx, ty = -ny, nx; hw = max(0.75, d["w"] / 2 + 0.15); a = d["at"]
                q = [(a[0] + tx * u + nx * v, a[1] + ty * u + ny * v) for u, v in ((-hw, 0.0), (hw, 0.0), (hw, 1.6), (-hw, 1.6))]
                s._add("paving", f"LD-{b.name}-{d['id']}", q, 0, 0, "limestone-paving", "Level landing", firm=True, auto=True)
        s.apron = True

    # -------------------------------------------------------------- element constructors
    def _add(s, kind, eid, poly, z0, z1, material, name="", **k):
        if any(e["id"] == eid for e in s.el): raise ValueError(f"duplicate element id {eid}")
        e = {"id": eid, "kind": kind, "name": name, "poly_m": [(round(x, 3), round(y, 3)) for x, y in poly], "z0_m": round(z0, 3), "z1_m": round(z1, 3), "material": material}
        for a, v in k.items():
            if v is not None: e[a] = v
        s.el.append(e); return e
    def paving(s, eid, poly, material="limestone-paving", name="Paving", **k): return s._add("paving", eid, poly, 0, 0, material, name, firm=material in FIRM, **k)
    def inlay(s, eid, circles, material="bronze joint 10 mm", name="Inlay"):
        """Pattern lines set flush in the paving: circles = [(centre, radius), ...]. No height, no obstacle."""
        s.inlays.append({"id": eid, "name": name, "material": material, "circles": [{"c_m": [round(c[0], 3), round(c[1], 3)], "r_m": round(r, 3)} for c, r in circles]})
    def path(s, eid, pts, width=1.8, material="stabilised-dg", name="Path", **k): return s._add("paving", eid, band(pts, width), 0, 0, material, name, firm=material in FIRM, width_m=width, centreline_m=[list(p) for p in pts], **k)
    def meadow(s, eid, poly, species="native-meadow", name="Meadow", **k): return s._add("meadow", eid, poly, 0, SPECIES[species][4], "soil", name, planting=[{"species": species, "cover": 1.0}], **k)
    def bed(s, eid, poly, plants, name="Planting bed", **k):
        """plants: {species: share of the bed (0-1)} at grade."""
        return s._add("bed", eid, poly, 0, max(SPECIES[p][4] for p in plants), "soil", name, planting=[{"species": p, "cover": c} for p, c in plants.items()], **k)
    def crop(s, eid, poly, species="annual-vegetables", row=0.75, angle=0, name="Crop bed", **k): return s._add("crop", eid, poly, 0, 0.3, "soil", name, planting=[{"species": species, "cover": 1.0}], row_m=row, row_angle_deg=angle, **k)
    def raised(s, eid, poly, plants, h=0.6, material="corten", name="Raised bed", **k): return s._add("raised-bed", eid, poly, 0, h, material, name, planting=[{"species": p, "cover": c} for p, c in plants.items()], **k)
    def hedge(s, eid, pts, species="coffeeberry", width=0.9, h=1.2, name="Hedge", **k): return s._add("hedge", eid, band(pts, width), 0, h, "soil", name, planting=[{"species": species, "cover": 1.0}], centreline_m=[list(p) for p in pts], **k)
    def water(s, eid, poly, depth=0.3, name="Water", kind="water", **k):
        if depth > 0.45: s.review.append(f"{eid}: water {depth} m deep; pool barrier and access lift to be designed")
        return s._add(kind, eid, poly, -depth, -0.05, "water", name, depth_m=depth, **k)
    def rill(s, eid, pts, width=0.3, depth=0.1, name="Rill", bridges=(), **k): return s._add("rill", eid, band(pts, width), -depth, -0.02, "water", name, centreline_m=[list(p) for p in pts], depth_m=depth, **k)
    def wall(s, eid, pts, h=0.9, t=0.4, material="limestone-wall", name="Wall", **k): return s._add("wall", eid, band(pts, t), 0, h, material, name, centreline_m=[list(p) for p in pts], thickness_m=t, **k)
    def seat(s, eid, poly, material="stone-seat", h=0.45, name="Bench", **k): return s._add("seat", eid, poly, 0, h, material, name, **k)
    def fire(s, eid, c, r=0.6, h=0.45, name="Fire bowl", **k):
        s.review.append(f"{eid}: outdoor fire feature subject to VCFD rules and red-flag closure"); return s._add("fire", eid, disc(c, r, 24), 0, h, "stone", name, **k)
    def structure(s, eid, poly, h=2.7, material="heavy-timber", name="Structure", **k): return s._add("structure", eid, poly, 0, h, material, name, **k)
    def compost(s, eid, poly, h=1.4, name="Compost bay", **k): return s._add("compost", eid, poly, 0, h, "block", name, **k)
    def trough(s, eid, poly, h=0.6, name="Trough", **k): return s._add("trough", eid, poly, 0, h, "stone", name, **k)
    def fence(s, eid, pts, h=1.35, material="timber-rail", name="Fence", **k): return s._add("fence", eid, band(pts, 0.12), 0, h, material, name, centreline_m=[list(p) for p in pts], **k)
    def yard(s, eid, poly, material="sand", name="Yard", **k): return s._add("yard", eid, poly, 0, 0, material, name, firm=False, **k)
    def pergola(s, eid, x0, y0, x1, y1, h=2.7, bay=3.0, material="heavy-timber", vine=False, name="Pergola", **k):
        """Open frame: posts are solid, the cover is overhead. Posts 0.15 m on bays of at most `bay`."""
        nx, ny = max(1, math.ceil((x1 - x0) / bay)), max(1, math.ceil((y1 - y0) / bay)); posts = []
        for i in range(nx + 1):
            for j in range(ny + 1):
                if i in (0, nx) or j in (0, ny):
                    if (j in (0, ny)) or (i in (0, nx)): posts.append((round(x0 + (x1 - x0) * i / nx, 3), round(y0 + (y1 - y0) * j / ny, 3)))
        posts = [p for p in posts if p[1] in (round(y0, 3), round(y1, 3))]
        return s._add("pergola", eid, rect(x0, y0, x1, y1), h - 0.25, h, material, name, posts_m=[list(p) for p in posts], post_m=0.15, planting=[{"species": "vine", "count": len(posts)}] if vine else None, **k)
    def tree(s, eid, c, species, court=False, name=None, **k):
        sp = SPECIES[species]; r = k.pop("crown", sp[3]); h = k.pop("height", sp[4])
        e = s._add("tree", eid, disc(c, r, 24), 0, h, "soil", name or sp[0], c_m=[round(c[0], 3), round(c[1], 3)], crown_r_m=r, height_m=h, planting=[{"species": species, "count": 1}], court=court or None, **k)
        if court: s.review.append(f"{eid}: court tree, crown within 3 m of the building; fire review and pruning plan")
        return e
    def orchard(s, prefix, poly, species, spacing=4.8, pattern="quincunx", skip=()):
        """Orchard trees on a square or quincunx (staggered) grid inside poly. species: one key or a list used by row."""
        x0, y0, x1, y1 = bb(poly); sp = [species] if isinstance(species, str) else list(species); out = []; j = 0; y = y0 + spacing / 2; dy = spacing * (math.sqrt(3) / 2 if pattern == "quincunx" else 1)
        P = np.array(poly, np.float32)
        while y <= y1 - spacing / 2 + 1e-6:
            x = x0 + spacing / 2 + (spacing / 2 if pattern == "quincunx" and j % 2 else 0)
            while x <= x1 - spacing / 2 + 1e-6:
                if cv2.pointPolygonTest(P, (float(x), float(y)), False) >= 0 and not any(math.hypot(x - a, y - b) < r for a, b, r in skip):
                    out.append(s.tree(f"{prefix}-{len(out) + 1:02d}", (x, y), sp[j % len(sp)], orchard=True))
                x += spacing
            y += dy; j += 1
        return out
    def destination(s, did, name, at, topic, verb="observe", text=""):
        """An educational or social stopping point on a firm surface. verb: observe | follow | gather | tend."""
        s.dest.append({"id": did, "name": name, "at_m": [round(at[0], 3), round(at[1], 3), 0.0], "topic": topic, "verb": verb, "text": text})
    def geo(s, principle, elements, measure): s.geometry.append({"principle": principle, "elements": elements, "measure": measure})

    # -------------------------------------------------------------- raster checks
    def _grid(s):
        x0, y0, x1, y1 = s.extent; s.nx, s.ny = int(round((x1 - x0) / CELL)), int(round((y1 - y0) / CELL)); return np.zeros((s.ny, s.nx), np.uint8)
    def _fill(s, m, poly, v=1):
        x0, y0 = s.extent[:2]; q = np.array([[(x - x0) / CELL - .5, (y - y0) / CELL - .5] for x, y in poly]); cv2.fillPoly(m, [np.round(q * 16).astype(np.int32)], int(v), shift=4); return m
    def _cell(s, p): return min(s.ny - 1, max(0, int((p[1] - s.extent[1]) / CELL))), min(s.nx - 1, max(0, int((p[0] - s.extent[0]) / CELL)))
    def masks(s):
        b = s._grid()
        for B in s.buildings:
            for r in B.rooms: s._fill(b, r)
        b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); s.b_raw = b
        k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(r / CELL)) + 1,) * 2)
        s.k = k; return b
    def check(s):
        err, warn = [], []; b = s.masks(); k = s.k; one = np.ones((3, 3), np.uint8)
        x0, y0, x1, y1 = s.extent
        for e in s.el:
            a = bb(e["poly_m"])
            if a[0] < x0 - .01 or a[1] < y0 - .01 or a[2] > x1 + .01 or a[3] > y1 + .01: err.append(f"{e['id']}: outside the drawn extent")
        z0 = cv2.dilate(b, k(ZONE0)) if b.any() else b; near = cv2.dilate(b, k(3.0)) if b.any() else b
        solid = s._grid(); firm = s._grid(); owner = {}
        if s.apron: firm |= z0
        landings = s._grid()
        for e in s.el:
            if e.get("auto"): s._fill(landings, e["poly_m"])
        lay = np.zeros((s.ny, s.nx), np.int32); ids = {}; ground = []; over = s._grid()
        for n, e in enumerate(s.el, 1):
            m = s._fill(s._grid(), e["poly_m"]); ids[n] = e["id"]; kd = e["kind"]
            if kd in ("meadow", "yard"):                      # ground layer: clipped by buildings, aprons and everything drawn on it
                ground.append((e, m)); continue
            over |= m if kd not in ("tree", "pergola") else 0
            if kd != "paving" and kd != "tree" and kd != "pergola":
                core = cv2.erode(m, one)
                ov = int((core & b).sum()) * CELL ** 2
                if ov > 0.05: err.append(f"{e['id']}: overlaps a building by {ov:.2f} m2")
                ol = int((core & landings).sum()) * CELL ** 2
                if kd in SOLID and ol > 0.05: err.append(f"{e['id']}: blocks a door landing ({ol:.2f} m2)")
            if kd == "tree":
                c = s._cell(e["c_m"])
                if b[c]: err.append(f"{e['id']}: trunk inside a building")
                if z0[c]: err.append(f"{e['id']}: trunk within {ZONE0} m of a wall")
                if (m & near).any() and not e.get("court"): err.append(f"{e['id']}: crown within 3.0 m of a building (declare court=True or move)")
                t = s._fill(s._grid(), disc(e["c_m"], 0.25, 12)); solid |= t
                if (lay[t > 0] > 0).any(): err.append(f"{e['id']}: trunk stands in {ids[int(lay[t > 0].max())]}")
                continue
            if kd == "pergola":
                for p in e["posts_m"]:
                    h = e["post_m"] / 2; t = s._fill(s._grid(), rect(p[0] - h, p[1] - h, p[0] + h, p[1] + h)); solid |= t
                    if (t & landings).any(): err.append(f"{e['id']}: post on a door landing")
                if e["material"] == "heavy-timber" and (m & z0).any(): warn.append(f"{e['id']}: timber pergola inside Zone 0; use steel or a listed assembly")
                continue
            if kd in COMBUSTIBLE_KIND and (cv2.erode(m, one) & cv2.erode(z0, one)).sum() * CELL ** 2 > 0.1: err.append(f"{e['id']}: planting or combustible within {ZONE0} m of a wall")
            if kd in SOLID:
                core = cv2.erode(m, one); hit = lay[core > 0]; hit = hit[hit > 0]
                if hit.size * CELL ** 2 > 0.03: err.append(f"{e['id']}: overlaps {ids[int(np.bincount(hit).argmax())]}")
                lay[m > 0] = n; solid |= m
            if e.get("firm"): firm |= m
            elif kd in ("bed", "crop"): e["_soft"] = True
        for i, (e, m) in enumerate(ground):                   # later ground layers win over earlier ones
            free = m & (1 - over) & (1 - z0)
            for _, m2 in ground[i + 1:]: free &= 1 - m2
            e["net_area_m2"] = round(float(free.sum()) * CELL ** 2, 1)
        soft = s._grid()
        for e in s.el:
            if e.pop("_soft", None): s._fill(soft, e["poly_m"])
        # paths drawn over meadow are firm; beds and crops drawn over paving are soft where declared later
        order = s._grid()
        for e in s.el:
            if e["kind"] in ("paving",): s._fill(order, e["poly_m"], 1 if e.get("firm") else 0)
            elif e["kind"] in ("bed", "crop"): s._fill(order, e["poly_m"], 0)
        firm = order | cv2.erode(z0, one) & (1 - soft) if s.apron else order
        s.free = cv2.erode(((firm > 0) & (solid == 0) & (b == 0)).astype(np.uint8), k(BODY_R), borderValue=0); s.firm, s.solid = firm, solid
        dist = s._flood(); s.routes = []
        def reach(name, pt, tol, kind):
            r = int(tol / CELL); i, j = s._cell(pt); w = dist[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1]; d = float(w.min()) if w.size else math.inf
            s.routes.append({"to": name, "kind": kind, "reached": math.isfinite(d), "walk_m": round(d, 1) if math.isfinite(d) else None})
            if not math.isfinite(d): err.append(f"{name}: no 0.915 m firm route from the arrival point")
        for B in s.buildings:
            for d in B.doors:
                if d["level"] == 0: reach(f"{B.name}:{d['id']}", (d["at"][0] + d["n"][0] * .9, d["at"][1] + d["n"][1] * .9), 0.4, "door")
                else: s.review.append(f"{B.name}:{d['id']}: exterior door on level {d['level']}; reached from grade only after siting")
        for d in s.dest: reach(d["id"], d["at_m"], 0.6, "destination")
        trees = [e for e in s.el if e["kind"] == "tree" and not e.get("orchard")]
        for i, a in enumerate(trees):
            for c in trees[i + 1:]:
                g = math.hypot(a["c_m"][0] - c["c_m"][0], a["c_m"][1] - c["c_m"][1]) - a["crown_r_m"] - c["crown_r_m"]
                if g < 3.0: warn.append(f"{a['id']} / {c['id']}: crowns {g:.1f} m apart (3.0 m design aim)")
        s.errors, s.warnings = err, warn; s.review = list(dict.fromkeys(s.review)); return err
    def _flood(s):
        D = np.full((s.ny, s.nx), np.inf); i0, j0 = s._cell(s.arrival); r = 6; w = np.argwhere(s.free[max(0, i0 - r):i0 + r + 1, max(0, j0 - r):j0 + r + 1])
        if not len(w): return D
        c = min(w.tolist(), key=lambda q: (q[0] - r) ** 2 + (q[1] - r) ** 2); st = (max(0, i0 - r) + c[0], max(0, j0 - r) + c[1]); D[st] = 0; h = [(0.0, st)]; F = s.free
        N = [(1, 0, CELL), (-1, 0, CELL), (0, 1, CELL), (0, -1, CELL)] + [(a, b_, CELL * 2 ** .5) for a in (1, -1) for b_ in (1, -1)]
        while h:
            d, (i, j) = heapq.heappop(h)
            if d > D[i, j]: continue
            for a, b_, c in N:
                u, v = i + a, j + b_
                if 0 <= u < s.ny and 0 <= v < s.nx and F[u, v] and d + c < D[u, v] - 1e-9: D[u, v] = d + c; heapq.heappush(h, (d + c, (u, v)))
        return D

    # -------------------------------------------------------------- schedules
    def planting(s):
        T = {}
        for e in s.el:
            A = e.get("net_area_m2") or parea(e["poly_m"])
            for p in e.get("planting") or []:
                sp = SPECIES[p["species"]]; t = T.setdefault(p["species"], {"species": p["species"], "common": sp[0], "botanical": sp[1], "form": sp[2], "origin": sp[5], "water_use_indicative": sp[6], "count": 0, "area_m2": 0.0, "note": sp[7]})
                if "count" in p: t["count"] += p["count"]
                else:
                    a = A * p["cover"]; t["area_m2"] += a
                    if sp[2] not in ("meadow", "crop"): t["count"] += max(1, round(a / (math.pi * sp[3] ** 2) * .8))
        return [dict(t, area_m2=round(t["area_m2"], 1)) for t in sorted(T.values(), key=lambda t: (t["form"], t["common"]))]
    def materials(s):
        T = {}
        for e in s.el:
            if e["kind"] in ("tree", "bed", "meadow", "crop", "hedge"): continue
            t = T.setdefault((e["kind"], e["material"]), {"kind": e["kind"], "material": e["material"], "specification": MATERIAL[e["material"]], "elements": 0, "plan_area_m2": 0.0, "volume_m3": 0.0})
            A = e.get("net_area_m2") or parea(e["poly_m"]); t["elements"] += 1; t["plan_area_m2"] += A
            if e["kind"] in ("wall", "seat", "raised-bed", "water"): t["volume_m3"] += A * abs(e["z1_m"] - e["z0_m"])
        return [dict(t, plan_area_m2=round(t["plan_area_m2"], 1), volume_m3=round(t["volume_m3"], 1)) for t in T.values()]
    def record(s):
        els = []
        for e in s.el:
            g = {k: v for k, v in e.items() if not k.startswith("_")}; g["area_m2"] = round(parea(e["poly_m"]), 2); g["walkable"] = bool(e.get("firm")) or e["kind"] in ("meadow", "yard"); g["collider"] = e["kind"] in SOLID or e["kind"] == "tree"; g.pop("firm", None); g["accessible_surface"] = bool(e.get("firm")); els.append(g)
        return {"schema": "bm-arch-landscape/1", "revision": REV, "id": s.id, "name": s.name, "intent": s.intent, "authority": s.authority,
                "status": "concept design for review; not approved, placed, permitted or engineered",
                "frame": "package or estate local, m, Z up, front = -Y; glTF = (x, z, -y); not georeferenced; level ground assumed", "extent_m": list(s.extent), "arrival_m": [*s.arrival, 0.0],
                "buildings": [{"id": b.id, "production": str(b.path.relative_to(MP)), "offset_m": [round(b.dx, 3), round(b.dy, 3), 0.0]} for b in s.buildings],
                "elements": els, "inlays": s.inlays, "destinations": s.dest, "routes": s.routes, "geometry_language": s.geometry, "planting_schedule": s.planting(), "material_schedule": s.materials(),
                "zone0_apron": {"width_m": ZONE0, "material": "stabilised-dg", "rule": "non-combustible, unplanted band on every side of each building"},
                "checks": {"errors": s.errors, "warnings": s.warnings}, "review_items": s.review}


# ------------------------------------------------------------------ drawing
FILL = {"limestone-paving": "#e9e0cd", "stabilised-dg": "#ecd9b4", "brick": "#d9a58a", "permeable-paver": "#dcd8cf", "stone-setts": "#ded3bd", "timber-deck": "#cfab7d", "concrete-broom": "#dddbd6", "resin-gravel": "#e4d3ae", "gravel": "#e6e2d8", "sand": "#f1e4c0", "mulch": "#c9ab85"}
KFILL = {"meadow": "#dfe8c4", "bed": "#b9cf95", "crop": "#cfdca6", "raised-bed": "#a4c07e", "hedge": "#7f9f63", "water": "#a9d3d8", "rill": "#8fc6cd", "wall": "#8d8371", "seat": "#b89b6c", "fire": "#c8623a", "compost": "#8a6f4d", "trough": "#7fb4ba", "structure": "#b58f63", "fence": "#6e5a41", "yard": "#efe1bd", "screen": "#8d8371", "boulder": "#a9a294"}
TREE_FILL = {"California native": "#6f9a5b", "California native (desert)": "#8fae6d", "Mediterranean": "#9db089", "cultivated": "#8dbb63"}


def _bld(sh, g, soft=False):
    for b in g.buildings:
        for r in b.rooms: sh.poly(r, fill="#c9bda6" if not soft else "#efebe2", stroke="#8a7f6c", sw=0.1)
        for w in b.walls:
            if w["type"] == "exterior" and w["level"] == 0: sh.line(w["a"], w["b"], stroke="#4a4234", sw=max(.25, sh.L(w["thickness_m"])))
        for f in b.roof: sh.poly([(p[0], p[1]) for p in f], stroke="#7c7161", sw=0.08, dash="0.9,0.6")
        for d in b.doors:
            if d["level"] == 0: sh.circle(d["at"], 0.35, fill="#b5452a", stroke="none")


def _fake(g): return {"name": g.name, "id": g.id}


def _el(sh, e, line=False):
    k = e["kind"]; fl = FILL.get(e["material"], "#eee") if k == "paving" else KFILL.get(k, "#ddd")
    if line: fl = "none" if k in ("paving", "yard") else fl
    sh.poly(e["poly_m"], fill=fl, stroke="#7a705f" if k in SOLID else "#b3a88f", sw=0.16 if k in SOLID else 0.08)
    if k == "crop" and not line:
        x0, y0, x1, y1 = bb(e["poly_m"]); a = e.get("row_angle_deg", 0); st = e.get("row_m", .75)
        if len(e["poly_m"]) == 4:
            n = int(((y1 - y0) if a == 0 else (x1 - x0)) / st)
            for i in range(1, n): sh.line(*(((x0 + .1, y0 + i * st), (x1 - .1, y0 + i * st)) if a == 0 else ((x0 + i * st, y0 + .1), (x0 + i * st, y1 - .1))), stroke="#93a866", sw=0.1)


def plan(g):
    sh = E.Sheet("Garden and courtyard plan (levels from FFL L0; flat site assumed)", "L-102", _fake(g)); x0, y0, x1, y1 = g.extent; sh.fit(x0, y0, x1, y1)
    sh.poly(rect(*g.extent), fill="#f4f3e6", stroke="#c9c2b0", sw=0.15)
    for z in ("meadow", "yard"): [_el(sh, e) for e in g.el if e["kind"] == z]
    for b in g.buildings:
        for r in b.rooms: sh.poly(r, fill="#ecd9b4", stroke="#ecd9b4", sw=sh.L(3.0))
    for e in g.el:
        if e["kind"] not in ("meadow", "yard", "tree", "pergola"): _el(sh, e)
    for q in g.inlays: [sh.circle(c["c_m"], c["r_m"], stroke="#a8741c", sw=0.18) for c in q["circles"]]
    _bld(sh, g)
    for e in g.el:
        if e["kind"] == "pergola":
            a, b_, c, d = bb(e["poly_m"]); sh.poly(e["poly_m"], fill="#e2cda6", stroke="#7a5f3a", sw=0.2, op=0.75); n = max(2, int((c - a) / .6)); [sh.line((a + (c - a) * i / n, b_), (a + (c - a) * i / n, d), stroke="#7a5f3a", sw=0.12) for i in range(n + 1)]
            for p in e["posts_m"]: sh.poly(rect(p[0] - .1, p[1] - .1, p[0] + .1, p[1] + .1), fill="#4a3820", stroke="none")
    for e in g.el:
        if e["kind"] == "tree":
            sp = SPECIES[e["planting"][0]["species"]]; x, y = sh.P(*e["c_m"]); r = sh.L(e["crown_r_m"]); f = TREE_FILL.get(sp[5], "#8dbb63")
            sh.body.append(f'<g><circle cx="{x + r * .12:.2f}" cy="{y + r * .14:.2f}" r="{r:.2f}" fill="#3b4a2c" opacity="0.16"/><circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{f}" opacity="0.8" stroke="#4d6b3c" stroke-width="0.12"/>'
                           + "".join(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{x + r * .8 * math.cos(q):.2f}" y2="{y + r * .8 * math.sin(q):.2f}" stroke="#4d6b3c" stroke-width="0.08"/>' for q in (0.3, 1.35, 2.4, 3.45, 4.5, 5.55)) + f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.35" fill="#4a3820"/></g>')
    sh.circle(g.arrival, 0.5, fill="#7b5ea7", stroke="none"); sh.text((g.arrival[0], g.arrival[1] - 1.6), "ARRIVAL", 1.7, fill="#5a4085", weight="bold")
    for n, d in enumerate(g.dest, 1):
        x, y = sh.P(*d["at_m"][:2]); sh.body.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.1" fill="#fff" stroke="#b5452a" stroke-width="0.4"/><text x="{x:.2f}" y="{y + .75:.2f}" font-size="2.2" font-weight="bold" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" fill="#b5452a">{n}</text>')
    for b in g.buildings:
        c = centroid([q for r in b.rooms for q in r]); sh.text(c, (b.p["identity"].get("founder_name") or b.name).split(" (")[0][:26] if len(g.buildings) == 1 else b.name, 2.2, weight="bold")
    sh.dim((x0, y0), (x1, y0), -1.2); 
    for n, d in enumerate(g.dest[:16], 1): sh.text((12, 14 + (n - 1) * 3.5), f"{n}  {d['name']}", 2.1, anchor="start", model=False)
    kinds = {}
    [kinds.setdefault(e["material"], 1) for e in g.el if e["kind"] == "paving"]
    for i, m in enumerate(list(kinds)[:7]):
        yy = 14 + i * 4; sh.body.append(f'<rect x="352" y="{yy - 2.4}" width="5" height="2.8" fill="{FILL.get(m, "#eee")}" stroke="#777" stroke-width="0.1"/>'); sh.text((359, yy), m.replace("-", " "), 2.0, anchor="start", model=False)
    fr = sum(1 for r in g.routes if r["reached"]); notes = [g.intent[:150], f"Checked: {fr} of {len(g.routes)} ground-floor doors and destinations reached from the arrival point on a firm route at least 0.915 m wide.",
        "Tan band round each building: 1.5 m non-combustible apron (Zone 0 design rule). Red dots: ground-floor doors. Numbers: destinations.", "Local frame, not georeferenced. Slope, oak drip lines, creek setbacks, water supply and VCFD zones are applied at placement."]
    return sh, notes


def planting_plan(g):
    sh = E.Sheet("Planting and materials plan with schedules", "L-103", _fake(g)); sh.fit(*g.extent, area=(8, 8, 262, 250)); _z = [e for e in g.el if e["kind"] in ("meadow", "yard")]
    for e in _z: _el(sh, e)
    for e in g.el:
        if e not in _z and e["kind"] not in ("tree", "pergola"): _el(sh, e, line=e["kind"] == "paving")
    _bld(sh, g, soft=True)
    for e in g.el:
        if e["kind"] == "tree": sh.circle(e["c_m"], e["crown_r_m"], stroke="#4d6b3c", sw=0.2); sh.circle(e["c_m"], 0.2, fill="#4a3820", stroke="none")
    ps = g.planting(); key = {p["species"]: i + 1 for i, p in enumerate(ps)}
    for e in g.el:
        if not e.get("planting") or (e.get("orchard") and not e["id"].endswith("-01")): continue
        c = e.get("c_m") or centroid(e["poly_m"]); lab = "/".join(str(key[p["species"]]) for p in e["planting"]); sh.text((c[0], c[1] - .3), lab, 1.7, fill="#23391a", weight="bold")
    X = 268; y = 14; T = lambda x, yy, t, sz=1.9, w="normal": sh.text((x, yy), t, sz, anchor="start", model=False, weight=w)
    T(X, y, "PLANTING SCHEDULE", 2.6, "bold"); y += 4
    for i, p in enumerate(ps):
        q = (f"{p['count']} no." if p["count"] else "") + (("  " if p["count"] else "") + f"{p['area_m2']:.0f} m²" if p["area_m2"] else ""); T(X, y, f"{key[p['species']]}", w="bold"); T(X + 6, y, p["common"][:34]); T(X + 52, y, p["botanical"][:44], 1.7); T(X + 108, y, q, 1.7); T(X + 132, y, p["water_use_indicative"], 1.7); y += 3.3
    y += 3; T(X, y, "MATERIAL SCHEDULE", 2.6, "bold"); y += 4
    for m in g.materials():
        if y > 247: break
        T(X, y, m["kind"], w="bold"); T(X + 20, y, m["specification"][:72], 1.7); T(X + 118, y, f"{m['plan_area_m2']:.0f} m²", 1.7); y += 3.3
    return sh, ["Counts are indicative, from bed area and mature spread at 80 % cover. Water use is indicative; confirm with WUCOLS for the site.", "Native, fire-wise and food species only. Mow meadow before fire season; keep crowns pruned up and dead wood out.",
                "Quantities are plan quantities for review, not a bill of materials.", "No medicinal or energetic effect is claimed for any plant or layout."]


def _cut(poly, axis, c):
    o = 1 - axis; xs = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[o] > c) != (b[o] > c): xs.append(a[axis] + (b[axis] - a[axis]) * (c - a[o]) / (b[o] - a[o]))
    xs.sort(); return list(zip(xs[::2], xs[1::2]))


def section(g, axis=0, c=0.0):
    """axis 0: cut along X at y = c, looking to +Y. axis 1: cut along Y at x = c, looking to +X."""
    sh = E.Sheet(f"Garden section {'X' if axis == 0 else 'Y'}-{'X' if axis == 0 else 'Y'} at {'y' if axis == 0 else 'x'} = {c:.1f} m", "L-401", _fake(g)); x0, x1 = g.extent[axis], g.extent[axis + 2]; o = 1 - axis
    top = max([b.p["envelope"]["top_m"] for b in g.buildings] + [e.get("height_m", 3) for e in g.el if e["kind"] == "tree"] + [5]); sh.fit(x0, -2.0, x1, top + 1)
    for b in g.buildings:
        for f in b.roof:
            if max(p[o] for p in f) > c: sh.poly([(p[axis], p[2]) for p in f], fill="#ddd4c2", stroke="#a79c88", sw=0.12)
        for w in b.walls:
            if w["type"] == "exterior" and min(w["a"][o], w["b"][o]) > c and abs(w["a"][axis] - w["b"][axis]) > .1: sh.poly([(w["a"][axis], w["z0_m"]), (w["b"][axis], w["z0_m"]), (w["b"][axis], w["z1_m"]), (w["a"][axis], w["z1_m"])], fill="#efe7d8", stroke="#a79c88", sw=0.12)
    T = sorted([e for e in g.el if e["kind"] == "tree" and -4 < e["c_m"][o] - c < 25], key=lambda e: -e["c_m"][o])
    for e in T:
        x = e["c_m"][axis]; r, h = e["crown_r_m"], e["height_m"]; far = min(1, max(0, (e["c_m"][o] - c) / 25)); cx, cy = sh.P(x, h * .62); sh.line((x, 0), (x, h * .5), stroke="#6b543a", sw=0.5); sh.body.append(f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{sh.L(r):.2f}" ry="{sh.L(h * .38):.2f}" fill="#7f9f63" opacity="{.85 - .5 * far:.2f}" stroke="#4d6b3c" stroke-width="0.12"/>')
    sh.poly([(x0, 0), (x1, 0), (x1, -1.6), (x0, -1.6)], fill="#cdb893", stroke="none")
    for b in g.buildings:
        for w in b.walls:
            for q in _cut(E.G and band([w["a"], w["b"]], max(.12, w["thickness_m"])), axis, c) if math.dist(w["a"], w["b"]) > .05 else []: sh.poly([(q[0], w["z0_m"]), (q[1], w["z0_m"]), (q[1], w["z1_m"]), (q[0], w["z1_m"])], fill="#333", stroke="#222", sw=0.15)
        for f in b.roof:
            pts = [(p[axis], p[2], p[o]) for p in f]; X = []
            for a, d in zip(pts, pts[1:] + pts[:1]):
                if (a[2] > c) != (d[2] > c): t = (c - a[2]) / (d[2] - a[2]); X.append((a[0] + (d[0] - a[0]) * t, a[1] + (d[1] - a[1]) * t))
            for i in range(0, len(X) - 1, 2): sh.line(X[i], X[i + 1], stroke="#222", sw=0.7)
        for r in b.rooms:
            for q in _cut(r, axis, c): sh.poly([(q[0], -.3), (q[1], -.3), (q[1], 0), (q[0], 0)], fill="#8f8674", stroke="#333", sw=0.15)
    used = []
    for e in g.el:
        if e["kind"] in ("tree", "meadow", "yard"): continue
        for q in _cut(e["poly_m"], axis, c):
            z0, z1 = e["z0_m"], e["z1_m"]; z0, z1 = (z0 - .1, z1) if e["kind"] == "paving" else (z0, z1); fl = FILL.get(e["material"], "#ddd") if e["kind"] == "paving" else KFILL.get(e["kind"], "#ddd"); sh.poly([(q[0], z0), (q[1], z0), (q[1], z1), (q[0], z1)], fill=fl, stroke="#444", sw=0.15)
            if e["kind"] == "pergola": [sh.line((x, 0), (x, z0), stroke="#7a5f3a", sw=0.5) for x in (q[0] + .1, q[1] - .1)]
            m = (q[0] + q[1]) / 2; w = sh.scale / 1000 * 15
            if e["name"] and not e.get("auto") and q[1] - q[0] > sh.scale / 1000 * 6 and all(abs(m - u) > w for u in used): used.append(m); x, y = sh.P((q[0] + q[1]) / 2, -1.9); sh.text((x, y + 1), e["name"][:22], 1.6, model=False)
    sh.line((x0, 0), (x1, 0), stroke="#222", sw=0.35)
    for px in (x0 + 2, x1 - 2):                                  # 1.7 m scale figures
        sh.poly([(px - .2, 0), (px + .2, 0), (px + .15, 1.45), (px - .15, 1.45)], fill="#6a6a6a", stroke="none"); sh.circle((px, 1.58), .12, fill="#6a6a6a", stroke="none")
    return sh, ["Cut elements in full tone; buildings and trees beyond the cut lighter. Grey figures 1.70 m.", "Level ground is a drawing assumption: real grades, drainage and retaining follow the site survey.", "Water depths and wall heights as in production-landscape-l61.json.", ""]


def dxf(g):
    d = E.DXF()
    for b in g.buildings:
        for r in b.rooms: d.poly(r, "A-BLDG-ROOM")
        for f in b.roof: d.poly([(p[0], p[1]) for p in f], "A-ROOF")
    for e in g.el:
        L = "L-" + e["kind"].upper()
        if e["kind"] == "tree": d.circle(e["c_m"], e["crown_r_m"], "L-TREE-CROWN"); d.circle(e["c_m"], .15, "L-TREE-TRUNK")
        else: d.poly(e["poly_m"], L)
        for p in e.get("posts_m", []): d.poly(rect(p[0] - .075, p[1] - .075, p[0] + .075, p[1] + .075), "L-POST")
        if not e.get("auto") and not e.get("orchard"): c = e.get("c_m") or centroid(e["poly_m"]); d.text(c, e["id"], .25, "L-ANNO-ID")
    for q in g.inlays: [d.circle(c["c_m"], c["r_m"], "L-INLAY") for c in q["circles"]]
    for q in g.dest: d.circle(q["at_m"][:2], .3, "L-DESTINATION"); d.text((q["at_m"][0] + .4, q["at_m"][1]), q["name"], .3, "L-DESTINATION")
    return d.dumps()


def build(g, outdir, cut=(0, 0.0), src="gardens_l61"):
    g.check(); outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True); E.REV = REV; rec = g.record(); (outdir / "production-landscape-l61.json").write_text(json.dumps(rec, indent=1))
    for n, (sh, notes) in (("L-102", plan(g)), ("L-103", planting_plan(g)), ("L-401", section(g, *cut))): (outdir / f"{n}.svg").write_text(sh.svg(notes, src))
    (outdir / "landscape.dxf").write_text(dxf(g))
    for n, rows in (("schedule-planting", rec["planting_schedule"]), ("schedule-materials", rec["material_schedule"])):
        with open(outdir / f"{n}.csv", "w", newline="") as f:
            if rows: w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    return rec


def estate(slug): return Building(MP / "l60" / "drawings" / "estates" / slug / "house" / "production-l60.json")
def package(slug):
    """Every building instance of an existing package at its V46 / L58 package offset (origin = footprint centre)."""
    sys.path.insert(0, str(MP / "l59")); import build_all_l59 as B59
    idx = {i: t for t in json.loads((MP / "l60" / "index-l60.json").read_text())["existing_types"] if not t["alternative"] for i in t["instances"]}; out = []
    p = next(p for p, _ in B59.packages() if p["id"].split("/")[-1] == slug)
    for b in p["buildings"]:
        f = bb(b["footprint_package_xy"]); path = MP / "l60" / idx[b["id"]]["production"]; B = Building(path, 0, 0, b["id"])
        dx, dy = (0.0, 0.0) if b["id"].startswith("bm-l58") else ((f[0] + f[2]) / 2 if b["id"].split("/")[-1] != "hay-barn" else f[0] + B.p["envelope"]["W_m"] / 2, f[3] - B.p["envelope"]["D_m"] / 2); out.append(Building(path, dx, dy, b["id"]))
    return out
