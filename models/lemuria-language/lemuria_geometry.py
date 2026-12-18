"""L58 Lemuria architectural language: reproducible geometric constructions and proportion analysis.

Everything here is plain mathematics (Python standard library only). Every construction is a pure
function of named parameters and returns drawing primitives, so any consumer (the drawing engine,
Blender via Codex, the twin, a CAD import) can rebuild the same geometry from the parameters.

Primitive vocabulary (package/building local frame, metres, Z up):
  {"t": "circle",   "c": [x, y], "r": r}
  {"t": "poly",     "pts": [[x, y], ...], "closed": bool}
  {"t": "arc",      "c": [x, y], "r": r, "a0": deg, "a1": deg}      counter-clockwise from a0 to a1
  {"t": "text",     "at": [x, y], "s": str}

What this module does NOT claim: no energetic, healing or physiological effect is attributed to any
geometry. The geometry is used for what it can be shown to do: proportion, modular coordination,
structural regularity, wayfinding, solar orientation and recognisable identity. Cultural origins
are recorded in LANGUAGE["cultural_notes"]; sacred or ceremonial use of any form on the ranch stays
with the tribal consultation process (AB 52 / SB 18).
"""
from __future__ import annotations
import math

PHI = (1 + 5 ** 0.5) / 2
MODULE = 0.6                      # Fibonacci module F, metres
FIB = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
CANONICAL = {"1:1": 1.0, "1:sqrt2": 2 ** 0.5, "1:phi": PHI, "1:sqrt3": 3 ** 0.5, "1:2": 2.0,
             "1:phi^2": PHI ** 2, "1:sqrt5": 5 ** 0.5, "1:3": 3.0}
SITE_LATITUDE_DEG = 34.45         # Upper Ojai, approximate; replace with the surveyed pad latitude
OBLIQUITY_DEG = 23.44


def fib_dims(limit=60.0):
    """Preferred dimensions: MODULE x Fibonacci numbers (0.6, 1.2, 1.8, 3.0, 4.8, 7.8, 12.6, 20.4, 33.0 m)."""
    return [round(MODULE * f, 3) for f in FIB if MODULE * f <= limit]


def phi_series(base, n=8):
    """Golden series base * phi^k, k = -2..n-3 (each term is the sum of the two before it)."""
    return [round(base * PHI ** k, 3) for k in range(-2, n - 2)]


# ------------------------------------------------------------------ constructions
def circle(c, r):
    return {"t": "circle", "c": [round(c[0], 4), round(c[1], 4)], "r": round(r, 4)}


def poly(pts, closed=True):
    return {"t": "poly", "pts": [[round(x, 4), round(y, 4)] for x, y in pts], "closed": closed}


def regular_polygon(n, R, c=(0.0, 0.0), rot_deg=0.0):
    """Vertices of a regular n-gon with circumradius R. rot_deg rotates the first vertex from +X."""
    return [(c[0] + R * math.cos(math.radians(rot_deg + 360 * k / n)),
             c[1] + R * math.sin(math.radians(rot_deg + 360 * k / n))) for k in range(n)]


def polygon_circumradius(n, side):
    return side / (2 * math.sin(math.pi / n))


def polygon_area(pts):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2


def vesica(c, r, axis_deg=0.0):
    """Vesica piscis: two circles of radius r whose centres are r apart on the axis.
    Returns the circles, the lens (as two arcs) and its key dimensions (width r, height r*sqrt3)."""
    ax = math.radians(axis_deg); dx, dy = math.cos(ax) * r / 2, math.sin(ax) * r / 2
    c1, c2 = (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy)
    return {"primitives": [circle(c1, r), circle(c2, r),
                           {"t": "arc", "c": list(c1), "r": r, "a0": axis_deg - 60, "a1": axis_deg + 60},
                           {"t": "arc", "c": list(c2), "r": r, "a0": axis_deg + 120, "a1": axis_deg + 240}],
            "lens_width_m": round(r, 4), "lens_height_m": round(r * 3 ** 0.5, 4), "ratio": "1:sqrt3"}


def seed_of_life(c, r, rot_deg=90.0):
    """Seven circles of radius r: one centre and six on its circumference, 60 degrees apart.
    The six outer centres are the vertices of a hexagon of side r: the same lattice as hexagonal
    modular architecture (centres double as hex-cell centres when the cell side = r / sqrt3)."""
    centres = [tuple(c)] + regular_polygon(6, r, c, rot_deg)
    return {"centres": [[round(x, 4), round(y, 4)] for x, y in centres], "primitives": [circle(p, r) for p in centres]}


def flower_of_life(c, r, rings=2, rot_deg=90.0):
    """Circles of radius r centred on the triangular lattice of spacing r, within `rings` of the centre (19 for rings=2),
    plus the bounding circle of radius (rings + 1) * r."""
    a = math.radians(rot_deg); e1 = (math.cos(a) * r, math.sin(a) * r); e2 = (math.cos(a + math.pi / 3) * r, math.sin(a + math.pi / 3) * r)
    cs = []
    for i in range(-rings, rings + 1):
        for j in range(-rings, rings + 1):
            if max(abs(i), abs(j), abs(i + j)) <= rings: cs.append((c[0] + i * e1[0] + j * e2[0], c[1] + i * e1[1] + j * e2[1]))
    return {"centres": [[round(x, 4), round(y, 4)] for x, y in cs], "primitives": [circle(p, r) for p in cs] + [circle(c, (rings + 1) * r)]}


def hex_cells(c, side, rings=1, rot_deg=0.0):
    """Hexagonal cells of a given side on a hex lattice (rings=1 -> 7 cells, 2 -> 19). Flat-top when rot_deg = 0.
    Cell centres are a seed/flower-of-life lattice of spacing side*sqrt3."""
    d = side * 3 ** 0.5; out = []
    a = math.radians(rot_deg + 30)
    e1 = (math.cos(a) * d, math.sin(a) * d); e2 = (math.cos(a + math.pi / 3) * d, math.sin(a + math.pi / 3) * d)
    for i in range(-rings, rings + 1):
        for j in range(-rings, rings + 1):
            if max(abs(i), abs(j), abs(i + j)) <= rings:
                p = (c[0] + i * e1[0] + j * e2[0], c[1] + i * e1[1] + j * e2[1])
                out.append({"ij": [i, j], "centre": [round(p[0], 4), round(p[1], 4)], "pts": [[round(x, 4), round(y, 4)] for x, y in regular_polygon(6, side, p, rot_deg)]})
    return out


def octagon_from_square(c, s):
    """Octagon cut from a square of side s (the classic 'sacred cut' octagon): side = s / (1 + sqrt2)."""
    side = s / (1 + 2 ** 0.5); R = polygon_circumradius(8, side)
    return {"side_m": round(side, 4), "circumradius_m": round(R, 4), "pts": [[round(x, 4), round(y, 4)] for x, y in regular_polygon(8, R, c, 22.5)]}


def golden_rectangle(c, short, vertical=False):
    """Golden rectangle short x short*phi with its whirling-square subdivision and quarter-circle spiral (8 turns)."""
    W, D = (short, short * PHI) if vertical else (short * PHI, short)
    x0, y0 = c[0] - W / 2, c[1] - D / 2
    prims = [poly([(x0, y0), (x0 + W, y0), (x0 + W, y0 + D), (x0, y0 + D)])]
    x, y, w, h = x0, y0, W, D
    for k in range(8):  # cut a square from the left, bottom, right, top in turn
        if k % 4 == 0: s = h; prims.append(poly([(x + s, y), (x + s, y + h)], False)); prims.append({"t": "arc", "c": [x + s, y], "r": s, "a0": 90, "a1": 180}); x += s; w -= s
        elif k % 4 == 1: s = w; prims.append(poly([(x, y + h - s), (x + w, y + h - s)], False)); prims.append({"t": "arc", "c": [x, y + h - s], "r": s, "a0": 0, "a1": 90}); h -= s
        elif k % 4 == 2: s = h; prims.append(poly([(x + w - s, y), (x + w - s, y + h)], False)); prims.append({"t": "arc", "c": [x + w - s, y + h], "r": s, "a0": 270, "a1": 360}); w -= s
        else: s = w; prims.append(poly([(x, y + s), (x + w, y + s)], False)); prims.append({"t": "arc", "c": [x + w, y + s], "r": s, "a0": 180, "a1": 270}); y += s; h -= s
    return {"W": round(W, 4), "D": round(D, 4), "primitives": prims}


def mandala(c, radii, spokes, petals=0, rot_deg=0.0):
    """Mandala landscape: concentric rings at `radii`, `spokes` radial paths, optional vesica petals on the
    innermost ring. Used for courts, garden rooms and arrival plazas (radial circulation)."""
    prims = [circle(c, r) for r in radii]
    for k in range(spokes):
        a = math.radians(rot_deg + 360 * k / spokes)
        prims.append(poly([(c[0] + radii[0] * math.cos(a), c[1] + radii[0] * math.sin(a)), (c[0] + radii[-1] * math.cos(a), c[1] + radii[-1] * math.sin(a))], False))
    if petals:
        r = radii[0]
        for k in range(petals):
            a = rot_deg + 360 * k / petals; p = (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))
            prims.append({"t": "arc", "c": [round(p[0], 4), round(p[1], 4)], "r": r, "a0": a + 120, "a1": a + 240})
    return {"radii": radii, "spokes": spokes, "petals": petals, "primitives": prims}


# ------------------------------------------------------------------ analysis
def nearest_ratio(a, b):
    """Nearest canonical proportion of a rectangle a x b and the deviation in percent."""
    r = max(a, b) / min(a, b)
    name, v = min(CANONICAL.items(), key=lambda kv: abs(kv[1] - r))
    return {"ratio": round(r, 4), "nearest": name, "deviation_pct": round(100 * (r / v - 1), 2)}


def on_module(v, module=MODULE, tol=0.05):
    return abs(v / module - round(v / module)) * module <= tol


def regulating_lines(x0, y0, x1, y1):
    """Golden sections, diagonals and end squares of a rectangle: the regulating lines a plan is tested against."""
    W, D = x1 - x0, y1 - y0; L = max(W, D); horiz = W >= D; out = {"diagonals": [poly([(x0, y0), (x1, y1)], False), poly([(x0, y1), (x1, y0)], False)]}
    g = [L / PHI, L - L / PHI]
    out["golden_cuts_m"] = [round(v, 3) for v in g]
    out["golden_lines"] = [poly([(x0 + v, y0), (x0 + v, y1)], False) if horiz else poly([(x0, y0 + v), (x1, y0 + v)], False) for v in g]
    s = min(W, D)
    out["end_squares"] = [poly([(x0, y0), (x0 + s, y0), (x0 + s, y1), (x0, y1)]), poly([(x1 - s, y0), (x1, y0), (x1, y1), (x1 - s, y1)])] if horiz else \
                         [poly([(x0, y0), (x1, y0), (x1, y0 + s), (x0, y0 + s)]), poly([(x0, y1 - s), (x1, y1 - s), (x1, y1), (x0, y1)])]
    return out


def plan_harmony(rooms_rects, bbox, tol=0.3):
    """Report how a rectangular plan relates to its regulating lines. Descriptive only; no score is a quality claim.
    rooms_rects: [(x0, y0, x1, y1)]; bbox: (x0, y0, x1, y1) of the level."""
    x0, y0, x1, y1 = bbox; W, D = x1 - x0, y1 - y0; horiz = W >= D
    cuts = [x0 + v for v in regulating_lines(*bbox)["golden_cuts_m"]] if horiz else [y0 + v for v in regulating_lines(*bbox)["golden_cuts_m"]]
    walls = sorted({round(v, 3) for r in rooms_rects for v in ((r[0], r[2]) if horiz else (r[1], r[3]))} - {round(x0 if horiz else y0, 3), round(x1 if horiz else y1, 3)})
    hits = [c for c in cuts if any(abs(c - w) <= tol for w in walls)]
    dims = [d for r in rooms_rects for d in (r[2] - r[0], r[3] - r[1])]
    return {"envelope": nearest_ratio(W, D), "partitions_on_golden_cuts": f"{len(hits)}/{len(cuts)}",
            "room_dims_on_0.6m_module_pct": round(100 * sum(on_module(d) for d in dims) / max(1, len(dims)), 1),
            "rooms_near_canonical_ratio": sum(1 for r in rooms_rects if abs(nearest_ratio(r[2] - r[0], r[3] - r[1])["deviation_pct"]) <= 3)}


# ------------------------------------------------------------------ solar
def noon_altitudes(lat=SITE_LATITUDE_DEG):
    return {"summer_solstice": round(90 - lat + OBLIQUITY_DEG, 2), "equinox": round(90 - lat, 2), "winter_solstice": round(90 - lat - OBLIQUITY_DEG, 2)}


def south_overhang(window_head_above_sill_m, gap_above_head_m=0.3, lat=SITE_LATITUDE_DEG):
    """Fixed overhang for equator-facing glazing: full shade of the window at summer-solstice noon,
    and the share of the window in sun at winter-solstice noon. Geometry only; annual performance needs modelling."""
    alt = noon_altitudes(lat); hs, hw = math.radians(alt["summer_solstice"]), math.radians(alt["winter_solstice"])
    depth = (window_head_above_sill_m + gap_above_head_m) / math.tan(hs)
    shaded_winter = max(0.0, depth * math.tan(hw) - gap_above_head_m)
    return {"overhang_depth_m": round(depth, 3), "winter_noon_sunlit_fraction": round(max(0.0, 1 - shaded_winter / window_head_above_sill_m), 3), "noon_altitudes_deg": alt}


def sun_position(day_of_year, hour_solar, lat=SITE_LATITUDE_DEG):
    """Approximate solar altitude and azimuth (deg, azimuth from north, clockwise) at local solar time."""
    dec = math.radians(OBLIQUITY_DEG) * math.sin(math.radians(360 * (284 + day_of_year) / 365))
    h = math.radians(15 * (hour_solar - 12)); la = math.radians(lat)
    alt = math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(h))
    az = math.degrees(math.atan2(math.sin(h), math.cos(h) * math.sin(la) - math.tan(dec) * math.cos(la))) + 180
    return round(math.degrees(alt), 2), round(az % 360, 2)


LANGUAGE = {
    "schema": "lemuria-language/1",
    "revision": "L58",
    "principles": [
        "Geometry organises: plans, structure, circulation and landscape are set out from the constructions below, not applied as ornament.",
        "One module: dimensions are multiples of the 0.6 m Fibonacci module wherever accessibility, structure or code allow; accessibility minimums always win.",
        "Proportion families: 1:1, 1:sqrt2, 1:phi, 1:sqrt3 (vesica), 1:2 for rooms and envelopes; the nearest family is recorded per room.",
        "Centred forms (hexagon, octagon, circle) are reserved for gathering, contemplation and healing rooms; daily and agricultural buildings stay linear and vernacular.",
        "Radial circulation at every gathering place: rings at Fibonacci radii, spokes at 6, 8 or 12.",
        "Thresholds are vesica gateways (opening width r, height r*sqrt3) on the solar axis where the site allows.",
        "Solar orientation first: long axis east-west, equator-facing glazing with fixed overhangs sized by south_overhang().",
        "Ground first: footprints follow the benches; buildings step with grade rather than levelling it; oaks keep their drip lines."],
    "module_m": MODULE, "fibonacci_dimensions_m": fib_dims(), "phi": PHI,
    "phi_series_from_module": phi_series(MODULE * 8),
    "archetypes": {
        "golden-bar": "linear building on a 1:phi or 1:phi^2 envelope; partitions on the golden cuts; farm, lodge and studio buildings",
        "hex-cluster": "rooms as hexagonal cells on the seed-of-life lattice; healing and treatment clusters around a shared skylit cell",
        "octagon-hall": "octagonal room cut from a square (side = s/(1+sqrt2)); council, assembly and teaching halls",
        "hex-pavilion": "single hexagonal room with a covered veranda ring and pyramidal roof with oculus; meditation",
        "radial-court": "mandala court with rings and spokes; arrival plazas, gardens, the Living Water promenade",
        "vesica-gate": "paired circles r apart; gateway, bridge and threshold geometry"},
    "solar": {"latitude_deg": SITE_LATITUDE_DEG, "noon_altitudes_deg": noon_altitudes()},
    "cultural_notes": [
        "Golden ratio and Fibonacci sequence: Greek mathematics (Euclid's extreme and mean ratio) and Fibonacci's Liber Abaci (1202), drawing on Indian mathematics; in architecture since Renaissance theory and 20th-century proportional systems.",
        "Vesica piscis, Seed and Flower of Life: overlapping-circle patterns found across Mesopotamian, Egyptian, Roman, Islamic, Christian and Asian ornament; the names 'Seed/Flower of Life' are modern (20th century).",
        "Mandala: Sanskrit term from Hindu and Buddhist traditions; used here only as a description of concentric radial geometry, not as a religious object.",
        "The ranch is Chumash land. No Chumash symbol, motif, ceremonial form or sacred-site reference is used or invented here; any such element, and the Temple and Indigenous Wisdom Center, wait for tribal consultation (AB 52 / SB 18)."],
    "claims_policy": "Design objectives only. No healing, energetic or physiological effect is claimed for any geometry; daylight, ventilation and comfort objectives require professional modelling.",
}
