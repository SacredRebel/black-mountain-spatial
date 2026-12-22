"""Meditation pavilion: a hexagonal garden of two nested walking rings, six wedge beds and a hexagonal still pool."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, ngon, rot, arc_pts
from _kit import curve, pol, arc_seat


def hexv(R, c=(0, 0), k0=0): return [(c[0] + R * math.cos(math.radians(60 * (k + k0))), c[1] + R * math.sin(math.radians(60 * (k + k0)))) for k in range(6)]


def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def wedge(R, k, inset):
    v = hexv(R); vk = v[k % 6]; ma = lerp(v[(k - 1) % 6], vk, .5); mb = lerp(vk, v[(k + 1) % 6], .5)
    ta = inset / (R / 2); return [lerp(ma, vk, ta), vk, lerp(mb, vk, ta)]


def hex_ring(R, w, name, eid, g, material="stabilised-dg"):
    """Closed hexagonal walking ring, started and finished at the middle of the south edge."""
    v = hexv(R); h = R * math.sqrt(3) / 2
    return g.path(eid, [(0, -h), (R / 2, -h), v[0], v[1], v[2], v[3], (-R / 2, -h), (0, -h)], w, material, name)


def garden():
    b = L.package("meditation")
    g = L.Garden("bm-l61/landscape/meditation", "Meditation pavilion hexagon garden", b, (-36, -20.5, 36, 24.5), (0, -19.6),
                 "The pavilion's hexagon repeats outward: an inner and an outer walking ring on hexagons of 7.8 and 12.6 m, six wedge beds between them, and a hexagonal still pool to the north.",
                 "L58 unplaced geometric study; D9 open where applicable")
    g.meadow("M1", rect(-36, -20.5, 36, 24.5), "native-meadow", "Native meadow")
    S = math.sqrt(3) / 2
    # rings and spokes
    hex_ring(12.6, 1.8, "Outer walking ring", "P-RING-O", g)
    hex_ring(7.8, 1.2, "Inner walking ring", "P-RING-I", g)
    g.path("P-DRIVE", [(0, -20.4), (0, -10.5)], 2.4, "limestone-paving", "Arrival walk")
    g.path("P-S", [(0, -10.5), (0, -5.6)], 1.8, "limestone-paving", "Pavilion approach")
    g.path("P-N", [(0, 5.8), (0, 12.8)], 1.5, "stabilised-dg", "Pool walk")
    for a, nm in ((30, "NE"), (150, "NW"), (210, "SW"), (330, "SE")):
        u = (math.cos(math.radians(a)), math.sin(math.radians(a)))
        g.path(f"P-SP-{nm}", [(u[0] * 7.0 * S, u[1] * 7.0 * S), (u[0] * 11.5 * S, u[1] * 11.5 * S)], 1.2, "stabilised-dg", "Spoke")
    g.geo("Hexagon", "P-RING-I, P-RING-O, wedge beds, pool", "the pavilion's 4.8 m hexagon repeated at 7.8 m and 12.6 m (Fibonacci), all on one axis, with the south edge parallel to the door wall")
    g.geo("Fibonacci module", "P-RING-I, P-RING-O, trees", "hexagon radii 4.8, 7.8, 12.6, 20.4 m")
    sp = [{"lavender": .4, "yarrow": .3, "california-fuchsia": .3}, {"deergrass": .4, "cleveland-sage": .4, "buckwheat": .2}]
    for k in range(6):
        pts = wedge(11.45, k, .8) + wedge(8.45, k, .8)[::-1]
        g.bed(f"B-WEDGE-{k + 1}", pts, sp[k % 2], "Wedge bed")
    # still pool, north
    P = (0, 17.0)
    g.paving("P-POOLCT", ngon(P, 6.9, 6, 0), "stone-setts", "Pool court")
    g.water("W-POOL", ngon(P, 4.2, 6, 0), .3, "Hexagonal still pool", material_edge="limestone")
    for k, a in enumerate((60, 120, 240, 300)):
        q = pol(P, 5.5, a); g.seat(f"S-POOL-{k + 1}", rot(rect(q[0] - 1.1, q[1] - .25, q[0] + 1.1, q[1] + .25), q, a + 90), name="Pool-edge bench")
    for sx in (-1, 1):
        g.bed(f"B-POOL-{sx}", disc((sx * 9.3, 17.0), 1.7, 24), {"juncus": .5, "yerba-mansa": .5}, "Pool-edge planting")
        g.path(f"P-POOLSP-{sx}", [(sx * 6.0, 17.0), (sx * 9.0, 17.0)], 1.2, "stabilised-dg", "Pool side step")
    g.geo("Hexagon", "W-POOL", "pool of side 4.2 m, the same orientation as the pavilion; still water, 0.3 m deep, topped from rain storage")
    # side hex pads
    for sx, nm in ((-1, "W"), (1, "E")):
        c = (sx * 25.5, 0.0)
        g.path(f"P-PADWALK-{nm}", curve([(sx * 12.0, 0), (sx * 16.0, -1.5), (sx * 21.0, -.6)]), 1.8, "stabilised-dg", "Side walk")
        g.paving(f"P-PAD-{nm}", ngon(c, 4.8, 6, 0), "stabilised-dg", "Hexagon pad")
        for k, a in enumerate((90, 210, 330)):
            q = pol(c, 3.1, a); g.seat(f"S-PAD-{nm}{k + 1}", rot(rect(q[0] - 1.0, q[1] - .25, q[0] + 1.0, q[1] + .25), q, a + 90), name="Pad bench")
        g.tree(f"T-PAD-{nm}", (sx * 31.5, 6.0), "western-redbud"); g.tree(f"T-PAD2-{nm}", (sx * 31.5, -6.0), "toyon")
    for k, (x, y) in enumerate(((-10, -17), (10, -17), (-13.5, 21.5), (14.5, 21))): g.tree(f"T-V{k + 1}", (x, y), "western-redbud" if k % 2 else "toyon")
    g.tree("T-OAK-W", (-23.0, 13.5), "coast-live-oak", crown=4.0); g.tree("T-OAK-E", (21.0, -14.0), "coast-live-oak", crown=4.0)
    for sx in (-1, 1): g.bed(f"B-DRIVE-{sx}", [(sx * 2.4, -18.5), (sx * 4.4, -18.5), (sx * 4.4, -12.5), (sx * 2.4, -12.5)], {"deergrass": .6, "purple-needlegrass": .4}, "Threshold planting")
    # destinations
    g.destination("D-POOL", "Hexagonal still pool", (0, 11.3), "water-conservation", "observe", "A shallow sealed pool loses little water; shade and a screen of rushes cut evaporation further.")
    g.destination("D-WEDGE", "Wedge beds, inner ring", (6.9 * S, 3.9), "native-ecology", "observe", "Six beds flower in turn from spring to autumn so pollinators always find food.")
    g.destination("D-RING", "Outer walking ring", (-9.45, 5.45), "permaculture", "follow", "Walk the ring clockwise: each side is 12.6 m, a full circuit about 76 m.")
    g.destination("D-PADW", "West hexagon pad", (-25.5, 0), "community-stewardship", "gather", "A small shared pad for two or three people, with seats facing in.")
    g.destination("D-PADE", "East hexagon pad", (25.5, 0), "sustainable-construction", "observe", "A hexagon tiles without gaps, so paving it needs few cut stones.")
    g.review += ["Pool: water depth 0.3 m; make-up water from rain storage to be sized at placement."]
    return g, (1, 0.0)
