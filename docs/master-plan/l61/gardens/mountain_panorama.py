"""Mountain Panorama: Fibonacci stepped view terraces (12.6 / 7.8 / 4.8 / 3.0 m deep) east of the plinth, an uphill arrival court, lower kitchen garden and orchard."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, arc_pts
from _common import AUTH, line_trees, arc_bench, curve, chain, blob


def garden():
    b = L.estate("mountain-panorama")
    g = L.Garden("bm-l61/landscape/mountain-panorama", "Mountain Panorama gardens", [b], (-42, -52, 78, 32), (-36.0, 0.0),
                 "Arrival is from uphill on the west, where the view opens only after the threshold. East of the plinth four terraces step toward the view; their depths follow the Fibonacci module (12.6, 7.8, 4.8, 3.0 m). "
                 "A lower route reaches the plinth entry, a kitchen garden, compost and orchard lie to the south, and chaparral islands and a trail link run east. Concept study; slope, view lines and levels are set at siting.", AUTH)
    g.meadow("M1", rect(-42, -52, 78, 32), "native-meadow", "Native meadow")
    # ---- arrival court (west, uphill) and main walk
    AC = (-28.0, 0.0)
    g.paving("P-ARRC", disc(AC, 7.8, 56), "stabilised-dg", "Arrival court"); g.inlay("I-ARRC", [(AC, 3.0), (AC, 4.8), (AC, 7.8)], name="Arrival court circles")
    g.path("P-ARRL", [(-37.0, 0.0), (-31.0, 0.0)], 3.0, "stabilised-dg", "Arrival lane")
    g.path("P-MAIN", [(-21.0, 0.0), (-6.2, 0.0)], 2.4, "limestone-paving", "Main walk to the front door")
    arc_bench(g, "S-ARR-1", AC, 4.2, 125, 235, 0.5, "Court bench"); arc_bench(g, "S-ARR-2", AC, 4.2, 305, 415 - 30, 0.5, "Court bench")
    for i, p in enumerate(((-28, 11.5), (-28, -11.5), (-21.5, 8.6), (-21.5, -8.6))): g.tree(f"T-ARR-{i + 1}", p, "toyon")
    g.tree("T-ARR-OAK", (-35.0, 20.0), "coast-live-oak"); g.tree("T-ARR-OAK2", (-12.0, 22.5), "coast-live-oak")
    # ---- east view terraces
    g.paving("P-T1", rect(5.0, -6.5, 17.6, 9.0), "limestone-paving", "Terrace 1 (12.6 m)")
    g.paving("P-T2", rect(17.6, -9.5, 25.4, 12.0), "stabilised-dg", "Terrace 2 (7.8 m)")
    g.paving("P-T3", rect(25.4, -12.0, 30.2, 14.5), "stabilised-dg", "Terrace 3 (4.8 m)")
    g.paving("P-T4", rect(30.2, -14.5, 33.2, 17.0), "limestone-paving", "View prow (3.0 m)")
    for nm, x, y0, y1 in (("W-RISER-1", 17.6, -6.5, 9.0), ("W-RISER-2", 25.4, -9.5, 12.0), ("W-RISER-3", 30.2, -12.0, 14.5)):
        g.wall(nm + "A", [(x, y0 + 0.3), (x, -0.4)], 0.45, 0.5, "limestone-wall", "Terrace seat wall"); g.wall(nm + "B", [(x, 2.4), (x, y1 - 0.3)], 0.45, 0.5, "limestone-wall", "Terrace seat wall")
    g.seat("S-PROW", rect(32.2, -9.0, 32.7, -1.0), name="Prow bench"); g.seat("S-PROW2", rect(32.2, 3.0, 32.7, 11.0), name="Prow bench")
    g.pergola("PG-T1", 8.0, -6.0, 14.0, -2.6, 2.7, 3.0, "steel-frame", True, "Vine pergola")
    g.seat("S-T1", rect(15.2, 3.0, 15.7, 8.0), name="Terrace bench")
    g.bed("B-T1", rect(8.0, 6.2, 14.4, 8.6), {"cleveland-sage": .4, "deergrass": .3, "california-fuchsia": .3}, "Terrace bed")
    g.geo("Fibonacci module", "P-T1..P-T4, W-RISER", "terrace depths 12.6 / 7.8 / 4.8 / 3.0 m step down toward the view")
    # ---- under the cantilever
    g.paving("P-UND", rect(-5.0, 14.0, 6.5, 21.0), "limestone-paving", "Court under the cantilever"); g.seat("S-UND-1", rect(-4.0, 19.8, 0.0, 20.3), name="Bench"); g.seat("S-UND-2", rect(2.0, 19.8, 6.0, 20.3), name="Bench")
    # ---- lower route and plinth entry
    g.path("P-LOW", [(-12.0, 0.0), (-12.0, -24.0), (14.0, -24.0), (14.0, -18.2)], 1.8, "stabilised-dg", "Lower route")
    g.paving("P-ENT", rect(5.0, -19.6, 14.8, -12.4), "limestone-paving", "Plinth entry court")
    g.seat("S-ENT", rect(12.0, -13.4, 14.4, -12.9), name="Entry bench")
    g.tree("T-ENT", (20.0, -17.0), "western-redbud")
    # ---- kitchen garden, compost, orchard
    g.path("P-KGL", [(14.0, -24.0), (33.0, -24.0), (33.0, -30.5)], 1.8, "stabilised-dg", "Kitchen-garden walk")
    g.paving("P-KG", rect(21.0, -47.5, 45.0, -30.5), "stabilised-dg", "Kitchen garden")
    for i in range(4):
        for j in range(5): g.raised(f"R-KG-{i + 1}{j + 1}", rect(23.4 + i * 4.8, -45.4 + j * 3.0, 26.4 + i * 4.8, -44.2 + j * 3.0), {("annual-vegetables", "culinary-herbs", "annual-vegetables", "culinary-herbs")[(i + j) % 4]: 1.0}, 0.6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisle")
    g.compost("K-1", rect(46.2, -44.0, 49.8, -42.6)); g.compost("K-2", rect(46.2, -40.2, 49.8, -38.8)); g.paving("P-COMP", rect(45.0, -42.6, 50.0, -40.2), "stabilised-dg", "Compost apron")
    g.path("P-TR", chain(curve((33.0, -24.0), (66.0, -22.0), 3.0, 12), [(76.0, -16.0)]), 1.8, "stabilised-dg", "Ranch trail link")
    g.path("P-ORW", [(58.0, -19.5), (58.0, -49.0)], 1.8, "stabilised-dg", "Orchard walk")
    g.orchard("O-1", rect(51.0, -49.0, 57.0, -27.0), ["olive", "fig", "pomegranate"], 4.8)
    g.orchard("O-2", rect(59.0, -49.0, 77.0, -27.0), ["stone-fruit", "citrus", "olive"], 4.8)
    # ---- chaparral islands (restoration, Zone 2) and trail north
    for i, (c, r, sd) in enumerate((((48, 4), 9.0, 0.3), ((60, -8), 7.0, 1.1), ((62, 16), 8.5, 2.0), ((42, 24), 5.5, 2.7))):
        g.bed(f"B-CHAP-{i + 1}", blob(c, r, sd), {"toyon": .1, "ceanothus": .25, "cleveland-sage": .2, "buckwheat": .25, "deergrass": .2}, "Chaparral island")
    for i, (c, r, sd) in enumerate((((-30, -30), 8.0, 0.9), ((-22, -44), 5.5, 2.2), ((4, 38 - 12), 4.5, 1.4), ((-34, 22), 4.0, 0.2))):
        if i < 2 or i == 2: g.bed(f"B-CHAPW-{i + 1}", blob(c, r, sd), {"ceanothus": .3, "cleveland-sage": .25, "buckwheat": .25, "yarrow": .2}, "Chaparral island")
    line_trees(g, "T-TOY", [(22.0, 22.0), (10.0, -32.0), (-2.0, -36.0), (70.0, 8.0), (72.0, -2.0)], "toyon")
    g.path("P-TRN", chain([(33.0, 3.0)], curve((36.0, 3.0), (54.0, 13.0), 2.5, 10), curve((54.0, 13.0), (76.0, 22.0), -2.0, 10)[1:]), 1.8, "stabilised-dg", "Contour trail")
    g.path("P-TL", [(33.2, 3.0), (36.0, 3.0)], 1.8, "stabilised-dg", "Terrace to trail")
    # ---- destinations
    g.destination("D-ARR", "Uphill arrival court", (-28.0, 0.0), "native-ecology", "observe", "Toyon, sage and bunchgrasses are chaparral plants adapted to dry summers.")
    g.destination("D-PER", "Terrace 1 under the vine pergola", (11.0, -4.3), "passive-design", "gather", "A pergola vine shades the east terrace in summer and lets winter sun through.")
    g.destination("D-STEP", "Stepped terraces", (21.5, 1.0), "sustainable-construction", "observe", "Each terrace is shallower than the last: 12.6, 7.8, 4.8 and 3.0 m, all terms of one sequence.")
    g.destination("D-PROW", "View prow", (31.7, 1.0), "passive-design", "observe", "Framing a view with a low rim keeps the eye on the horizon without a railing.")
    g.destination("D-UND", "Court under the cantilever", (0.5, 17.5), "passive-design", "gather", "A deep overhang shades the glass above and makes a cool seat below.")
    g.destination("D-KIT", "Kitchen garden", (32.1, -38.5), "regenerative-farming", "tend", "Raised beds at 0.6 m can be worked from a chair or standing.")
    g.destination("D-COM", "Compost bays", (47.5, -41.4), "regenerative-farming", "tend", "Garden waste returns to the beds as compost.")
    g.destination("D-ORCH", "Orchard", (58.0, -38.0), "permaculture", "observe", "Fruit trees on a drip line can be watered with harvested rain.")
    g.destination("D-TRAIL", "Ranch trail link", (66.0, -22.0), "native-ecology", "follow", "Trails at the garden edge connect to the wider landscape; chaparral islands give shelter to wildlife.")
    return g, (1, 0.0)
