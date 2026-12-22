"""D healing: kitchen hall and three wellness pavilions linked by a golden-rectangle kitchen garden, vine loggias and two circular courts."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, rot, arc_pts, PHI
from _kit import curve, pol, arc_seat


def garden():
    b = L.package("d-healing")
    g = L.Garden("bm-l61/landscape/d-healing", "D healing kitchen hall and wellness pavilion gardens", b, (-58, -22, 58, 50.5), (-5, -20.6),
                 "The kitchen hall opens north onto a kitchen garden laid out as a golden rectangle of Fibonacci squares (12.6, 7.8, 4.8, 3.0 m); a cross-walk with vine loggias links it to the three pavilions, and two round courts sit in the gaps between them.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-58, -22, 58, 50.5), "native-meadow", "Native meadow")
    # ---- south forecourt and arrival
    g.path("P-DRIVE", [(-5, -21.6), (-5, -14.0)], 3.0, "limestone-paving", "Arrival walk")
    g.paving("P-FORE", disc((-5, -14.8), 6.3, 48), "stone-setts", "Forecourt"); g.paving("P-FORE2", rect(-7.0, -14.8, -3.0, -8.4), "limestone-paving", "Door walk")
    g.inlay("I-FORE", [((-5, -14.8), r) for r in (1.2, 3.0, 4.8)], name="Forecourt rings")
    g.geo("Concentric rings", "P-FORE, I-FORE", "forecourt rings at 1.2, 3.0, 4.8 m inside a 6.3 m circle, centred on the hall door axis")
    for sx, x in ((-1, -13.0), (1, 3.0)): g.tree(f"T-FORE-{sx}", (x - 4.3 * 0, -17.5 if sx < 0 else -18.5), "olive")
    arc_seat(g, "S-FORE-W", (-5, -14.8), 5.4, 190, 240, .5, "Forecourt bench"); arc_seat(g, "S-FORE-E", (-5, -14.8), 5.4, 300, 350, .5, "Forecourt bench")
    # ---- walks round the hall, east and west
    g.path("P-WEST", curve([(-9.5, -12.0), (-17.0, -9.0), (-19.5, 0.0), (-19.0, 12.0), (-18.0, 23.5)]), 2.0, "stabilised-dg", "West walk")
    g.path("P-EAST", curve([(-1.0, -12.0), (8.0, -12.5), (18.5, -8.0), (19.5, 0.5), (19.0, 12.0), (17.0, 23.8)]), 2.0, "stabilised-dg", "East walk")
    g.path("P-D07", [(14.4, 0.5), (19.0, 0.5)], 1.8, "stabilised-dg", "East door walk")
    # ---- kitchen garden: golden rectangle 20.4 x 12.6 of Fibonacci squares
    g.paving("P-S1", rect(-13.2, 9.6, -0.6, 23.2), "stabilised-dg", "Kitchen garden court (12.6 m square)")
    g.path("P-D02", [(-5, 8.2), (-5, 10.4)], 1.8, "stabilised-dg", "Kitchen door walk")
    cols = [(-11.9, -9.5), (-8.3, -5.9), (-4.1, -1.7)]; rows = [(11.1, 13.5), (14.7, 17.1), (18.3, 20.7)]; crops = ["annual-vegetables", "culinary-herbs", "annual-vegetables"]
    for i, (a, c) in enumerate(cols):
        for j, (d, e) in enumerate(rows): g.raised(f"R-K{i + 1}{j + 1}", rect(a, d, c, e), {crops[(i + j) % 3]: 1.0}, .6, "corten", "Kitchen raised bed", access="0.6 m high; 2.4 m wide, reached from both 1.2 m aisles; 1.8 m spine")
    g.paving("P-S2", rect(-0.6, 14.4, 7.2, 22.2), "limestone-paving", "Herb and tasting square (7.8 m)")
    g.raised("R-S2", disc((3.3, 18.5), 1.7, 28), {"culinary-herbs": 1.0}, .6, "corten", "Round herb bed")
    g.seat("S-S2A", rect(0.4, 15.0, 2.2, 15.55), name="Tasting bench"); g.seat("S-S2B", rect(4.4, 15.0, 6.2, 15.55), name="Tasting bench")
    g.paving("P-S3", rect(-0.6, 9.6, 4.2, 14.4), "stabilised-dg", "Potting and tool square (4.8 m)"); g.trough("TR-S3", rect(.4, 10.6, 2.6, 11.3), name="Watering trough")
    g.paving("P-S4", rect(4.2, 11.4, 7.2, 14.4), "stabilised-dg", "Seed-saving square (3.0 m)")
    g.path("P-S2E", [(7.0, 16.0), (10.5, 16.0)], 1.8, "stabilised-dg", "Garden east gate")
    g.inlay("I-GOLD", [((-6.9, 15.9), 6.3), ((3.3, 18.3), 3.9), ((1.8, 12.0), 2.4), ((5.7, 12.9), 1.5)], name="Golden rectangle inscribed circles")
    g.geo("Golden rectangle", "P-S1..P-S4, I-GOLD", "20.4 x 12.6 m = 1.619 : 1; squares 12.6, 7.8, 4.8 and 3.0 m, the 0.6 m Fibonacci module; a circle in each square")
    # D06 walk north to the cross-walk
    g.path("P-D06", curve([(8.0, 8.2), (8.6, 10.0), (10.5, 12.0), (10.5, 22.0), (10.5, 24.2)]), 1.8, "stabilised-dg", "North-door walk")
    # ---- cross-walk with vine loggias
    g.path("P-CROSS", [(-52.0, 24.3), (52.0, 24.3)], 2.4, "stabilised-dg", "Cross-walk")
    for nm, (x0, x1) in (("W", (-46.4, -37.1)), ("C", (-6.4, 2.9)), ("E", (33.6, 42.9))):
        g.pergola(f"PG-{nm}", x0, 22.8, x1, 25.2, 2.7, 3.1, vine=True, name="Vine loggia")
    g.geo("Fibonacci module", "PG-W, PG-C, PG-E", "loggias 9.3 m long on 3.1 m bays between each pair of pavilion doors")
    # ---- linked courts in the two gaps between pavilions
    for nm, cx in (("W", -20.0), ("E", 20.0)):
        g.path(f"P-L{nm}S", [(cx, 24.3), (cx, 28.5)], 2.4, "stabilised-dg", "Court link"); g.path(f"P-L{nm}N", [(cx, 39.5), (cx, 44.3)], 2.4, "stabilised-dg", "Court link")
        g.paving(f"P-C{nm}", disc((cx, 34.0), 6.0, 48), "limestone-paving" if nm == "W" else "stone-setts", "Linked court")
    cW, cE = (-20.0, 34.0), (20.0, 34.0)
    g.water("W-CW", disc(cW, .9, 24), .2, "Tea court bowl", material_edge="limestone")
    for k, (a0, a1) in enumerate(((30, 80), (100, 150), (200, 255), (285, 340))): arc_seat(g, f"S-CW-{k + 1}", cW, 4.6, a0, a1, .5, "Court seat")
    for k, (a0, a1) in enumerate(((15, 75), (105, 165), (195, 255), (285, 345))):
        g.raised(f"R-CE-{k + 1}", sector(cE, 1.3, 3.5, a0, a1, 12), {"culinary-herbs": .6, "calming-herbs": .4}, .6, "corten", "Herb quadrant", access="0.6 m high; 1.2 m aisles on the cross axes")
    for k, a in enumerate((60, 120, 240, 300)): arc_seat(g, f"S-CE-{k + 1}", cE, 4.9, a - 18, a + 18, .5, "Court seat")
    g.geo("Concentric mandala", "P-CW, P-CE", "two round courts of 6.0 m radius in the 18 m gaps; west a still bowl, east four herb quadrants on the cross axes")
    g.tree("T-CW-1", (-23.7, 34.0), "fig", crown=1.8); g.tree("T-CW-2", (-16.2, 38.6), "citrus"); g.tree("T-CE-1", (24.0, 38.6), "pomegranate"); g.tree("T-CE-2", (16.2, 38.6), "fig", crown=1.8)
    # ---- north shade gardens
    g.path("P-NORTH", [(-52.0, 44.3), (52.0, 44.3)], 2.0, "stabilised-dg", "North walk")
    for x in (-48.5, -41.0, -8.5, -1.0, 31.5, 39.0): g.path(f"P-N-{int(x * 10)}", [(x, 42.2), (x, 44.3)], 1.8, "stabilised-dg", "North door stub")
    for nm, x in (("W", -44.75), ("C", -4.75), ("E", 35.25)):
        pts = curve([(x - 10, 47.6), (x - 5, 48.8), (x, 47.6), (x + 5, 48.8), (x + 10, 47.6)])
        g.bed(f"B-N{nm}", band(pts, 2.6), {"coffeeberry": .3, "ceanothus": .3, "deergrass": .2, "white-sage-relative": .2}, "North shade bed")
    g.seat("S-N1", rect(-26.0, 45.8, -23.0, 46.35), name="North bench"); g.seat("S-N2", rect(23.0, 45.8, 26.0, 46.35), name="North bench")
    # ---- service yard, compost and orchards
    g.paving("P-YARD", rect(19.0, -2.4, 24.0, 3.4), "stabilised-dg", "Service yard"); g.compost("K-1", rect(24.2, -2.2, 26.6, 0.0), name="Compost bay"); g.compost("K-2", rect(24.2, 1.8, 26.6, 4.0), name="Compost bay")
    g.orchard("O-E", rect(28.0, -16.0, 52.0, 12.0), ["citrus", "pomegranate", "stone-fruit"], 4.8, skip=[(x, 0.0, 2.3) for x in range(26, 41, 2)] + [(x, y, 2.6) for x in (24.5, 25.5) for y in (-1, 2)])
    g.orchard("O-W", rect(-54.0, -16.0, -26.0, 12.0), ["olive", "fig", "olive"], 4.8, skip=[(x, 0.0, 2.3) for x in range(-30, -19, 2)] + [(-31.0, 1.0, 3.6)])
    g.path("P-ORCH-E", curve([(24.0, 0.9), (30.0, 0.0), (38.0, 0.0)]), 1.8, "stabilised-dg", "Orchard walk"); g.path("P-ORCH-W", curve([(-19.5, 0.0), (-26.0, 0.0), (-30.0, 1.0)]), 1.8, "stabilised-dg", "Orchard walk")
    g.paving("P-ORCH-EP", disc((38.0, 0.0), 2.4, 24), "stabilised-dg", "Orchard pause"); g.paving("P-ORCH-WP", disc((-31.0, 1.0), 2.4, 24), "stabilised-dg", "Orchard pause")
    # ---- destinations
    g.destination("D-FORE", "Forecourt", (-5, -14.8), "community-stewardship", "gather", "Arrival is a circle, so everyone meets face to face before going in to eat together.")
    g.destination("D-KIT", "Kitchen garden", (-5.0, 15.9), "regenerative-farming", "tend", "Raised beds 2.4 m wide are worked from both sides, with compost returned from the kitchen.")
    g.destination("D-GOLD", "Golden rectangle", (3.3, 15.1), "sustainable-construction", "observe", "Squares of 12.6, 7.8, 4.8 and 3.0 m fill a golden rectangle: each is the previous two combined.")
    g.destination("D-LOG", "Vine loggia", (-3.3, 24.3), "renewable-energy", "observe", "A deciduous vine shades in summer and lets winter sun through to the pavilion walls.")
    g.destination("D-TEA", "Tea court", (-20.0, 31.0), "water-conservation", "observe", "A still bowl fed from roof water shows how little a small basin needs once it is shaded.")
    g.destination("D-HERB", "Herb court", (20.0, 28.7), "permaculture", "tend", "Four herb quadrants on the cross axes put every plant within arm's reach of a path.")
    g.destination("D-NORTH", "North shade garden", (-24.5, 45.0), "native-ecology", "observe", "Shaded native shrubs on the cool north side give birds cover through the summer.")
    g.destination("D-COMP", "Compost bays", (22.5, 0.5), "regenerative-farming", "tend", "Kitchen scraps and prunings return to the beds as compost within a season.")
    g.destination("D-ORCH-E", "East orchard pause", (38.0, 0.0), "regenerative-farming", "observe", "Mixed fruit on a staggered grid spreads harvest across the year.")
    g.destination("D-ORCH-W", "West olive and fig grove", (-31.0, 1.0), "permaculture", "observe", "Olives and figs need little water once established and fruit in different seasons.")
    return g, (1, 34.0)
