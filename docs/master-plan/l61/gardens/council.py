"""Council house: an octagonal mandala plaza, three amphitheatre arcs and a fire circle."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, ngon, arc_pts, PHI
from _kit import curve, pol, arc_seat


def garden():
    bs = L.package("council")
    g = L.Garden("bm-l61/landscape/council", "Council house plaza and amphitheatre", bs, (-45, -37.2, 45, 17.2), (0, -36.4),
                 "An octagonal mandala plaza lies in front of the octagonal hall: concentric rings of 1.2, 3.0, 4.8, 7.8 and 12.6 m, three curved seating arcs facing a central fire circle, a quiet tea terrace behind.",
                 "L58 unplaced geometric study; D9 open where applicable")
    C = (0.0, -21.0)
    g.meadow("M1", rect(-45, -37.2, 45, 17.2), "native-meadow", "Native meadow")
    # --- plaza: octagon of circumradius 13.6 (circle 12.6 + 1.0 setts edge)
    g.paving("P-OCT", ngon(C, 13.6, 8, 22.5), "stone-setts", "Octagonal mandala plaza")
    g.paving("P-OCT2", disc(C, 9.0, 64), "limestone-paving", "Inner plaza")
    g.inlay("I-MAN", [(C, r) for r in (1.2, 3.0, 4.8, 7.8, 12.6)] + [(pol(C, 4.8, 45 * k), 3.0) for k in range(8)], name="Mandala setting-out circles")
    g.geo("Octagon", "P-OCT, hall footprint", "8 sides, circumradius 13.6 m in front of the hall, whose own flat width is 14.4 m; each side 10.4 m")
    g.geo("Concentric mandala", "I-MAN", "rings at the 0.6 m Fibonacci module: 1.2, 3.0, 4.8, 7.8, 12.6 m; eight 3.0 m petal circles on the 4.8 m ring")
    # --- fire circle and amphitheatre
    g.paving("P-FIREPAD", disc(C, 3.0, 40), "stabilised-dg", "Fire circle floor")
    g.fire("F-1", C, .9, .45, "Council fire bowl")
    for i, (r, d) in enumerate(((4.8, .55), (7.8, .55))):
        for j, (a0, a1) in enumerate(((196, 254), (286, 344))):
            arc_seat(g, f"S-ARC{i + 1}{'AB'[j]}", C, r, a0, a1, d, f"Amphitheatre arc {i + 1}")
    arc_seat(g, "S-ARC3A", C, 10.9, 200, 250, .55, "Outer arc"); arc_seat(g, "S-ARC3B", C, 10.9, 290, 340, .55, "Outer arc")
    g.geo("Amphitheatre arcs", "S-ARC1A..S-ARC3B", "three concentric arcs on 4.8, 7.8 and 10.9 m radii about the fire; 1.8 m aisle on the axis and 36 degree wheelchair gaps")
    # --- approach and hall connections
    g.path("P-IN", [(0, -37.0), (0, -33.0)], 3.0, "limestone-paving", "Arrival walk")
    g.path("P-AXIS", [(0, -10.5), (0, -8.0)], 3.0, "limestone-paving", "Hall step walk")
    g.path("P-W", curve([(-8.9, 0), (-12.5, -3), (-14.5, -9), (-14.6, -13.5), (-12.6, -16.0)]), 1.8, "stabilised-dg", "West door walk")
    g.path("P-E", curve([(8.9, 0), (12.5, -3), (14.5, -9), (14.6, -13.5), (12.6, -16.0)]), 1.8, "stabilised-dg", "East door walk")
    g.path("P-TEA", curve([(-8.9, 0), (-11.0, 5.5), (-9.6, 12.5), (-7.0, 14.8), (-4.6, 15.4)]), 1.8, "stabilised-dg", "Tea terrace walk")
    g.paving("P-TERR", rect(-5.5, 13.6, 5.5, 17.0), "limestone-paving", "Tea terrace")
    g.water("W-BOWL", disc((0, 16.0), .6, 24), .15, "Rain bowl", material_edge="limestone")
    g.seat("S-TEA-W", rect(-5.0, 13.8, -3.2, 14.35), name="Terrace bench"); g.seat("S-TEA-E", rect(3.2, 13.8, 5.0, 14.35), name="Terrace bench")
    # --- eight ring beds around the octagon corners, alternating
    for k in range(8):
        a = 45 * k + 22.5
        if k in (1, 2, 6): continue                    # south axis stays open for the arrival walk
        sp = {"deergrass": .35, "cleveland-sage": .35, "california-fuchsia": .3} if k % 2 else {"lavender": .3, "yarrow": .3, "buckwheat": .4}
        g.bed(f"B-RING-{k + 1}", sector(C, 14.4, 15.8, a - 16, a + 16), sp, "Plaza ring bed")
    g.bed("B-RING-S", sector(C, 14.4, 15.8, 222, 258), {"deergrass": .5, "cleveland-sage": .5}, "Plaza ring bed")
    g.bed("B-RING-S2", sector(C, 14.4, 15.8, 282, 318), {"deergrass": .5, "cleveland-sage": .5}, "Plaza ring bed")
    g.path("P-MEAD", [(-11.5, -21.0), (-17.0, -21.0)], 1.8, "stabilised-dg", "Meadow edge walk"); g.paving("P-MEADPAD", disc((-17.6, -21.0), 1.9, 24), "stabilised-dg", "Meadow seat pad")
    g.seat("S-MEAD", rect(-19.9, -21.3, -19.3, -20.7 + .6), name="Meadow edge bench")
    for sx, nm in ((-1, "W"), (1, "E")):
        nc = (sx * 24.0, -3.6)
        g.path(f"P-NOOK-{nm}", curve([(sx * 14.5, -9.0), (sx * 18.5, -6.0), (sx * 22.0, -3.8)]), 1.8, "stabilised-dg", "Nook walk")
        g.paving(f"P-NOOK-{nm}PAD", disc(nc, 2.6, 28), "stabilised-dg", "Conversation nook")
        arc_seat(g, f"S-NOOK-{nm}", nc, 3.1, 40, 140, .5, "Nook bench"); g.bed(f"B-NOOK-{nm}", sector(nc, 4.6, 6.2, 30, 150), {"cleveland-sage": .5, "california-fuchsia": .5}, "Nook planting")
    g.destination("D-NOOK", "West conversation nook", (-24.0, -3.6), "community-stewardship", "gather", "Small circles of six to eight suit the quiet conversations that come out of a large gathering.")
    # --- trees: shade at the edge of the plaza
    for n, (x, y) in enumerate(((-21, -21), (21, -21), (-17, -33), (17, -33), (-28, -12), (28, -12))):
        g.tree(f"T-{n + 1}", (x, y), "coast-live-oak" if n < 2 else "western-redbud", **({"crown": 4.2} if n < 2 else {}))
    g.tree("T-HALL-W", (-19, 8), "toyon"); g.tree("T-HALL-E", (19, 8), "toyon")
    # benches at the plaza edge, each facing the fire
    for k, a in enumerate((165, 195, 345, 15)):
        arc_seat(g, f"S-EDGE-{k + 1}", C, 12.1, a - 7, a + 7, .5, "Plaza edge bench")
    # --- destinations
    g.destination("D-PLAZA", "Mandala plaza", pol(C, 6.2, 90), "community-stewardship", "gather", "A circle with no head and no back: everyone present can see everyone else, which is why councils have used it for centuries.")
    g.destination("D-FIRE", "Fire circle", (0, -24.2), "community-stewardship", "gather", "A fire circle needs a cleared, non-combustible floor and is closed on red-flag days; gatherings move indoors then.")
    g.destination("D-ARC", "Amphitheatre arcs", (0, -28.9), "sustainable-construction", "observe", "Seats cut from local stone need no timber, no paint and little upkeep, and stay cool in shade.")
    g.destination("D-TEA", "Tea terrace and rain bowl", (0, 14.9), "water-conservation", "observe", "A shallow bowl filled from the roof's rain catches and shows a year's weather; it is drained in dry months to stop mosquitoes.")
    g.destination("D-MEAD", "Meadow edge", (-17.6, -21.0), "native-ecology", "observe", "Native bunchgrasses stay green-gold through summer and are mown short before the fire season.")
    g.review += ["Plaza axis is drawn on the hall's own axis; orientation and a ceremonial reading of the fire circle are for the community to confirm at placement.",
                 "Fire circle: VCFD approval, red-flag closure and a spark-free ground ring to be confirmed."]
    return g, (1, 0.0)
