"""Aqua Sanctuary: concentric ripple court on the rill axis, pool court behind the house, rain-garden rooms and a rain-fed pond."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, arc_pts, PHI
from _common import AUTH, ring_beds, arc_bench, line_trees, curve, chain


def garden():
    b = L.estate("aqua-sanctuary")
    g = L.Garden("bm-l61/landscape/aqua-sanctuary", "Aqua Sanctuary gardens", [b], (-56, -48, 56, 30), (0.15, -46.5),
                 "Water is the organising idea. A concentric ripple court (radii on the 0.6 m Fibonacci module) receives the visitor and sends the rill to the house; "
                 "the pool court, west terrace, rain-garden room, pond and orchard follow the same water line. Rain-fed and recirculating features only; concept study, no site assumed.", AUTH)
    g.meadow("M1", rect(-56, -48, 56, 30), "native-meadow", "Native meadow")
    g.meadow("M2", rect(-30, -34, -2, -22), "carex-lawn", "Sedge lawn")
    # ---- concentric ripple court (arrival)
    C = (0.15, -33.0)
    g.path("P-ARR", [(0.15, -47.5), (0.15, -40.0)], 3.0, "limestone-paving", "Arrival walk")
    g.paving("P-MAN", disc(C, 7.8, 72), "stone-setts", "Ripple court")
    g.inlay("I-MAN", [(C, r) for r in (3.0, 4.8, 6.0, 7.8)], name="Ripple setting-out circles")
    g.water("W-SPR", disc(C, 1.8, 40), 0.3, "Spring basin")
    skip = [(90, 24), (270, 24), (20, 24)]
    ring_beds(g, "B-RIP", C, 8.4, 12.6, 30, {"juncus": .3, "deergrass": .3, "carex-lawn": .2, "yarrow": .2}, skip, name="Ripple ring bed", offset=5)
    ring_beds(g, "B-RIP2", C, 12.9, 14.7, 30, {"purple-needlegrass": .5, "california-fuchsia": .5}, skip, half=11.5, name="Outer ripple bed", offset=5)
    for i, (a0, a1) in enumerate(((150, 210), (330, 390 - 25))):
        arc_bench(g, f"S-MAN-{i + 1}", C, 5.4, a0 % 360 if a0 < 360 else a0, a1, 0.5, "Court bench")
    g.geo("Concentric mandala", "P-MAN, I-MAN, W-SPR, B-RIP", "rings at 1.8 / 3.0 / 4.8 / 7.8 / 12.6 m from one centre; every radius a term of the 0.6 m Fibonacci module")
    g.tree("T-ARR-W", (-6.2, -44.0), "olive"); g.tree("T-ARR-E", (6.5, -44.0), "olive")
    g.path("P-SVC2", [(-17.2, -17.6), (-17.2, -22.0), (-12.0, -28.0), (-7.2, -32.0)], 1.8, "stabilised-dg", "Service link to the court")
    g.path("P-WALK", [(0.15, -25.3), (0.15, -14.0)], 2.4, "limestone-paving", "Rill walk to the door")
    # rill from the spring basin to the house (house data: x 4.75 from y -23.36), crossed by one limestone slab
    g.rill("R-A", chain([(2.6, -33.0)], curve((2.6, -33.0), (4.75, -26.0), 1.2, 10)[1:], [(4.75, -23.36), (4.75, -21.0)]), 0.8, 0.15, "Rill (spring basin to the slab)")
    g.rill("R-B", [(4.75, -18.6), (4.75, -15.6)], 0.8, 0.15, "Rill (slab to the house, passes under the bridge)")
    g.path("P-SLAB", [(0.15, -20.0), (11.4, -20.0)], 1.8, "limestone-paving", "Limestone slab crossing the rill")
    # ---- rain-garden room east of the rill
    E = (15.5, -26.4)
    g.paving("P-RG", disc(E, 3.6, 40), "limestone-paving", "Rain-garden room")
    arc_bench(g, "S-RG", E, 2.6, 205, 335, 0.5, "Rill bench")
    ring_beds(g, "B-RG", E, 4.2, 6.6, 40, {"juncus": .4, "yerba-mansa": .3, "carex-lawn": .3}, [(180, 28)], name="Rain-garden bed")
    g.path("P-RGL", [(10.4, -20.0), (12.4, -23.0), (15.5, -24.2)], 1.8, "stabilised-dg", "Link to the rain-garden room")
    g.path("P-SE", [(10.4, -20.0), (10.4, -16.3)], 1.8, "stabilised-dg", "Link to the east apron")
    g.geo("Concentric mandala", "P-RG, B-RG", "second ripple at 3.6 / 4.2 / 6.6 m")
    # ---- pool court (house court; pool trimmed 0.64 m to clear door D26 landing)
    g.paving("P-COURT", [(-5.85, -9.36), (6.15, -9.36), (6.15, 10.74), (-5.85, 10.74)], "limestone-paving", "Pool court paving")
    g.water("W-POOL", [(-1.85, -8.36), (2.15, -8.36), (2.15, 9.05), (-1.85, 9.05)], 1.4, "Pool 4 m wide (house polygon, north end trimmed)")
    g.rill("R-C", [(4.75, -8.9), (4.75, 8.54)], 0.8, 0.15, "Court rill")
    for j, y in enumerate((-4, 0, 4)):
        g.seat(f"S-COURT-{j + 1}", rect(-4.9, y - 0.5, -4.4, y + 0.5) if j != 1 else rect(-4.9, y - 0.8, -4.4, y + 0.8), name="Pool bench")
    # ---- west terrace off the great room, pergola, rain-garden ring and kitchen garden
    W = (-27.5, -7.3)
    g.paving("P-WT", disc(W, 4.8, 48), "stone-setts", "West terrace"); g.paving("P-WS", rect(-23.0, -9.1, -15.85, -5.5), "limestone-paving", "Door strip")
    g.inlay("I-WT", [(W, 1.8), (W, 3.0), (W, 4.8)], name="West terrace circles")
    ring_beds(g, "B-WT", W, 5.4, 7.8, 30, {"deergrass": .35, "cleveland-sage": .25, "yerba-mansa": .2, "carex-lawn": .2}, [(0, 34), (90, 18), (270, 18)], name="Terrace ring bed", offset=15)
    arc_bench(g, "S-WT", W, 3.4, 125, 235, 0.5, "Terrace bench")
    g.pergola("PG-WT", -31.5, -12.4, -23.5, -2.2, 2.7, 3.0, "steel-frame", True, "Vine pergola")
    g.path("P-WN", [(-27.5, -2.6), (-27.5, 3.8)], 1.8, "stabilised-dg", "Kitchen-garden walk")
    g.paving("P-KG", rect(-38, 3.8, -19.5, 15.0), "stabilised-dg", "Kitchen garden")
    for i in range(4):
        for j in range(3):
            x = -36.4 + i * 4.3; y = 5.4 + j * 3.2
            g.raised(f"R-KG-{i + 1}{j + 1}", rect(x, y, x + 3.0, y + 1.2), {("annual-vegetables", "culinary-herbs", "annual-vegetables")[(i + j) % 3]: 1.0}, 0.6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisle")
    g.path("P-SVC", [(-17.2, -14.1), (-17.2, -17.6), (-34.0, -17.6)], 1.8, "stabilised-dg", "Service walk")
    g.compost("K-1", rect(-37.6, -20.0, -34.0, -18.6)); g.compost("K-2", rect(-37.6, -16.4, -34.0, -15.0))
    g.paving("P-COMP", rect(-37.8, -18.6, -33.2, -16.4), "stabilised-dg", "Compost apron")
    # ---- east terrace, rain-fed pond and orchard
    g.paving("P-ET", rect(15.8, -0.9, 22.0, 4.2), "limestone-paving", "East terrace"); g.seat("S-ET", rect(18.5, -0.8, 21.0, -0.3), name="East bench")
    g.path("P-E", [(22.0, 1.6), (29.0, 1.6), (35.0, -3.0), (35.0, -8.0)], 1.8, "stabilised-dg", "Pond walk")
    g.paving("P-DECK", rect(27.5, 2.4, 33.5, 5.3), "timber-deck", "Pond deck")
    g.rill("R-D", curve((16.0, 8.54), (27.6, 8.54), 0.0, 6), 0.8, 0.15, "Rill to the pond")
    g.water("W-EP", disc((31.0, 9.0), 3.2, 36), 0.3, "Rain-fed pond")
    g.bed("B-EP", sector((31.0, 9.0), 3.8, 6.6, 300, 590, 24), {"juncus": .4, "yerba-mansa": .3, "carex-lawn": .3}, "Pond edge bed")
    g.path("P-OR", [(7.9, -33.0), (35.0, -33.0), (35.0, -8.0)], 1.8, "stabilised-dg", "Orchard walk")
    g.orchard("O-A", rect(23.0, -29.0, 33.4, -9.0), ["fig", "pomegranate", "citrus"], 4.8)
    g.orchard("O-B", rect(36.6, -29.0, 47.0, -9.0), ["stone-fruit", "apple", "fig"], 4.8)
    g.seat("S-OR", rect(36.0, -20.0, 36.5, -17.6), name="Orchard bench")
    # ---- backdrop oaks and shade
    line_trees(g, "T-OAK", [(-22, 25), (-6, 24.5), (12, 25), (28, 24.5), (-46, 6), (-46, -22), (46, 8)], "coast-live-oak")
    line_trees(g, "T-RED", [(-30, -26), (-20, -27)], "western-redbud")
    g.tree("T-SYC", (46.0, -38.0), "western-sycamore")
    # ---- destinations
    g.destination("D-RIP", "Ripple court and spring basin", (-3.8, -33.0), "water-conservation", "observe", "Rain collected from the roofs feeds the basin and rill; a recirculating pump moves the same water again and again.")
    g.destination("D-SLAB", "Rill slab crossing", (8.5, -20.0), "water-conservation", "observe", "A shallow 0.15 m rill is safe for children and keeps a small water surface cool in summer.")
    g.destination("D-RG", "Rain-garden room", (15.5, -26.4), "native-ecology", "observe", "Rushes and sedges soak up storm runoff and filter it before it reaches the soil.")
    g.destination("D-WT", "West terrace under the vine pergola", (-27.5, -7.3), "passive-design", "gather", "A deciduous vine gives shade in summer and lets winter sun through.")
    g.destination("D-KG", "Kitchen garden", (-28.0, 9.0), "regenerative-farming", "tend", "Raised beds at 0.6 m can be worked from a chair or standing.")
    g.destination("D-COM", "Compost bays", (-35.8, -17.5), "regenerative-farming", "tend", "Kitchen scraps and prunings return to the beds as compost.")
    g.destination("D-OR", "Orchard", (35.0, -18.0), "permaculture", "observe", "Mixed fruit trees spread the harvest across the seasons.")
    g.destination("D-EP", "Pond deck", (30.5, 3.9), "native-ecology", "observe", "A rain-fed pond draws dragonflies, birds and amphibians.")
    return g, (1, 0.15)
