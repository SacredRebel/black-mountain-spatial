"""Regenerative Garden Estate: the Fibonacci module (0.6 / 1.2 / 1.8 / 3.0 / 4.8 / 7.8 / 12.6 m) sets out a productive courtyard, pollinator hedgerows, cisterns, chicken yard, compost and orchards."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, arc_pts
from _common import AUTH, line_trees, arc_bench, curve, chain, blob


def garden():
    b = L.estate("regenerative-garden-estate")
    g = L.Garden("bm-l61/landscape/regenerative-garden-estate", "Regenerative Garden Estate gardens", [b], (-62, -46, 62, 40), (-0.6, -44.0),
                 "A farmstead garden on the Fibonacci module. Raised beds 1.2 x 4.8 m with 1.8 m aisles fill the 16 x 14 m kitchen-garden court (house polygon), citrus stand in the court, and a harvest table sits under a vine pergola at its open end. "
                 "Pollinator hedgerows line the farm lanes, two rain cisterns, a chicken yard, compost bays and a greenhouse yard serve the east wing, and a mixed orchard fills the open south. Drip irrigation from harvested rain. Concept study; no site assumed.", AUTH)
    g.meadow("M1", rect(-62, -46, 62, 40), "native-meadow", "Native meadow")
    # ---- arrival and forecourt (front, north of the kitchen wing)
    X = -0.6
    g.path("P-ARR", [(X, -45.0), (X, -15.8)], 2.4, "limestone-paving", "Arrival walk to the front door")
    g.paving("P-FORE", rect(X - 4.8, -26.0, X + 4.8, -16.0), "stabilised-dg", "Forecourt (9.6 x 10 m)")
    for sx in (-1, 1): g.hedge(f"H-ARR-{'W' if sx < 0 else 'E'}", [(X + sx * 3.8, -44.0), (X + sx * 3.8, -30.0)], "coffeeberry", 0.9, 1.2, "Entry hedge")
    g.tree("T-FORE-W", (X - 9.0, -22.0), "citrus"); g.tree("T-FORE-E", (X + 9.0, -22.0), "citrus")
    g.seat("S-FORE-W", rect(X - 4.6, -22.6, X - 4.1, -19.0), name="Forecourt bench"); g.seat("S-FORE-E", rect(X + 4.1, -22.6, X + 4.6, -19.0), name="Forecourt bench")
    # ---- kitchen-garden court (house polygon x -7.79..8.21, y -6.6..7.4): raised beds on a 3.0 x 6.6 m grid
    g.paving("P-COURT", rect(-7.79, -6.6, 8.21, 7.4), "stabilised-dg", "Kitchen-garden court"); g.paving("P-COURT2", rect(-7.8, 7.4, 8.2, 15.5), "stabilised-dg", "Court terrace")
    crops = ["annual-vegetables", "culinary-herbs", "annual-vegetables", "culinary-herbs"]
    for i in range(4):
        for j in range(2):
            x = -5.1 + 3.0 * i; y = -4.1 + 6.6 * j
            g.raised(f"R-KG-{i + 1}{j + 1}", rect(x, y, x + 1.2, y + 4.8), {crops[(i + j) % 4]: 1.0}, 0.6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisles")
    g.tree("T-CIT-W", (-5.9, 11.4), "citrus", court=True); g.tree("T-CIT-E", (5.9, 11.4), "citrus", court=True)
    g.seat("S-CT-1", rect(-7.55, -1.4, -7.05, 2.4), name="Court bench"); g.seat("S-CT-2", rect(-7.55, 3.6, -7.05, 5.8), name="Court bench")
    g.geo("Fibonacci module", "R-KG-*, P-COURT, PG-H", "beds 1.2 x 4.8 m, aisles 1.8 m, pitch 3.0 m; harvest pergola 7.2 x 4.8 m on 3.0 m bays")
    g.pergola("PG-H", -3.6, 9.0, 3.6, 13.8, 2.7, 3.2, "steel-frame", True, "Harvest-table pergola")
    g.seat("S-H-1", rect(-3.0, 10.2, 3.0, 10.7), name="Harvest bench"); g.seat("S-H-2", rect(-3.0, 12.1, 3.0, 12.6), name="Harvest bench")
    # ---- greenhouse yard and cisterns
    g.paving("P-GHY", rect(8.6, 6.6, 17.6, 12.6), "stabilised-dg", "Greenhouse and potting yard")
    g.path("P-GHL", [(17.6, 10.0), (26.0, 10.0)], 1.8, "stabilised-dg", "Link to the farm lane")
    g.structure("ST-C1", disc((22.2, -3.0), 2.0, 28), 2.4, "steel-frame", "Rain cistern 20 m3"); g.structure("ST-C2", disc((22.2, 2.6), 2.0, 28), 2.4, "steel-frame", "Rain cistern 20 m3")
    # ---- farm lanes, hedgerows, chicken yard, compost
    g.path("P-EY", [(X, -30.0), (26.0, -30.0)], 1.8, "stabilised-dg", "East farm lane")
    g.path("P-E2", [(26.0, -30.0), (26.0, 10.0), (26.0, 22.0)], 1.8, "stabilised-dg", "Farm lane south")
    g.hedge("H-LANE", [(28.4, -24.0), (28.4, 4.0)], "ceanothus", 0.9, 1.0, "Pollinator hedgerow"); g.hedge("H-LANE2", [(28.4, 6.0), (28.4, 18.0)], "coffeeberry", 0.9, 1.2, "Pollinator hedgerow")
    g.yard("Y-HENS", rect(30.4, -23.6, 45.6, -10.4), "sand", "Chicken run")
    g.fence("F-HENS", [(36.8, -24.0), (30.0, -24.0), (30.0, -10.0), (46.0, -10.0), (46.0, -24.0), (39.2, -24.0)], 1.5, "steel-mesh", "Chicken-run fence (gate at the north)")
    g.structure("ST-COOP", rect(41.0, -21.5, 44.6, -18.5), 2.0, "heavy-timber", "Chicken coop")
    g.path("P-YG", [(26.0, -26.5), (38.0, -26.5), (38.0, -24.8)], 1.8, "stabilised-dg", "Chicken-run gate walk")
    g.paving("P-COMP", rect(10.0, -29.4, 18.0, -26.0), "stabilised-dg", "Compost apron"); g.compost("K-1", rect(10.4, -26.0, 14.0, -24.6)); g.compost("K-2", rect(14.4, -26.0, 18.0, -24.6))
    g.path("P-WL", [(X, -30.0), (-26.0, -30.0), (-26.0, 22.0)], 1.8, "stabilised-dg", "West farm lane")
    g.hedge("H-WL", [(-28.4, -26.0), (-28.4, 14.0)], "coffeeberry", 0.9, 1.2, "Pollinator hedgerow")
    # ---- primary suite garden room (D26)
    g.paving("P-PRG", rect(-17.5, 15.1, -9.5, 19.5), "limestone-paving", "Suite garden room"); g.seat("S-PRG", rect(-17.2, 18.6, -10.0, 19.1), name="Garden-room bench")
    g.path("P-PRL", [(-17.5, 17.2), (-26.0, 17.2)], 1.8, "stabilised-dg", "Suite garden walk")
    for i, (c, r, sd) in enumerate((((-40, -18), 7.0, 0.4), ((-41, -2), 6.0, 1.6), ((-38, 10), 5.0, 2.5), ((50, 14), 6.0, 0.9))):
        g.bed(f"B-POL-{i + 1}", blob(c, r, sd), {"yarrow": .3, "buckwheat": .25, "california-fuchsia": .2, "cleveland-sage": .15, "purple-needlegrass": .1}, "Pollinator island")
    # ---- mixed orchard on the open south
    sk = [(x, y, 1.7) for y in range(18, 41, 2) for x in (-26, 26)] + [(0.0, y, 1.6) for y in range(16, 41, 2)]
    g.path("P-CS", [(0.0, 15.0), (0.0, 38.0)], 1.8, "stabilised-dg", "Orchard centre walk")
    g.orchard("O-S", rect(-52.0, 19.0, 52.0, 38.0), ["fig", "pomegranate", "citrus", "olive", "apple", "stone-fruit"], 4.8, skip=sk)
    line_trees(g, "T-OAK", [(-48, -30), (-48, 0), (48, 8), (54, -38), (-56, -18)], "coast-live-oak")
    # ---- destinations
    g.destination("D-POL", "Pollinator hedgerow lane", (-26.0, -10.0), "native-ecology", "follow", "Flowering natives in rows and islands feed native bees from spring to autumn.")
    g.destination("D-ARR", "Forecourt and hedge", (X, -22.5), "native-ecology", "observe", "Hedges of coffeeberry and ceanothus feed pollinators and give birds cover.")
    g.destination("D-COURT", "Kitchen-garden court", (0.0, 1.1), "regenerative-farming", "tend", "Raised beds 1.2 m wide can be worked from both sides; aisles of 1.8 m take a wheelchair or a barrow.")
    g.destination("D-HARV", "Harvest table", (0.0, 11.4), "permaculture", "gather", "A vine on a steel frame shades the table in summer and drops its leaves for winter sun.")
    g.destination("D-GH", "Greenhouse and potting yard", (13.0, 9.6), "regenerative-farming", "tend", "A greenhouse starts seedlings early and extends the growing season.")
    g.destination("D-CIS", "Rain cisterns", (26.0, -0.2), "water-conservation", "observe", "Two 20 m3 tanks hold roof rain for the drip lines through the dry months.")
    g.destination("D-HENS", "Chicken-run gate", (38.0, -25.6), "regenerative-farming", "observe", "Hens turn kitchen scraps into eggs and manure for the compost.")
    g.destination("D-COM", "Compost bays", (14.2, -27.8), "regenerative-farming", "tend", "Prunings, scraps and manure return to the beds as compost.")
    g.destination("D-PRG", "Suite garden room", (-14.0, 17.2), "passive-design", "gather", "A garden room off the bedroom wing gives a shaded outdoor seat in summer.")
    g.destination("D-ORCH", "Orchard", (0.0, 28.0), "permaculture", "observe", "Fig, pomegranate, citrus, olive and stone fruit ripen at different times across the year.")
    return g, (1, 0.0)
