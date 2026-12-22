"""L63-06: the 60 new concepts. Each builder sets out its geometry from a stated rule; the text says what it is.
All are concept designs: not placed, not permit-ready, not structurally certified."""
import math
from kit_l63 import gable_ends, PHI, reg_poly, circle, rect, rot_pts, move, offset_convex, pyramid_facets, frustum_facets, gable_facets, shed_facets, centroid
from plan_l63 import (Design, radial, hex_cells, golden_spiral, vesica, pavilion, fan, bar_roof, rect_rooms, clip_convex, sector,
                      x_pergola, x_seat_rings, x_ramp_helix, x_bench, x_deck, x_furnish, OUTSIDE, LEVEL_Z)

REG = []
R3 = math.sqrt(3); R2 = math.sqrt(2)


def concept(aid, name, cat, territory, function, **text):
    def wrap(fn):
        REG.append(dict(aid=aid, name=name, category=cat, territory=territory, function=function, build=fn, **text)); return fn
    return wrap


def links_to(D, hub, rooms, w=.915):
    for r in rooms: D.link(r, hub, w)


# ================================================================== 1. SACRED GEOMETRY RESIDENCES
@concept("L63-SG-01", "Octave Hearth House", "sacred_residence", "A",
         "Three-bedroom family residence around a lantern-lit hearth hall.",
         geometry="Regular octagon core (circumradius 4.5 m) inside a concentric octagon ring of R = 4.5·φ² = 11.78 m. The eight radial lines from the ring vertices to the core vertices make eight equal trapezoid wedges; two wedges, on the east-west axis, are left as covered terraces. The glazed lantern has a radius of 0.3 × the core radius (1.35 m).",
         exterior="Low ochre rammed-earth ring under a shallow zinc skirt roof, rising to a steeper zinc cone and a glazed lantern. Deep 0.9 m eaves on all eight faces.",
         interior="The hearth hall is 5.4 m to the ring of the cone, lit from the lantern; wedges open to it through 915 mm doors. Kitchen and study wedges are fully glazed to the south and west.",
         landscape="An octagonal natural swimming pool sits on the south axis 17 m out; the two covered terraces frame morning and evening outlooks. Oaks are kept 3 m clear of the eave line.",
         structure="Glulam rafters from a steel tension ring at the eaves to a compression ring under the lantern; rammed-earth ring walls 400 mm as shear walls; slab on grade.",
         materials=["rammed_earth", "zinc", "glass", "oak_floor", "lime", "cedar", "travertine", "water"],
         nearest="L58 octagonal council house (concept 34)", distinct="A dwelling with a φ² ring of private rooms, not an assembly room; different proportion and program.")
def sg01(D):
    ring = [("ENT", "Entry and boot room"), ("K", "Kitchen", "room", "glass"), None, ("B1", "Primary bedroom"), ("BA", "Bath"), ("B2", "Bedroom 2"), None, ("ST", "Study and bedroom 3", "room", "glass")]
    radial(D, 8, 4.5, 4.5 * PHI ** 2, ("HALL", "Hearth hall"), ring, h_core=5.4, roof_core="cone", lantern=.3, core_rise=3.2)
    links_to(D, "HALL", ["ENT", "K", "B1", "B2", "ST"]); D.link("BA", "B1"); D.link("ENT", OUTSIDE, 1.2)
    D.pools.append((reg_poly(8, 3.2, 0, -17.5, rot=22.5), 1.4)); D.trees += [(15, 9, 10, "oak"), (-14, 11, 9, "oak")]
    D.main = "HALL"


@concept("L63-SG-02", "Pentagram Court House", "sacred_residence", "A",
         "Courtyard residence for a family of five around an open pentagonal court.",
         geometry="Pentagonal court of circumradius 5.0 m, ring of five trapezoid rooms out to R = 5·φ² = 13.09 m, and five triangular garden points whose apexes lie on the pentagram drawn through the ring vertices. Every ratio between court, ring and star is φ.",
         exterior="Five pale lime-rendered wings with sedum roofs sloping inward to the court, so rain falls to a central rill; the star points are low planted gardens edged in limestone.",
         interior="Each wing is one room deep with glazing to the court and a narrow window to its garden point. The living wing is fully glazed on both sides.",
         landscape="Five garden points: kitchen herbs, cutting flowers, dry meadow, fruit and a quiet stone garden. Court planted with a single multi-trunk olive and permeable stone.",
         structure="Timber post-and-beam wings on rammed-earth end walls; inward-sloping green roofs on glulam joists to a perimeter court beam; court gutter sized for a 100-year storm.",
         materials=["lime", "sedum", "glulam", "glass", "oak_floor", "limestone", "travertine", "meadow"],
         nearest="Sacred Geometry Estate (nine-square mandala)", distinct="Five-fold court house with φ star rather than a square nine-square grid.")
def sg02(D):
    ring = [("ENT", "Entry and family room", "room", "glass"), ("K", "Kitchen and dining", "room", "glass"), ("B1", "Primary suite"), ("B2", "Children's rooms"), ("LIV", "Living room", "room", "glass")]
    C, O = radial(D, 5, 5.0, 5.0 * PHI ** 2, ("COURT", "Pentagonal court"), ring, h_ring=3.3, core_kind="court", core_floor="meadow", ring_roof_m="sedum", ring_rise=-.6, tips=5.0 * PHI, tip_kind="court")
    for a, b in (("ENT", "K"), ("K", "B1"), ("B1", "B2"), ("ENT", "LIV")): D.link(a, b)
    for r in ("ENT", "K", "LIV"): D.link(r, "COURT", 1.2, "glass")
    D.link("ENT", OUTSIDE, 1.2); D.trees.append((0, 0, 6, "olive")); D.main = "LIV"


@concept("L63-SG-03", "Honeycomb Court House", "sacred_residence", "B",
         "Four-bedroom home built from six hexagonal rooms around a hexagonal court.",
         geometry="Flower-of-life lattice: seven hexagons of side a = 4.2 m, centres √3·a = 7.27 m apart. The centre cell is the open court; the six petals are rooms that share exact edges, so every wall is one lattice edge.",
         exterior="Six cedar-and-earth hex pavilions, each with its own six-sided pyramid roof in patinated copper, stepping in height around the court.",
         interior="Every room is a 45.8 m² hexagon with a peak of 5.2 to 6.4 m; doors are on the lattice edges between neighbours, so circulation runs around the court without a corridor.",
         landscape="The court holds a shallow round reflecting basin and low thyme; the outer six faces each get a planted hexagonal bed of the same side.",
         structure="Six timber hex frames with a king-post at each apex, ring beams at plate height; shared walls are rammed earth 300 mm acting as cross bracing.",
         materials=["rammed_earth", "copper", "cedar", "glass", "oak_floor", "travertine", "lime"],
         nearest="L58 seed-of-life healing cluster (concept 33)", distinct="Residence of edge-sharing hexagons (one building) rather than seven separate circular pavilions for healing.")
def sg03(D):
    a = 4.2
    cells = [(0, 0, "COURT", "Hexagonal court", "court", 0, None),
             (0, -1, "LIV", "Living hall", "room", 3.6, 2.8), (1, -1, "K", "Kitchen and dining", "room", 3.4, 2.6), (1, 0, "B1", "Primary bedroom", "room", 3.2, 2.4),
             (0, 1, "B2", "Bedroom 2", "room", 3.0, 2.2), (-1, 1, "B3", "Bedroom 3 and bath", "room", 3.0, 2.2), (-1, 0, "ST", "Studio and bedroom 4", "room", 3.2, 2.4)]
    hex_cells(D, a, cells, roof_m="copper")
    for x, y in (("LIV", "K"), ("K", "B1"), ("B1", "B2"), ("B2", "B3"), ("B3", "ST"), ("ST", "LIV")): D.link(x, y)
    for r in ("LIV", "K", "B1"): D.link(r, "COURT", 1.2, "glass")
    D.link("LIV", OUTSIDE, 1.2); D.pools.append((circle(1.6, 0, 0, n=24), .35)); D.main = "LIV"


@concept("L63-SG-04", "Golden Spiral House", "sacred_residence", "M",
         "One-bedroom retreat for a couple, growing room by room along a golden spiral.",
         geometry="Whirling squares of side 1.5 m × Fibonacci (1, 1, 2, 3, 5, 8): 1.5, 1.5, 3, 4.5, 7.5, 12 m. Together they fill a 12 × 19.5 m rectangle, within 0.5 % of φ. Each room is one square; every shed roof turns 90° and climbs 0.45 m, so the roofline itself spirals.",
         exterior="Six cedar-clad volumes each a step higher than the last, under standing-seam zinc mono-pitches, ending in the tall great room facing the view.",
         interior="From a 1.5 m planted lightwell, the sequence is: WC, a 3 m bath, a 4.5 m entry and stair, a 7.5 m bedroom suite, then the 12 m great room, 5.25 m at its eave rising to 6.2 m.",
         landscape="The quarter-circle arcs of the spiral are paved in stabilised DG and continue past the house into the meadow as a walking path.",
         structure="Light timber frame on a stepped slab; each square is a braced box, so the spiral needs no transfer beams. Rammed-earth back wall to the great room for thermal mass.",
         materials=["cedar", "zinc", "glass", "oak_floor", "rammed_earth", "gravel", "lime"],
         nearest="Golden Solar Estate (sawtooth sun bar)", distinct="Square-by-square spiral of rising volumes, not a linear sawtooth.")
def sg04(D):
    names = [("LW", "Planted lightwell"), ("WC", "WC"), ("BA", "Bath"), ("ENT", "Entry"), ("B1", "Bedroom suite"), ("GR", "Great room")]
    sq = golden_spiral(D, 1.5, names, h0=3.0, step=.45, roof_m="zinc", kinds=["court", "room", "room", "room", "room", "room"])
    D.R("GR")["glass"] = True
    D.link("WC", "BA"); D.link("BA", "ENT"); D.link("ENT", "B1"); D.link("B1", "GR"); D.link("ENT", OUTSIDE, 1.2)
    D.trees += [(14, 6, 9, "oak")]; D.main = "GR"


def _vesica_rooms(D, r, names, h_side=3.4, h_lens=5.4, chord=None):
    left, lens, right = vesica(D, r, h_side=h_side, h_lens=h_lens)
    D.rooms = [x for x in D.rooms if x["id"] not in ("L", "R", "LENS")]
    chord = chord if chord is not None else r * .75
    big = 4 * r
    lens_c = clip_convex(lens, rect(-big, -chord, big, chord))
    D.room("LENS", "Lens hall", lens_c, h=h_lens, glass=True)
    for poly, (top, bot) in ((left, names["L"]), (right, names["R"])):
        for half, (rid, nm, gl) in ((rect(-big, 0, big, big), top), (rect(-big, -big, big, 0), bot)):
            D.room(rid, nm, clip_convex(poly, half), h=h_side, glass=gl)
    return left, lens_c, right


@concept("L63-SG-05", "Vesica House", "sacred_residence", "A",
         "Three-bedroom house of two circular wings joined by a lens-shaped hall.",
         geometry="Vesica piscis: two circles of r = 8 m, each through the other's centre. The lens between them is 13.86 m long (r·√3) and 8 m wide; the lens is cut square at y = ±6 m to give a 2.6 m glazed door at each end, and the crescents are halved on the east-west axis.",
         exterior="Two low earth-plastered crescents with living roofs, and between them a tall copper-roofed lens hall glazed at both ends, set on the north-south axis so it frames sunrise and sunset light through the sides.",
         interior="The lens hall is a 5.4 m high gathering room with a ridge along its length; the west crescent holds the primary suite and two bedrooms with a bath, the east crescent the kitchen and dining and a studio.",
         landscape="The crescents' living roofs come down to grade on the north as meadow; the lens opens south to a terrace and a lens-shaped pool on the same geometry at half size.",
         structure="Curved rammed-earth crescent walls (radius 8 m, stable in plan) carry green roofs on radial glulam joists; the lens is a ridge-beam and rafter roof on two curved glulam plates.",
         materials=["cob", "sedum", "copper", "glass", "glulam", "oak_floor", "rammed_earth", "water"],
         nearest="Earth Sanctuary (earth-sheltered crescent)", distinct="Two equal circles and a lens hall; a symmetric figure, not one crescent.")
def sg05(D):
    names = {"L": [("B1", "Primary bedroom and bath", False), ("B2", "Bedrooms 2 and 3, bath", False)],
             "R": [("K", "Kitchen and dining", True), ("ST", "Studio", True)]}
    _vesica_rooms(D, 8.0, names, chord=6.0)
    for r in ("B1", "B2", "K", "ST"): D.link(r, "LENS", 1.0)
    D.link("LENS", OUTSIDE, 1.5, "glass", at=(0, -6.0)); D.link("LENS", OUTSIDE, 1.5, "glass", at=(0, 6.0)); D.link("K", OUTSIDE, 1.0)
    lens_s = [(x * .5, y * .5 - 12.5) for x, y in rot_pts(D.R("LENS")["poly"], 90)]
    D.pools.append((lens_s, 1.2)); D.main = "LENS"


@concept("L63-SG-06", "Sun Wheel House", "sacred_residence", "A",
         "Four-bedroom house around a domed atrium with an oculus.",
         geometry="Twelve-fold radial plan: dodecagon atrium (circumradius 3.6 m) and a ring to R = 9.6 m, so each wedge's outer edge is 4.97 m: two 2.4 m glazed bays. The oculus diameter is 1/6 of the dome span, so the sun's disc of light crosses the atrium floor through the day like a sundial pointer.",
         exterior="Twelve narrow rammed-earth bays under one continuous shallow cone of zinc, with a lime-plastered dome and bronze oculus ring rising from the centre.",
         interior="The atrium is a calm round room 6.5 m high to the oculus, floored in travertine. Rooms take two or three wedges each; three wedges are open loggias.",
         landscape="A twelve-point sun circle of stone markers on the lawn continues the radial lines; one marker per hour from 6 am to 6 pm on the equinox.",
         structure="Dome: 180 mm reinforced lime-crete or timber gridshell with lime plaster, on a ring beam at 4.6 m; radial glulam rafters at 4.97 m centres at the outer ring.",
         materials=["rammed_earth", "zinc", "lime", "glass", "travertine", "oak_floor", "bronze", "limestone"],
         nearest="Hexagonal meditation pavilion (concept 32)", distinct="Dwelling with a twelve-fold plan and a domed atrium; not a pavilion.")
def sg06(D):
    ring = [("ENT", "Entry"), ("K", "Kitchen", "room", "glass"), ("K2", "Pantry and laundry"), ("DIN", "Dining", "room", "glass"), None, ("B1", "Primary bedroom"),
            ("BA1", "Primary bath"), ("B2", "Bedroom 2"), ("B3", "Bedroom 3"), None, ("B4", "Bedroom 4 and bath"), None]
    radial(D, 12, 3.6, 9.6, ("ATR", "Domed atrium", ), ring, h_core=4.6, h_ring=3.1, roof_core="dome", core_rise=2.4, oculus=.6, core_floor="travertine")
    links_to(D, "ATR", ["ENT", "K", "DIN", "B1", "B2", "B3", "B4"]); D.link("K", "K2"); D.link("B1", "BA1"); D.link("ENT", OUTSIDE, 1.2)
    D.trees += [(16, 8, 10, "oak"), (-15, -6, 8, "olive")]; D.main = "ATR"


@concept("L63-SG-07", "Ad Quadratum House", "sacred_residence", "J",
         "Two-bedroom house with study, set out by the masons' rule of the rotated square.",
         geometry="Ad quadratum: outer square of side 18 m; the square through its edge midpoints is rotated 45° with side 18/√2 = 12.73 m; a third square, axis-aligned, has side 9 m. Each step is ×1/√2. The four corner triangles of the outer square are rooms and terraces; the middle diamond is the living hall; the inner square is a raised clerestory roof.",
         exterior="A square of limestone with four triangular corner pavilions under hipped terracotta, and a stepped square lantern above the centre.",
         interior="A 162 m² diamond hall whose walls run at 45° to the outer walls, with light from a 9 m square clerestory above. Bedrooms occupy the two north triangles; the south-east triangle is entry and study, the south-west kitchen and dining.",
         landscape="Square forecourt and four corner gardens repeat the √2 sequence outward (25.4 m and 36 m squares) as hedges and paths.",
         structure="Loadbearing limestone-faced masonry or rammed earth to the corner rooms; the diamond hall roof spans on four glulam beams along the 12.73 m sides with a square timber lantern on top.",
         materials=["limestone", "terracotta", "glass", "lime", "oak_floor", "glulam", "travertine"],
         nearest="Sacred Geometry Estate (nine-square mandala)", distinct="Uses the rotated-square √2 sequence, not the nine-square grid.")
def sg07(D):
    s = 9.0
    outer = rect(-s, -s, s, s); dia = [(0, -s), (s, 0), (0, s), (-s, 0)]
    D.room("HALL", "Diamond hall", dia, h=5.3, glass=False)
    D.room("B1", "Bedroom 1 and bath", [(s, s), (0, s), (s, 0)], h=3.2)
    D.room("B2", "Bedroom 2 and bath", [(-s, s), (-s, 0), (0, s)], h=3.2)
    D.room("K", "Kitchen and dining", [(-s, -s), (0, -s), (-s, 0)], h=3.2, glass=True)
    D.room("ST", "Entry and study", [(s, -s), (s, 0), (0, -s)], h=3.2, glass=True)
    for r in ("B1", "B2", "K", "ST"): D.link(r, "HALL", 1.0)
    D.link("ST", OUTSIDE, 1.2); D.link("K", OUTSIDE, 1.0)
    for tri in ([(s, s), (0, s), (s, 0)], [(-s, s), (-s, 0), (0, s)], [(-s, -s), (0, -s), (-s, 0)], [(s, -s), (s, 0), (0, -s)]):
        D.roof("facets", "terracotta", facets=pyramid_facets(tri, 3.2, 5.0, overhang=.6), t=.28)
    D.roof("facets", "zinc", facets=[[(x, y, 5.6) for x, y in offset_convex(dia, .2)]], t=.25)
    D.roof("facets", "zinc", facets=pyramid_facets(rect(-4.5, -4.5, 4.5, 4.5), 7.2, 8.6, overhang=.3), t=.25)
    for x, y in rect(-4.5, -4.5, 4.5, 4.5): D.col(x, y, .15, 5.6, 7.2)
    D.c_poly(outer, "18 m"); D.c_poly(dia); D.c_poly(rect(-4.5, -4.5, 4.5, 4.5)); D.c_poly(rect(-s * R2, -s * R2, s * R2, s * R2)); D.c_circle((0, 0), s * R2, "√2 chain")
    D.param("outer_square_side", 18.0); D.param("diamond_side", 18 / R2); D.param("inner_square_side", 9.0); D.param("ratio_per_step", 1 / R2, "-", "ad quadratum")
    D.gardens += [(rect(-12.7, -12.7, -9.3, -9.3), "herb"), (rect(9.3, 9.3, 12.7, 12.7), "herb")]; D.main = "HALL"


@concept("L63-SG-08", "Sunflower Pavilions", "sacred_residence", "B",
         "A family dwelling as seven round room-pavilions set by the golden angle.",
         geometry="Phyllotaxis: pavilion k (k = 1…7) sits at angle k·137.508° and radius 5.2·√k m, the arrangement of seeds in a sunflower head. Each is an octagon of circumradius 2.6 to 3.6 m; sizes grow with k. No two pavilions touch; covered walks run between them.",
         exterior="Seven small cedar octagons with conical sedum roofs, scattered as if grown, each looking a different way.",
         interior="Every pavilion is one room with its own view: kitchen, living, three sleeping pavilions, a bath house and a studio.",
         landscape="Between the pavilions a sheltered garden of the same spiral: herb beds along the parastichy lines, a fire circle at the centre.",
         structure="Each pavilion a stand-alone timber octagon on screw piles, minimal grading; roofs with a ring beam and eight hips.",
         materials=["cedar", "sedum", "glass", "oak_floor", "gravel", "glulam"],
         nearest="Earth Village pods (concept 11)", distinct="One household split by phyllotaxis; not a village of pods.")
def sg08(D):
    for k in range(1, 8):
        a = math.radians(k * 137.50776); r = 5.2 * math.sqrt(k); cx, cy = r * math.cos(a), r * math.sin(a)
        rad = 2.6 + .15 * k
        nm = ["Kitchen", "Living", "Sleeping 1", "Bath house", "Sleeping 2", "Sleeping 3", "Studio"][k - 1]
        poly = reg_poly(8, rad, cx, cy, rot=22.5)
        D.room(f"P{k}", nm, poly, h=2.9, glass=k in (1, 2, 7))
        D.roof("facets", "sedum", facets=pyramid_facets(poly, 2.9, 2.9 + rad * .55, overhang=.5), t=.3)
        D.link(f"P{k}", OUTSIDE, 1.0, at=(cx * .7, cy * .7))
        D.c_circle((cx, cy), rad)
    D.c_circle((0, 0), 5.2 * math.sqrt(7), "r = 5.2·√7"); D.param("golden_angle", 137.50776, "deg"); D.param("spiral_constant_c", 5.2, "m", "r = c·√k")
    D.terraces.append((circle(2.2, 0, 0, n=16), "travertine", -.05)); D.main = "P2"


@concept("L63-SG-09", "Ring House", "sacred_residence", "A",
         "Accessible single-storey family home wrapped around a round garden.",
         geometry="Sixteen-fold ring: inner circle of a garden court r = 7.0 m and outer r = 7·φ = 11.33 m. Sixteen equal wedges; rooms take 2 to 4 wedges. The roof is a butterfly cone falling inward to a rain chain at each wedge line.",
         exterior="A continuous low ring of lime render and timber, its roof sloping in, so from outside it reads as a calm level eave line.",
         interior="One loop of rooms with no dead ends: every room has a court door, and the circulation is the court edge itself under a 1.8 m inner eave.",
         landscape="The court is a round garden with a single valley oak and a rain garden ring fed by sixteen chains.",
         structure="Timber ring frame, inner and outer glulam ring beams, radial rafters falling to the court; steel rain chains into a planted swale.",
         materials=["lime", "zinc", "glass", "glulam", "oak_floor", "meadow", "travertine"],
         nearest="Earth Sanctuary (crescent)", distinct="Closed ring around a court, single storey, fully accessible loop.")
def sg09(D):
    n = 16; ring = []
    plan = [("ENT", "Entry"), ("ENT", None), ("K", "Kitchen", "room", "glass"), ("K", None), ("DIN", "Dining and living", "room", "glass")] + [None] * 11
    names = ["Entry", "Entry", "Kitchen", "Kitchen", "Living", "Living", "Living", "Bedroom 1", "Bedroom 1", "Bath", "Bedroom 2", "Bedroom 2", "Bedroom 3", "Bedroom 3", "Utility", "Covered porch"]
    ids = ["ENT", "ENT", "K", "K", "LIV", "LIV", "LIV", "B1", "B1", "BA", "B2", "B2", "B3", "B3", "UT", None]
    for i in range(n):
        ring.append(None if ids[i] is None else (f"{ids[i]}_{i}", names[i], "room", "glass" if ids[i] in ("K", "LIV") else ""))
    radial(D, n, 7.0, 7.0 * PHI, ("COURT", "Round garden court"), ring, h_ring=3.0, core_kind="court", core_floor="meadow", ring_rise=-.5, overhang=1.0)
    # merge wedges of the same room into one room by renaming and opening their shared walls (as wide openings)
    prev = None
    for i in range(n):
        rid = ids[i]
        if rid is None: continue
        if prev == rid: D.link(f"{rid}_{i - 1}", f"{rid}_{i}", 1.8, "opening")
        prev = rid
    order = [i for i in range(n) if ids[i]]
    for a, b in zip(order, order[1:]):
        if ids[a] != ids[b]: D.link(f"{ids[a]}_{a}", f"{ids[b]}_{b}")
    for i in (2, 4, 7, 10, 12): D.link(f"{ids[i]}_{i}", "COURT", 1.2, "glass")
    D.link("ENT_0", OUTSIDE, 1.2); D.trees.append((0, 0, 11, "oak")); D.main = "LIV_5"


@concept("L63-SG-10", "Pentagonal Tower House", "sacred_residence", "M",
         "Two-storey house with a pentagonal tower study above a single-storey ring.",
         geometry="Pentagon of circumradius 4.0 m rises two storeys; the single-storey ring extends to R = 4·φ = 6.47 m on three sides and to R = 4·φ² = 10.47 m on the two view sides. Tower height to ridge = 4·φ² = 10.5 m, the same number as the long radius.",
         exterior="A slender limestone pentagonal tower with a copper pyramid, rising from a low ring of cedar rooms with green roofs.",
         interior="Ground: living and kitchen wedges glazed to the view, bedrooms behind, and a stair inside the tower to a pentagonal study at level 1 with five windows, one to each horizon.",
         landscape="A five-sided stone terrace with seat walls on the view side; the tower doubles as a lookout over the ridge (dark-sky lighting only).",
         structure="Tower: reinforced masonry or cross-laminated timber core with limestone veneer, braces the ring; ring roofs on glulam rafters off the tower.",
         materials=["limestone", "copper", "cedar", "sedum", "glass", "oak_floor", "lime"],
         nearest="Chalets / ridge retreat (concept 24)", distinct="Pentagonal tower and ring dwelling, not a chalet.")
def sg10(D):
    r0 = 4.0; C = reg_poly(5, r0, rot=-90 - 36)
    D.room("TWR", "Tower hall and stair", C, h=3.4)
    D.room("TST", "Tower study", C, level=1, h=3.0, glass=True)
    Rl = [r0 * PHI ** 2, r0 * PHI ** 2, r0 * PHI, r0 * PHI, r0 * PHI]
    names = [("LIV", "Living room", True), ("K", "Kitchen and dining", True), ("B1", "Primary bedroom", False), ("BA", "Bath and laundry", False), ("B2", "Bedroom 2", False)]
    for k in range(5):
        a0, a1 = -90 - 36 + 72 * k, -90 - 36 + 72 * (k + 1)
        R = Rl[k]; o0 = (R * math.cos(math.radians(a0)), R * math.sin(math.radians(a0))); o1 = (R * math.cos(math.radians(a1)), R * math.sin(math.radians(a1)))
        poly = [C[k], C[(k + 1) % 5], o1, o0]
        rid, nm, gl = names[k]; D.room(rid, nm, poly, h=3.2, glass=gl)
        D.roof("facets", "sedum", facets=[[(o0[0] * 1.06, o0[1] * 1.06, 3.1), (o1[0] * 1.06, o1[1] * 1.06, 3.1), (C[(k + 1) % 5][0], C[(k + 1) % 5][1], 3.7), (C[k][0], C[k][1], 3.7)]], t=.3)
        D.link(rid, "TWR")
    D.link("B1", "BA"); D.link("K", OUTSIDE, 1.2); D.link("LIV", OUTSIDE, 1.5, "glass")
    D.roof("facets", "copper", facets=pyramid_facets(C, 6.6, 6.6 + 3.9, overhang=.5), t=.25)
    D.stairs.append(dict(a=(-1.2, 1.6), b=(-1.2, -1.9), w=1.0, n=20, z0=0., z1=3.6))
    D.c_circle((0, 0), r0, "r0"); D.c_circle((0, 0), r0 * PHI, "r0·φ"); D.c_circle((0, 0), r0 * PHI ** 2, "r0·φ²"); D.c_poly(C)
    D.param("tower_circumradius", r0); D.param("tower_top_height", 10.5, "m", "= r0·φ²"); D.main = "LIV"


@concept("L63-SG-11", "Isometric Hex House", "sacred_residence", "I",
         "Compact two-bedroom home assembled from 24 equilateral triangles.",
         geometry="Triangular lattice of 3.0 m triangles: the core hexagon is 6 triangles (side 3 m), the ring adds 18 more to a hexagon of side 6 m. Six trapezoid rooms of exactly three triangles each (11.7 m²) surround the 23.4 m² core. One panel size builds every wall and roof plane.",
         exterior="A crisp hexagon in charred timber and lime, roofed by six identical triangular roof panels pitched to a central skylight point.",
         interior="Hexagonal living-kitchen core with a skylight; six trapezoid rooms off it: two bedrooms, bath, entry, pantry and a glazed garden room.",
         landscape="Planted triangles of the same 3 m module form the garden edge, alternately paved and planted.",
         structure="Prefabricated triangular timber cassettes (3 m) for walls and roof; one jig, one module, low waste, suited to community self-build.",
         materials=["cedar", "lime", "zinc", "glass", "oak_floor", "gravel"],
         nearest="Hexagonal meditation pavilion (concept 32)", distinct="A dwelling from a triangular module; the hexagon is the result of the lattice, not a pavilion type.")
def sg11(D):
    ring = [("ENT", "Entry and coats"), ("K2", "Pantry and laundry"), ("B1", "Bedroom 1"), ("BA", "Bath"), ("B2", "Bedroom 2"), ("GR", "Garden room", "room", "glass")]
    radial(D, 6, 3.0, 6.0, ("CORE", "Living and kitchen"), ring, h_core=3.4, h_ring=2.9, roof_core="cone", core_rise=1.4, ring_rise=.8, rot=-120)
    links_to(D, "CORE", ["ENT", "K2", "B1", "B2", "GR"]); D.link("BA", "B1"); D.link("ENT", OUTSIDE, 1.0)
    for k in range(6):
        p = reg_poly(6, 6.0, rot=-120)
        for j in range(6): D.c_line(p[j], p[(j + 3) % 6])
    D.param("triangle_module", 3.0, "m"); D.main = "CORE"


@concept("L63-SG-12", "Spiral Ramp Observatory House", "sacred_residence", "M",
         "Two-level house where an accessible spiral ramp, not a stair, connects every level and the roof observatory.",
         geometry="Cylinder core r = 6.0 m, two levels at 3.6 m; an accessible ramp of 1:14 winds outside the core on a helix between r = 6.6 and 8.1 m. Rise 3.6 m over 50.4 m of run takes 1.08 turns (390°) with landings at 0°, 180° and arrival; a second turn reaches the roof deck.",
         exterior="A round tower in rammed earth with a bronze-railed ramp wrapping it like a vine, topped by a shallow copper dome over an open observation ring.",
         interior="Level 0: round living hall, kitchen and an accessible bedroom suite. Level 1: two bedrooms and a library under the dome, reached on foot or wheel without a lift.",
         landscape="The ramp lands on a roof deck for star-gazing; lighting is shielded and warm (≤ 2200 K) for dark skies.",
         structure="Rammed-earth core 450 mm with a concrete ring beam per level; ramp as cantilevered steel or CLT segments off the core with outer posts at 4 m; dome glulam ribs.",
         materials=["rammed_earth", "copper", "bronze", "travertine", "glass", "oak_floor", "lime"],
         nearest="none in the 47 types", distinct="Only helical-ramp, step-free two-level dwelling in the collection.")
def sg12(D):
    C = circle(6.0, n=24)
    D.room("HALL0", "Living hall and kitchen", C, h=3.4, glass=True)
    D.room("HALL1", "Library and bedrooms", C, level=1, h=3.2)
    D.link("HALL0", OUTSIDE, 1.2, at=(0, -6))
    D.roof("dome", "copper", cx=0, cy=0, z0=7.0, r=6.3, rise=1.8, inner="lime", t=.18)
    D.extra.append((x_ramp_helix(0, 0, 6.6, 8.1, 0, 3.6, -90, 300), 0, 0, 0))
    D.extra.append((x_ramp_helix(0, 0, 6.6, 8.1, 3.6, 7.0, 300, 680), 0, 0, 0))
    D.c_circle((0, 0), 6.0, "core"); D.c_circle((0, 0), 8.1, "ramp")
    D.param("ramp_gradient", "1:14", "-", "less than the 1:12 maximum, with level landings"); D.param("ramp_run_per_level", 50.4)
    D.main = "HALL0"


# ================================================================== 2. LUXURY REGENERATIVE ESTATES
def _bar(D, x0, y0, x1, y1, specs, axis, h, roof="flat", m="sedum"):
    if axis == "x":
        depth = y1 - y0; rect_rooms(D, x0, y0, specs, depth, "x", h)
        bar_roof(D, rect(x0, y0, x1, y1), 0, h, roof, m)
    else:
        depth = x1 - x0; rect_rooms(D, x0, y0, specs, depth, "y", h)
        bar_roof(D, rect(x0, y0, x1, y1), 90, h, roof, m)


@concept("L63-LE-01", "Golden Cloister Estate", "luxury_estate", "A",
         "Five-bedroom estate around a golden-rectangle cloister with a natural pool on the view side.",
         geometry="Cloister 21 × 13 m (Fibonacci pair, ratio 1.615); four 7 m deep wings make the outer rectangle 35 × 27 m. The pool is the next golden rectangle down: 13 × 8 m, set beyond the open south wing.",
         exterior="Four limestone and lime wings with living roofs, cloister arcade in glulam on all sides, the south side left as a pergola so the court opens to the view.",
         interior="Every room opens to the cloister walk; living, dining and the primary suite also look out to the view through full glazing.",
         landscape="Cloister planted as a citrus and olive garden around a rill; pool zone of reeds and rushes cleans the swim water; dry meadow and oaks beyond.",
         structure="Masonry-faced rammed-earth outer walls, timber frame cloister walls, green roofs on CLT; no transfer structures.",
         materials=["limestone", "lime", "sedum", "glulam", "glass", "travertine", "oak_floor", "water"],
         nearest="Regenerative Garden Estate (farmstead courtyard)", distinct="Golden-ratio cloister with arcade and pool axis; residential luxury scale.")
def le01(D):
    W, L, d = 21.0, 13.0, 7.0
    X0, Y0 = -W / 2 - d, -L / 2 - d
    _bar(D, X0, L / 2, X0 + W + 2 * d, L / 2 + d, [("GAR", "Garage and workshop", 8), ("GU", "Guest suite", 9), ("B3", "Bedroom 3", 9), ("B4", "Bedroom 4", 9)], "x", 3.4)
    _bar(D, X0, Y0 + d, X0 + d, L / 2, [("DIN", "Dining", 6.5, "room", True), ("K", "Kitchen", 6.5)], "y", 3.6)
    _bar(D, W / 2, Y0 + d, W / 2 + d, L / 2, [("B1", "Primary suite", 8.5, "room", True), ("BA1", "Primary bath", 4.5)], "y", 3.6)
    _bar(D, X0, Y0, X0 + W + 2 * d, Y0 + d, [("LIB", "Library", 8.5), ("LIV", "Living room", 12, "room", True), ("ENT", "Entry hall", 6), ("WEL", "Wellness", 8.5)], "x", 4.0)
    D.room("CL", "Cloister garden", rect(-W / 2, -L / 2, W / 2, L / 2), kind="court", floor="meadow")
    for a, b in (("K", "DIN"), ("DIN", "LIB"), ("LIB", "LIV"), ("LIV", "ENT"), ("ENT", "WEL"), ("WEL", "B1"), ("BA1", "B1"), ("K", "GAR"), ("GU", "B3"), ("B3", "B4"), ("GAR", "GU")):
        D.link(a, b)
    for r in ("LIV", "DIN", "B1", "GU", "B3", "B4", "K"): D.link(r, "CL", 1.2, "glass")
    D.link("ENT", OUTSIDE, 1.5); D.link("LIV", OUTSIDE, 1.8, "glass")
    D.pools.append((rect(-6.5, Y0 - 13, 6.5, Y0 - 5), 1.6)); D.gardens.append((rect(-6.5, Y0 - 5, 6.5, Y0 - 1.5), "herb"))
    for x in (-8, 8): D.trees.append((x * .6, 0, 6, "olive"))
    D.c_poly(rect(-W / 2, -L / 2, W / 2, L / 2), "21×13"); D.c_poly(rect(-6.5, Y0 - 13, 6.5, Y0 - 5), "13×8")
    D.param("cloister", "21 x 13", "m", "Fibonacci pair"); D.param("wing_depth", d); D.main = "LIV"


@concept("L63-LE-02", "Amphitheatre Estate", "luxury_estate", "A",
         "Four-bedroom estate whose rooms fan around a semicircular pool terrace facing the panorama.",
         geometry="Half-ring fan: inner radius 9 m, outer 9·φ = 14.56 m, 180° divided into nine 20° wedges. The pool is a concentric half-disc of r = 9/φ = 5.56 m; terrace between. All walls are radial lines or arcs from one centre, the point where the view is best.",
         exterior="Nine radial bays of stone piers and glass under a fan of green roofs that rise toward the view, like seating in a small theatre turned to the landscape.",
         interior="Each wedge widens toward the view. Living and dining take three wedges in the middle; bedrooms take the wings, each with its own slice of the horizon.",
         landscape="The half-round natural pool sits on the stage point; rings of planting step down beyond it; nothing taller than 1 m in the view cone.",
         structure="Radial limestone-faced piers on a curved grade beam; glulam rafters radial; green roof; the arc walls are glazed curtain walls between piers.",
         materials=["limestone", "sedum", "glass", "glulam", "travertine", "oak_floor", "water"],
         nearest="Mountain Panorama (cantilevered view bar)", distinct="A radial fan focused on one view point; not a bar.")
def le02(D):
    specs = [("B1", "Primary suite", "room", "glass"), ("BA1", "Primary bath"), ("ST", "Study"), ("DIN", "Dining", "room", "glass"), ("LIV", "Living", "room", "glass"),
             ("K", "Kitchen", "room", "glass"), ("B2", "Bedroom 2"), ("B3", "Bedroom 3"), ("B4", "Bedroom 4", "room", "glass")]
    fan(D, 9.0, 9.0 * PHI, 0, 180, specs, h=3.6, roof_m="sedum", rise=-.7, n_arc=2)
    for a, b in zip(["B1", "BA1", "ST", "DIN", "LIV", "K", "B2", "B3"], ["BA1", "ST", "DIN", "LIV", "K", "B2", "B3", "B4"]): D.link(a, b)
    D.link("ST", OUTSIDE, 1.4, at=(0, 15)); D.link("LIV", OUTSIDE, 1.2, "glass", at=(0, 9)); D.link("DIN", OUTSIDE, 1.2, "glass", at=(-3, 8.5)); D.link("K", OUTSIDE, 1.2, "glass", at=(3, 8.5))
    D.pools.append((circle(9 / PHI, 0, 0, n=12, a0=0, a1=180), 1.5))
    D.terraces.append((sector(0, 0, 9 / PHI + .45, 9.0, 0, 180, 12), "travertine", 0))
    D.main = "LIV"


@concept("L63-LE-03", "Windmill Court Estate", "luxury_estate", "J",
         "Six-bedroom estate of four wings turning around a square water court.",
         geometry="Square court 12 × 12 m. Four wings 7.4 m deep (12/φ) each run 12 + 7.4 = 19.4 m and are shifted one wing-depth, so each wing's end passes the next: rotational symmetry of order 4 (a windmill or tartan plan). The outer square is 26.8 m.",
         exterior="Four flat-roofed limestone wings with deep cedar soffits; each wing ends in a fully glazed room looking out one of the four directions.",
         interior="Each wing is a household zone: living, kitchen and dining, primary suite, and guest suites; the court links them under a continuous covered edge.",
         landscape="A square natural pool fills the court centre (7.4 × 7.4 m); each wing end has its own garden: orchard, meadow, kitchen garden, oak shade.",
         structure="Four independent structural blocks with movement joints at the corners, each on its own grade beam; CLT roofs on glulam.",
         materials=["limestone", "cedar", "sedum", "glass", "travertine", "oak_floor", "water"],
         nearest="Sacred Geometry Estate (nine-square)", distinct="Order-4 rotational (windmill) plan, not mirror symmetry.")
def le03(D):
    c, d = 12.0, 12.0 / PHI; L = c + d; h = c / 2
    D.room("COURT", "Water court", rect(-h, -h, h, h), kind="court", floor="travertine")
    wings = [(("LIV", "Living wing", True), ("ENT", "Entry")), (("K", "Kitchen and dining", True), ("PAN", "Pantry")), (("B1", "Primary suite", True), ("BA1", "Primary bath")), (("GU", "Guest suites", True), ("GB", "Guest bath"))]
    for k in range(4):
        base = rect(-h, -h - d, -h + L, -h)    # south wing, running east, overshooting the court by d
        rot = 90 * k
        p1 = rot_pts(rect(-h, -h - d, -h + c * .55, -h), rot); p2 = rot_pts(rect(-h + c * .55, -h - d, -h + L, -h), rot)
        (a, an, ag), (b, bn) = wings[k]
        D.room(b, bn, p1, h=3.4); D.room(a, an, p2, h=3.6, glass=ag)
        D.link(a, b); D.link(a, "COURT", 1.5, "glass")
        bar_roof(D, rot_pts(base, rot), rot, 3.6, "flat", "sedum")
    D.link("ENT", OUTSIDE, 1.5); D.link("ENT", "COURT", 1.2); D.link("PAN", "COURT"); D.link("BA1", "B1"); D.link("GB", "GU")
    D.pools.append((rect(-d / 2, -d / 2, d / 2, d / 2), 1.5))
    D.c_poly(rect(-h, -h, h, h), "12 m"); D.c_poly(rect(-h - d, -h - d, h + d, h + d)); D.param("wing_depth", d, "m", "court side / φ"); D.main = "LIV"


@concept("L63-LE-04", "Terraced Hillside Estate", "luxury_estate", "M",
         "Five-bedroom split-level estate stepping down a slope in three garden-roofed terraces.",
         geometry="Three parallel bars along the contour, lengths 34, 21 and 13 m (Fibonacci), depths 8 m, each 1.8 m lower than the one behind (a 1:4.4 cut). The roof of each bar is the garden terrace of the bar above; the pool is the next Fibonacci length, 8 m.",
         exterior="Long horizontal bands of rammed earth and glass with planted roofs, so from the valley the house reads as three planted terraces in the hillside.",
         interior="Top bar: arrival, bedrooms; middle: living and kitchen with terrace on the lower roof; lowest: wellness and guest wing at pool level. A lift and a 1:12 ramp system join all three.",
         landscape="Terrace roofs planted with native bunchgrass and lavender; 8 m natural pool at the lowest level; swales on every terrace catch run-off.",
         structure="Retaining rammed-earth back walls designed as earth-retaining (geotechnical review needed); CLT floor and roof plates; green roofs 200 mm intensive.",
         materials=["rammed_earth", "sedum", "glass", "travertine", "oak_floor", "lime", "water"],
         nearest="Earth Sanctuary (earth-sheltered)", distinct="Split-level stepped Fibonacci bars on a slope.")
def le04(D):
    # levels represented as level 0 bars offset in plan; heights noted (z of each bar 0, -1.8, -3.6 shown by plan only)
    _bar(D, -17, 8, 17, 16, [("GAR", "Garage", 7), ("ENT", "Arrival hall", 6), ("B1", "Primary suite", 9, "room", True), ("B2", "Bedroom 2", 6), ("B3", "Bedroom 3", 6)], "x", 3.3)
    _bar(D, -10.5, 0, 10.5, 8, [("LIV", "Living", 9, "room", True), ("K", "Kitchen and dining", 8, "room", True), ("ST", "Study", 4)], "x", 3.6)
    _bar(D, -6.5, -8, 6.5, 0, [("WEL", "Wellness", 6.5, "room", True), ("GU", "Guest suite", 6.5, "room", True)], "x", 3.3)
    for a, b in (("GAR", "ENT"), ("ENT", "B1"), ("B1", "B2"), ("B2", "B3"), ("LIV", "K"), ("K", "ST"), ("WEL", "GU"), ("ENT", "LIV"), ("LIV", "WEL")): D.link(a, b, 1.0)
    D.link("ENT", OUTSIDE, 1.5)
    D.pools.append((rect(-4, -14, 4, -10), 1.5)); D.terraces += [(rect(-10.5, -8, -6.5, 0), "travertine", 0), (rect(6.5, -8, 10.5, 0), "travertine", 0)]
    D.param("bar_lengths", "34, 21, 13", "m", "Fibonacci"); D.param("level_drop", 1.8, "m", "per terrace (modelled flat; drop in sections and handoff)")
    D.main = "LIV"


@concept("L63-LE-05", "Octagon Atrium Estate", "luxury_estate", "A",
         "Five-bedroom estate around an octagonal atrium with an impluvium pool, set in a square.",
         geometry="Square 30 × 30 m with a regular octagon court of circumradius 9.0 m at its centre. The eight octagon vertices and the square's corners and mid-points give four corner pentagon rooms and four trapezoid side rooms (ad octagonum). Impluvium: octagon r = 9/φ² = 3.44 m.",
         exterior="A square of honey limestone with terracotta roofs pitched inward to the atrium (compluvium), so the outside is a plain dignified block and all life faces in.",
         interior="Living, dining, primary suite and guest suite in the corner rooms; kitchen, library, wellness and entry on the sides. A shaded walk runs around the octagon under the inward eave.",
         landscape="The impluvium collects the roof water (≈ 730 m² of roof) into an underground cistern; the outer garden is a square of olives on a 6 m grid.",
         structure="Masonry outer square, timber roof sloping in to an octagonal ring beam on columns; cistern by civil engineer.",
         materials=["limestone", "terracotta", "glass", "travertine", "oak_floor", "lime", "water", "glulam"],
         nearest="Crystal Light Residence (light court)", distinct="Ad octagonum square with an impluvium roof falling inward.")
def le05(D):
    S = 15.0; O = reg_poly(8, 9.0, rot=22.5); sq = rect(-S, -S, S, S)
    D.room("ATR", "Octagonal atrium", O, kind="court", floor="travertine")
    names = [("ENT", "Entry hall", False), ("LIV", "Living room", True), ("LIB", "Library", False), ("B1", "Primary suite", True), ("WEL", "Wellness", False), ("GU", "Guest suite", True), ("K", "Kitchen", False), ("DIN", "Dining", True)]
    mids = [(0, -S), (S, -S), (S, 0), (S, S), (0, S), (-S, S), (-S, 0), (-S, -S)]
    # rooms between octagon edge k and the square boundary
    for k in range(8):
        a, b = O[(k + 6) % 8], O[(k + 7) % 8]
        ang = math.degrees(math.atan2((a[1] + b[1]) / 2, (a[0] + b[0]) / 2))
        wedge = [(0, 0), (60 * math.cos(math.radians(ang - 22.5)), 60 * math.sin(math.radians(ang - 22.5))), (60 * math.cos(math.radians(ang + 22.5)), 60 * math.sin(math.radians(ang + 22.5)))]
        poly = clip_convex(sq, wedge); poly = [p for p in poly]
        # remove the octagon part: replace origin with the octagon edge
        poly = [p for p in poly if math.hypot(*p) > 8.0] + [b, a]
        from kit_l63 import ccw
        cxy = centroid([a, b] + [p for p in poly])
        poly = sorted(poly, key=lambda p: math.atan2(p[1] - cxy[1], p[0] - cxy[0]))
        rid, nm, gl = names[k]; D.room(rid, nm, poly, h=3.6, glass=gl)
    for k in range(8): D.link(names[k][0], names[(k + 1) % 8][0])
    for r in ("ENT", "LIV", "B1", "GU", "DIN"): D.link(r, "ATR", 1.5, "glass")
    D.link("ENT", OUTSIDE, 1.5)
    out = offset_convex(sq, .6); fs = []
    for k in range(4):
        a, b = out[k], out[(k + 1) % 4]; c1 = offset_convex(O, -0.0)
        fs.append([(a[0], a[1], 4.9), (b[0], b[1], 4.9), (b[0] * .5, b[1] * .5, 3.75), (a[0] * .5, a[1] * .5, 3.75)])
    D.roof("facets", "terracotta", facets=fs, t=.3)
    D.pools.append((reg_poly(8, 9 / PHI ** 2, rot=22.5), .6))
    for i in range(-3, 4):
        for j in range(-3, 4):
            if max(abs(i), abs(j)) == 3 and (i + j) % 2 == 0: D.trees.append((i * 6.8, j * 6.8, 5.5, "olive"))
    D.c_poly(sq, "30 m"); D.c_poly(O); D.c_circle((0, 0), 9.0, "octagon r"); D.param("impluvium_r", 9 / PHI ** 2); D.main = "LIV"


@concept("L63-LE-06", "Three Courts Estate", "luxury_estate", "A",
         "Six-bedroom estate threaded through three courts that shrink by φ: arrival, garden and pool.",
         geometry="Three square courts of 18, 11.1 and 6.9 m (each = previous/φ), stepping east along one line, each wrapped on two sides by single-loaded wings 6 m deep, so the plan moves from the largest public court to the smallest private one.",
         exterior="Low lime-washed wings with timber screens and green roofs; each court has a different floor: gravel and oaks, a planted garden, then a pool.",
         interior="Arrival wing with garage and guest rooms; family wing with living and kitchen between garden court and view; private wing with the primary suite opening to the pool court.",
         landscape="A sequence from public to private and from dry to wet: oak gravel court, food and flower garden, swimming pond with reed zone.",
         structure="Timber frame on rammed-earth spine walls; green roofs on CLT; courts drained to a single rain garden.",
         materials=["lime", "cedar", "sedum", "glass", "oak_floor", "gravel", "travertine", "water"],
         nearest="Ceremonial Axis Estate (processional axis)", distinct="Turning sequence of φ-scaled courts, not a straight axis.")
def le06(D):
    a1, a2, a3 = 18.0, 18 / PHI, 18 / PHI ** 2; d = 6.0
    D.room("C1", "Arrival court", rect(0, 0, a1, a1), kind="court", floor="meadow")
    rect_rooms(D, 0, a1, [("GAR", "Garage", 7), ("ENT", "Entry hall", 5), ("GU1", "Guest room 1", 6)], d, "x", 3.4)
    bar_roof(D, rect(0, a1, a1, a1 + d), 0, 3.4, "flat", "sedum")
    D.room("C2", "Garden court", rect(a1 + d, a1 + d - a2, a1 + d + a2, a1 + d), kind="court", floor="meadow")
    rect_rooms(D, a1, 0, [("GU2", "Guest room 2", 6), ("B4", "Bedroom 4", 6), ("B3", "Bedroom 3", 6)], d, "y", 3.4)
    rect_rooms(D, a1, a1, [("K", "Kitchen and dining", 6, "room", True)], d, "y", 3.6)
    bar_roof(D, rect(a1, 0, a1 + d, a1 + d), 90, 3.6, "flat", "sedum")
    rect_rooms(D, a1, a1 + d, [("LIV", "Living room", 9.0, "room", True), ("ST", "Study", d + a2 - 9.0)], d, "x", 3.8)
    bar_roof(D, rect(a1, a1 + d, a1 + d + a2, a1 + 2 * d), 0, 3.8, "flat", "sedum")
    D.room("C3", "Pool court", rect(a1 + d + a2, a1 + d - a3, a1 + d + a2 + a3, a1 + d), kind="court", floor="travertine")
    rect_rooms(D, a1 + d + a2, a1 + d, [("B1", "Primary suite", a3, "room", True)], d, "x", 3.6)
    rect_rooms(D, a1 + d + a2 + a3, a1 + d - a3, [("BA1", "Primary bath", a3 + d)], d, "y", 3.4)
    bar_roof(D, rect(a1 + d + a2, a1 + d, a1 + d + a2 + a3, a1 + 2 * d), 0, 3.6, "flat", "sedum"); bar_roof(D, rect(a1 + d + a2 + a3, a1 + d - a3, a1 + 2 * d + a2 + a3, a1 + 2 * d), 90, 3.4, "flat", "sedum")
    for a, b in (("GAR", "ENT"), ("ENT", "GU1"), ("GU1", "K"), ("K", "B3"), ("B3", "B4"), ("B4", "GU2"), ("K", "LIV"), ("LIV", "ST"), ("ST", "B1"), ("B1", "BA1")): D.link(a, b)
    D.link("ENT", "C1", 1.5); D.link("K", "C2", 1.5, "glass"); D.link("LIV", "C2", 1.5, "glass"); D.link("B1", "C3", 1.5, "glass"); D.link("ENT", OUTSIDE, 1.5)
    D.pools.append((rect(a1 + d + a2 + .8, a1 + d - a3 + .8, a1 + d + a2 + a3 - .8, a1 + d - .8), 1.5))
    D.trees += [(5, 5, 9, "oak"), (13, 12, 8, "oak")]; D.gardens.append((rect(a1 + d + 1, a1 + d - a2 + 1, a1 + d + a2 - 1, a1 + d - 1), "herb"))
    D.param("court_sides", "18.0, 11.1, 6.9", "m", "each previous / φ"); D.main = "LIV"


@concept("L63-LE-07", "Canopy Estate", "luxury_estate", "A",
         "Four-bedroom estate raised on slender piers among existing oaks, wrapped around a heritage tree.",
         geometry="Square-ring plan of 9 bays on a 7.2 m grid around a 7.2 × 7.2 m open bay holding the oak; floor at +3.6 m (level 1). Piers sit only on grid points outside each tree's protection radius; the arrival bridge meets uphill grade without a step.",
         exterior="Cedar pavilions on steel piers, in the canopy layer, under thin zinc roofs; from the ground the oaks read first and the house second.",
         interior="Eight rooms around the tree court, each looking into leaves; a continuous deck runs around the inside of the ring.",
         landscape="The ground plane is left as oak woodland understory; no lawns. Roof water to infiltration at the dripline edge, never at trunks.",
         structure="Steel piers on micropiles (no spread footings in root zones), glulam ring frame, CLT floor plates; fire hardening of the underside (WUI) is essential.",
         materials=["cedar", "zinc", "steel", "glass", "oak_floor", "glulam"],
         nearest="Forest Sanctuary (gabled pavilions among oaks)", distinct="Raised canopy ring on piers around one heritage oak; floor lifted for root protection.")
def le07(D):
    g = 7.2; names = [("ENT", "Arrival and stair"), ("K", "Kitchen", True), ("DIN", "Dining", True), ("LIV", "Living", True), ("ST", "Study"), ("B1", "Primary suite", True), ("B2", "Bedroom 2"), ("B3", "Bedroom 3 and bath")]
    cells = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
    for (i, j), nm in zip(cells, names):
        rid, n = nm[0], nm[1]; gl = len(nm) > 2
        D.room(rid, n, rect(i * g - g / 2, j * g - g / 2, i * g + g / 2, j * g + g / 2), level=1, h=3.2, glass=gl)
        D.roof("facets", "zinc", facets=shed_facets(rect(i * g - g / 2, j * g - g / 2, i * g + g / 2, j * g + g / 2), 7.0, 7.9, math.degrees(math.atan2(-j, -i)) if (i or j) else 0, .5), t=.25)
    D.room("TREE", "Oak court (open to the ground)", rect(-g / 2, -g / 2, g / 2, g / 2), level=1, kind="void")
    order = ["ENT", "K", "DIN", "LIV", "ST", "B1", "B2", "B3"]
    for a, b in zip(order, order[1:] + order[:1]): D.link(a, b)
    D.link("ENT", OUTSIDE, 1.2)
    for i in range(-1, 3):
        for j in range(-1, 3):
            x, y = (i - .5) * g, (j - .5) * g
            if abs(x) < g / 2 + .1 and abs(y) < g / 2 + .1: continue
            D.col(x, y, .18, -.15, 3.3, "steel")
    D.trees.append((0, 0, 12, "oak")); D.trees += [(-16, 8, 10, "oak"), (15, -9, 9, "oak")]
    D.extra.append((x_deck(rect(-g * 1.5, -g * 2.2, -g * .9, -g * 1.5), 3.6), 0, 0, 0))
    D.param("grid", g, "m"); D.param("floor_level", 3.6, "m", "above grade; arrival bridge from uphill"); D.main = "LIV"


@concept("L63-LE-08", "Quatrefoil Estate", "luxury_estate", "J",
         "Four-suite estate: a square hall with four round pavilions on its sides, one of them a pool.",
         geometry="Square hall 13 × 13 m; on each side a semicircular pavilion of radius 6.5 m (half the side), giving the four-lobed quatrefoil. Each lobe's arc meets two corners of the square exactly; the whole fits inside a circle of radius 13 m.",
         exterior="A tall timber-roofed square hall with four low round lobes of rammed earth under copper half-domes; the south lobe is open water.",
         interior="Square hall for living and dining 4.8 m high; three lobes are private suites (each 66 m²) with curved glazing to their own garden; the fourth is a natural pool.",
         landscape="Four quarter-gardens between the lobes: shade, fruit, herbs and meadow; a ring path joins them on the outer circle.",
         structure="Hall: four glulam corner columns and a pyramidal roof; lobes: curved rammed-earth walls with radial rafters to a half ring beam.",
         materials=["rammed_earth", "copper", "glulam", "glass", "oak_floor", "travertine", "water", "zinc"],
         nearest="none", distinct="Only quatrefoil plan in the collection.")
def le08(D):
    s = 6.5
    D.room("HALL", "Living and dining hall", rect(-s, -s, s, s), h=4.8)
    lobes = [((0, s), 0, 180, "B1", "Primary suite"), ((s, 0), -90, 90, "B2", "Suite 2"), ((-s, 0), 90, 270, "B3", "Suite 3")]
    for c, a0, a1, rid, nm in lobes:
        poly = circle(s, *c, n=12, a0=a0, a1=a1)
        D.room(rid, nm, poly, h=3.4, glass=True); D.link(rid, "HALL", 1.2)
        D.roof("dome", "copper", cx=c[0], cy=c[1], z0=3.4, r=s + .4, rise=2.0, inner="lime", t=.15)
    D.pools.append((circle(s, 0, -s, n=12, a0=180, a1=360), 1.6))
    D.link("HALL", OUTSIDE, 1.8, "glass", at=(0, -s)); D.link("HALL", OUTSIDE, 1.2, at=(-s, -3))
    D.roof("facets", "zinc", facets=pyramid_facets(rect(-s, -s, s, s), 4.8, 8.0, overhang=.4), t=.3)
    for c in ((0, s), (s, 0), (-s, 0), (0, -s)): D.c_circle(c, s)
    D.c_poly(rect(-s, -s, s, s)); D.param("hall_side", 2 * s); D.param("lobe_radius", s, "m", "half the hall side")
    for x, y in ((9, 9), (-9, 9), (9, -9), (-9, -9)): D.gardens.append((rect(x - 2.5, y - 2.5, x + 2.5, y + 2.5), "orchard"))
    D.main = "HALL"


# ================================================================== 3. ECO-VILLAGE AND COMMUNITY HOUSING
def hex_cottage(D, prefix="", a=4.5):
    v = reg_poly(6, a, rot=-90); c = (0., 0.)
    D.room(prefix + "LIV", "Living and kitchen", [c, v[0], v[1], v[2]], h=2.9, glass=True)
    D.room(prefix + "BED", "Bedroom", [c, v[2], v[3], v[4]], h=2.9)
    D.room(prefix + "BA", "Bath and bunk room", [c, v[4], v[5], v[0]], h=2.9)
    D.link(prefix + "BED", prefix + "LIV"); D.link(prefix + "BA", prefix + "LIV"); D.link(prefix + "LIV", OUTSIDE, 1.0)
    D.roof("facets", "zinc", facets=pyramid_facets(v, 2.9, 2.9 + a * .5, overhang=.6), t=.25)
    return v


@concept("L63-EV-01", "Rhombic Hex Cottage", "eco_village", "B",
         "Compact one-bedroom home (52.6 m²) for singles, couples or elders.",
         geometry="A hexagon of side 4.5 m split into three 60° rhombi from its centre (the isometric cube figure). Each rhombus is 17.5 m²: living-kitchen, bedroom, bath and bunk. Every wall is a hexagon side or a radius.",
         exterior="Lime-plastered straw-bale walls under a six-sided zinc roof with deep eaves; a single porch post at the entry.",
         interior="Three equal rooms meeting at a central post; no corridor; the bath rhombus has a roll-in shower.",
         landscape="Each cottage gets a hexagonal kitchen-garden bed of the same side on its sunny face.",
         structure="Straw bale infill in a timber frame, CRC Appendix AS path; prefabricated roof cassette.",
         materials=["lime", "cob", "zinc", "glass", "oak_floor", "gravel"],
         nearest="Earth Village pods (concept 11)", distinct="Rhombic hexagon one-bedroom type; different module and geometry from the cob pods.")
def ev01(D):
    hex_cottage(D); D.c_circle((0, 0), 4.5, "a = 4.5")
    for k in range(3): D.c_line((0, 0), reg_poly(6, 4.5, rot=-90)[2 * k])
    D.gardens.append((reg_poly(6, 2.2, 0, -7.5, rot=0), "herb")); D.param("hex_side", 4.5); D.main = "LIV"


@concept("L63-EV-02", "Golden Row Homes", "eco_village", "I",
         "Five two-storey family homes in a shared-wall row with south gardens.",
         geometry="Each home is 6.0 m wide and 6·φ = 9.71 m deep; two storeys (3.6 m floor to floor); ridges at 6.6 m, every second home's gable 0.9 m higher so each home reads on its own.",
         exterior="Lime-plastered row with timber porches; alternate gables in zinc and terracotta.",
         interior="Ground: kitchen-living across the full width to the garden, WC and accessible bedroom; first floor: two bedrooms and bath.",
         landscape="5 × 12 m south gardens, shared orchard lane at the back; bike and cart shed at the row end.",
         structure="Party walls in 300 mm rammed earth or acoustic masonry (fire separation); timber floors and roof.",
         materials=["lime", "zinc", "terracotta", "glass", "oak_floor", "cedar"],
         nearest="Farmworker homes (concept 18)", distinct="Shared-wall row type with golden proportion units.")
def ev02(D):
    w, d = 6.0, 6.0 * PHI
    for i in range(5):
        x0 = -12.5 * 1.2 + i * w; p = f"H{i + 1}_"
        D.room(p + "LIV", f"Home {i + 1} living", rect(x0, -d / 2, x0 + w, d / 2 - 3.2), h=3.0, glass=True)
        D.room(p + "BED", f"Home {i + 1} ground bedroom", rect(x0, d / 2 - 3.2, x0 + w, d / 2), h=3.0)
        D.room(p + "UP", f"Home {i + 1} upper bedrooms", rect(x0, -d / 2, x0 + w, d / 2), level=1, h=2.8)
        D.link(p + "BED", p + "LIV"); D.link(p + "LIV", OUTSIDE, 1.0)
        D.stairs.append(dict(a=(x0 + .6, d / 2 - 3.6), b=(x0 + .6, d / 2 - 3.6 - 4.8), w=.95, n=18, z0=0, z1=3.6))
        zr = 6.6 + (.9 if i % 2 else 0)
        D.roof("facets", "zinc" if i % 2 else "terracotta", facets=gable_facets(x0 + w / 2, 0, d, w, 90, 6.4, zr, .4, .0), ends=gable_ends(x0 + w / 2, 0, d, w, 90, 6.4, zr), t=.25)
        D.gardens.append((rect(x0 + .5, -d / 2 - 11, x0 + w - .5, -d / 2 - 1.5), "herb"))
    D.param("unit_width", w); D.param("unit_depth", d, "m", "width·φ"); D.main = "H3_LIV"


@concept("L63-EV-03", "Phyllotaxis Hamlet", "eco_village", "B",
         "Thirteen compact homes on a golden-angle spiral around a common house and orchard.",
         geometry="Home k (1…13) at angle k·137.508° and radius 7.5·√k m; homes are rotated to face the centre. The common house is an octagon of R = 7.5 m at the centre; paths follow the 8 and 13 parastichy spirals so every home is on two paths.",
         exterior="A loose cluster of hexagonal rhombic cottages in earth plaster with zinc roofs around a taller octagonal common house with a lantern.",
         interior="Homes are the L63-EV-01 type; the common house holds a shared kitchen, dining for 40, laundry, and guest room.",
         landscape="Orchard and food garden between homes on the spiral lines; no cars inside the hamlet; a cart path loops outside.",
         structure="As EV-01; common house glulam radial roof.",
         materials=["lime", "cob", "zinc", "glass", "oak_floor", "gravel", "glulam"],
         nearest="Earth Village pods (concept 11)", distinct="Phyllotaxis-planned hamlet with a common house.")
def ev03(D):
    ring = [("CK", "Shared kitchen", "room", "glass"), ("CD", "Dining", "room", "glass"), ("CD2", "Dining 2", "room", "glass"), None, ("LAU", "Laundry"), ("GU", "Guest room"), ("ST", "Stores"), ("ENTC", "Entry")]
    radial(D, 8, 3.2, 7.5, ("CH", "Common hall"), ring, h_core=5.0, roof_core="cone", lantern=.3, core_rise=2.5)
    links_to(D, "CH", ["CK", "CD", "CD2", "LAU", "GU", "ST", "ENTC"]); D.link("ENTC", OUTSIDE, 1.2)
    for k in range(1, 14):
        a = k * 137.50776; r = 7.5 * math.sqrt(k) + 9
        x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        E_ = Design("x", "x", "x"); hex_cottage(E_, a=4.2)
        D.merge(E_, x, y, a + 90, prefix=f"U{k:02d}_")
    D.param("golden_angle", 137.50776, "deg"); D.param("radius_rule", "r = 7.5·√k + 9", "m"); D.main = "CH"


@concept("L63-EV-04", "Cohousing Square", "eco_village", "B",
         "Eight homes and a common house around a shared square green.",
         geometry="Green 24 × 24 m; homes 6 m wide × 9.7 m deep (×φ) on three sides, common house 24 m long on the north side, open south side for sun. Corners left open as gates on the diagonals.",
         exterior="Single-storey homes in timber and lime with sedum roofs; a taller common house with a gabled zinc roof and a deep porch onto the green.",
         interior="Homes: two-bedroom, step-free, kitchens facing the green for passive overlook. Common house: kitchen, dining for 50, kids' room, workshop.",
         landscape="Shared green with play mound, fruit trees, rain garden at the low corner; private gardens behind the homes.",
         structure="Light timber frame, prefab panels; common house glulam portal frames.",
         materials=["lime", "cedar", "sedum", "zinc", "glass", "oak_floor", "meadow"],
         nearest="Farmworker homes (concept 18)", distinct="Cohousing square with a common house; collective type.")
def ev04(D):
    G = 24.0; d = 6 * PHI
    D.room("GREEN", "Shared green", rect(-G / 2, -G / 2, G / 2, G / 2), kind="court", floor="meadow")
    for side, rot in (("W", 90), ("E", -90)):
        for i in range(4):
            p = rot_pts(rect(-G / 2 + i * 6, G / 2, -G / 2 + i * 6 + 6, G / 2 + d), rot - 90 if side == "W" else rot + 90)
    # west row
    for i in range(4):
        D.room(f"W{i}", f"Home W{i + 1}", rect(-G / 2 - d, -G / 2 + i * 6, -G / 2, -G / 2 + i * 6 + 6), h=3.0, glass=True); D.link(f"W{i}", "GREEN", 1.0)
        D.room(f"E{i}", f"Home E{i + 1}", rect(G / 2, -G / 2 + i * 6, G / 2 + d, -G / 2 + i * 6 + 6), h=3.0, glass=True); D.link(f"E{i}", "GREEN", 1.0)
    bar_roof(D, rect(-G / 2 - d, -G / 2, -G / 2, G / 2), 90, 3.0, "flat", "sedum"); bar_roof(D, rect(G / 2, -G / 2, G / 2 + d, G / 2), 90, 3.0, "flat", "sedum")
    rect_rooms(D, -G / 2, G / 2, [("CK", "Common kitchen", 6), ("CD", "Common dining", 10, "room", True), ("KID", "Children's room", 4), ("WS", "Workshop", 4)], 9.0, "x", 4.0)
    bar_roof(D, rect(-G / 2, G / 2, G / 2, G / 2 + 9), 0, 4.0, "gable", "zinc", rise=2.8)
    for a, b in (("CK", "CD"), ("CD", "KID"), ("KID", "WS")): D.link(a, b)
    D.link("CD", "GREEN", 1.8, "glass"); D.link("CK", OUTSIDE, 1.0, at=(-G / 2, G / 2 + 9))
    D.trees += [(-5, -4, 7, "olive"), (5, 4, 7, "olive")]; D.param("green", G); D.main = "CD"


@concept("L63-EV-05", "Grow-Home", "eco_village", "I",
         "Adaptable family home that grows in Fibonacci steps from one module to eight.",
         geometry="Module 3.6 × 3.6 m. Stage 1 = 1 module (studio with wet core), stage 2 = 2, stage 3 = 3, stage 4 = 5, stage 5 = 8 modules (2 × 4). Each stage adds the previous two, keeping one roof line and one wet wall. The drawn model shows stage 5 with the stage boundaries.",
         exterior="Simple timber boxes with mono-pitch roofs that line up stage to stage; corrugated or standing-seam metal; the newest module can be a different cladding colour.",
         interior="Stage 5: kitchen-living (3 modules), three bedrooms, bath core, entry/utility; every module boundary has a pre-framed opening.",
         landscape="Plot laid out for the full stage 5 footprint from day one; future modules are garden beds until built.",
         structure="Panelised timber frame on helical piles at each module corner; future connections pre-installed.",
         materials=["cedar", "zinc", "glass", "oak_floor", "gravel"],
         nearest="Earth Village pods", distinct="Incremental growth type; module and stage logic.")
def ev05(D):
    m = 3.6; spec = [("CORE", "Studio and wet core (stage 1)", 0, 0), ("B1", "Bedroom (stage 2)", 1, 0), ("LIV", "Living (stage 3)", 0, 1),
                     ("K", "Kitchen (stage 4)", 1, 1), ("B2", "Bedroom 2 (stage 4)", 2, 0), ("B3", "Bedroom 3 (stage 5)", 2, 1), ("ENT", "Entry and utility (stage 5)", 3, 0), ("DIN", "Dining (stage 5)", 3, 1)]
    for rid, nm, i, j in spec:
        D.room(rid, nm, rect(i * m - 2 * m, j * m - m, (i + 1) * m - 2 * m, (j + 1) * m - m), h=2.9, glass=rid in ("LIV", "K", "DIN"))
        D.c_poly(rect(i * m - 2 * m, j * m - m, (i + 1) * m - 2 * m, (j + 1) * m - m))
    for a, b in (("CORE", "B1"), ("CORE", "LIV"), ("LIV", "K"), ("K", "B1"), ("B1", "B2"), ("K", "B3"), ("B2", "ENT"), ("B3", "DIN"), ("ENT", "DIN")): D.link(a, b)
    D.link("ENT", OUTSIDE, 1.0); D.link("CORE", OUTSIDE, 1.0)
    D.roof("facets", "zinc", facets=shed_facets(rect(-2 * m, -m, 2 * m, m), 2.9, 4.1, 90, .6), t=.25)
    D.param("module", m); D.param("stages", "1, 2, 3, 5, 8", "modules", "Fibonacci growth"); D.main = "LIV"


@concept("L63-EV-06", "Multigenerational Courtyard House", "eco_village", "I",
         "Five-bedroom family house with a separate accessible elder suite around a √2 court.",
         geometry="Court 10 × 14.14 m (√2 rectangle); L-shaped main house on the north and east; elder suite on the west as a separate unit sharing the court; the √2 diagonal is the main path.",
         exterior="Earth-plastered walls, timber screens and terracotta roofs, two scales of building around one shared garden.",
         interior="Main house: kitchen-living, four bedrooms, two baths. Elder suite: one-bedroom, step-free, roll-in shower, own kitchenette and porch onto the court.",
         landscape="Court of fruit trees, raised beds at 600 mm for seated gardening; shaded bench on the diagonal.",
         structure="Timber frame and rammed-earth thermal walls; terracotta clay tile roofs.",
         materials=["cob", "terracotta", "cedar", "glass", "oak_floor", "travertine"],
         nearest="Farmworker homes", distinct="Multigenerational type with independent elder suite.")
def ev06(D):
    W, L = 10.0, 10 * R2
    D.room("COURT", "Shared court", rect(0, 0, W, L), kind="court", floor="meadow")
    rect_rooms(D, 0, L, [("K", "Kitchen and living", 10, "room", True), ("B1", "Bedroom 1", 4.5)], 7.0, "x", 3.2)
    rect_rooms(D, W + 4.5 - 4.5, -0.0, [], 7, "y")
    rect_rooms(D, W, 0, [("B2", "Bedroom 2", 4.0), ("B3", "Bedroom 3", 4.0), ("BA", "Bath", 2.5), ("B4", "Bedroom 4", 3.64)], 4.5, "y", 3.0)
    rect_rooms(D, -6.5, 2.0, [("EK", "Elder suite living", 5.5, "room", True), ("EB", "Elder bedroom and bath", 5.0)], 6.5, "y", 3.0)
    bar_roof(D, rect(0, L, W + 4.5, L + 7), 0, 3.2, "gable", "terracotta"); bar_roof(D, rect(W, 0, W + 4.5, L), 90, 3.0, "gable", "terracotta")
    bar_roof(D, rect(-6.5, 2.0, 0, 12.5), 90, 3.0, "gable", "terracotta")
    for a, b in (("K", "B1"), ("B1", "B4"), ("B4", "BA"), ("BA", "B3"), ("B3", "B2"), ("EK", "EB")): D.link(a, b)
    D.link("K", "COURT", 1.5, "glass"); D.link("EK", "COURT", 1.2); D.link("B2", "COURT"); D.link("K", OUTSIDE, 1.2, at=(3, L + 7)); D.link("EK", OUTSIDE, 1.2, at=(-6.5, 4))
    D.gardens.append((rect(1.5, 1.5, 4.5, 6.5), "raised")); D.trees.append((7, 4, 6, "olive")); D.c_line((0, 0), (W, L), "√2 diagonal")
    D.param("court", "10 x 14.14", "m", "√2 rectangle"); D.main = "K"


@concept("L63-EV-07", "Tiny Home Circle", "eco_village", "B",
         "Six tiny homes (24 m² each) around a shared hexagonal bath, laundry and kitchen house.",
         geometry="Shared house: hexagon side 4.0 m. Six tiny homes 4 × 6 m on a circle of radius 13 m at 60° steps, each turned to face the centre, so all doors see the same commons. Porches touch the inner circle r = 9.5 m.",
         exterior="Small timber homes with shed roofs on skids or piles; a hexagonal common house with a sedum roof and a central lantern.",
         interior="Tiny homes: sleeping loft-free, single level, built-in storage; the hex house has 2 accessible baths, laundry, shared kitchen and table for 12.",
         landscape="Circular commons with fire circle and herb ring; outer ring of fruiting shrubs.",
         structure="Tiny homes as moveable or permanent; common house timber with hex roof.",
         materials=["cedar", "zinc", "sedum", "glass", "oak_floor", "gravel"],
         nearest="Earth Village pods", distinct="Tiny-home circle with shared services.")
def ev07(D):
    ring = [("SK", "Shared kitchen", "room", "glass"), ("SB1", "Accessible bath 1"), ("SB2", "Accessible bath 2"), ("SL", "Laundry"), ("SS", "Stores"), ("SE", "Entry", "room", "glass")]
    radial(D, 6, 2.0, 4.0, ("ST", "Shared table"), ring, h_core=3.6, roof_core="cone", core_rise=1.2, ring_roof_m="sedum", lantern=.3)
    links_to(D, "ST", ["SK", "SB1", "SB2", "SL", "SS", "SE"]); D.link("SE", OUTSIDE, 1.2)
    for k in range(6):
        a = 90 + 60 * k + 30; cx, cy = 13 * math.cos(math.radians(a)), 13 * math.sin(math.radians(a))
        E_ = Design("x", "x", "x"); E_.room("T", "Tiny home", rect(-2, -3, 2, 3), h=2.8, glass=True); E_.link("T", OUTSIDE, .915, at=(0, -3))
        E_.roof("facets", "zinc", facets=shed_facets(rect(-2, -3, 2, 3), 2.8, 3.6, 90, .5), t=.2)
        D.merge(E_, cx, cy, a - 90, prefix=f"H{k + 1}_")
    D.c_circle((0, 0), 13, "home circle r = 13"); D.c_circle((0, 0), 9.5); D.param("home_circle_r", 13.0); D.main = "ST"


@concept("L63-EV-08", "Communal Longhouse", "eco_village", "B",
         "Shared longhouse for 14 to 20 people: private sleeping rooms along a common hearth hall.",
         geometry="Hall 42 m long (Fibonacci 34 + 8) × 8 m, with seven 4.2 × 3.5 m sleeping rooms along each side (14 in all). The vault rises 8/φ = 4.94 m above the springing; hearths at the 1/φ points of the length.",
         exterior="A long earth-plastered building with a single continuous vaulted roof in zinc and a row of chimneys.",
         interior="One great communal room with two hearths, shared kitchen at the east end, washrooms at the west; 14 private rooms with doors onto the hall.",
         landscape="South porch along its full length; kitchen garden and wash courts at the ends.",
         structure="Glulam arches at 3.0 m centres springing from rammed-earth side walls; vault sheathing and zinc.",
         materials=["cob", "zinc", "glulam", "glass", "oak_floor", "lime"],
         nearest="Retreat lodge (concept 12)", distinct="Shared longhouse with hearth hall; communal living type.")
def ev08(D):
    L, W = 42.0, 8.0
    D.room("HALL", "Hearth hall", rect(-L / 2, -W / 2, L / 2, W / 2), h=4.2)
    n = 7
    for i in range(n):
        x0 = -L / 2 + 6 + i * 4.2
        D.room(f"S{i}", f"Sleeping room S{i + 1}", rect(x0, W / 2, x0 + 4.2, W / 2 + 3.5), h=3.0); D.link(f"S{i}", "HALL")
        D.room(f"N{i}", f"Sleeping room N{i + 1}", rect(x0, -W / 2 - 3.5, x0 + 4.2, -W / 2), h=3.0); D.link(f"N{i}", "HALL")
    D.room("KIT", "Shared kitchen", rect(L / 2, -W / 2, L / 2 + 7, W / 2), h=3.6, glass=True); D.link("KIT", "HALL", 1.5)
    D.room("WASH", "Washrooms", rect(-L / 2 - 6, -W / 2, -L / 2, W / 2), h=3.0); D.link("WASH", "HALL", 1.0)
    D.link("HALL", OUTSIDE, 1.5, at=(-L / 2 + 2, -W / 2)); D.link("HALL", OUTSIDE, 1.5, at=(L / 2 - 2, W / 2))
    D.roof("vault", "zinc", cx=0, cy=0, L=L + 1.5, W=W + 7.6, ang=0, z0=3.0, rise=W / PHI, t=.14)
    for x in (-L / 2 + L / PHI ** 2, L / 2 - L / PHI ** 2): D.cons.append(("line", (x, -W / 2), (x, W / 2), "1/φ"))
    D.param("hall_length", L); D.param("vault_rise", W / PHI); D.main = "HALL"


# ================================================================== 4. SANCTUARIES AND MEDITATION
@concept("L63-SA-01", "Sanctuary of Stillness", "sanctuary", "P",
         "Central non-denominational ceremonial sanctuary for gatherings of up to 240 seated, open to every tradition and none.",
         geometry="Dodecagon hall of circumradius 12.0 m (seat rings at 5.0, 6.6, 8.2 m) under a dome of span 24 m and rise 24/φ³ = 5.67 m with an oculus of r = 1.5 m. A ring of twelve alcoves (depth 3 m) lies outside; the entry axis passes a square water court 12 × 12 m. Nothing inside is iconographic: geometry, light and water only.",
         exterior="A broad low dome in lime plaster over a twelve-sided wall of rammed earth, with deep alcove niches between buttresses, approached across still water.",
         interior="One calm room, daylight only from the oculus and twelve low slots; concentric stone benches; no altar or fixed focal object, so any group can use it on its own terms.",
         landscape="Water court at the entry with a stepping-stone path; quiet meadow around; no amplified sound outside.",
         structure="Shell: 200 mm reinforced lime-crete or timber gridshell dome on a ring beam carried by twelve rammed-earth buttresses; full structural engineering and an assembly-occupancy egress review.",
         materials=["rammed_earth", "lime", "limestone", "travertine", "bronze", "water", "glass"],
         nearest="White Buffalo Temple & Indigenous Wisdom Center (concept 16, consultation only)", distinct="Not the Temple: a general sanctuary, outside territory G, using no Indigenous form or symbol; does not preempt the Temple consultation.",
         cultural="Respect for provenance: no Indigenous ceremonial form and no religious symbol is used. Lemuria should seek review from the consulting Indigenous partners so this building does not compete with or preempt the White Buffalo Temple.")
def sa01(D):
    ring = [("AL%d" % k, "Alcove %d" % (k + 1)) for k in range(12)]
    ring[0] = ("ENT", "Entry porch", "open")
    radial(D, 12, 12.0, 15.0, ("HALL", "Sanctuary hall"), ring, h_core=6.0, h_ring=3.2, roof_core="dome", core_rise=24 / PHI ** 3, oculus=1.5, core_floor="travertine", ring_roof_m="sedum", ring_rise=.3)
    for k in range(1, 12): D.link(f"AL{k}", "HALL", 1.2, "opening")
    D.link("HALL", "ENT", 2.4, "door")
    D.extra.append((x_seat_rings(0, 0, 5.0, 3, 1.6, 0, 360, rise=.0), 0, 0, 0))
    D.room("WC", "Water court", rect(-6, -29, 6, -17), kind="court")
    D.pools.append((rect(-5.2, -28.2, -1, -17.8), .5)); D.pools.append((rect(1, -28.2, 5.2, -17.8), .5))
    D.param("hall_capacity_seated", 240, "people", "assembly occupancy; to be confirmed by egress design"); D.main = "HALL"


@concept("L63-SA-02", "Garden of Seven Rooms", "sanctuary", "P",
         "Contemplative walled garden: seven open-air rooms in a φ sequence, each for a different kind of quiet.",
         geometry="Seven square garden rooms, each side = previous/φ^½ (×0.786), from 13.0 m down to 3.1 m, stepping alternately east and north, each centred on the wall it shares with the last, so every threshold turns the walker 90° and the rooms close in toward the smallest. Walls 2.4 m high, earth.",
         exterior="Low earth walls with single framed openings, roofless except a small timber shelter in the last room.",
         interior="Rooms: arrival meadow, water room, shade (oak), scent (herbs), sound (dry stream of stones), light (white wall), and the stillness room.",
         landscape="All planting native or Mediterranean, low water; benches in every room; a level DG path 1.5 m wide throughout.",
         structure="Garden walls in rammed earth on rubble trench footings, 2.4 m, freestanding with buttress returns.",
         materials=["rammed_earth", "gravel", "meadow", "glulam", "limestone", "water"],
         nearest="Healing gardens (concept 29)", distinct="Walled sequence of seven contemplative rooms; not a garden pavilion with greenhouses.",
         cultural="Avoids labyrinths and named religious garden forms; the spiral sequence is an original layout.")
def sa02(D):
    s = 13.0; x, y = 0., 0.
    names = ["Arrival meadow", "Water room", "Shade room", "Scent room", "Stone stream room", "Light room", "Stillness room"]
    sq = []
    for i, nm in enumerate(names):
        D.room(f"G{i}", nm, rect(x, y, x + s, y + s), h=2.4, kind="walled"); sq.append((x, y, s))
        s2 = s * (1 / PHI) ** .5
        if i % 2 == 0: x, y = x + s, y + (s - s2) / 2      # step east, centred on the shared wall
        else: x, y = x + (s - s2) / 2, y + s               # step north, centred on the shared wall
        s = s2
    for i in range(6): D.link(f"G{i}", f"G{i + 1}", 1.5, "opening")
    D.link("G0", OUTSIDE, 1.8, "opening")
    g6 = sq[6]; D.roof("facets", "cedar", facets=pyramid_facets(rect(g6[0] + .4, g6[1] + .4, g6[0] + g6[2] - .4, g6[1] + g6[2] - .4), 2.6, 3.4, overhang=.3), t=.15)
    for xx, yy, ss in sq: D.c_poly(rect(xx, yy, xx + ss, yy + ss))
    x1, y1, s1 = sq[1]; D.pools.append((rect(x1 + 2, y1 + 2, x1 + s1 - 2, y1 + s1 - 2), .3))
    x2, y2, s2 = sq[2]; D.trees.append((x2 + s2 / 2, y2 + s2 / 2, 9, "oak"))
    x3, y3, s3 = sq[3]; D.gardens.append((rect(x3 + 1.2, y3 + 1.2, x3 + s3 - 1.2, y3 + s3 - 1.2), "herb"))
    D.param("first_room", 13.0); D.param("ratio", (1 / PHI) ** .5, "-", "each room side = previous / √φ"); D.main = "G0"


@concept("L63-SA-03", "Woodland Cells", "sanctuary", "R",
         "Three single-person meditation cells on piers along a woodland path.",
         geometry="Square-in-circle cell: floor square 3.0 m inscribed in a circle of r = 2.12 m (3/√2); roof is the circumscribed square of the circle (4.24 m) rotated 45°, so eaves overhang each wall by exactly 0.62 m. Three cells on a 21 m path, spaced 8 and 13 m.",
         exterior="Small cedar rooms raised 600 mm on four screw piles, pyramid roofs turned 45° to the walls; no glass on the path side.",
         interior="One window in each, low and wide at seated eye level, framing ground and trunks, not sky; a fixed bench.",
         landscape="Built without removing trees; path of chipped wood; cells are in Conservation Sanctuary edges only where the habitat survey allows.",
         structure="Screw piles, timber platform, SIP walls; no concrete.",
         materials=["cedar", "zinc", "glass", "glulam", "gravel"],
         nearest="Trails and meditation stations (concept 31)", distinct="Enclosed single-person cells, not open stations.")
def sa03(D):
    for k, x in enumerate((0., 8., 21.)):
        p = rect(x - 1.5, -1.5, x + 1.5, 1.5); D.room(f"C{k + 1}", f"Cell {k + 1}", p, h=2.6); D.link(f"C{k + 1}", OUTSIDE, .915, at=(x, -1.5))
        D.roof("facets", "zinc", facets=pyramid_facets(rot_pts(rect(x - 2.12, -2.12, x + 2.12, 2.12), 45, x, 0), 2.6, 3.6, overhang=0.0), t=.18)
        D.c_circle((x, 0), 3 / R2); D.c_poly(p)
    D.trees += [(4, 5, 11, "oak"), (14, -5, 10, "oak"), (11, 6, 9, "oak"), (-5, 4, 10, "oak"), (25, 5, 9, "oak")]
    D.param("cell_side", 3.0); D.param("roof_square", 3 * R2, "m", "circumscribed and rotated 45°"); D.main = "C1"


@concept("L63-SA-04", "Dawn Terrace", "sanctuary", "P",
         "East-facing outdoor gathering terrace for sunrise, for 120 people, with a light shade canopy.",
         geometry="Half-ring of five seating steps (r = 6.0 m stepping by 1.2 m) opening east; the stage point is the circle centre. The canopy is a φ rectangle 13 × 8 m held on six posts at the back of the seats.",
         exterior="Stone seat rings cut into a gentle slope; a thin timber pergola canopy behind; no walls.",
         interior="Outdoor only. Accessible seats at the top ring and a level aisle at the front.",
         landscape="Natural slope used for the seating; native meadow and oaks frame the eastern horizon; no lighting except low step lights.",
         structure="Stone or rammed-earth seat walls; timber canopy on steel shoes.",
         materials=["limestone", "glulam", "gravel", "meadow"],
         nearest="none", distinct="Outdoor sunrise terrace; no building.")
def sa04(D):
    D.room("STAGE", "Stage circle", circle(3.0, n=24), kind="open", floor="limestone")
    D.extra.append((x_seat_rings(0, 0, 6.0, 5, 1.2, 90, 270, rise=.4), 0, 0, 0))
    D.extra.append((x_pergola(rect(-14.2, -6.5, -6.2, 6.5), 3.6, .7), 0, 0, 0))
    for y in (-6.5, -2.2, 2.2, 6.5):
        D.col(-14.2, y, .12, 0, 3.8); D.col(-6.2, y, .12, 2.0, 3.8)
    D.c_circle((0, 0), 6.0, "seat ring 1"); D.c_circle((0, 0), 12.0); D.c_poly(rect(-14.2, -6.5, -6.2, 6.5)); D.bbox_extra = circle(12.5, n=12)
    D.param("first_seat_radius", 6.0); D.param("seat_step", 1.2); D.main = "STAGE"


@concept("L63-SA-05", "Light Well Chamber", "sanctuary", "R",
         "Earth-sheltered round chamber for silence with one opening aligned to the winter-solstice sunrise.",
         geometry="Round chamber (16-sided, r = 3.6 m), height 4.2 m, under an earth mound; the entry passage (1.2 m wide, 9 m long) is cut on azimuth 118°, the winter-solstice sunrise bearing at 34.4° N on a level horizon (to be corrected for the real skyline). A 0.9 m oculus admits zenith light.",
         exterior="A grassy mound with a limestone-lined entry slot and a bronze oculus ring at the top; nothing else visible.",
         interior="Cool, quiet, dim; a stone bench ring; on the solstice morning a beam runs down the passage to the far wall.",
         landscape="Mound planted with native grasses; drainage around the base; no planting in the alignment.",
         structure="Reinforced shotcrete or masonry dome under earth (heavy loads, waterproofing, drainage, geotechnical review).",
         materials=["limestone", "lime", "meadow", "bronze", "travertine"],
         nearest="none", distinct="Earth-sheltered solar-aligned chamber.",
         cultural="Solar alignment is a general astronomical rule, not tied to any tradition; avoid naming or imitating any sacred site.")
def sa05(D):
    th = 90 - 118   # math angle of azimuth 118°
    CHP = reg_poly(16, 3.6, rot=th - 11.25)
    D.room("CH", "Chamber", CHP, h=3.0, floor="travertine")
    p0, p1 = CHP[0], CHP[1]; d = (math.cos(math.radians(th)), math.sin(math.radians(th)))
    D.room("PAS", "Entry passage", [p0, (p0[0] + d[0] * 9, p0[1] + d[1] * 9), (p1[0] + d[0] * 9, p1[1] + d[1] * 9), p1], h=2.4, floor="limestone")
    D.link("PAS", "CH", 1.0); D.link("PAS", OUTSIDE, 1.0, at=(p0[0] + d[0] * 9, p0[1] + d[1] * 9))
    D.roof("dome", "meadow", cx=0, cy=0, z0=-.2, r=8.5, rise=4.6, oculus=.45, inner="lime", t=1.2)
    D.c_line((0, 0), (d[0] * 16, d[1] * 16), "az 118°"); D.c_circle((0, 0), 3.6)
    D.param("alignment_azimuth", 118.0, "deg", "winter-solstice sunrise, level horizon, 34.4°N; correct for skyline"); D.main = "CH"


@concept("L63-SA-06", "Grove Circle", "sanctuary", "R",
         "A living sanctuary: a ring of twelve oaks planted now, with a stone seat circle, to mature over decades.",
         geometry="Twelve trees at 30° on a circle r = 13.0 m (spacing 6.73 m, an oak's mature crown); seat ring r = 8.0 m (= 13/φ); open centre r = 5 m (= 8/φ).",
         exterior="At first a ring of young oaks and a low stone circle; at maturity a domed green room of canopy.",
         interior="Outdoor only; level DG floor; seat ring with backrest segments for accessibility.",
         landscape="Oak acorns from on-site parent trees (local genetics); irrigation only for establishment; grazing excluded until established.",
         structure="Stone seat wall on rubble footing; no buildings.",
         materials=["limestone", "gravel", "meadow"],
         nearest="none", distinct="Planted living sanctuary.")
def sa06(D):
    D.room("FLOOR", "Grove floor", circle(9.0, n=36), kind="open", floor="gravel")
    for k in range(12):
        a = math.radians(30 * k); D.trees.append((13 * math.cos(a), 13 * math.sin(a), 7 + (k % 3), "oak"))
    D.extra.append((x_seat_rings(0, 0, 8.0, 1, .5, 0, 360, rise=.45), 0, 0, 0))
    D.c_circle((0, 0), 13.0, "trees"); D.c_circle((0, 0), 8.0, "seats = 13/φ"); D.c_circle((0, 0), 5.0, "centre = 8/φ")
    D.param("tree_circle_r", 13.0); D.bbox_extra = circle(17, n=12); D.main = "FLOOR"


# ================================================================== 5. WELLNESS AND RETREAT
@concept("L63-WR-01", "Thermal Bath House", "wellness", "C",
         "Bath house for 40 guests: warm, temperate and cool pools in a sequence of vaulted rooms. Rest and pleasure only; no medical claims.",
         geometry="Three vaulted bays 8 m wide in a row, lengths 13, 8 and 5 m (Fibonacci) for warm, temperate and cool; changing rooms and rest room alongside; a φ-proportioned outdoor pool 13 × 8 m beyond.",
         exterior="Low rammed-earth walls with grass-covered vaults; bronze vents; it reads as part of the hill.",
         interior="Dim stone rooms, each pool lit by one roof slot; rest room with a view and timber loungers.",
         landscape="Outdoor pool edged in reeds; heat recovered from a ground-source loop; all water treatment by health-code engineer (public pool).",
         structure="Glulam or masonry vaults with waterproofing and earth cover; pool tanks in concrete; corrosion-resistant fixings.",
         materials=["rammed_earth", "sedum", "limestone", "travertine", "water", "glulam", "glass"],
         nearest="Retreat resort spa (concept 12)", distinct="Stand-alone public bath house in Fibonacci vaults.")
def wr01(D):
    x = -13.0
    for rid, nm, L in (("WARM", "Warm pool hall", 13.0), ("TEMP", "Temperate pool hall", 8.0), ("COOL", "Cool pool hall", 5.0)):
        D.room(rid, nm, rect(x, 0, x + L, 8), h=3.2, floor="travertine"); D.roof("vault", "sedum", cx=x + L / 2, cy=4, L=L, W=8.8, ang=0, z0=3.0, rise=2.0, t=.3)
        D.pools.append((rect(x + 1.2, 1.5, x + L - 1.2, 6.5), 1.2)); x += L
    rect_rooms(D, -13, -6, [("CH1", "Changing", 6.5), ("CH2", "Changing", 6.5), ("REST", "Rest room", 13, "room", True)], 6, "x", 3.2)
    bar_roof(D, rect(-13, -6, 13, 0), 0, 3.2, "flat", "sedum")
    for a, b in (("WARM", "TEMP"), ("TEMP", "COOL"), ("CH1", "WARM"), ("CH2", "WARM"), ("REST", "TEMP"), ("CH1", "CH2"), ("COOL", "REST")): D.link(a, b, 1.2)
    D.link("CH1", OUTSIDE, 1.5); D.link("REST", OUTSIDE, 1.8, "glass")
    D.pools.append((rect(-6.5, -21, 6.5, -13), 1.4)); D.param("bay_lengths", "13, 8, 5", "m"); D.main = "WARM"


@concept("L63-WR-02", "Movement Hall", "wellness", "C",
         "Twelve-sided timber hall with a sprung floor for yoga, dance and gentle movement for 40 people.",
         geometry="Dodecagon of circumradius 9.0 m (floor 243 m²); twelve glulam rafters rise to a compression ring at 9.0/φ² = 3.44 m radius, which carries a glazed clerestory drum 1.2 m high. Wall height 3.6 m; ring at 5.83 m, drum top 7.0 m.",
         exterior="Cedar-clad twelve-sided hall, low glazing band at floor level to the meadow, a clerestory crown.",
         interior="Uninterrupted floor; daylight from low glazing and the crown; no columns; storage and changing in a separate linked wing.",
         landscape="Level lawn ring outside for outdoor classes; shade trees on the west.",
         structure="Twelve glulam rafters to a steel compression ring; braced in the wall plane; sprung floor on battens.",
         materials=["cedar", "zinc", "glulam", "glass", "oak_floor"],
         nearest="L58 octagonal council house (concept 34)", distinct="Twelve-sided clear-span movement hall; different function and frame.")
def wr02(D):
    C = reg_poly(12, 9.0, rot=-90 - 15)
    D.room("HALL", "Movement hall", C, h=3.6, glass=True)
    ap = 9.0 * math.cos(math.radians(15)); hw = 9.0 * math.sin(math.radians(15))
    rect_rooms(D, -hw, ap, [("CHG", "Changing and stores", 2 * hw)], 4.0, "x", 3.0); bar_roof(D, rect(-hw, ap, hw, ap + 4), 0, 3.0, "flat", "sedum")
    D.link("CHG", "HALL", 1.2); D.link("HALL", OUTSIDE, 1.8, "glass", at=(0, -9)); D.link("CHG", OUTSIDE, 1.0)
    inner = reg_poly(12, 9 / PHI ** 2, rot=-90 - 15)
    D.roof("facets", "zinc", facets=pyramid_facets(C, 3.6, 7.2, overhang=.9, lantern=1 / PHI ** 2), t=.3)
    zt = 3.6 + 3.6 * (1 - 1 / PHI ** 2)
    D.roof("facets", "zinc", facets=pyramid_facets(inner, zt + 1.2, zt + 2.0, overhang=.4), t=.2)
    for x, y in inner: D.col(x, y, .1, zt, zt + 1.2, "bronze")
    def drum(M, dx, dy, rot):
        for i in range(12):
            a, b = inner[i], inner[(i + 1) % 12]; M.face([(*a, zt), (*b, zt), (*b, zt + 1.2), (*a, zt + 1.2)], "glass")
    D.extra.append((drum, 0, 0, 0))
    D.c_circle((0, 0), 9.0); D.c_circle((0, 0), 9 / PHI ** 2, "ring = R/φ²"); D.param("hall_circumradius", 9.0); D.param("crown_ring_radius", 9 / PHI ** 2, "m", "R/φ²"); D.main = "HALL"


@concept("L63-WR-03", "Spiral Rest Cabins", "wellness", "E",
         "Eight guest cabins stepping down a slope along a golden spiral path, each turned to its own view.",
         geometry="Cabin k at polar angle 50·k degrees on a logarithmic spiral r = 6·φ^(2θ/π) (θ in radians), so the spacing grows by φ every quarter turn; cabins 4.0 × 6.5 m (≈ φ).",
         exterior="Small cedar cabins with zinc shed roofs and a deep porch each; all face outward, never into each other.",
         interior="One room with bed, desk, shower room; full-height glass to the porch.",
         landscape="Path along the spiral in stabilised DG at under 1:20; shrubs between cabins for privacy.",
         structure="Screw-pile timber cabins; minimal grading.",
         materials=["cedar", "zinc", "glass", "oak_floor", "gravel"],
         nearest="Retreat center cabins (concept 14)", distinct="Spiral-planned cabin set with growth spacing; not a row.")
def wr03(D):
    pts = []
    for k in range(8):
        th = math.radians(50 * k); r = 6 * PHI ** (2 * th / math.pi); x, y = r * math.cos(th), r * math.sin(th); pts.append((x, y))
        E_ = Design("x", "x", "x"); E_.room("C", "Cabin", rect(-2, -3.25, 2, 3.25), h=2.9, glass=True); E_.link("C", OUTSIDE, .915, at=(0, -3.25))
        E_.roof("facets", "zinc", facets=shed_facets(rect(-2, -3.25, 2, 3.25), 2.9, 3.7, 90, .6), t=.2)
        D.merge(E_, x, y, math.degrees(th) + 90, prefix=f"K{k + 1}_")
    D.c_poly(pts, closed=False); D.param("spiral", "r = 6·φ^(2θ/π)", "m"); D.main = "K1_C"


@concept("L63-WR-04", "Sensory Garden Shelter", "wellness", "P",
         "Accessible therapeutic garden with raised beds and a pergola shelter: touch, scent, sound and shade. Not a medical facility.",
         geometry="Golden rectangle garden 34 × 21 m; pergola 13 × 8 m on its long axis at the φ point; raised beds 600 mm high on a 1.5 m wide grid of paths so every bed is reachable from a wheelchair (max reach 600 mm from each side of a 1.2 m bed).",
         exterior="Low timber pergola with climbing vines, stone raised beds, a small water runnel along the path.",
         interior="Sheltered seating under the pergola, a potting bench at accessible height.",
         landscape="Sequenced planting: scented (sage, lavender), textured (grasses), edible (strawberries, herbs), sound (dry grasses, water).",
         structure="Timber pergola; raised beds in stone or rammed earth.",
         materials=["glulam", "limestone", "gravel", "meadow", "water"],
         nearest="Healing gardens (concept 29)", distinct="Fully accessible sensory garden with raised beds; no greenhouse.")
def wr04(D):
    D.room("GARDEN", "Sensory garden", rect(-17, -10.5, 17, 10.5), kind="open", floor="gravel")
    for i in range(-3, 4):
        if i in (-1, 0, 1): continue
        for j in (-1, 1): D.gardens.append((rect(i * 4 - 1.25, j * 5 - 3.5, i * 4 + 1.25, j * 5 + 3.5), "raised"))
    D.extra.append((x_pergola(rect(-6.5, -4, 6.5, 4), 2.9, .6), 0, 0, 0))
    for x in (-6.5, 0, 6.5):
        for y in (-4, 4): D.col(x, y, .1, 0, 3.15)
    D.extra.append((x_bench(-4, -.4, 4, .4), 0, 0, 0)); D.pools.append((rect(-15, -.4, -8, .4), .2))
    D.c_poly(rect(-17, -10.5, 17, 10.5), "34 × 21"); D.c_poly(rect(-6.5, -4, 6.5, 4)); D.param("garden", "34 x 21", "m", "Fibonacci pair ≈ φ"); D.param("pergola", "13 x 8", "m"); D.param("raised_bed_width", 2.5, "m", "reachable 1.25 m from each side; raised 0.6 m"); D.param("path_width", 1.5); D.main = "GARDEN"


@concept("L63-WR-05", "Guest Lodge of Three Courts", "wellness", "C",
         "Twelve-room guest lodge of three hexagonal courts, four rooms each, with a shared lounge.",
         geometry="Three hex courts of side 5.0 m on the flower-of-life lattice; around each court a ring of four 3.2 m-deep rooms on four sides and two open sides (entry and view). Court centres form an equilateral triangle of side 22 m; the lounge hexagon sits at its centroid.",
         exterior="Low earth-plastered rings with sedum roofs; each court has a single olive.",
         interior="Rooms 26 m² each with bath and a door to their court; the shared lounge is a fourth hex at the junction.",
         landscape="Courts are quiet gardens; paths between them shaded by pergolas.",
         structure="Timber frame, rammed-earth party walls for acoustic separation.",
         materials=["cob", "sedum", "glass", "oak_floor", "travertine", "glulam"],
         nearest="Retreat lodge (concept 12)", distinct="Hex court lodge type.")
def wr05(D):
    a = 5.0
    for k, (cx, cy) in enumerate([(0, 0), (22.0, 0), (11.0, 19.05)]):
        E_ = Design("x", "x", "x")
        ring = [None, ("R1", "Guest room 1"), ("R2", "Guest room 2"), ("R3", "Guest room 3"), ("R4", "Guest room 4"), None]
        radial(E_, 6, a, a + 3.6, ("COURT", "Guest court"), ring, h_ring=3.0, core_kind="court", core_floor="meadow", ring_roof_m="sedum", ring_rise=-.4, rot=-120)
        for r in ("R1", "R2", "R3", "R4"): E_.link(r, "COURT", 1.0)
        E_.trees.append((0, 0, 6, "olive"))
        D.merge(E_, cx, cy, 0, prefix=f"C{k + 1}_")
    D.room("LNG", "Shared lounge", reg_poly(6, 4.0, 11.0, 6.35, rot=0), h=3.6, glass=True); D.link("LNG", OUTSIDE, 1.5)
    D.roof("facets", "zinc", facets=pyramid_facets(reg_poly(6, 4.0, 11.0, 6.35, rot=0), 3.6, 5.2, overhang=.6), t=.25); D.param("hex_side", 5.0); D.param("court_triangle_side", 22.0, "m", "court centres on an equilateral triangle"); D.main = "LNG"


@concept("L63-WR-06", "Sauna and Plunge Pavilion", "wellness", "O",
         "Wood-fired sauna, warm room and cold-plunge pond beside water. Rest and pleasure; no health claims.",
         geometry="Two regular octagons, sauna r = 2.6 m and warm room r = 2.6·φ = 4.21 m, touching along one face so the sauna door opens straight into the warm room; the round plunge pond (r = 2.4 m) sits 7 m south on the axis between them.",
         exterior="Two round timber buildings with conical cedar-shingle-look zinc roofs and a stone chimney; a round plunge pond with a timber edge.",
         interior="Sauna with tiered benches; warm room with a stove and benches for cooling off; accessible bench and shower in the warm room.",
         landscape="Reed edge to the plunge pond, stepping stones, a sheltered outdoor rest terrace.",
         structure="Log or stud timber; sauna stove by certified installer, fire separation and spark arrestor (WUI).",
         materials=["cedar", "zinc", "limestone", "water", "glass"],
         nearest="Healing campus pavilions (concept 13)", distinct="Small round sauna pair and plunge pond.")
def wr06(D):
    r1, r2 = 2.6, 2.6 * PHI; k = math.cos(math.radians(22.5))
    c1, c2 = (-r1 * k, 0.), (r2 * k, 0.)
    S1, S2 = reg_poly(8, r1, *c1, rot=22.5), reg_poly(8, r2, *c2, rot=22.5)
    D.room("SAU", "Sauna", S1, h=2.6, floor="travertine"); D.room("WARM", "Warm room", S2, h=2.9, glass=True)
    D.link("SAU", "WARM"); D.link("WARM", OUTSIDE, 1.0, at=(c2[0], -r2))
    D.roof("facets", "zinc", facets=pyramid_facets(S1, 2.6, 2.6 + r1 * .8, overhang=.5), t=.2); D.roof("facets", "zinc", facets=pyramid_facets(S2, 2.9, 2.9 + r2 * .8, overhang=.5), t=.2)
    D.pools.append((circle(2.4, 0, -7.0, n=16), 1.4)); D.c_circle(c1, r1); D.c_circle(c2, r2, "r·φ"); D.c_circle((0, -7.0), 2.4)
    D.param("sauna_r", r1); D.param("warm_room_r", r2, "m", "sauna r·φ"); D.main = "WARM"


# ================================================================== 6. COMMUNITY AND EDUCATION
@concept("L63-CE-01", "Lemuria Headquarters", "community", "J",
         "Lemuria's headquarters: offices, council room, exhibition and café around a ten-sided forum court.",
         geometry="Decagon court of circumradius 12 m; two-storey ring of ten trapezoid bays to R = 12·φ = 19.4 m. Ten-fold symmetry gives two interlocking pentagons for the main entrances (south and north) and the council room on the axis.",
         exterior="Two-storey ring in rammed earth and timber with a continuous green roof; an arcade on the court side; the court is open to the sky with a single large oak.",
         interior="Ground: exhibition, café, council room and visitor reception; level 1: open offices and meeting rooms in every bay, with views both in and out.",
         landscape="Forum court as a shaded public square; south forecourt with bicycle parking and EV-charging bays screened by planting.",
         structure="CLT floor and roof on glulam frames; rammed-earth stair and core walls for bracing; lift on the north axis.",
         materials=["rammed_earth", "sedum", "glulam", "glass", "oak_floor", "travertine", "cedar"],
         nearest="Partner campus hall prototype (concept 19); D6 partner headquarters (open)", distinct="A new candidate for HQ; it does not decide D6.")
def ce01(D):
    names = [("ENT", "Reception and entry", "room", "glass"), ("EXH", "Exhibition", "room", "glass"), ("EXH2", "Exhibition 2", "room", "glass"), ("CAF", "Café", "room", "glass"), ("MEET", "Meeting rooms"),
             ("COU", "Council room", "room", "glass"), ("LIFT", "Lift and stair"), ("WC", "WCs"), ("WS", "Workshop"), ("LIB", "Library")]
    radial(D, 10, 12.0, 12 * PHI, ("FORUM", "Forum court"), names, h_ring=3.6, core_kind="court", core_floor="travertine", ring_roof_m="sedum", ring_rise=-.4)
    for i in range(10):
        a, b = names[i][0], names[(i + 1) % 10][0]; D.link(a, b, 1.2)
    for r in ("ENT", "CAF", "COU", "EXH"): D.link(r, "FORUM", 1.8, "glass")
    D.link("ENT", OUTSIDE, 2.0, "glass"); D.link("LIFT", OUTSIDE, 1.2)
    C = reg_poly(10, 12.0, rot=-90 - 18); O = reg_poly(10, 12 * PHI, rot=-90 - 18)
    for k in range(10): D.room(f"OF{k}", f"Offices bay {k + 1}", [C[k], C[(k + 1) % 10], O[(k + 1) % 10], O[k]], level=1, h=3.4, glass=k % 2 == 0)
    D.roofs = [r for r in D.roofs]  # ring roof was set at single-storey height; lift it
    D.roofs[-1]["facets"] = [[(x, y, z + 3.6) for x, y, z in f] for f in D.roofs[-1]["facets"]]
    D.stairs.append(dict(a=(-1.5, 14.0), b=(-1.5, 18.5), w=1.2, n=22, z0=0, z1=3.6))
    D.trees.append((0, 0, 13, "oak")); D.main = "CAF"


@concept("L63-CE-02", "Learning Commons", "community", "J",
         "Open-air school: five classrooms fanned around a half-round commons for 120 learners of all ages.",
         geometry="Fan of 150° divided into five 30° classroom wedges between r = 10 m and r = 18 m; the commons is the half-disc r = 10 m with a 6 m teaching circle at its centre.",
         exterior="Five timber classrooms with fully openable glass doors to the commons; green roofs rising outward.",
         interior="Each classroom is 58.6 m²; sliding walls let two combine; accessible WC between bays.",
         landscape="Commons as a teaching garden with a seat step; outer edge planted as a native-plant classroom.",
         structure="Glulam radial frames, CLT roof; rammed-earth wedge end walls.",
         materials=["cedar", "sedum", "glass", "glulam", "oak_floor", "rammed_earth", "gravel"],
         nearest="Partner campus hall (concept 19)", distinct="Fan-shaped multi-classroom school.")
def ce02(D):
    specs = [("CL1", "Classroom 1", "room", "glass"), ("CL2", "Classroom 2", "room", "glass"), ("CL3", "Classroom 3", "room", "glass"), ("CL4", "Classroom 4", "room", "glass"), ("CL5", "Classroom 5", "room", "glass")]
    fan(D, 10.0, 18.0, 15, 165, specs, h=3.6, roof_m="sedum", rise=-.6, n_arc=2)
    D.room("COMM", "Commons", sector(0, 0, 0, 10.0, 15, 165, 10), kind="open", floor="gravel")
    for k in range(1, 6): D.link(f"CL{k}", "COMM", 1.8, "glass")
    for a, b in zip(["CL1", "CL2", "CL3", "CL4"], ["CL2", "CL3", "CL4", "CL5"]): D.link(a, b, 1.2)
    D.link("CL3", OUTSIDE, 1.2, at=(0, 18))
    D.extra.append((x_seat_rings(0, 0, 4.5, 2, 1.0, 15, 165, rise=.4), 0, 0, 0)); D.main = "CL3"


@concept("L63-CE-03", "Gathering Hall", "community", "L",
         "Village gathering hall for 400 standing or 250 at tables: dances, feasts, markets in the rain.",
         geometry="Golden rectangle 34 × 21 m clear span under eleven glulam arches at 3.4 m centres (34/10); arch rise 21/φ² = 8.0 m. Kitchen and service bar 21 × 8 m on the north; south porch 34 × 5 m.",
         exterior="A big quiet barrel of standing-seam zinc on low earth walls; the south wall is glazed doors under a deep porch.",
         interior="A warm timber vault over one open floor; stage at the west end; acoustic timber slats.",
         landscape="Market square in front, with trees in a 6.8 m grid for shade.",
         structure="Three-hinged glulam arches on concrete thrust blocks; bracing in roof plane; assembly occupancy egress and fire design required.",
         materials=["glulam", "zinc", "rammed_earth", "glass", "oak_floor", "travertine"],
         nearest="Retreat center hall (concept 14)", distinct="Large clear-span assembly hall for the village.")
def ce03(D):
    D.room("HALL", "Gathering hall", rect(-17, -10.5, 17, 10.5), h=4.0, glass=True)
    rect_rooms(D, -10.5, 10.5, [("KIT", "Kitchen", 13), ("SRV", "Stores and WCs", 8)], 8.0, "x", 3.4)
    bar_roof(D, rect(-10.5, 10.5, 10.5, 18.5), 0, 3.4, "flat", "sedum")
    D.room("PORCH", "South porch", rect(-17, -15.5, 17, -10.5), kind="open")
    D.link("KIT", "HALL", 1.5); D.link("SRV", "HALL", 1.2); D.link("HALL", "PORCH", 2.4, "glass"); D.link("KIT", OUTSIDE, 1.2)
    D.roof("vault", "zinc", cx=0, cy=-2.5, L=35, W=31, ang=0, z0=3.4, rise=8.0, t=.18)
    for k in range(11): D.cons.append(("line", (-17 + k * 3.4, -10.5), (-17 + k * 3.4, 10.5), None))
    for i in range(-2, 3):
        for j in (0, 1): D.trees.append((i * 6.8, -22 - j * 6.8, 7, "sycamore"))
    D.param("span", 21.0); D.param("arch_spacing", 3.4); D.param("arch_rise", 8.0, "m", "21/φ²"); D.main = "HALL"


@concept("L63-CE-04", "Makers' Barn", "community", "F",
         "Creative collaboration workshop: wood, clay, textile and digital studios under north-light sawtooth roofs.",
         geometry="Barn 30 × 18.5 m (φ) divided into five 6 m sawtooth bays; each roof tooth is a 3:φ triangle with the glazed face due north for even light. A central street 3.6 m wide runs the length.",
         exterior="Corrugated zinc sawtooth roof, timber walls, big sliding doors at both ends of the street.",
         interior="Five studios each 6 × 7.5 m on either side of the street; shared tool library and spray-booth (ventilated) at the end.",
         landscape="Yard for outdoor making with a crane beam; collection of rainwater from every valley gutter.",
         structure="Steel or glulam portal frames at 6 m; valley gutters to a cistern.",
         materials=["zinc", "cedar", "glass", "glulam", "terracotta", "steel"],
         nearest="Golden Solar Estate (sawtooth sun bar); Majestic Studios (concept 15)", distinct="North-light workshop barn for makers; not a residence or film stage.")
def ce04(D):
    W, L = 18.5, 30.0
    rect_rooms(D, -15, 3.6 / 2, [("W1", "Wood studio", 6), ("W2", "Clay studio", 6), ("W3", "Textile studio", 6), ("W4", "Digital studio", 6), ("W5", "Tool library", 6)], 7.45, "x", 4.0)
    rect_rooms(D, -15, -W / 2, [("S1", "Studio 6", 6), ("S2", "Studio 7", 6), ("S3", "Studio 8", 6), ("S4", "Studio 9", 6), ("S5", "Finishing room", 6)], 7.45, "x", 4.0)
    D.room("ST", "Studio street", rect(-15, -1.8, 15, 1.8), h=4.0)
    for k in range(1, 6): D.link(f"W{k}", "ST", 1.5); D.link(f"S{k}", "ST", 1.5)
    D.link("ST", OUTSIDE, 3.0, at=(-15, 0)); D.link("ST", OUTSIDE, 3.0, at=(15, 0))
    bar_roof(D, rect(-15, -W / 2, 15, W / 2), 0, 4.0, "sawtooth", "zinc", rise=2.6); D.param("barn", "30 x 18.5", "m", "≈ φ"); D.param("bay", 6.0); D.param("street_width", 3.6); D.main = "ST"


@concept("L63-CE-05", "Library Rotunda", "community", "L",
         "Two-storey community library and archive in a round reading room with a domed reading gallery.",
         geometry="Cylinder r = 10.0 m; inner reading void r = 10/φ = 6.18 m open through both levels; shelves on the ring between; dome rise 10/φ² = 3.82 m with oculus r = 1.0 m.",
         exterior="A round limestone drum with a copper dome, ringed by a colonnade of 16 timber columns at r = 11.8 m.",
         interior="A double-height reading room under the oculus; stacks on the ring at both levels; children's corner and archive vault on the ground.",
         landscape="Reading garden in the shade of the colonnade; quiet zone around.",
         structure="Masonry drum carries the dome; inner ring of 8 columns carries the gallery; archive fire and climate control to be designed.",
         materials=["limestone", "copper", "glulam", "glass", "oak_floor", "lime"],
         nearest="none", distinct="Library rotunda type.")
def ce05(D):
    D.room("READ", "Reading room", circle(10.0, n=32), h=3.6, glass=True)
    D.room("GAL", "Reading gallery", circle(10.0, n=32), level=1, h=3.2)
    D.link("READ", OUTSIDE, 1.5, "glass", at=(0, -10))
    D.roof("dome", "copper", cx=0, cy=0, z0=6.8, r=10.4, rise=10 / PHI ** 2, oculus=1.0, inner="lime", t=.2)
    for k in range(16):
        a = math.radians(360 * k / 16); D.col(11.8 * math.cos(a), 11.8 * math.sin(a), .16, 0, 4.2)
    for k in range(8):
        a = math.radians(360 * k / 8 + 22.5); D.col(6.18 * math.cos(a), 6.18 * math.sin(a), .2, 0, 3.6)
    D.roof("facets", "zinc", facets=frustum_facets(0, 0, 32, 10.0, 12.6, 4.6, 4.2), t=.2)
    D.stairs.append(dict(a=(7.0, -3.0), b=(7.0, 2.5), w=1.2, n=20, z0=0, z1=3.6))
    D.c_circle((0, 0), 10.0); D.c_circle((0, 0), 6.18, "void = R/φ"); D.c_circle((0, 0), 11.8, "colonnade"); D.param("drum_radius", 10.0); D.param("void_radius", 10 / PHI, "m", "R/φ"); D.param("dome_rise", 10 / PHI ** 2, "m", "R/φ²"); D.param("colonnade_radius", 11.8); D.main = "READ"


@concept("L63-CE-06", "Community Kitchen and Food Hall", "community", "H",
         "Teaching kitchen and shared food hall where harvests are cooked, preserved and shared.",
         geometry="Square 21 × 21 m with a 13 × 13 m courtyard set on the diagonal axis toward the gardens; kitchen and preserving rooms on two sides, food hall on the third, courtyard dining under a pergola on the fourth.",
         exterior="Lime-washed walls, terracotta roofs, chimneys from the wood oven and smoker; a long pergola with grapes.",
         interior="Teaching kitchen with 12 stations including 2 at seated height; preserving and cold room; food hall for 80.",
         landscape="Courtyard of fruit trees and a herb spiral; harvest delivery yard from the farm road.",
         structure="Load-bearing earth or masonry with timber roofs; commercial kitchen ventilation and grease management by engineer.",
         materials=["lime", "terracotta", "glulam", "glass", "terracotta", "travertine", "oak_floor"],
         nearest="Healing campus kitchen hall (concept 13)", distinct="Community teaching kitchen and food hall.")
def ce06(D):
    D.room("COURT", "Courtyard dining", rect(-6.5, -6.5, 6.5, 6.5), kind="court")
    rect_rooms(D, -10.5, 6.5, [("KIT", "Teaching kitchen", 12, "room", True), ("PRE", "Preserving and cold room", 9)], 4.0, "x", 3.6)
    rect_rooms(D, 6.5, -10.5, [("STO", "Stores", 7), ("HALL", "Food hall", 10, "room", True)], 4.0, "y", 3.8)
    rect_rooms(D, -10.5, -10.5, [("WC", "WCs", 4), ("ENT", "Entry and wash", 4), ("OFF", "Office", 9)], 4.0, "y", 3.2)
    bar_roof(D, rect(-10.5, 6.5, 10.5, 10.5), 0, 3.6, "gable", "terracotta"); bar_roof(D, rect(6.5, -10.5, 10.5, 6.5), 90, 3.8, "gable", "terracotta")
    bar_roof(D, rect(-10.5, -10.5, -6.5, 6.5), 90, 3.2, "gable", "terracotta")
    D.extra.append((x_pergola(rect(-6.5, -10.5, 6.5, -6.5), 2.8, .5), 0, 0, 0))
    for x in (-6.5, 0, 6.5): D.col(x, -10.5, .1, 0, 3.0)
    for a, b in (("KIT", "PRE"), ("PRE", "HALL"), ("STO", "HALL"), ("WC", "ENT"), ("ENT", "OFF"), ("OFF", "KIT")): D.link(a, b)
    for r in ("KIT", "HALL", "ENT"): D.link(r, "COURT", 1.5, "glass")
    D.link("ENT", OUTSIDE, 1.5); D.link("STO", OUTSIDE, 1.5); D.trees.append((0, 0, 6, "olive")); D.param("square_side", 21.0); D.param("court_side", 13.0, "m", "21 and 13 Fibonacci"); D.main = "KIT"


# ================================================================== 7. AGRICULTURE AND GREENHOUSES
@concept("L63-AG-01", "Seed Vault and Seed Library", "agriculture", "Q",
         "Cool earth-bermed seed vault and a public seed library and cleaning room.",
         geometry="Barrel vault 8 m span, 13 m long, half buried on the north; library room a 13 × 8 m golden rectangle in front, its long glazed side south. The vault's interior stays near ground temperature (~15-17 °C) with no mechanical cooling for most seed; a small cold room at 5 °C for long storage.",
         exterior="A grassy mound with a limestone portal and a timber library pavilion in front.",
         interior="Library with drawers, cleaning tables and a germination lab bench; vault with shelving and an insulated cold room.",
         landscape="Seed-saving demonstration plots beside it; pollinator meadow on the mound.",
         structure="Buried concrete or masonry vault with waterproofing and drainage; library timber frame.",
         materials=["limestone", "sedum", "glulam", "glass", "terracotta", "lime"],
         nearest="Research and demonstration shed (concept 30)", distinct="Seed vault and library.")
def ag01(D):
    D.room("VAULT", "Seed vault", rect(-4, 0, 4, 13), h=3.2, floor="terracotta")
    D.room("COLD", "Cold room (5 °C)", rect(-2, 13, 2, 16), h=2.6)
    D.room("LIB", "Seed library and cleaning room", rect(-6.5, -8, 6.5, 0), h=3.6, glass=True)
    D.link("VAULT", "LIB", 1.2); D.link("COLD", "VAULT", 1.0); D.link("LIB", OUTSIDE, 1.5)
    D.roof("vault", "sedum", cx=0, cy=6.5, L=14, W=9.5, ang=90, z0=2.8, rise=2.6, t=.5)
    bar_roof(D, rect(-6.5, -8, 6.5, 0), 0, 3.6, "shed", "zinc", rise=1.0)
    D.gardens += [(rect(-16, -10, -9, -2), "herb"), (rect(9, -10, 16, -2), "herb")]; D.param("vault_span", 8.0); D.param("vault_length", 13.0); D.param("library", "13 x 8", "m", "Fibonacci pair"); D.main = "LIB"


@concept("L63-AG-02", "Climate Dome Nursery", "agriculture", "H",
         "Glazed dome nursery for raising native plants and young trees for the restoration program.",
         geometry="Spherical-cap dome span 18 m, rise 18/φ² = 6.88 m (low profile for wind), framed as a three-frequency triangulated grid; potting shed a 6 × 9.7 m bar on the north.",
         exterior="A low glass dome on a stone plinth with a timber potting shed behind.",
         interior="Benches in concentric rings at 600 and 900 mm heights (seated and standing), misting zone in the centre.",
         landscape="Hardening-off yard of shade cloth on the east; water from a 50 m³ cistern fed by the shed and dome.",
         structure="Steel or aluminium grid dome with tempered glazing; wind and seismic engineering; plinth footing.",
         materials=["polycarb", "bronze", "limestone", "cedar", "zinc", "gravel"],
         nearest="Market farm greenhouses (concept 17)", distinct="Domed nursery for native plants.")
def ag02(D):
    D.room("DOME", "Nursery dome floor", circle(9.0, n=32), h=.6, kind="open", floor="gravel")
    D.roof("dome", "polycarb", cx=0, cy=0, z0=.6, r=9.0, rise=18 / PHI ** 2, inner="polycarb", t=.06)
    D.room("SHED", "Potting shed", rect(-3, 9.5, 3, 19.2), h=3.0); D.link("SHED", OUTSIDE, 1.5)
    bar_roof(D, rect(-3, 9.5, 3, 19.2), 90, 3.0, "gable", "zinc")
    D.extra.append((x_seat_rings(0, 0, 3.0, 3, 1.6, 0, 360, rise=.0, m="cedar"), 0, 0, 0))
    D.c_circle((0, 0), 9.0); D.param("dome_rise", 18 / PHI ** 2, "m", "span/φ²"); D.main = "DOME"


@concept("L63-AG-03", "Sunken Earth Greenhouse", "agriculture", "H",
         "Earth-sheltered pit greenhouse for winter growing with almost no heating.",
         geometry="Growing floor 2.0 m below grade, 21 × 8 m; north wall bermed; south glazing tilted at 55.6° from horizontal (90° − winter noon sun altitude 32.2° at 34.4° N, + 12° tolerance) so the low sun meets the glass nearly square.",
         exterior="A long low glass roof barely above the ground, the north side an earth bank with a sedum roof.",
         interior="Raised beds along the north thermal wall, potting bench, water barrels as thermal mass.",
         landscape="Drainage trench and sump all round (essential); swale above to divert run-off.",
         structure="Retaining walls in rammed earth or concrete (geotechnical review; site landslide mapping must be checked); timber roof frame.",
         materials=["rammed_earth", "polycarb", "glulam", "sedum", "gravel"],
         nearest="Market farm greenhouses", distinct="Earth-sheltered pit greenhouse.")
def ag03(D):
    D.room("PIT", "Growing pit (-2.0 m)", rect(-10.5, -4, 10.5, 4), h=2.4, floor="gravel")
    D.link("PIT", OUTSIDE, 1.2, at=(-10.5, 0))
    D.roof("facets", "polycarb", facets=[[(-11, -4.4, .6), (11, -4.4, .6), (11, 1.0, 3.0), (-11, 1.0, 3.0)]], t=.05, soffit="polycarb")
    D.roof("facets", "sedum", facets=[[(11, 1.0, 3.0), (11, 5.5, 1.8), (-11, 5.5, 1.8), (-11, 1.0, 3.0)]], t=.4)
    D.param("glazing_tilt_from_horizontal", 55.6, "deg", "winter noon altitude 32.2° at 34.4°N"); D.param("floor_depth", 2.0, "m", "modelled at grade; depth in section and handoff"); D.main = "PIT"


@concept("L63-AG-04", "Fibonacci Propagation Range", "agriculture", "H",
         "Row of ridge-and-furrow greenhouses whose bays grow 3, 5, 8, 13 m for seedlings to mature stock.",
         geometry="Four gabled glass bays of widths 3, 5, 8 and 13 m, all 21 m long, ridge height = width·0.4 + 3.0 m; plants move bay to bay as they grow, so the building itself is the growth sequence.",
         exterior="A stepped run of glasshouses rising from a small seedling house to a big growing house, white-washable glass, timber frames.",
         interior="Benches matched to each stage; irrigation manifold along the shared gutter line.",
         landscape="Packing yard at the large end; shade trees at the small end for the seedlings.",
         structure="Timber or galvanised steel glasshouse frames; gutters shared between bays.",
         materials=["polycarb", "glulam", "gravel", "zinc"],
         nearest="Market farm greenhouses (concept 17)", distinct="Fibonacci-stepped propagation range.")
def ag04(D):
    x = 0.
    for k, w in enumerate((3, 5, 8, 13)):
        D.room(f"GH{k}", f"Glasshouse {w} m bay", rect(x, 0, x + w, 21), h=3.0, glass=True, floor="gravel")
        D.roof("facets", "polycarb", facets=gable_facets(x + w / 2, 10.5, 21, w, 90, 3.0, 3.0 + w * .4, .05, .1), ends=[], t=.04, soffit="polycarb")
        if k: D.link(f"GH{k - 1}", f"GH{k}", 1.5)
        x += w
    D.link("GH3", OUTSIDE, 2.4, at=(x, 10)); D.param("bay_widths", "3, 5, 8, 13", "m"); D.main = "GH3"


@concept("L63-AG-05", "Food Forest Field Station", "agriculture", "H",
         "Field station for the food forest: tool barn, teaching porch and harvest shade.",
         geometry="Pole barn of 5 bays at 4.2 m (21 m) by 8 m with a 5 m teaching porch on the south; roof pitch 30° so a 6 kW PV array sits on the south slope.",
         exterior="Simple timber pole barn with corrugated zinc, open teaching porch, wash station.",
         interior="Tool room, seed and harvest room, washing and packing table, accessible WC.",
         landscape="Food forest guilds start at its edge: canopy (walnut, oak), sub-canopy (fig, pomegranate), shrubs (currant), herbs, ground covers.",
         structure="Treated poles in post holes or on steel shoes; zinc roof.",
         materials=["glulam", "zinc", "cedar", "gravel", "terracotta"],
         nearest="Market barn (concept 17)", distinct="Field station for the food forest with teaching porch.")
def ag05(D):
    rect_rooms(D, -10.5, 0, [("TOOL", "Tool room", 8.4), ("HARV", "Harvest and wash room", 8.4), ("WC", "Accessible WC", 4.2)], 8.0, "x", 3.2)
    D.room("PORCH", "Teaching porch", rect(-10.5, -5, 10.5, 0), kind="open")
    for x in (-10.5, -6.3, -2.1, 2.1, 6.3, 10.5): D.col(x, -5, .12, 0, 3.0)
    D.roof("facets", "zinc", facets=shed_facets(rect(-10.5, -5, 10.5, 8), 3.0, 3.0 + 13 * math.tan(math.radians(30)) * .5, 90, .5), t=.2)
    D.link("TOOL", "PORCH", 2.4); D.link("HARV", "PORCH", 1.5); D.link("WC", "PORCH", .915); D.link("TOOL", "HARV")
    for k in range(6): D.trees.append((-16 + k * 6.5, -14 - (k % 2) * 5, 6 + (k % 3), "olive"))
    D.param("bay", 4.2); D.param("bays", 5, "-"); D.param("roof_pitch", 30, "deg", "for PV"); D.main = "PORCH"


@concept("L63-AG-06", "Soil and Compost Lab", "agriculture", "H",
         "Regenerative soil centre: covered compost bays, biochar kiln yard and a small soil-testing lab classroom.",
         geometry="Eight compost bays 3 × 4 m in a 24 m row under a mono-pitch roof (bay count = Fibonacci 8, one for each week of a hot-compost turn sequence); lab classroom 8 × 13 m at the end.",
         exterior="Open-sided compost shed in timber and zinc; lab in timber and earth.",
         interior="Lab with benches, microscopes, sinks and a seated-height bench; classroom for 20.",
         landscape="Biochar kiln on a gravel pad 15 m from any building (fire); leachate collected to a planted sump.",
         structure="Timber frame shed; concrete bay floors with falls; lab timber frame.",
         materials=["glulam", "zinc", "rammed_earth", "glass", "gravel", "terracotta"],
         nearest="Research and demonstration shed (concept 30)", distinct="Soil centre with compost and lab.")
def ag06(D):
    for k in range(8):
        D.room(f"B{k + 1}", f"Compost bay {k + 1}", rect(-24 + k * 3, 0, -21 + k * 3, 4), kind="open", floor="travertine")
    D.roof("facets", "zinc", facets=shed_facets(rect(-24, 0, 0, 4), 3.0, 4.2, 90, .6), t=.2)
    for k in range(9): D.col(-24 + k * 3, 0, .1, 0, 3.0); D.col(-24 + k * 3, 4, .1, 0, 4.1)
    D.room("LAB", "Soil lab and classroom", rect(0, -4.5, 13, 3.5), h=3.4, glass=True); D.link("LAB", OUTSIDE, 1.5)
    bar_roof(D, rect(0, -4.5, 13, 3.5), 0, 3.4, "gable", "zinc"); D.terraces.append((circle(3, -10, -12, n=16), "gravel", 0)); D.param("compost_bays", 8, "-", "Fibonacci"); D.param("bay", "3 x 4", "m"); D.param("lab", "13 x 8", "m"); D.main = "LAB"


# ================================================================== 8. LANDSCAPE PAVILIONS AND VIEWPOINTS
@concept("L63-LP-01", "Ridge Viewpoint", "landscape_pavilion", "R",
         "Cantilevered viewing deck with a thin steel shade at a ridge lookout.",
         geometry="Deck a golden rectangle 8.0 × 4.94 m, cantilevering 3.06 m (= 8/φ²) beyond its two piers; shade blade 8 × 3 m at 2.7 m.",
         exterior="Weathering steel and timber deck, a single blade roof, glass balustrade only on the cliff side.",
         interior="Open; a bench along the back.",
         landscape="Reached by a 1:20 path; ground disturbance limited to two pier footings.",
         structure="Steel cantilever on two drilled piers; balustrade loads; engineered for wind.",
         materials=["steel", "cedar", "glass", "bronze", "gravel"],
         nearest="Trails and meditation stations (concept 31)", distinct="Cantilevered lookout deck.")
def lp01(D):
    D.room("DECK", "Viewing deck", rect(-4, -4.94, 4, 0), kind="open", floor="travertine")
    D.extra.append((x_deck(rect(-4, -4.94, 4, 0), 0.0, "cedar", posts=False), 0, 0, 0))
    for x in (-2.5, 2.5): D.col(x, -1.88, .2, -3.0, 0, "steel")
    D.roof("slab", "steel", poly=rect(-4, -3, 4, 0), z=2.8, t=.12, edge="steel", soffit="steel")
    for x in (-4, 4): D.col(x, -.15, .08, 0, 2.7, "steel")
    D.extra.append((x_bench(-3.5, -.6, 3.5, -.15), 0, 0, 0)); D.param("cantilever", 8 / PHI ** 2); D.main = "DECK"


@concept("L63-LP-02", "Vesica Garden Shelter", "landscape_pavilion", "P",
         "Small garden shelter whose roof is the lens of two circles, on four posts.",
         geometry="Vesica of r = 4.0 m: roof lens 6.93 × 4.0 m; four posts at the lens tips and mid-sides; ridge along the long axis.",
         exterior="Copper lens roof on slim timber posts over a stone floor.",
         interior="Two curved benches following the circles.",
         landscape="Placed where two garden paths cross; the circles are drawn on the ground in stone.",
         structure="Timber posts and curved glulam edge beams.",
         materials=["copper", "glulam", "limestone", "gravel"],
         nearest="none", distinct="Small vesica-roofed shelter.")
def lp02(D):
    r = 4.0
    left, lens, right = vesica(Design("x", "x", "x"), r)
    D.room("FLOOR", "Shelter floor", lens, kind="open", floor="limestone")
    D.roof("facets", "copper", facets=[[(x, y, 2.6) for x, y in lens]], t=.12)
    for p in ((0, -3.2), (0, 3.2), (-1.6, 0), (1.6, 0)): D.col(*p, .09, 0, 2.6)
    D.c_circle((-2, 0), r); D.c_circle((2, 0), r); D.param("vesica_radius", 4.0); D.param("lens_length", 4 * 3 ** .5, "m", "r·√3"); D.main = "FLOOR"


@concept("L63-LP-03", "Rain Gathering Shelter", "landscape_pavilion", "R",
         "Pentagonal trail shelter with an inverted roof that gathers rain into a stone basin for wildlife.",
         geometry="Regular pentagon circumradius 3.4 m; inverted roof rises 1.2 m from centre to eaves; a central rain chain drops into a 1.2 m round basin; five benches on the sides.",
         exterior="Zinc butterfly-cone roof on five posts; stone basin and seat walls.",
         interior="Open shelter for 10 to 15 people.",
         landscape="Basin overflow to a small seep planted with rushes; wildlife drinking ledge.",
         structure="Timber posts with steel connections; roof ring beam; basin masonry.",
         materials=["zinc", "glulam", "limestone", "water", "gravel"],
         nearest="Trailhead restroom and shelter (concept 23)", distinct="Rain-gathering pentagonal shelter without facilities.")
def lp03(D):
    pavilion(D, 5, 3.4, 2.5, roof="inverted", m="zinc", rise=1.2)
    D.pools.append((circle(.6, 0, 0, n=12), .4)); D.main = "DECK"


@concept("L63-LP-04", "Oak Grove Pergola", "landscape_pavilion", "N",
         "Picnic pergola among oaks for 30 people with long tables.",
         geometry="Golden rectangle 13 × 8 m; rafters at 0.618 m; posts at 4.33 m (13/3) centres; tables 5.0 m long.",
         exterior="Timber pergola with deciduous vines (grape, wisteria) for summer shade, winter sun.",
         interior="Two long tables and benches, one end left open for wheelchairs.",
         landscape="Set at the edge of an oak grove, never within 3 m of a trunk or in the root zone without an arborist.",
         structure="Timber posts on steel shoes and small pads.",
         materials=["glulam", "gravel", "limestone"],
         nearest="none", distinct="Picnic pergola.")
def lp04(D):
    D.room("FLOOR", "Pergola floor", rect(-6.5, -4, 6.5, 4), kind="open", floor="gravel")
    D.extra.append((x_pergola(rect(-6.5, -4, 6.5, 4), 2.8, 1 / PHI), 0, 0, 0))
    for x in (-6.5, -2.17, 2.17, 6.5):
        for y in (-4, 4): D.col(x, y, .1, 0, 3.05)
    for y in (-1.5, 1.5): D.extra.append((x_bench(-2.5, y - .45, 2.5, y + .45, h=.75), 0, 0, 0))
    D.trees += [(-12, 6, 11, "oak"), (11, -8, 10, "oak"), (13, 7, 9, "oak")]; D.param("pergola", "13 x 8", "m", "Fibonacci pair"); D.param("rafter_spacing", 1 / PHI, "m"); D.param("post_spacing", 13 / 3); D.main = "FLOOR"


@concept("L63-LP-05", "Spiral Overlook", "landscape_pavilion", "R",
         "Viewpoint seat wall that winds as a golden spiral around a lookout point.",
         geometry="Seat wall along r = 1.5·φ^(2θ/π) from θ = 0 to 1.75π, ending 7.6 m out; wall height 0.45 m seat, 0.9 m where it shelters from the prevailing wind (north-west).",
         exterior="Dry-laid stone wall rising from the ground and wrapping a small paved centre.",
         interior="Open lookout; level paved centre for wheelchairs.",
         landscape="Native grasses grow up to the wall; nothing tall in the view direction.",
         structure="Dry-stone or mortared seat wall on a rubble trench.",
         materials=["limestone", "gravel", "meadow"],
         nearest="none", distinct="Spiral seat wall viewpoint.")
def lp05(D):
    D.room("CENTRE", "Lookout centre", circle(2.4, n=20), kind="open", floor="limestone")
    pts = [(1.5 * PHI ** (2 * t / math.pi) * math.cos(t), 1.5 * PHI ** (2 * t / math.pi) * math.sin(t)) for t in [i * .1 for i in range(56)]]
    def f(M, dx, dy, rot):
        for i in range(len(pts) - 1):
            h = .45 if i < 35 else .9
            M.wallseg((pts[i][0] + dx, pts[i][1] + dy), (pts[i + 1][0] + dx, pts[i + 1][1] + dy), .45, -.1, h, "limestone")
    D.extra.append((f, 0, 0, 0)); D.c_poly(pts, closed=False); D.param("spiral", "r = 1.5·φ^(2θ/π)", "m"); D.bbox_extra = circle(8, n=12); D.main = "CENTRE"


@concept("L63-LP-06", "Pond Bird Hide", "landscape_pavilion", "O",
         "Quiet timber hide on the pond edge for watching birds without disturbing them.",
         geometry="Hide 6.0 × 2.4 m, viewing slots at 1.05 and 1.35 m (seated and standing); approach screen of woven willow 13 m long on a curve so people are not seen from the water.",
         exterior="Weathered timber box with a turf roof, half-hidden in reeds.",
         interior="Bench, slot shutters, a wheelchair bay with a lower slot.",
         landscape="Approach along the screen; no light at night; placed with the habitat team outside nesting season.",
         structure="Timber on screw piles at the edge, no fill in water.",
         materials=["cedar", "sedum", "thatch_reed", "gravel"],
         nearest="Pond boathouse (concept 27)", distinct="Bird hide.")
def lp06(D):
    D.room("HIDE", "Hide", rect(-3, -1.2, 3, 1.2), h=2.4); D.link("HIDE", OUTSIDE, .915, at=(0, 1.2))
    D.roof("slab", "sedum", poly=rect(-3.4, -1.6, 3.4, 1.6), z=2.7)
    pts = circle(10, 0, 11, n=10, a0=200, a1=340)
    def f(M, dx, dy, rot):
        for a, b in zip(pts, pts[1:]): M.wallseg(a, b, .15, -.1, 2.0, "thatch_reed")
    D.extra.append((f, 0, 0, 0)); D.pools.append((rect(-14, -16, 14, -3), .8)); D.param("hide", "6.0 x 2.4", "m"); D.param("slot_heights", "1.05 seated, 1.35 standing", "m"); D.param("screen_radius", 10.0); D.main = "HIDE"


@concept("L63-LP-07", "Star Deck", "landscape_pavilion", "R",
         "Dark-sky star-gazing deck with reclining benches and a low wind wall.",
         geometry="Circular deck r = 6.0 m divided into eight 45° sectors; four reclining benches on alternate sectors; low wall r = 6.6 m to 1.0 m high on the north-west only (wind).",
         exterior="Timber deck nearly flush with the meadow, a curved stone wind wall.",
         interior="Open; red, shielded step lights only (≤ 600 nm).",
         landscape="Placed away from all site lighting; meadow kept low around it.",
         structure="Timber deck on short posts; stone wall.",
         materials=["cedar", "limestone", "gravel"],
         nearest="none", distinct="Star-gazing deck.")
def lp07(D):
    D.room("DECK", "Star deck", circle(6.0, n=32), kind="open", floor="cedar")
    def f(M, dx, dy, rot):
        pts = circle(6.6, 0, 0, n=10, a0=100, a1=190)
        for a, b in zip(pts, pts[1:]): M.wallseg(a, b, .4, -.1, 1.0, "limestone")
    D.extra.append((f, 0, 0, 0))
    for k in range(4):
        a = math.radians(45 + 90 * k); x, y = 3.4 * math.cos(a), 3.4 * math.sin(a)
        D.extra.append((x_bench(x - .9, y - .35, x + .9, y + .35, h=.35), 0, 0, 0))
    D.c_circle((0, 0), 6.0); D.param("deck_radius", 6.0); D.param("sectors", 8, "-"); D.param("wind_wall_radius", 6.6); D.main = "DECK"


@concept("L63-LP-08", "Arroyo Bridge Pavilion", "landscape_pavilion", "R",
         "Covered footbridge over a seasonal arroyo, giving the trail a shaded crossing and a pause.",
         geometry="Span 13 m (Fibonacci) between bank abutments set outside the active channel; deck width 2.4 m; roof a shallow vault of rise 13/φ⁴ = 1.9 m on posts at 4.33 m.",
         exterior="Timber truss bridge with a light vaulted zinc roof, open sides.",
         interior="Benches at mid-span looking up and down the arroyo.",
         landscape="No piers in the channel; banks replanted with willow and mule fat; designed with the drainage engineer for the flood flow.",
         structure="Glulam trusses or steel beams on concrete abutments above the flood level; hydraulic review and stream permits (CDFW 1602) likely.",
         materials=["glulam", "zinc", "cedar", "steel", "boulder"],
         nearest="none", distinct="Covered footbridge.")
def lp08(D):
    D.room("BR", "Bridge deck", rect(-6.5, -1.2, 6.5, 1.2), kind="open", floor="cedar")
    D.extra.append((x_deck(rect(-6.5, -1.2, 6.5, 1.2), .0, "cedar", posts=False), 0, 0, 0))
    for x in (-6.5, -2.17, 2.17, 6.5):
        for y in (-1.2, 1.2): D.col(x, y, .1, 0, 2.6)
    D.roof("vault", "zinc", cx=0, cy=0, L=14, W=3.6, ang=0, z0=2.6, rise=13 / PHI ** 4, t=.1)
    D.pools.append((rect(-4, -12, 4, 12), .6)); D.param("span", 13.0); D.main = "BR"
