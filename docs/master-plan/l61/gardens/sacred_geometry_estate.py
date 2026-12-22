"""Sacred Geometry Estate: gardens on the nine-square mandala of the house."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, vesica_pts, spiral_band, arc_pts, PHI


def garden():
    b = L.estate("sacred-geometry-estate")
    g = L.Garden("bm-l61/landscape/sacred-geometry-estate", "Sacred Geometry Estate gardens", [b], (-42, -52, 42, 42), (0, -49),
                 "The house's nine-square plan continues outdoors: a flower-of-life arrival court, a seed-of-life water court, vesica beds, a golden-spiral herb walk and a kitchen garden.",
                 "L60 plan study; founder review D2 / D4 open; unplaced")
    # ground
    g.meadow("M1", rect(-42, -52, 42, 42), "native-meadow", "Native meadow")
    # ---- arrival axis and flower-of-life court (R = 7.8, a Fibonacci value of the 0.6 m module)
    C = (0, -31.0); R = 7.8; r = R / 3
    g.path("P-DRIVE", [(0, -51.5), (0, C[1] - R + .3)], 3.0, "resin-gravel", "Arrival walk")
    g.paving("P-FOL", disc(C, R, 72), "stone-setts", "Flower-of-life arrival court")
    lat = [(C[0] + r * (q + s / 2), C[1] + r * math.sqrt(3) / 2 * s) for q in range(-2, 3) for s in range(-2, 3) if abs(q + s) <= 2]
    g.inlay("I-FOL", [(c, r) for c in lat] + [(C, R)], name="Flower-of-life setting-out circles")
    g.geo("Flower of life", "P-FOL, I-FOL", f"19-circle lattice, circle radius {r:.2f} m inside R {R} m")
    for i, a in enumerate((25, 65, 115, 155, 205, 245, 295, 335)):
        if a in (245, 295): continue
        g.bed(f"B-RING-{i + 1}", sector(C, R + .6, R + 3.0, a - 15, a + 15), {"deergrass": .4, "cleveland-sage": .4, "california-fuchsia": .2}, "Court ring bed")
    g.path("P-AXIS", [(0, C[1] + R - .3), (0, -14.5)], 3.0, "limestone-paving", "Meditation axis")
    for sx in (-1, 1):
        g.seat(f"S-COURT-{'W' if sx < 0 else 'E'}", sector(C, R - .75, R - .3, 180 - 18 if sx < 0 else -18, 180 + 18 if sx < 0 else 18), name="Curved court bench")
        g.tree(f"T-AXIS-{'W' if sx < 0 else 'E'}", (sx * 6.6, -20.2), "olive")
        g.tree(f"T-GATE-{'W' if sx < 0 else 'E'}", (sx * 15.6, -31.0), "western-redbud")
    # ---- seed-of-life water court (south-east court, 9.7 x 9.7 m)
    c = (9.7, -9.7)
    g.paving("P-SOL", rect(4.95, -14.45, 14.45, -4.95), "limestone-paving", "Seed-of-life court")
    g.water("W-SOL", disc(c, 1.2, 36), .3, "Seed pool")
    for n in range(6):
        a = 60 * n + 30; q = (c[0] + 2.0 * math.cos(math.radians(a)), c[1] + 2.0 * math.sin(math.radians(a)))
        g.raised(f"R-SOL-{n + 1}", vesica_pts(q, .62, a), {"succulents": .5, "white-sage-relative": .5}, .45, "corten", "Petal planter")
    g.geo("Seed of life", "W-SOL, R-SOL-1..6", "one circle and six petals at 60 degrees")
    # ---- vesica garden, east (long axis 1.732 x width)
    V = (27.0, -4.0); g.paving("P-VES", vesica_pts(V, 12.6, 90), "stabilised-dg", "Vesica garden")
    for n, (dy, w) in enumerate(((-6.0, 2.4), (0, 3.9), (6.0, 2.4))):
        g.bed(f"B-VES-{n + 1}", vesica_pts((V[0], V[1] + dy), w, 0), {"lavender": .5, "yarrow": .3, "california-fuchsia": .2}, "Vesica bed")
    g.path("P-EAST", [(15.6, -1.8), (21.4, -1.8)], 1.8); g.path("P-EAST-S", [(16.0, -13.0), (24.0, -13.0)], 1.8); g.path("P-EAST-S2", [(14.9, -15.4), (15.9, -13.0), (17.0, -13.0)], 1.8)
    g.seat("S-VES", rect(31.9, -5.2, 32.4, -2.8), name="Vesica bench")
    g.geo("Vesica piscis", "P-VES, B-VES-1..3", "two arcs of radius 12.6 m; length 21.8 m = sqrt(3) x width 12.6 m")
    for n, p in enumerate(((36.5, 6.5), (36.5, -14.5), (24.0, 14.0))): g.tree(f"T-E-{n + 1}", p, ("toyon", "toyon", "desert-willow")[n])
    # ---- golden-spiral herb walk, north
    S = (-1.0, 28.5); g.paving("P-SPI", disc(S, 9.0, 72), "stabilised-dg", "Spiral herb walk")
    outer = 7.4; inner = outer / PHI ** 4
    g.bed("B-SPI", spiral_band(S, inner, outer, 1.0, 1.0, 100), {"culinary-herbs": .6, "calming-herbs": .4}, "Golden-spiral herb bed")
    g.geo("Golden spiral", "B-SPI", "radius grows by phi each quarter turn, from 1.08 to 7.40 m")
    g.water("W-BOWL", disc(S, .45, 24), .15, "Still bowl", material_edge="limestone")
    g.path("P-NORTH", [(-1.0, 15.9), (-1.0, 20.2)], 2.4, "limestone-paving", "Great-room terrace walk"); g.paving("P-TERR", rect(-4.85, 14.55, 14.55, 18.2), "limestone-paving", "Great-room terrace")
    for n, p in enumerate(((-15.5, 33.5), (13.5, 33.5))): g.tree(f"T-N-{n + 1}", p, "coast-live-oak")
    # ---- kitchen garden, west (raised beds in a 3 x 5 Fibonacci count)
    g.paving("P-KIT", rect(-34.2, -10.2, -17.4, 11.4), "stabilised-dg", "Kitchen garden")
    crops = ["annual-vegetables", "culinary-herbs", "annual-vegetables"]
    for i in range(3):
        for j in range(5): g.raised(f"R-KIT-{i + 1}{j + 1}", rect(-32.4 + i * 4.8, -8.4 + j * 3.9, -29.4 + i * 4.8, -7.2 + j * 3.9), {crops[i]: 1.0}, .6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisle on the long side")
    g.path("P-WEST", [(-15.6, 1.0), (-17.8, 1.0)], 1.8); g.compost("K-1", rect(-33.9, 12.4, -30.3, 13.8)); g.paving("P-COMP", rect(-34.2, 11.3, -30.0, 12.45), "stabilised-dg", "Compost apron")
    g.orchard("O-W", rect(-29.0, 14.0, -17.0, 30.0), ["fig", "pomegranate", "citrus"], 4.8); g.path("P-ORCH", [(-26.0, 11.2), (-26.0, 13.0), (-18.2, 13.0), (-10.0, 20.5), (-9.0, 25.0)], 1.8, name="Orchard walk")
    g.orchard("O-W2", rect(-34.5, -30.0, -19.5, -13.0), ["olive"], 6.0)
    # ---- destinations
    g.destination("D-FOL", "Flower-of-life arrival court", (0, -31), "sustainable-construction", "observe", "How one circle repeated on a hexagonal grid sets out a court with only a peg and a cord.")
    g.destination("D-SOL", "Seed-of-life water court", (9.7, -13.4), "water-conservation", "observe", "A small recirculated pool cools a court by evaporation and shade.")
    g.destination("D-VES", "Vesica garden", (30.9, -4.0), "native-ecology", "observe", "Flowering natives feed pollinators from spring to autumn.")
    g.destination("D-SPI", "Golden-spiral herb walk", (-1.0, 26.6), "permaculture", "follow", "Follow the spiral inward: each quarter turn the bed's radius shrinks by the golden ratio.")
    g.destination("D-KIT", "Kitchen garden", (-28.2, 1.0), "regenerative-farming", "tend", "Raised beds at 0.6 m can be worked from a chair or standing.")
    g.destination("D-COM", "Compost bays", (-32.0, 11.9), "regenerative-farming", "tend", "Kitchen scraps and prunings return to the beds.")
    return g, (1, 0.0)
