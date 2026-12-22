"""O water: a boathouse with a stone slip, deck and jetty; shore walk with stations at the golden section. Shore edge is indicative only."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, arc_pts, PHI
from _kit import curve, pol, arc_seat, dd


def ys(x): return 14.0 + ((x + 4.0) / 22.0) ** 2 * 2.5      # indicative shore line, not surveyed


def garden():
    b = L.package("o-water")
    g = L.Garden("bm-l61/landscape/o-water", "O water boathouse deck and shore walk", b, (-34, -14, 34, 36), (-4.0, -12.6),
                 "A stone slip and timber jetty run on the boathouse's boat-door axis to an existing pond; a shore walk keeps a planted margin between path and water, with its stations placed at golden-section points. The shore line is an indicative concept edge, not a survey.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-34, -14, 34, 36), "native-meadow", "Native meadow")
    # ---- pond: indicative shore edge, with a notch for the jetty
    sh = [(x, ys(x)) for x in range(-34, 35, 2) if not -7 < x < -1]
    left = [p for p in sh if p[0] < -4]; right = [p for p in sh if p[0] > -4]
    poly = left + [(-6.2, ys(-6.2)), (-6.2, ys(-6.2) + 6.7), (-1.8, ys(-1.8) + 6.7), (-1.8, ys(-1.8))] + right + [(34, 35.6), (-34, 35.6)]
    g.water("W-POND", poly, .3, "Pond water (indicative shore edge, unsurveyed)")
    # ---- south side: arrival and door walks
    g.path("P-IN", [(-4.0, -13.6), (-4.0, -9.0)], 2.4, "limestone-paving", "Arrival walk")
    g.path("P-S", [(-12.0, -9.0), (12.0, -9.0)], 2.4, "stabilised-dg", "South door walk")
    g.path("P-D02", [(-4.0, -8.8), (-4.0, -5.8)], 1.8, "limestone-paving", "South door stub"); g.path("P-D03", [(5.0, -8.8), (5.0, -5.8)], 1.8, "limestone-paving", "South door stub")
    g.path("P-W", curve([(-12.0, -9.0), (-13.5, -3.0), (-13.0, 3.0), (-11.0, 7.0)]), 1.8, "stabilised-dg", "West walk"); g.path("P-E", curve([(12.0, -9.0), (13.5, -3.0), (13.0, 3.0), (11.0, 7.0)]), 1.8, "stabilised-dg", "East walk")
    # ---- north: deck, slip, jetty
    g.paving("P-DECK", rect(-12.0, 5.9, 12.0, 9.4), "timber-deck", "Boathouse deck"); g.path("P-D05", [(5.0, 4.4), (5.0, 6.2)], 1.8, "limestone-paving", "North door stub")
    g.paving("P-SLIP", rect(-6.0, 9.2, -2.0, ys(-4.0) + .5), "concrete-broom", "Boat slip");
    g.paving("P-JETTY", rect(-5.8, ys(-4.0) + .4, -2.2, ys(-4.0) + 6.4), "timber-deck", "Jetty")
    g.seat("S-DECK-1", rect(-11.4, 8.5, -8.6, 9.05), name="Deck bench"); g.seat("S-DECK-2", rect(7.0, 8.5, 9.8, 9.05), name="Deck bench")
    g.seat("S-JETTY", rect(-5.6, ys(-4.0) + 5.5, -4.2, ys(-4.0) + 6.05), name="Jetty end seat")
    # ---- shore walk with golden-section stations
    x0, x1 = -24.0, 28.4; xj = -4.0
    g.path("P-SHORE", [(x, ys(x) - 3.3) for x in range(-24, 30, 4)] + [(28.4, ys(28.4) - 3.3)], 1.8, "stabilised-dg", "Shore walk")
    g.path("P-WD", [(-11.0, 6.5), (-11.0, ys(-11.0) - 3.3)], 1.8, "stabilised-dg", "West link"); g.path("P-ED", [(11.0, 6.5), (11.0, ys(11.0) - 3.3)], 1.8, "stabilised-dg", "East link")
    xe = xj + (x1 - xj) / PHI ** 2
    xw = x0 + (xj - x0) / PHI
    g.paving("P-EDECK", rect(xe - 4.2, ys(xe) - 5.8, xe + 4.2, ys(xe) - 0.9), "timber-deck", "East shore deck"); g.seat("S-EDECK-1", rect(xe - 3.8, ys(xe) - 1.7, xe - 1.2, ys(xe) - 1.15), name="Shore bench"); g.seat("S-EDECK-2", rect(xe + 1.2, ys(xe) - 1.7, xe + 3.8, ys(xe) - 1.15), name="Shore bench")
    g.paving("P-WPAD", disc((xw, ys(xw) - 4.0), 2.2, 24), "stabilised-dg", "West reed pad"); arc_seat(g, "S-WPAD", (xw, ys(xw) - 4.0), 1.9, 20, 160, .5, "Reed pad bench")
    g.geo("Golden section", "P-SHORE, P-SLIP, P-EDECK, P-WPAD", f"shore walk {x0:.1f} to {x1:.1f} m ({x1 - x0:.1f} m): the slip at x = {xj:.1f} divides it at 0.382, the east deck at x = {xe:.1f} divides the longer part again at 0.382, the west pad at x = {xw:.1f} divides the shorter part at 0.618")
    # ---- margin planting (wetland) and trees
    for nm, a, c in (("W", -22.0, -9.0), ("E", 14.5, 27.0)):
        xs = [a + (c - a) * i / 8 for i in range(9)]
        g.bed(f"B-EDGE-{nm}", band([(x, ys(x) - 1.3) for x in xs], 1.1), {"juncus": .5, "yerba-mansa": .5}, "Pond margin planting")
    g.tree("T-SYC", (-27.0, 3.0), "western-sycamore", crown=4.5); g.tree("T-W2", (22.0, 6.0), "western-redbud"); g.tree("T-W3", (-31.0, 14.0), "desert-willow"); g.tree("T-OAK", (25.0, -8.0), "coast-live-oak", crown=4.0)
    # ---- destinations
    g.destination("D-SLIP", "Boat slip", (-4.0, 11.0), "water-conservation", "observe", "Boats are launched by hand over a stone slip, so no fuel, no ramp for trailers and no disturbance beyond the slip.")
    g.destination("D-JETTY", "Jetty end", (-4.0, ys(-4.0) + 4.5), "native-ecology", "observe", "From the jetty end, the margin plants' reflection and the birds that use them can be watched without wading in.")
    g.destination("D-DECK", "East shore deck", (xe, ys(xe) - 3.3), "community-stewardship", "gather", "A level deck for six to ten people, close to the water but 1 m back from it.")
    g.destination("D-REED", "West reed pad", (xw, ys(xw) - 4.0), "native-ecology", "observe", "Rushes and sedges along the margin shade the shallows and filter run-off before it reaches the water.")
    g.destination("D-WALK", "Shore walk", (14.0, ys(14.0) - 3.3), "sustainable-construction", "follow", "The walk keeps stations at golden-section points: each shorter stretch is 0.618 of the longer.")
    g.destination("D-ROOF", "Boathouse deck", (9.0, 7.7), "renewable-energy", "observe", "Rain from the boathouse roof can be stored in a tank beside the deck for the garden.")
    g.review += ["Shore edge, pond extent, depth, water rights, setbacks, flood levels, public access and drowning-prevention (rails, rescue gear) are unresolved: the shore edge is an indicative concept line, not a survey.",
                 "Timber deck and jetty: ignition-resistant or non-combustible assembly to be confirmed with VCFD; stone landing next to the building wall.",
                 "The pond is beyond the boathouse on the main-door side (y > 0); water in the plan is a placeholder polygon with a 0.3 m nominal depth."]
    return g, (1, 0.0)
