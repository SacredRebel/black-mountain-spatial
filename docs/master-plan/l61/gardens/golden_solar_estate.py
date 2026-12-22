"""Golden Solar Estate: a golden-rectangle sun court (Fibonacci squares 20.4 / 12.6 / 7.8 / 4.8 / 3.0 m) south of the sun bar, with a dry orchard."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, arc_pts, PHI
from _common import AUTH, line_trees, arc_bench


def garden():
    b = L.estate("golden-solar-estate")
    g = L.Garden("bm-l61/landscape/golden-solar-estate", "Golden Solar Estate gardens", [b], (-52, -58, 60, 22), (-23.4, -56.5),
                 "A golden-rectangle sun court (33.0 x 20.4 m, divided into Fibonacci squares) lies south of the sun bar; its spiral arcs are laid in limestone and its eye is the sundial. "
                 "Squares hold an open sun floor, a kitchen garden in quarter-ring beds, herbs and the sundial. An olive avenue brings visitors to the door; a dry orchard on level terrace lines and rainwater drip feed the south. Concept study, no site assumed.", AUTH)
    g.meadow("M1", rect(-52, -58, 60, 22), "native-meadow", "Native meadow")
    s = 20.4; X0, Y0 = -16.5, -32.7
    U = lambda u, v: (X0 + u * s, Y0 + v * s)
    # ---- arrival avenue
    g.path("P-AVE", [(-23.4, -57.5), (-23.4, -12.3)], 2.4, "limestone-paving", "Arrival walk to the front door")
    for i, y in enumerate((-48.0, -39.6, -31.2, -22.8, -14.4)):
        for sx in (-1, 1): g.tree(f"T-AVE-{i + 1}{'W' if sx < 0 else 'E'}", (-23.4 + sx * 5.4, y), "olive")
    g.path("P-LINK", [(-23.4, -23.0), (-16.0, -23.0)], 1.8, "stabilised-dg", "Link to the sun court")
    # ---- loggia terrace and planters
    g.paving("P-LOG", rect(-24.9, -12.3, 34.0, -6.3), "limestone-paving", "South loggia terrace")
    for i, x in enumerate((-12.0, -7.0, 4.0, 9.0, 14.0)):
        g.raised(f"R-LOG-{i + 1}", rect(x, -11.9, x + 3.0, -11.1), {"rosemary": .5, "lavender": .5}, 0.5, "corten", "Loggia planter (outside Zone 0)")
    # ---- golden court: squares
    g.paving("P-S0", rect(*U(0, 0), *U(1, 1)), "resin-gravel", "Sun floor (square 20.4 m)")
    g.paving("P-S1", rect(*U(1, 0), *U(1.618, .618)), "stabilised-dg", "Kitchen-garden square (12.6 m)")
    g.paving("P-S2", rect(*U(1.236, .618), *U(1.618, 1)), "stabilised-dg", "Herb square (7.8 m)")
    g.paving("P-S3", rect(*U(1, .764), *U(1.236, 1)), "limestone-paving", "Sundial square (4.8 m)")
    g.paving("P-S4", rect(*U(1, .618), *U(1.146, .764)), "limestone-paving", "Eye square (3.0 m)")
    # kitchen garden: quarter rings about the S1 corner (3.9, -20.1)
    K = U(1, .618)
    for ri, (r0, r1) in enumerate(((3.0, 4.2), (6.0, 7.2), (9.0, 10.2))):
        rm = (r0 + r1) / 2; gap = math.degrees(1.8 / rm); n = 3; span = 90 - 2 * 6; seg = (span - (n - 1) * gap) / n
        for k in range(n):
            a0 = 270 + 6 + k * (seg + gap)
            g.raised(f"R-KIT-{ri + 1}{k + 1}", sector(K, r0, r1, a0, a0 + seg, 10), {("annual-vegetables", "culinary-herbs", "annual-vegetables")[(ri + k) % 3]: 1.0}, 0.6, "corten", "Quarter-ring raised bed", access="0.6 m high; 1.8 m aisles")
    g.bed("B-S2", sector(U(1.236, .618), 1.8, 6.2, 8, 82, 10), {"culinary-herbs": .4, "lavender": .3, "rosemary": .3}, "Herb quadrant")
    # spiral arcs in limestone (quarter circles centred on square corners)
    arcs = [(U(1, 1), s, 180, 270), (U(1, .618), .618 * s, 270, 360), (U(1.236, .618), .382 * s, 0, 90), (U(1.236, .764), .236 * s, 90, 180), (U(1.146, .764), .146 * s, 180, 270)]
    for i, (c, r, a0, a1) in enumerate(arcs): g.path(f"P-ARC-{i + 1}", arc_pts(c, r, a0, a1, 30), 0.5, "limestone-paving", f"Golden spiral arc {i + 1}")
    eye = U(1.146, .764)
    g.paving("P-DIAL", disc(eye, 2.0, 32), "limestone-paving", "Sundial floor")
    g.inlay("I-DIAL", [(eye, 0.9), (eye, 1.5), (eye, 2.0)], name="Sundial circles")
    g.structure("ST-GNO", rect(eye[0] - .15, eye[1] - .15, eye[0] + .15, eye[1] + .15), 1.4, "steel-frame", "Sundial gnomon")
    g.path("P-SOL", [(eye[0] - 14.0, eye[1] - 6.5), (eye[0] - 2.0, eye[1] - 0.9)], 0.3, "limestone-paving", "Solstice line (re-aligned on site)")
    g.geo("Golden rectangle and spiral", "P-S0..P-S4, P-ARC-1..5, R-KIT, P-DIAL", "court 33.0 x 20.4 m (ratio 1.618); squares 20.4, 12.6, 7.8, 4.8, 3.0 m; quarter-circle arcs of the same radii meet at the sundial")
    arc_bench(g, "S-SUN-1", U(.5, .5), 3.0, 200, 340, 0.5, "Sun-floor bench")
    arc_bench(g, "S-SUN-2", U(.5, .5), 3.0, 20, 160, 0.5, "Sun-floor bench")
    g.inlay("I-S0", [(U(.5, .5), r) for r in (3.6, 6.0, 9.0)], name="Sun-floor circles")
    g.bed("B-S0N", rect(-14.0, -31.7, 1.5, -30.2), {"lavender": .4, "yarrow": .3, "california-fuchsia": .3}, "Sun-floor edge bed")
    g.bed("B-S0S", rect(-14.0, -15.6, 1.5, -14.2), {"rosemary": .4, "buckwheat": .3, "cleveland-sage": .3}, "Sun-floor edge bed")
    g.tree("T-SUN-1", (-10.0, -29.5), "olive"); g.tree("T-SUN-2", (-10.0, -16.0), "fig")
    # ---- east garden room off the primary suite (D23)
    g.paving("P-EG", rect(24.9, -19.0, 34.0, -12.3), "limestone-paving", "Garden room terrace")
    g.pergola("PG-E", 26.0, -18.6, 32.4, -13.0, 2.7, 3.2, "steel-frame", True, "Vine pergola")
    g.seat("S-EG-1", rect(27.0, -16.9, 31.4, -16.4), name="Table bench"); g.seat("S-EG-2", rect(27.0, -14.6, 31.4, -14.1), name="Table bench")
    g.path("P-EO", [(34.0, -9.2), (46.0, -9.2), (46.0, -44.0)], 1.8, "stabilised-dg", "Orchard walk")
    # ---- dry orchard on contour lines (arcs about a distant centre), with low terrace walls
    C0 = (4.0, 60.0)
    for ri, R in enumerate((101.0, 107.0, 113.0)):
        a_c = math.degrees(math.atan2(-1, 0)) % 360
        pts = [(C0[0] + R * math.cos(math.radians(a)), C0[1] + R * math.sin(math.radians(a))) for a in [a_c + t for t in range(-23, 24, 1)]]
        # walls with gaps for the arrival walk and the orchard walk
        for si, (lo, hi) in enumerate(((-18, 36),)):
            seg = [p for p in pts if lo <= p[0] - C0[0] <= hi]
            if len(seg) > 2 and ri < 2: g.wall(f"W-TER-{ri + 1}{si + 1}", seg, 0.5, 0.35, "limestone-wall", "Contour terrace wall")
        for j, a in enumerate([a_c + t * (6.0 / R * 57.2958) for t in range(-14, 15)]):
            p = (C0[0] + (R + 3.0) * math.cos(math.radians(a)), C0[1] + (R + 3.0) * math.sin(math.radians(a)))
            if ri == 2: continue
            if -50 < p[0] < 58 and abs(p[0] + 23.4) > 6 and abs(p[0] - 46) > 3.4 and p[1] > -57:
                g.tree(f"O-T{ri + 1}-{j + 1:02d}", p, ("olive", "fig", "pomegranate", "olive")[j % 4], orchard=True)
    g.orchard("O-E", rect(48.5, -34.0, 59.0, -10.5), ["stone-fruit", "citrus", "apple"], 4.8)
    g.structure("ST-CIS", rect(34.0, -39.9, 36.4, -37.5), 2.4, "steel-frame", "Rainwater cistern")
    g.path("P-CIS", [(36.4, -38.7), (46.0, -38.7)], 1.8, "stabilised-dg", "Cistern link")
    # ---- service yard and compost, north
    g.path("P-SVC", [(-10.6, 6.5), (-10.6, 12.0), (-22.0, 12.0)], 1.8, "stabilised-dg", "Service walk")
    g.compost("K-1", rect(-27.0, 9.0, -23.4, 10.4)); g.compost("K-2", rect(-27.0, 13.6, -23.4, 15.0)); g.paving("P-COMP", rect(-27.2, 10.4, -21.0, 13.6), "stabilised-dg", "Compost apron")
    line_trees(g, "T-OAK", [(-42, 6), (-30, 16.2), (-8, 16.2), (14, 16.2), (36, 16.2), (52, 6)], "coast-live-oak")
    line_trees(g, "T-TOY", [(-44, -22), (-44, -42), (56, -48)], "toyon")
    # ---- destinations
    g.destination("D-AVE", "Olive avenue", (-23.4, -36.0), "permaculture", "follow", "Olives tolerate dry summers once established and are common in Mediterranean-climate landscapes.")
    g.destination("D-SUN", "Sundial at the spiral's eye", (eye[0] + 0.0, eye[1] - 1.1), "passive-design", "observe", "The shadow of a vertical rod moves through the day; its length changes with the seasons.")
    g.destination("D-GOLD", "Golden court", (-6.0, -22.0), "sustainable-construction", "observe", "Each square is 0.618 of the one before; all sides are terms of the 0.6 m Fibonacci module.")
    g.destination("D-KIT", "Quarter-ring kitchen garden", (9.63, -25.83), "regenerative-farming", "tend", "Curved raised beds put every plant within reach of an aisle.")
    g.destination("D-LOG", "South loggia", (-8.5, -9.0), "passive-design", "gather", "A deep loggia shades south glass in summer and lets low winter sun reach the rooms.")
    g.destination("D-EG", "Garden room under the vine", (29.2, -15.5), "passive-design", "gather", "Deciduous vines shade in summer and drop their leaves for winter sun.")
    g.destination("D-CIS", "Rainwater cistern", (38.5, -38.7), "water-conservation", "observe", "Roof rain stored in a tank runs the drip lines of the orchard.")
    g.destination("D-ORCH", "Dry orchard", (46.0, -30.0), "regenerative-farming", "observe", "Mulched, widely spaced trees on drip lines use little water once established.")
    g.destination("D-COM", "Compost bays", (-24.5, 12.0), "regenerative-farming", "tend", "Prunings and kitchen scraps return to the soil.")
    return g, (1, 0.0)
