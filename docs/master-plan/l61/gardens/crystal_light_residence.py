"""Crystal Light Residence: hexagonal geometry. Honeycomb gardens (cells 6.0 m on centre, 1.8 m gaps as paths) either side of a limestone avenue, a hexagonal rear court, and hex-packed orchards."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, ngon, arc_pts
from _common import AUTH, line_trees, arc_bench, curve, chain


def garden():
    b = L.estate("crystal-light-residence")
    AX = 1.1
    g = L.Garden("bm-l61/landscape/crystal-light-residence", "Crystal Light Residence gardens", [b], (-62, -54, 62, 34), (AX, -52.5),
                 "A hexagonal lattice carries the light-court idea outdoors. A 4.8 m limestone avenue climbs to the front door between two honeycomb gardens (silver foliage and a hex pool to the west, a hex kitchen garden to the east); "
                 "behind the great room a hexagonal court with a pool and vine pergola; hex-packed orchards run east and west. The light court keeps its 9 x 9 m paving and 6 x 6 m water mirror (50 mm). Concept study; no site assumed.", AUTH)
    g.meadow("M1", rect(-62, -54, 62, 34), "native-meadow", "Native meadow")
    D = 6.0; rho = (D - 1.8) / math.sqrt(3)
    # ---- light court (house court polygon): paving, 50 mm mirror, hex corner tiles, benches. Enclosed: no door in the house data.
    g.paving("P-LC", rect(-4.5, -5.654, 4.5, 3.346), "limestone-paving", "Light court floor")
    g.water("W-MIRROR", rect(-3.0, -4.154, 3.0, 1.846), 0.05, "Water mirror (50 mm)")
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))): g.paving(f"P-LCH-{i + 1}", ngon((sx * 3.75, -1.154 + sy * 3.6), 0.62, 6), "stone-setts", "Court hex tile")
    g.seat("S-LC-W", rect(-4.35, -2.4, -3.85, 0.1), name="Court bench"); g.seat("S-LC-E", rect(3.85, -2.4, 4.35, 0.1), name="Court bench")
    # ---- avenue and honeycomb gardens
    g.paving("P-BASE-W", rect(-22.8, -44.0, 0.0, -17.0), "stabilised-dg", "West honeycomb floor"); g.paving("P-BASE-E", rect(2.2, -44.0, 25.0, -17.0), "stabilised-dg", "East honeycomb floor")
    cells = {}
    for side in (1, -1):
        for k in range(4):
            for m in range(4):
                cells[(side, k, m)] = (AX + side * (5.4 + k * 5.196), -41.0 + m * 6.0 + (k % 2) * 3.0)
    for (side, k, m), c in cells.items():
        eid = f"{'E' if side > 0 else 'W'}{k}{m}"
        if side > 0 and k < 3:
            g.raised(f"R-HEX-{eid}", ngon(c, rho, 6), {("annual-vegetables", "culinary-herbs", "annual-vegetables")[(k + m) % 3]: 1.0}, 0.6, "corten", "Hex kitchen bed", access="0.6 m high; 1.8 m path on every side")
        elif side > 0:
            g.bed(f"B-HEX-{eid}", ngon(c, rho, 6), {"culinary-herbs": .4, "lavender": .3, "yarrow": .3}, "Hex herb bed")
        elif (k, m) == (1, 2):
            g.water("W-HEX", ngon(c, rho - 0.5, 6), 0.15, "Hex reflecting pool")
        elif (k, m) == (2, 1):
            g.paving("P-HEXN", ngon(c, rho, 6), "limestone-paving", "Hex seat nook"); g.seat("S-HEXN", sector(c, 1.3, 1.8, 200, 340, 12), name="Nook bench")
        else:
            mix = ({"cleveland-sage": .35, "yarrow": .25, "succulents": .2, "deergrass": .2}, {"buckwheat": .3, "lavender": .3, "succulents": .2, "purple-needlegrass": .2}, {"rosemary": .3, "yarrow": .3, "california-fuchsia": .2, "succulents": .2})[(k + m) % 3]
            g.bed(f"B-HEX-{eid}", ngon(c, rho, 6), mix, "Silver hex bed")
    g.path("P-AVE", [(AX, -52.5), (AX, -12.0)], 4.8, "limestone-paving", "Crystal avenue to the front door")
    g.inlay("I-AVE", [((AX, y), 0.9) for y in (-44.0, -38.0, -32.0, -26.0, -20.0)], name="Avenue hex-centre rings")
    g.geo("Hexagon", "R-HEX-*, B-HEX-*, W-HEX, P-HEXN, P-REAR*", "honeycomb of 6.0 m centres, hex circumradius 2.43 m, 1.8 m gaps; rear court hexagon R 7.8 and R 4.8 turned 30 degrees")
    # ---- west silver bed along the house, east service yard
    g.bed("B-SIDE-W", rect(-16.6, -7.0, -12.8, 6.0), {"cleveland-sage": .3, "succulents": .3, "yarrow": .2, "deergrass": .2}, "Silver side bed")
    g.bed("B-SIDE-E", rect(12.8, 1.0, 16.2, 8.0), {"buckwheat": .3, "succulents": .3, "lavender": .2, "yarrow": .2}, "Silver side bed")
    g.path("P-SVC", [(12.4, -5.7), (30.0, -5.7)], 1.8, "stabilised-dg", "Service walk")
    g.paving("P-COMP", rect(30.0, -8.4, 36.0, -3.0), "stabilised-dg", "Compost apron"); g.compost("K-1", rect(30.5, -9.8, 34.1, -8.4)); g.compost("K-2", rect(30.5, -3.0, 34.1, -1.6))
    # ---- rear hexagonal court off the great room (D26)
    RC = (2.95, 18.0)
    g.path("P-RTL", [(2.95, 10.5), (2.95, 12.0)], 2.4, "limestone-paving", "Door to the rear court")
    g.paving("P-REAR", ngon(RC, 7.8, 6), "limestone-paving", "Hexagonal rear court"); g.paving("P-REAR2", ngon(RC, 4.8, 6, 30), "stone-setts", "Inner hexagon")
    g.water("W-REAR", ngon(RC, 1.8, 6), 0.3, "Hex pool")
    arc_bench(g, "S-REAR-W", RC, 2.6, 150, 210, 0.5, "Pool bench"); arc_bench(g, "S-REAR-E", RC, 2.6, -30, 30, 0.5, "Pool bench")
    g.pergola("PG-R", -1.5, 20.4, 7.4, 24.2, 2.7, 3.0, "steel-frame", True, "Vine pergola"); g.seat("S-PER", rect(-0.5, 23.2, 6.4, 23.7), name="Pergola bench")
    for sx, nm in ((-1, "W"), (1, "E")):
        g.bed(f"B-RC-{nm}", rect(RC[0] + sx * 9.0 - (2.0 if sx > 0 else 0), 14.0, RC[0] + sx * 9.0 + (0 if sx > 0 else -2.0) + (2.0 if sx > 0 else 0), 22.0), {"deergrass": .3, "cleveland-sage": .3, "succulents": .2, "yarrow": .2}, "Court-side bed")
    # ---- orchards (hex-packed = quincunx)
    g.path("P-RO", [(7.2, 18.0), (44.0, 18.0)], 1.8, "stabilised-dg", "East orchard walk"); g.path("P-RW", [(-1.6, 18.0), (-44.0, 18.0)], 1.8, "stabilised-dg", "West orchard walk")
    skipE = [(x, 18.0, 1.6) for x in range(30, 58, 2)] + [(32.3, -2.3, 3.0)]; skipW = [(-x, 18.0, 1.6) for x in range(30, 58, 2)]
    g.orchard("O-E", rect(28.0, -4.0, 58.0, 32.0), ["citrus", "stone-fruit", "olive", "pomegranate"], 4.8, skip=skipE)
    g.orchard("O-W", rect(-58.0, -4.0, -28.0, 32.0), ["apple", "fig", "olive", "stone-fruit"], 4.8, skip=skipW)
    line_trees(g, "T-DW", [(-14.0, 26.0), (20.0, 26.0)], "desert-willow"); line_trees(g, "T-OLV", [(-30.0, -46.0), (34.0, -46.0), (-30.0, -20.0), (34.0, -26.0)], "olive")
    line_trees(g, "T-OAK", [(-48.0, -36.0), (48.0, -40.0), (52.0, -20.0)], "coast-live-oak")
    # ---- destinations
    mid = lambda a, c: ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
    g.destination("D-AVE", "Crystal avenue", (AX, -30.0), "sustainable-construction", "follow", "A pale limestone avenue reflects light and stays cooler than dark paving.")
    g.destination("D-POOL", "Hex reflecting pool", mid(cells[(-1, 1, 2)], cells[(-1, 0, 2)]), "water-conservation", "observe", "A shallow, still pool cools the air by evaporation; recirculating the water keeps use small.")
    g.destination("D-SILV", "Silver-foliage garden", mid(cells[(-1, 2, 2)], cells[(-1, 3, 2)]), "native-ecology", "observe", "Grey and silver leaves reflect heat and lose less water in dry summers.")
    g.destination("D-NOOK", "Hex seat nook", cells[(-1, 2, 1)], "passive-design", "gather", "Six equal edges tile without gaps: the shape bees use for comb.")
    g.destination("D-KIT", "Hex kitchen garden", mid(cells[(1, 1, 1)], cells[(1, 1, 2)]), "regenerative-farming", "tend", "Raised beds at 0.6 m can be worked from a chair or standing; every bed has a 1.8 m path on each side.")
    g.destination("D-REAR", "Hexagonal rear court", (RC[0] - 5.4, RC[1]), "passive-design", "gather", "The court opens from the great room; a deciduous vine shades it in summer.")
    g.destination("D-PER", "Vine pergola", (RC[0], 22.0), "passive-design", "gather", "Deciduous vines shade in summer and drop their leaves for winter sun.")
    g.destination("D-COM", "Compost bays", (33.0, -5.7), "regenerative-farming", "tend", "Garden waste returns to the soil as compost.")
    g.destination("D-ORCH", "East orchard", (44.0, 18.0), "permaculture", "observe", "Trees packed on a hexagonal grid make the most of the ground with equal spacing.")
    return g, (1, 0.0)
