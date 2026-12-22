"""Lemuria Signature Estate: a processional axis (forecourt 25.2 x 12.6 m, gate, ceremonial garden, great room) with wing courts, a wellness court with still water, emerald garden, kitchen garden and orchards."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, arc_pts
from _common import AUTH, line_trees, arc_bench, curve, chain, blob


def garden():
    b = L.estate("lemuria-signature-estate")
    g = L.Garden("bm-l61/landscape/lemuria-signature-estate", "Lemuria Signature Estate gardens", [b], (-68, -54, 68, 42), (0.0, -52.0),
                 "One axis organises the grounds: an olive-and-hedge approach, a 25.2 x 12.6 m forecourt, the gate pavilion and the ceremonial garden (house court, decomposed-granite floor, six court trees, benches for about 60) leading to the great room. "
                 "Either side the wing courts differ: a wellness court with an 8 x 3 m still pool and vine pergola to the west, an emerald garden in the west inner court, a kitchen terrace in the east inner court. "
                 "Behind the service door a kitchen garden, compost and orchards extend the axis. Concept study; no site assumed.", AUTH)
    g.meadow("M1", rect(-68, -54, 68, 42), "native-meadow", "Native meadow")
    # ---- processional approach and forecourt (Fibonacci stations: 12.6 forecourt depth, 25.2 width)
    g.path("P-AX", [(0.0, -53.0), (0.0, -36.0)], 4.8, "limestone-paving", "Processional approach")
    for sx in (-1, 1): g.hedge(f"H-AX-{'W' if sx < 0 else 'E'}", [(sx * 4.2, -52.0), (sx * 4.2, -38.0)], "coffeeberry", 0.9, 1.2, "Approach hedge")
    g.paving("P-FORE", rect(-12.6, -37.2, 12.6, -24.6), "limestone-paving", "Forecourt (25.2 x 12.6 m)"); g.paving("P-FORE2", disc((0.0, -30.9), 4.8, 48), "stone-setts", "Forecourt roundel")
    g.inlay("I-FORE", [((0.0, -30.9), r) for r in (1.8, 3.0, 4.8)], name="Forecourt roundel circles")
    for sx, nm in ((-1, "W"), (1, "E")):
        g.seat(f"S-FORE-{nm}", rect(sx * 11.4 - 0.25, -36.4, sx * 11.4 + 0.25, -32.6), name="Forecourt bench")
        g.tree(f"T-FORE-{nm}", (sx * 23.0, -40.0), "coast-live-oak"); g.tree(f"T-APP-{nm}", (sx * 9.0, -49.0), "olive"); g.tree(f"T-APP2-{nm}", (sx * 9.0, -41.0), "olive")
    g.geo("Processional axis", "P-AX, P-FORE, gate, P-CER, great room", "single N-S axis x = 0: approach, forecourt 25.2 x 12.6 m (2:1), gate, ceremonial garden 9.0 x 23.3 m, entry, great room; stations at Fibonacci distances")
    # ---- ceremonial garden (house court polygon x -4.5..4.5, y -20.67..2.67); enclosed by the gate and entry rooms
    g.paving("P-CER", rect(-4.5, -20.667, 4.5, 2.667), "stabilised-dg", "Ceremonial garden floor (decomposed granite)")
    g.path("P-CERA", [(0.0, -20.5), (0.0, 2.5)], 2.4, "limestone-paving", "Ceremonial axis")
    for sx, nm in ((-1, "W"), (1, "E")):
        for j, y0 in enumerate((-18.6, -12.6, -6.6)): g.seat(f"S-CER-{nm}{j + 1}", rect(sx * 4.4 - (0 if sx > 0 else 0), y0, sx * 3.9, y0 + 5.0) if sx > 0 else rect(-4.4, y0, -3.9, y0 + 5.0), name="Ceremonial bench (about 10 seats)")
        for j, y in enumerate((-16.0, -4.0) if sx < 0 else (-10.0, 1.0)): g.tree(f"T-CER-{nm}{j + 1}", (sx * 2.6, y), "toyon" if j % 2 == 0 else "western-redbud", court=True)
    # ---- west inner court: emerald garden
    g.path("P-EM", [(-10.0, 10.6), (-10.0, 26.5)], 1.8, "stabilised-dg", "Emerald walk")
    g.bed("B-EM-W", rect(-12.4, 11.6, -11.0, 22.0), {"coffeeberry": .3, "ceanothus": .2, "white-sage-relative": .3, "carex-lawn": .2}, "Emerald bed")
    g.bed("B-EM-E", rect(-9.0, 11.6, -7.6, 22.0), {"toyon": .15, "coffeeberry": .25, "white-sage-relative": .3, "carex-lawn": .3}, "Emerald bed")
    g.paving("P-EMR", rect(-12.4, 15.2, -7.6, 18.4), "limestone-paving", "Emerald room"); g.water("W-EM", disc((-10.0, 16.8), 0.9, 24), 0.2, "Still bowl"); g.seat("S-EM", rect(-12.2, 17.7, -10.9, 18.2), name="Emerald bench")
    g.path("P-EMS", [(-10.0, 26.0), (-5.0, 26.0)], 1.8, "stabilised-dg", "Emerald walk to the service yard")
    g.path("P-EMN", [(-10.0, -4.5), (-10.0, 7.5)], 1.8, "stabilised-dg", "Inner court walk (north)")
    # ---- west wing court (wellness): 8 x 3 m still pool, pergola, walls
    g.paving("P-WC", rect(-38.0, -6.0, -22.5, 12.0), "limestone-paving", "Wellness court"); g.paving("P-WCD", rect(-23.6, 1.9, -21.9, 4.0), "limestone-paving", "Door landing link")
    g.water("W-WC", rect(-33.0, 1.4, -25.0, 4.4), 0.3, "Still pool 8 x 3 m")
    g.pergola("PG-WC", -36.0, 6.0, -27.0, 10.4, 2.7, 3.0, "steel-frame", True, "Vine pergola"); g.seat("S-WC-1", rect(-35.0, 8.0, -28.0, 8.5), name="Pergola bench")
    for j, y in enumerate((-2.0,)): g.seat(f"S-WC-{j + 2}", rect(-33.0, y - 0.25, -25.0, y + 0.25), name="Pool bench")
    g.wall("W-WC-W", [(-38.6, -6.0), (-38.6, 12.0)], 0.9, 0.4, "limestone-wall", "Court wall")
    g.bed("B-WC", rect(-37.0, -5.2, -29.0, -3.4), {"white-sage-relative": .3, "yerba-mansa": .3, "carex-lawn": .4}, "Court edge bed")
    g.path("P-WCL", [(-8.0, -30.6), (-30.0, -30.6), (-30.0, -6.0)], 1.8, "stabilised-dg", "Walk to the wellness court")
    # ---- east inner court: kitchen terrace
    for i, x in enumerate((7.7, 10.7)):
        for j, y in enumerate((11.8, 18.4)): g.raised(f"R-EC-{i + 1}{j + 1}", rect(x, y, x + 1.2, y + 4.8), {("annual-vegetables", "culinary-herbs")[(i + j) % 2]: 1.0}, 0.6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisle")
    g.path("P-ECN", [(10.0, -3.0), (10.0, 7.5)], 1.8, "stabilised-dg", "Inner court walk (east)")
    # ---- rear: service yard, compost, kitchen garden
    g.paving("P-SY", rect(-6.6, 24.0, 6.6, 31.0), "stabilised-dg", "Service yard"); g.paving("P-COMP", rect(7.0, 24.4, 12.4, 28.0), "stabilised-dg", "Compost apron")
    g.compost("K-1", rect(8.0, 28.0, 11.6, 29.4)); g.compost("K-2", rect(8.0, 22.9, 11.6, 24.3)) if False else None
    g.paving("P-KG", rect(-24.0, 31.0, 24.0, 41.0), "stabilised-dg", "Kitchen garden")
    for i in range(6):
        for j in range(3): g.raised(f"R-KG-{i + 1}{j + 1}", rect(-19.8 + 6.6 * i, 33.0 + 3.0 * j, -15.0 + 6.6 * i, 34.2 + 3.0 * j), {("annual-vegetables", "culinary-herbs", "annual-vegetables")[(i + j) % 3]: 1.0}, 0.6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisle")
    # ---- east: guest garden, orchard
    g.path("P-EL", [(8.0, -30.6), (45.0, -30.6)], 1.8, "stabilised-dg", "East walk"); g.path("P-EW", [(45.0, -31.5), (45.0, 36.0)], 1.8, "stabilised-dg", "Orchard walk")
    g.paving("P-GG", rect(23.4, 0.0, 31.4, 8.0), "limestone-paving", "Guest garden room"); g.seat("S-GG", rect(24.0, 7.0, 30.0, 7.5), name="Guest bench"); g.path("P-GGL", [(31.4, 4.0), (45.0, 4.0)], 1.8, "stabilised-dg", "Guest garden walk")
    g.bed("B-GG", rect(24.0, 0.8, 30.8, 2.2), {"lavender": .4, "rosemary": .3, "yarrow": .3}, "Guest garden bed")
    g.orchard("O-E1", rect(33.0, -28.0, 43.2, 2.0), ["olive", "fig", "pomegranate"], 4.8); g.orchard("O-E2", rect(33.0, 6.0, 43.2, 38.0), ["citrus", "stone-fruit", "apple"], 4.8)
    g.orchard("O-E3", rect(46.8, -28.0, 66.0, 38.0), ["apple", "stone-fruit", "fig", "olive", "pomegranate"], 4.8)
    g.path("P-SYL", [(6.6, 27.5), (45.0, 27.5)], 1.8, "stabilised-dg", "Service walk to the orchard")
    g.path("P-WO", [(-30.0, -12.0), (-52.0, -12.0)], 1.8, "stabilised-dg", "West orchard walk")
    g.orchard("O-W1", rect(-64.0, -30.0, -42.0, -14.0), ["fig", "olive", "pomegranate"], 4.8); g.orchard("O-W2", rect(-64.0, -10.0, -42.0, 12.0), ["citrus", "apple", "stone-fruit"], 4.8)
    for i, (c, r, sd) in enumerate((((-26, -45), 6.0, 0.5), ((26, -45), 6.0, 1.9), ((-44, 30), 5.5, 2.4), ((-20, -20), 3.0, 0.7))):
        g.bed(f"B-POL-{i + 1}", blob(c, r, sd), {"yarrow": .3, "buckwheat": .25, "california-fuchsia": .2, "cleveland-sage": .15, "purple-needlegrass": .1}, "Pollinator island")
    line_trees(g, "T-OAK", [(-50, -34), (-52, 30), (-34, 36), (38, -49), (58, -45)], "coast-live-oak")
    # ---- destinations
    g.destination("D-APP", "Processional approach", (0.0, -44.0), "sustainable-construction", "follow", "One straight axis, set out with a cord, ties forecourt, gate and great room together.")
    g.destination("D-FORE", "Forecourt roundel", (0.0, -30.9), "sustainable-construction", "gather", "The roundel's circles are 1.8, 3.0 and 4.8 m, terms of the 0.6 m Fibonacci module.")
    g.destination("D-WC", "Wellness court still pool", (-29.0, -0.6), "water-conservation", "observe", "A still pool holds a small amount of water and reflects the sky; a cover cuts evaporation.")
    g.destination("D-PER", "Wellness court pergola", (-31.5, 7.1), "passive-design", "gather", "A vine on a steel frame shades the court in summer and lets the winter sun in.")
    g.destination("D-EM", "Emerald garden", (-10.0, 20.5), "native-ecology", "observe", "Deep green native shrubs and sedges stay green with little water once established.")
    g.destination("D-KIT", "Kitchen garden", (-0.9, 36.0), "regenerative-farming", "tend", "Raised beds at 0.6 m can be worked from a chair or standing.")
    g.destination("D-COM", "Compost bays", (9.7, 26.6), "regenerative-farming", "tend", "Prunings and kitchen scraps return to the beds as compost.")
    g.destination("D-GG", "Guest garden room", (27.4, 4.4), "passive-design", "gather", "A small walled seat in the east garden catches the morning sun.")
    g.destination("D-WO", "West orchard walk", (-47.0, -12.0), "permaculture", "follow", "A second orchard on the west side shares the same drip lines as the kitchen garden.")
    g.destination("D-ORCH", "Orchard", (45.0, 14.0), "permaculture", "observe", "Mixed fruit trees spread the harvest across the seasons.")
    return g, (1, 0.0)
