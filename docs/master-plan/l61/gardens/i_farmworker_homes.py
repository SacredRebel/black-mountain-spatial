"""Farmworker homes: a generous shared court, private kitchen gardens, play lawn, orchard and outdoor dining."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc

AUTH = "independently authorised concept in concept-register-l58; unplaced"


def garden():
    bs = L.package("i-farmworker-homes")
    g = L.Garden("bm-l61/landscape/i-farmworker-homes", "Farmworker homes: shared court and kitchen gardens", bs, (-42, -27, 48, 27), (45, -4.2),
                 "Four homes face each other across a shared court of 25.2 x 15.6 m with a vine-covered dining table; each household has its own terrace and kitchen garden, and the community shares a play lawn, an orchard and the shared building.", AUTH)
    DG, LS = "stabilised-dg", "limestone-paving"
    g.meadow("M-EDGE", rect(-42, -27, 48, 27), "native-meadow", "Native meadow margin")
    # court: 25.2 x 15.6 m = 42 x 26 modules of 0.6 m (ratio 1.615)
    g.paving("P-COURT", rect(-12.6, -6.6, 12.6, 9.0), LS, "Shared court")
    g.pergola("PG-DINE", -6.6, -1.2, 6.6, 3.6, 2.9, 3.3, "heavy-timber", True, "Dining pergola")
    g.seat("T-DINE", rect(-3.6, 0.6, 3.6, 1.8), "oak-seat", 0.75, "Long dining table")
    g.seat("B-DINE-N", rect(-3.6, -0.3, 3.6, 0.2), "oak-seat", 0.45, "Dining bench")
    g.seat("B-DINE-S", rect(-3.6, 2.2, 3.6, 2.7), "oak-seat", 0.45, "Dining bench")
    for i, x in enumerate((-10.2, 7.2)):
        g.raised(f"R-HERB-N{i + 1}", rect(x, -4.9, x + 3.0, -3.7), {"culinary-herbs": 1.0}, .6, "corten", "Shared herb planter")
        g.raised(f"R-HERB-S{i + 1}", rect(x, 6.2, x + 3.0, 7.4), {"culinary-herbs": 1.0}, .6, "corten", "Shared herb planter")
    # approach and links (all 1.8 to 2.4 m, firm)
    g.path("P-ARR", [(47, -4.2), (11, -4.2)], 2.4, LS, "Arrival walk")
    g.path("P-S", [(11, 6.5), (24, 6.5)], 1.8, DG, "Shared building south walk")
    g.path("P-N-KIT", [(-13, -18), (13, -18)], 1.8, DG, "North kitchen-garden walk")
    g.path("P-S-KIT", [(-13, 19.4), (13, 19.4)], 1.8, DG, "South kitchen-garden walk")
    g.path("P-W", [(-12, 1.5), (-24, 1.5)], 1.8, DG, "Walk to the play lawn")
    g.paving("P-TERR-E", rect(23, 7.5, 34, 15), LS, "Shared terrace")
    g.path("P-TERR-LINK", [(24, 6.5), (28, 6.5), (28, 8)], 1.8, DG, "Terrace link")
    g.pergola("PG-TERR", 25, 9, 33, 14, 2.9, 3.0, "heavy-timber", True, "Terrace pergola")
    g.seat("T-TERR", rect(27, 10.9, 31, 11.9), "oak-seat", 0.75, "Terrace table")
    # private kitchen gardens: 2 rows of 3 raised beds (3.0 x 1.2 m), 1.8 m aisles, beds start 1.5 m clear of walls
    for hx, ys, tag in ((-7, -1, "H3"), (7, -1, "H4"), (-7, 1, "H1"), (7, 1, "H2")):
        north = tag in ("H3", "H4")
        x0 = hx - 5.4
        for r in range(2):
            for c in range(3):
                y0 = (-21.8 - r * 3.0 if north else 21.2 + r * 3.0)
                g.raised(f"R-{tag}-{r}{c}", rect(x0 + c * 3.6 + .3, y0, x0 + c * 3.6 + 3.3, y0 + 1.2 if not north else y0 + 1.2), {("annual-vegetables" if c != 1 else "culinary-herbs"): 1.0}, .6, "corten", f"{tag} kitchen bed", access="0.6 m high, 1.8 m aisle")
        g.bed(f"B-{tag}-FLOW", rect(x0 + .3, -26.6 if north else 25.6, x0 + 10.5, -25.4 if north else 26.8), {"buckwheat": .35, "yarrow": .35, "california-fuchsia": .3}, f"{tag} pollinator edge")
    g.hedge("H-N", [(0, -19.6), (0, -27)], "coffeeberry", .9, 1.8, "Privacy hedge between gardens"); g.hedge("H-S", [(0, 21.2), (0, 27)], "coffeeberry", .9, 1.8, "Privacy hedge between gardens")
    g.tree("T-FRUIT-N1", (-15, -22.5), "fig"); g.tree("T-FRUIT-N2", (15, -22.5), "pomegranate"); g.tree("T-FRUIT-S1", (-15, 23.5), "citrus"); g.tree("T-FRUIT-S2", (15, 23.5), "stone-fruit")
    # play lawn and orchards
    g.meadow("L-PLAY", rect(-34, -9, -17, 11), "carex-lawn", "Play lawn")
    g.path("P-PLAY", [(-24, 1.5), (-30, 1.5)], 1.8, DG, "Play lawn walk")
    for i, (c, r) in enumerate((((-26, -5), .9), ((-22, 7), .7), ((-30, 6.5), .6))): g._add("boulder", f"BL-{i + 1}", disc(c, r, 16), 0, 0.5, "stone", "Play boulder")
    g.seat("S-PLAY", rect(-33.2, -2.5, -32.7, 5.5), "oak-seat", 0.45, "Lawn bench")
    g.tree("T-SHADE", (-31, -20), "coast-live-oak")
    g.orchard("O-W", rect(-41, 14, -20, 26.5), ["apple", "stone-fruit", "citrus"], 4.8)
    g.orchard("O-NE", rect(26, -19, 48, -7.2), ["apple", "stone-fruit", "pomegranate"], 4.8)
    g.orchard("O-SE", rect(36, 1, 48, 26), ["fig", "citrus", "olive"], 4.8)
    g.path("P-ORCH", [(46, -4.2), (44, 12), (44, 25)], 1.8, DG, "Orchard walk")
    g.seat("S-ORCH", rect(41.8, 5, 42.3, 8), "oak-seat", .45, "Orchard bench")
    g.geo("Fibonacci module", "P-COURT, kitchen beds", "court 25.2 x 15.6 m = 42 x 26 modules of 0.6 m (ratio 1.615); beds 3.0 x 1.2 m on 3.6 m centres; orchard on a quincunx 4.8 m grid")
    d = g.destination
    d("D-COURT", "Shared court", (-8, 4), "community-stewardship", "gather", "A shared court keeps households within sight and earshot of one another for meals and play.")
    d("D-DINE", "Dining pergola", (0, 4.8), "permaculture", "gather", "A deciduous vine overhead shades the table in summer and lets low winter sun through.")
    d("D-HERB", "Shared herb planters", (8.5, 5.3), "regenerative-farming", "tend", "Raised planters at 0.6 m can be tended standing or seated.")
    d("D-KIT-N", "North kitchen gardens", (0, -17.8), "regenerative-farming", "tend", "Each household grows its own vegetables and herbs; beds are rotated yearly.")
    d("D-KIT-S", "South kitchen gardens", (0, 19.4), "regenerative-farming", "tend", "Pollinator edges beside the beds bring beneficial insects close to the crops.")
    d("D-PLAY", "Play lawn", (-28, 1.5), "community-stewardship", "gather", "A walkable low-mow sedge lawn gives children a safe open place within sight of the court.")
    d("D-ORCH", "Orchard", (44, 10), "permaculture", "gather", "Shared fruit trees give every household fresh fruit through the season.")
    d("D-TERR", "Shared terrace", (28.5, 12.5), "community-stewardship", "gather", "The shared building opens onto a terrace for community meals and meetings.")
    return g, (1, 0.0)
