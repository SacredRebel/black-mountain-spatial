"""Equestrian arena: forecourt and tie-up, warm-up ring, viewing terrace, trailer yard and trail head."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, arc_pts

AUTH = "independently authorised concept in concept-register-l58; unplaced"


def garden():
    bs = L.package("n-equestrian")
    g = L.Garden("bm-l61/landscape/n-equestrian", "Equestrian arena: ring, viewing and trail head", bs, (-49, -27.5, 45, 27), (-17, -24),
                 "The covered arena is flanked by a tie-up forecourt on the north, a 14 m round warm-up ring on the west, a spectator terrace on the east and a trailer yard and trail head on the south; roof water drains to a rain garden.", AUTH)
    PV, DG = "permeable-paver", "stabilised-dg"
    g.meadow("M-EDGE", rect(-49, -27.5, 45, 27), "native-meadow", "Native meadow margin")
    g.paving("Y-N", rect(-34, -27.5, 38, -15), PV, "Forecourt and tie-up yard")
    g.paving("Y-S", rect(-22, 16, 38, 27), PV, "Trailer yard and trail head")
    g.paving("R-E", rect(34, -27.5, 38, 27), PV, "East service lane 4.0 m", width_m=4.0)
    g.inlay("I-TURN", [((-17, -21.5), 6.0)], "bronze joint 10 mm", "12 m turning circle in the forecourt; the trailer yard is a drive-through loop via the east lane")
    # warm-up ring: round pen 14 m, fence with a 3.6 m gate on the arena side
    c = (-41.5, 0); r = 7.0; a = math.degrees(math.asin(1.8 / r))
    g.yard("Y-RING", disc(c, r - .1, 48), "sand", "Warm-up ring (sand)")
    g.fence("F-RING", arc_pts(c, r, a, 360 - a, 48), 1.5, "timber-rail", "Warm-up ring fence, gate gap on the east")
    g.path("P-W", [(-34.8, -16), (-34.8, 0), (-33, 0)], 1.8, DG, "Walk and horse route to the ring gate")
    # tie-up under a light shade frame
    g.pergola("PG-TIE", -9, -24, 3, -19, 2.9, 3.0, "heavy-timber", False, "Tie-up shade frame")
    g.structure("TR-RAIL", rect(-8, -22.3, 2, -22.1), 1.4, "heavy-timber", "Tie rail")
    g.seat("MB-1", rect(8, -24, 9.2, -23), "stone-seat", 0.6, "Mounting block"); g.seat("MB-2", rect(18, 18, 19.2, 19), "stone-seat", 0.6, "Mounting block")
    # rain garden receives roof water at the north edge
    g.bed("B-RAIN", rect(-32, -27.3, -12, -25.4), {"juncus": .35, "yerba-mansa": .25, "deergrass": .4}, "Roof-water rain garden")
    g.bed("B-RAIN2", rect(8, -27.3, 30, -25.4), {"deergrass": .4, "cleveland-sage": .3, "yarrow": .3}, "Border planting")
    # viewing terrace east of the service lane
    g.paving("V-DECK", rect(38, -14, 44.5, 3), "timber-deck", "Spectator terrace")
    g.path("P-VIEW", [(36, -6), (38.5, -6)], 1.8, DG, "Terrace link")
    g.paving("P-D04", rect(32, -7.2, 34, -4.8), DG, "Side door link")
    for i in range(3): g.seat(f"S-VIEW-{i + 1}", rect(42.4, -12.6 + i * 4.8, 43.4, -9.4 + i * 4.8), "oak-seat", 0.45, "Viewing bench")
    g.pergola("PG-VIEW", 38.6, -13.5, 41.6, 2.5, 2.9, 3.2, "steel-frame", False, "Terrace shade frame")
    # trail head: gated fence line with a 3.6 m gap
    g.fence("F-TRAIL", [(2, 16), (2, 19.7)], 1.35, "timber-rail", "Trail-head fence"); g.fence("F-TRAIL2", [(2, 23.3), (2, 27)], 1.35, "timber-rail", "Trail-head fence")
    g.trough("TR-1", rect(-12, 24, -9, 25), 0.6, "Trail-head trough")
    g.tree("T-O1", (-38, -22), "olive"); g.tree("T-O2", (-30, -22), "olive"); g.tree("T-O3", (28, -22), "olive")
    g.tree("T-S1", (-20, 24), "western-redbud"); g.tree("T-S2", (30, 24), "toyon")
    g.geo("Working grid", "all", "plain 0.6 m module working grid: round ring 14 m diameter = 23.3 modules (rounded to 14.0 m), gates 3.6 m, lanes 4.0 m; not a sacred-geometry plan")
    d = g.destination
    d("D-TIE", "Tie-up forecourt", (-3, -17), "community-stewardship", "gather", "Riders tack up in the shade before entering the arena.")
    d("D-RING", "Warm-up ring", (-35.2, 0), "regenerative-farming", "observe", "A sand ring protects pasture soil from the repeated turning of warm-up work.")
    d("D-RAIN", "Roof-water rain garden", (-22, -17), "water-conservation", "observe", "The large arena roof sheds water to a planted basin that soaks it into the ground.")
    d("D-ROOF", "Arena roof and daylight", (12, -17), "sustainable-construction", "observe", "A tall open roof gives shade and daylight and keeps the riding surface dry.")
    d("D-VIEW", "Spectator terrace", (41, -6), "community-stewardship", "gather", "Families and neighbours watch lessons from a shaded terrace.")
    d("D-TRAIL", "Trail head", (6, 22), "native-ecology", "observe", "Trails cross native grassland; riders stay on marked routes to protect habitat.")
    return g, (1, 0.0)
