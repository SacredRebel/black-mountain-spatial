"""Healing cluster (seed of life): six garden rooms, one per petal, on a ring around the seven-hexagon cluster."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, ngon, rot, arc_pts, vesica_pts
from _kit import curve, pol, arc_seat

RC = 17.6; RR = 10.4


def hv(c, R, k): a = math.radians(60 * k); return (c[0] + R * math.cos(a), c[1] + R * math.sin(a))


def garden():
    b = L.package("healing")
    g = L.Garden("bm-l61/landscape/healing", "Healing cluster seed-of-life gardens", b, (-35, -24.5, 35, 24.5), (0, -23.4),
                 "The cluster's seed of life grows outward into a flower: a walking ring at 10.4 m (two lattice steps of 5.2 m) and six hexagonal garden rooms, one beyond each petal, each with its own planting and its own use. Wings of orchard and gathering lawn extend east and west.",
                 "L58 unplaced geometric study; D9 open where applicable")
    g.meadow("M1", rect(-35, -24.5, 35, 24.5), "native-meadow", "Native meadow")
    # ring and spokes
    g.path("P-RING", arc_pts((0, 0), RR, 276, 624, 90), 1.8, "stabilised-dg", "Petal ring walk")
    g.path("P-S", [(0, -23.9), (0, -8.8)], 2.4, "limestone-paving", "Arrival walk")
    for a in (-30, 30, 150):
        g.path(f"P-DOOR-{a}", [pol((0, 0), 8.1, a), pol((0, 0), RR, a)], 1.8, "stabilised-dg", "Door spoke")
    g.geo("Seed of life", "P-RING, six petal rooms", "the cluster's seven hexagons sit on a lattice of 5.2 m; the ring is two lattice steps (10.4 m) and the room centres three and a half (17.6 m) from the middle, in the same six directions")
    rooms = [("S", 270, "Threshold room"), ("SE", -30, "Scent and herb room"), ("NE", 30, "Water room"), ("N", 90, "Stone and succulent room"), ("NW", 150, "Pollinator room"), ("SW", 210, "Quiet room")]
    cen = {}
    for nm, a, label in rooms:
        c = pol((0, 0), RC, a); cen[nm] = c
        if nm != "S": g.path(f"P-IN-{nm}", [pol((0, 0), RR, a), pol((0, 0), RC - 4.2, a)], 1.8, "stabilised-dg", "Room entry")
        g.paving(f"P-RM-{nm}", [hv(c, 5.0, k) for k in range(6)], "stabilised-dg" if nm in ("SE", "NW") else "limestone-paving", label)
        far = [k for k in range(6) if abs((60 * k + 30 - a + 180) % 360 - 180) <= 60.1]
        if nm == "S":                                   # the south edge is the arrival gate: walls on the two flanking edges only
            for n2, k in enumerate([k for k in far if abs((60 * k + 30 - a + 180) % 360 - 180) > 1]): g.wall(f"W-RM-{nm}{n2 + 1}", [hv(c, 5.0, k), hv(c, 5.0, (k + 1) % 6)], .6, .4, "limestone-wall", f"{label} low wall")
            continue
        k0 = next(k for k in far if (k - 1) % 6 not in far); pts = [hv(c, 5.0, (k0 + j) % 6) for j in range(len(far) + 1)]
        g.wall(f"W-RM-{nm}", pts, .6, .4, "limestone-wall", f"{label} low wall")
    g.geo("Hexagon", "P-RM-*, W-RM-*", "six rooms of 5.0 m circumradius, each with its near edge open to the ring and three edges closed by a 0.6 m seat wall")
    # --- S threshold room: seed-of-life inlay, olives
    c = cen["S"]; g.inlay("I-SEED", [(c, 1.5)] + [(pol(c, 1.5, 60 * k), 1.5) for k in range(6)], name="Seed-of-life setting-out circles")
    g.geo("Seed of life", "I-SEED", "seven 1.5 m circles, six on the first circle at 60 degrees")
    for k, a in enumerate((20, 160)): g.bed(f"B-S-{k + 1}", disc(pol(c, 3.2, a), 0.9, 20), {"lavender": .5, "yarrow": .5}, "Threshold bed")
    # --- SE herb room: six raised beds
    c = cen["SE"]
    for k in range(6):
        q = pol(c, 2.9, 60 * k + 15)
        if k in (1, 2): continue                      # the entry stays clear (near edge faces north-west)
        g.raised(f"R-SE-{k + 1}", rot(rect(q[0] - 0.75, q[1] - .75, q[0] + .75, q[1] + .75), q, 60 * k + 15), {"culinary-herbs": .6, "calming-herbs": .4}, .6, "corten", "Herb bed", access="0.6 m high; 1.0 m clear aisle")
    g.seat("S-SE", rect(c[0] - .8, c[1] - .25, c[0] + .8, c[1] + .25), name="Herb room seat")
    # --- NE water room: hexagonal pool
    c = cen["NE"]; g.water("W-NE", [hv(c, 1.8, k) for k in range(6)], .3, "Small hexagonal pool", material_edge="limestone")
    for k in (0, 2, 3, 4): g.bed(f"B-NE-{k + 1}", disc(hv(c, 3.8, k), .7, 16), {"juncus": .5, "yerba-mansa": .5}, "Pool-edge planting")
    # --- N stone room: succulent drifts and a vesica seat
    c = cen["N"]; g.bed("B-N-1", vesica_pts((c[0], c[1] + .6), 3.4, 0), {"succulents": .6, "buckwheat": .4}, "Vesica succulent bed")
    g.seat("S-N-1", rect(c[0] - 1.4, c[1] - 2.9, c[0] + 1.4, c[1] - 2.4), name="Room seat")
    g.geo("Vesica piscis", "B-N-1", "two arcs of radius 3.4 m, long axis 5.9 m = sqrt(3) x 3.4 m")
    # --- NW pollinator room
    c = cen["NW"]
    for k in (0, 2, 3, 4): g.bed(f"B-NW-{k + 1}", sector(c, 1.1, 3.3, 60 * k - 2 + 15, 60 * k + 40 + 15), {"california-fuchsia": .4, "yarrow": .3, "cleveland-sage": .3}, "Pollinator bed")
    g.seat("S-NW", rect(c[0] - .8, c[1] - .25, c[0] + .8, c[1] + .25), name="Room seat")
    # --- SW quiet room: oak and bench
    c = cen["SW"]; g.tree("T-SW", (c[0] - 1.2, c[1] - 1.0), "coast-live-oak", crown=3.0); g.seat("S-SW", rect(c[0] + 1.0, c[1] + .5, c[0] + 2.8, c[1] + 1.05), name="Quiet bench")
    # --- west orchard wing and east gathering lawn
    g.path("P-W", curve([(pol((0, 0), RR, 180)[0], 0), (-19, 0.6), (-24.5, 0)]), 1.8, "stabilised-dg", "Orchard walk")
    g.orchard("O-W", rect(-34.5, -11, -27.0, 11.0), ["fig", "pomegranate", "citrus"], 4.8)
    g.paving("P-ORCH", disc((-24.0, 0), 2.6, 24), "stabilised-dg", "Orchard pause"); g.seat("S-ORCH", rect(-25.4, -.2, -22.6, .4), name="Orchard bench")
    g.path("P-E", curve([(RR, 0), (19.0, -0.6), (24.0, 0)]), 1.8, "stabilised-dg", "Lawn walk")
    g.paving("P-LAWN", disc((27.5, 0), 5.2, 36), "stabilised-dg", "Gathering lawn ring")
    g.meadow("M-LAWN", disc((27.5, 0), 3.6, 36), "carex-lawn", "Sedge lawn")
    for k, a in enumerate((0, 60, 120, 240, 300)): arc_seat(g, f"S-LAWN-{k + 1}", (27.5, 0), 4.5, a - 16, a + 16, .5, "Lawn seat")
    g.tree("T-E-1", (31.5, 10.5), "western-redbud"); g.tree("T-E-2", (31.5, -10.5), "toyon"); g.tree("T-E-3", (22.5, 17.5), "coast-live-oak", crown=4.0)
    g.tree("T-W-1", (-27, 17.5), "western-redbud"); g.tree("T-W-2", (-27, -17.5), "toyon")
    # --- destinations
    g.destination("D-SEED", "Threshold room, seed-of-life court", pol(cen["S"], 3.5, 270), "sustainable-construction", "observe", "Seven circles of one size set out with a peg and a cord; the same cord lays out the six rooms.")
    g.destination("D-HERB", "Scent and herb room", pol(cen["SE"], 3.9, 150), "permaculture", "tend", "Raised beds at 0.6 m are worked standing or seated; herbs are grown for the kitchen and for scent.")
    g.destination("D-WATER", "Water room", (cen["NE"][0] + .8, cen["NE"][1] - 3.1), "water-conservation", "observe", "A shallow lined pool with rushes keeps water cool and gives birds a drink.")
    g.destination("D-STONE", "Stone and succulent room", pol(cen["N"], 3.7, 270), "native-ecology", "observe", "Low succulents and buckwheat need no summer water once established.")
    g.destination("D-POLL", "Pollinator room", pol(cen["NW"], 3.9, 330), "native-ecology", "observe", "Natives flower in sequence from February to October; a pollinator needs forage in every month it flies.")
    g.destination("D-QUIET", "Quiet room", pol(cen["SW"], 3.2, 30), "community-stewardship", "gather", "A room for one or two people: a bench under an oak, kept free of noise and equipment.")
    g.destination("D-ORCH", "Orchard pause", (-24.0, 1.3), "regenerative-farming", "observe", "Mixed fruit on a staggered grid shades the soil and spreads harvest across the year.")
    g.destination("D-LAWN", "Gathering lawn", (27.5, 4.3), "community-stewardship", "gather", "A sedge lawn takes foot traffic with a quarter of the water of turf and mows twice a year.")
    return g, (1, 0.0)
