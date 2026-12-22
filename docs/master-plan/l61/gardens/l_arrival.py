"""L arrival: a vesica plaza before the visitor centre, a drop-off loop with a planted island, a six-petal orientation garden and a gathering lawn."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, arc_pts, vesica_pts
from _kit import curve, pol, arc_seat, dd


def garden():
    b = L.package("l-arrival")
    g = L.Garden("bm-l61/landscape/l-arrival", "L arrival visitor centre grounds", b, (-54, -42, 54, 28), (-2.0, -34.8),
                 "A vesica plaza, two overlapping circles of 12.6 m, receives visitors from a one-way drop-off loop; east of it a six-petal orientation garden introduces the plant communities of the region, and a ringed lawn behind the centre holds larger gatherings.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-54, -42, 54, 28), "native-meadow", "Native meadow")
    # ---- drop-off loop and island
    ring = [(-22 + 4.0 * i, -36.0) for i in range(11)] + arc_pts((18, -29), 7, -90, 90, 20) + [(18 - 4.0 * i, -22.0) for i in range(11)] + arc_pts((-22, -29), 7, 90, 270, 20)
    isl = [(-22, -34.0), (18, -34.0)] + arc_pts((18, -29), 5, -90, 90, 16) + [(18, -24.0), (-22, -24.0)] + arc_pts((-22, -29), 5, 90, 270, 16)
    g.bed("B-ISLE", dd(isl), {"deergrass": .3, "cleveland-sage": .3, "buckwheat": .2, "california-fuchsia": .2}, "Loop island planting")
    g.path("P-LOOP", dd(ring + [ring[0]]), 4.0, "permeable-paver", "One-way drop-off loop")
    g.path("P-IN", [(-54.0, -29.0), (-28.0, -29.0)], 4.0, "permeable-paver", "Vehicle entry"); g.path("P-OUT", [(24.0, -29.0), (54.0, -29.0)], 4.0, "permeable-paver", "Vehicle exit")
    g.path("P-CROSS", [(-2.0, -35.2), (-2.0, -22.5)], 2.4, "limestone-paving", "Island crossing")
    for k, (x, y) in enumerate(((-14, -29), (-8.0, -27.2), (6.0, -30.5), (12.0, -28.0))): g.tree(f"T-ISLE-{k + 1}", (x, y), "toyon" if k % 2 == 0 else "western-redbud", crown=1.5)
    g.geo("Fibonacci module", "P-LOOP, P-CROSS", "one-way loop 4.0 m wide, radius 7.0 m at the ends; island 40 m long; crossing 2.4 m")
    # ---- vesica plaza
    V = (-2.0, -15.0)
    g.paving("P-VES", vesica_pts(V, 12.6, 0), "limestone-paving", "Vesica plaza"); g.paving("P-VESC", vesica_pts(V, 5.0, 0), "stone-setts", "Plaza centre")
    g.inlay("I-VES", [((V[0], V[1] - 6.3), 12.6), ((V[0], V[1] + 6.3), 12.6)], name="Vesica setting-out circles")
    g.geo("Vesica piscis", "P-VES, I-VES", "two circles of radius 12.6 m whose centres are 12.6 m apart; the lens is 21.8 m long across the door axis and 12.6 m deep (= sqrt(3) : 1)")
    g.path("P-D01", [(-2.0, -9.6), (-2.0, -9.0)], 3.0, "limestone-paving", "Front door walk")
    for k, (x0, x1) in enumerate(((-11.0, -7.0), (3.0, 7.0))): g.seat(f"S-VES-{k + 1}", rect(x0, -18.9, x1, -18.35), name="Plaza bench")
    g.tree("T-PLZ-W", (-16.0, -20.0), "coast-live-oak", crown=4.0); g.tree("T-PLZ-E", (13.0, -21.0), "olive")
    # ---- east: orientation garden
    O = (31.0, -14.0)
    g.path("P-D08", curve([(17.6, 5.0), (24.0, 2.0), (30.0, -2.0), (31.0, -4.2)]), 1.8, "stabilised-dg", "East door walk")
    g.path("P-PLZE", [(8.0, -15.0), (24.0, -14.0)], 2.4, "stabilised-dg", "Plaza to orientation garden")
    g.paving("P-ORI", disc(O, 9.6, 48), "stabilised-dg", "Orientation garden"); g.paving("P-ORIC", disc(O, 2.4, 24), "limestone-paving", "Orientation table")
    comm = [({"toyon": .3, "coffeeberry": .4, "california-fuchsia": .3}, "Oak woodland edge"), ({"cleveland-sage": .4, "buckwheat": .3, "ceanothus": .3}, "Chaparral and sage scrub"), ({"purple-needlegrass": .5, "yarrow": .3, "deergrass": .2}, "Grassland"),
            ({"juncus": .5, "yerba-mansa": .5}, "Creek-side rushes"), ({"lavender": .3, "rosemary": .3, "succulents": .4}, "Dry Mediterranean garden"), ({"culinary-herbs": .5, "calming-herbs": .5}, "Herb and tea garden")]
    for k, (pl, nm) in enumerate(comm):
        a = 60 * k + 30; g.bed(f"B-ORI-{k + 1}", sector(O, 3.2, 7.8, a - 18, a + 18, 14), pl, nm)
    arc_seat(g, "S-ORI-1", O, 8.8, 197, 223, .5, "Garden bench"); arc_seat(g, "S-ORI-2", O, 8.8, 317, 343, .5, "Garden bench")
    g.geo("Fibonacci module", "P-ORI, B-ORI-1..6", "six petals at 60 degrees between radii 3.2 and 7.8 m (7.8 = Fibonacci), 1.0 m aisles at the narrow end widening outwards")
    g.tree("T-ORI-1", (44.0, -2.0), "coast-live-oak", crown=4.0); g.tree("T-ORI-2", (45.0, -25.5), "western-redbud")
    # ---- west door walk and shade grove
    g.path("P-D05", curve([(-17.6, 0.5), (-24.0, -2.5), (-29.0, -8.0), (-30.0, -12.0)]), 1.8, "stabilised-dg", "West door walk")
    g.paving("P-WPAD", disc((-30.0, -13.8), 3.2, 28), "stabilised-dg", "Shade pad"); arc_seat(g, "S-WPAD", (-30.0, -13.8), 2.6, 190, 340, .5, "Shade pad bench"); g.tree("T-WPAD", (-37.5, -10.0), "coast-live-oak", crown=4.0)
    g.path("P-PLZW", curve([(-12.0, -15.0), (-20.0, -15.0), (-27.5, -14.0)]), 2.0, "stabilised-dg", "Plaza west walk")
    # ---- north: gathering lawn
    N = (-2.0, 18.2)
    g.path("P-D02", [(-2.0, 8.2), (-2.0, 9.6)], 2.4, "limestone-paving", "North door walk")
    g.path("P-LAWNR", arc_pts(N, 7.9, 266, 634, 70), 1.8, "stabilised-dg", "Gathering lawn ring"); g.path("P-LAWNS", [(-2.0, 9.4), (-2.0, 11.4)], 2.4, "stabilised-dg", "Ring entry"); g.meadow("M-LAWN", disc(N, 6.6, 44), "carex-lawn", "Gathering lawn")
    for k, (a0, a1) in enumerate(((20, 70), (110, 160), (200, 250), (290, 340))): arc_seat(g, f"S-LAWN-{k + 1}", N, 9.4, a0, a1, .5, "Lawn seat")
    g.path("P-LWW", curve([(-9.4, 17.0), (-15.0, 13.0), (-20.0, 6.0), (-21.5, -1.0)]), 1.8, "stabilised-dg", "Lawn west walk")
    g.geo("Concentric mandala", "P-LAWNR, M-LAWN", "lawn of radius 6.6 m inside a ring walk of centreline radius 7.9 m, centred on the north door; four seat arcs leave 40 degree openings")
    for k, p in enumerate(((-18.0, 21.0), (14.0, 21.0), (-30.0, 6.0), (38.0, 14.0))): g.tree(f"T-N-{k + 1}", p, "coast-live-oak" if k < 2 else "toyon", **({"crown": 4.0} if k < 2 else {}))
    # ---- destinations
    g.destination("D-PLAZA", "Vesica plaza", (-2.0, -15.0), "community-stewardship", "gather", "Two overlapping circles make a meeting place with two centres: one for arriving, one for leaving.")
    g.destination("D-LOOP", "Drop-off loop island", (-2.0, -29.0), "sustainable-construction", "observe", "Permeable pavers let rain soak into the ground instead of running off a hard surface.")
    g.destination("D-ORIENT", "Orientation table", (31.0, -14.0), "native-ecology", "observe", "Six plant communities in six petals show what grows on which kind of ground in this region.")
    g.destination("D-GRASS", "Grassland petal", pol(O, 8.4, 120), "native-ecology", "observe", "Bunchgrasses stay deep-rooted through summer and are cut short before fire season.")
    g.destination("D-CREEK", "Creek-side rushes", pol(O, 8.4, 240), "water-conservation", "observe", "Rushes and sedges mark where water gathers, and slow it down.")
    g.destination("D-HERB", "Herb and tea garden", pol(O, 8.4, 300), "permaculture", "tend", "Herbs grown near the door are picked daily and need little else.")
    g.destination("D-LAWN", "Gathering lawn ring", pol(N, 7.9, 90), "community-stewardship", "gather", "A sedge lawn takes foot traffic with far less water than turf.")
    g.destination("D-WPAD", "Shade pad", (-30.0, -13.8), "native-ecology", "observe", "A coast live oak shades the pad; its roots stay dry in summer, so nothing is watered under it.")
    g.review += ["Drop-off loop: vehicle turning radii, fire-apparatus access, accessible parking count and drop-off kerb heights are for the civil engineer; shown only as a 4.0 m one-way concept.",
                 "Plant communities are general regional groupings, not a survey of the ranch."]
    return g, (1, -15.0)
