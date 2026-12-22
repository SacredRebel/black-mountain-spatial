"""E retreat: a golden-spiral walk between the hall and the cabin fronts, a cabin cross-walk and quiet pads."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, rot, arc_pts, spiral_band, PHI
from _kit import curve, pol, arc_seat, dd


def garden():
    b = [x for x in L.package("e-retreat") if x.dy < 100]
    g = L.Garden("bm-l61/landscape/e-retreat", "E retreat hall and cabin gardens", b, (-45, -14, 45, 40), (-11, -12.4),
                 "A golden-spiral walk winds inward from the hall's north door to a still centre, its coils planted with scent herbs and sages; a gentle cross-walk serves the three cabin fronts, and small pads look out across the meadow.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-45, -14, 45, 40), "native-meadow", "Native meadow")
    # ---- front
    g.path("P-DRIVE", [(-11, -13.8), (-11, -8.6)], 2.4, "limestone-paving", "Arrival walk")
    g.paving("P-FORE", rect(-15.5, -12.0, -6.5, -8.6), "limestone-paving", "Forecourt")
    g.seat("S-FORE-1", rect(-15.0, -11.6, -13.2, -11.05), name="Forecourt bench"); g.seat("S-FORE-2", rect(-8.8, -11.6, -7.0, -11.05), name="Forecourt bench")
    g.tree("T-F1", (-20.0, -10.5), "olive"); g.tree("T-F2", (-29.5, -9.0), "olive")
    g.path("P-WEST", curve([(-12.5, -10.2), (-18.0, -8.0), (-19.5, 0.0), (-18.5, 12.0), (-17.0, 21.0), (-16.0, 24.0), (-15.0, 26.6)]), 2.0, "stabilised-dg", "West walk")
    # ---- golden spiral walk
    S = (0.0, 17.5); ro = 8.0; ri = ro / PHI ** 3
    g.bed("B-SPI", disc(S, 8.6, 48), {"calming-herbs": .3, "lavender": .3, "deergrass": .2, "cleveland-sage": .2}, "Spiral coil planting")
    g.path("P-D05", [(0.0, 8.2), (0.0, 10.4)], 1.8, "limestone-paving", "North door walk")
    th = 270.0; sp_pts = [(S[0] + ri * (ro / ri) ** (j / 60) * math.cos(math.radians(th * j / 60)), S[1] + ri * (ro / ri) ** (j / 60) * math.sin(math.radians(th * j / 60))) for j in range(61)]
    g.path("P-SPI", sp_pts, 1.8, "stabilised-dg", "Golden spiral walk")
    g.paving("P-CEN", disc(S, 1.8, 24), "limestone-paving", "Still centre")
    ln = sum(math.dist(a, c) for a, c in zip(sp_pts, sp_pts[1:]))
    g.geo("Golden spiral", "P-SPI", f"logarithmic spiral, radius grows by phi each quarter turn: {ri:.2f} m at the centre to {ro:.1f} m after three quarter turns; walk length about {ln:.0f} m")
    # ---- cabin cross-walk and spurs
    g.path("P-CROSS", curve([(-36.0, 25.2), (-20.0, 26.2), (-5.0, 26.0), (8.0, 26.4), (17.0, 25.8), (28.0, 25.6)]), 1.8, "stabilised-dg", "Cabin cross-walk")
    for k, x in enumerate((-27.3, -7.3, 12.7)): g.path(f"P-CF{k + 1}", [(x, 28.4), (x, 26.0)], 1.8, "stabilised-dg", "Cabin front spur")
    g.path("P-CW", curve([(-34.0, 25.4), (-38.5, 28.0), (-39.0, 33.0), (-36.5, 38.2)]), 1.8, "stabilised-dg", "Cabin west walk")
    g.path("P-NORTH", curve([(-36.0, 38.4), (-22.0, 38.8), (-8.0, 38.4), (6.0, 38.8), (14.0, 38.4)]), 1.8, "stabilised-dg", "Cabin north walk")
    for k, x in enumerate((-31.8, -11.8, 8.2)): g.path(f"P-CB{k + 1}", [(x, 36.6), (x, 38.6)], 1.8, "stabilised-dg", "Cabin back spur")
    for k, x in enumerate((-27.3, -7.3, 12.7)):
        g.bed(f"B-CAB-{k + 1}", band(curve([(x - 6.0, 23.4), (x - 2.0, 22.3), (x + 3.0, 23.2), (x + 6.0, 22.4)]), 1.4), {"lavender": .3, "california-fuchsia": .4, "yarrow": .3}, "Front wave bed")
    g.geo("Fibonacci module", "P-CABINS, cabin pitch", "cabins on a 20 m pitch (nearest Fibonacci step 20.4); front-door spurs 1.8 m, walks 1.8 m, beds 1.2 m")
    # ---- pads
    g.path("P-EAST", curve([(26.0, 25.5), (30.0, 26.0)]), 1.8, "stabilised-dg", "East pad walk")
    g.paving("P-EPAD", disc((32.0, 26.0), 3.2, 28), "stabilised-dg", "East view pad"); arc_seat(g, "S-EPAD", (32.0, 26.0), 2.6, -60, 60, .5, "East pad bench"); g.tree("T-EPAD", (38.0, 29.0), "coast-live-oak", crown=4.0)
    g.path("P-WPAD", curve([(-19.6, 0.6), (-28.0, 2.0), (-35.0, 5.6)]), 1.8, "stabilised-dg", "Meadow walk")
    g.paving("P-WPADC", disc((-37.0, 7.0), 2.8, 24), "stabilised-dg", "Meadow view pad"); arc_seat(g, "S-WPAD", (-37.0, 7.0), 2.3, 60, 180, .5, "Meadow pad bench")
    g.tree("T-W1", (-30.0, 13.0), "toyon"); g.tree("T-E1", (24.0, 8.0), "coast-live-oak", crown=4.0); g.tree("T-E2", (36.0, 4.0), "western-redbud"); g.tree("T-E3", (24.0, -9.0), "toyon")
    # ---- destinations
    g.destination("D-SPIRAL", "Golden-spiral walk", pol(S, 8.0, 270)[0:2], "sustainable-construction", "follow", "Walk inward: each quarter turn the path's radius shrinks by the golden ratio, 1.618.")
    g.destination("D-CENTRE", "Still centre", S, "native-ecology", "observe", "From the centre, six scent and pollinator plants can be counted within arm's reach of the walk.")
    g.destination("D-CROSS", "Cabin cross-walk", (-5.0, 26.0), "permaculture", "observe", "Front beds of lavender, fuchsia and yarrow feed bees from spring until autumn and stay below 0.6 m near the cabins.")
    g.destination("D-EPAD", "East view pad", (32.0, 26.0), "community-stewardship", "gather", "A small pad for two or three people with the cabins behind and the open meadow ahead.")
    g.destination("D-WPAD", "Meadow view pad", (-37.0, 7.0), "native-ecology", "observe", "Native bunchgrasses are mown to 0.1 m each spring so summer fire has little to carry.")
    g.destination("D-FORE", "Forecourt", (-11.0, -10.4), "community-stewardship", "gather", "The place to meet before going in, with shade from two olives.")
    g.review += ["The three ridge cabins of this package (cabin04-06, about 300 m north of the hall) lie outside the drawn extent and have no garden here; they need their own ridge-top fire-wise study at placement.",
                 "Only the hall and cabin01-03 (within 100 m of the hall) are drawn."]
    return g, (1, 0.0)
