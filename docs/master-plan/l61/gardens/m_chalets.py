"""M chalets: a ridge terrace, a walled fire court and fire-wise beds set out at the golden angle."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, arc_pts, PHI
from _kit import curve, pol, arc_seat, dd


def garden():
    b = L.package("m-chalets")
    g = L.Garden("bm-l61/landscape/m-chalets", "M chalets ridge chalet garden", b, (-28, -22, 34, 17), (-14.0, -18.5),
                 "A paved ridge terrace in front of the chalet, a stone-walled fire court to the east, and low fire-wise beds scattered round it at the golden angle (137.5 degrees) on gravel ground, so no tall or dense fuel stands near the building.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-28, -22, 34, 17), "native-meadow", "Native meadow (mown short)")
    g.yard("Y-ZONE1", rect(-19, -15, 34, 11), "gravel", "Gravel ground, Zone 1")
    # ---- terrace and arrival walk
    g.path("P-IN", curve([(-14.0, -19.6), (-11.0, -14.0), (-6.0, -9.0), (-3.0, -6.2)]), 1.8, "stabilised-dg", "Arrival walk")
    g.paving("P-TERR", rect(-9.0, -12.6, 3.0, -6.4), "limestone-paving", "Ridge terrace")
    for k, (x0, x1) in enumerate(((-8.2, -5.0), (-0.6, 2.2))): g.seat(f"S-TERR-{k + 1}", rect(x0, -12.2, x1, -11.65), name="Terrace wall seat")
    # ---- east door and fire court
    F = (19.0, -3.0)
    g.path("P-D05", [(8.0, -3.0), (14.5, -3.0)], 1.8, "stabilised-dg", "East door walk")
    g.paving("P-FC", disc(F, 4.8, 48), "stone-setts", "Fire court"); g.fire("F-1", F, .6, .45, "Fire bowl")
    g.inlay("I-FC", [(F, 1.8), (F, 3.0), (F, 4.8)], name="Fire court rings")
    for k, (a0, a1) in enumerate(((100, 160), (200, 240), (300, 350))): arc_seat(g, f"S-FC-{k + 1}", F, 3.6, a0, a1, .5, "Fire court seat")
    g.wall("W-FC", arc_pts(F, 5.5, 10, 150, 20), 1.1, .5, "limestone-wall", "Sheltering crescent wall")
    g.geo("Concentric mandala", "P-FC, I-FC, W-FC", "fire court of 4.8 m radius with rings at 1.8, 3.0 and 4.8 m (Fibonacci); a 1.1 m dry-stone crescent of 140 degrees at 5.5 m")
    # ---- golden-angle beds
    GA = math.radians(137.5077); n_ok = 0; path_line = ((8.0, -3.0), (14.5, -3.0))
    for n in range(14, 70):
        r = 1.6 * math.sqrt(n); a = n * GA; p = (F[0] + r * math.cos(a), F[1] + r * math.sin(a))
        if p[0] < 10.8 or r < 6.6 or abs(p[1] + 3.0) < 1.8 and p[0] < 15.5 or not (-20.5 < p[1] < 16): continue
        n_ok += 1; g.bed(f"B-GA-{n_ok:02d}", disc(p, .55 + .12 * ((n % 3)), 16), {["buckwheat", "ceanothus", "succulents", "california-fuchsia", "yarrow"][n % 5]: 1.0}, "Fire-wise bed")
    g.geo("Golden angle", "B-GA-01..", f"{n_ok} beds at radius 1.6 x sqrt(n) and angle n x 137.5 degrees about the fire court centre; no two beds touch and none grows above 0.7 m")
    # ---- fire-wise drifts west and north of chalet
    g.bed("B-DRIFT-1", band(curve([(-15.0, -2.0), (-14.0, 2.0), (-12.0, 6.0), (-9.0, 9.0)]), 1.8), {"ceanothus": .5, "succulents": .3, "buckwheat": .2}, "Low drift")
    g.bed("B-DRIFT-2", band(curve([(-3.0, 9.8), (2.0, 10.2), (6.0, 9.4)]), 1.4), {"succulents": .5, "california-fuchsia": .5}, "Low drift")
    for k, p in enumerate(((-24.0, -8.0), (-20.0, 10.0), (26.0, -17.0))): g.tree(f"T-{k + 1}", p, "coast-live-oak" if k == 0 else "toyon", **({"crown": 4.0} if k == 0 else {}))
    # ---- destinations
    g.destination("D-TERR", "Ridge terrace", (-3.0, -9.2), "renewable-energy", "observe", "Paving and stone take winter sun and give it back at dusk; the roof overhang shades them in summer.")
    g.destination("D-FIRE", "Fire court", (F[0] - 3.0, F[1]), "community-stewardship", "gather", "A stone-floored court is the only place a fire is allowed; on red-flag days the fire bowl is closed and covered.")
    g.destination("D-WALL", "Crescent wall", pol(F, 4.0, 55), "sustainable-construction", "observe", "Dry-laid stone needs no mortar, no timber and no paint, and does not burn.")
    g.destination("D-WALK", "East door walk", (11.0, -3.0), "native-ecology", "observe", "Low natives beside the walk: nothing taller than 0.7 m within 10 m of the building.")
    g.review += ["Ridge exposure: wind direction, slope and defensible-space zones (VCFD) decide the side of the crescent wall and the planting list at placement.",
                 "Fire court: outdoor fire feature subject to VCFD rules, red-flag closure and a spark-free floor ring; not a design approval."]
    return g, (1, -3.0)
