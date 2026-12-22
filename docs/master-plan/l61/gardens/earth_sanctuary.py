"""Earth Sanctuary: nested vesica piscis gardens (radii 12.6 / 20.4 / 33.0 m) in the open mouth of the crescent; rammed-earth arrival ramp from uphill."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, vesica_pts, arc_pts, band
from _common import AUTH, line_trees, arc_bench, offset, chain


def lens_arcs(c, r, a_up=(30, 150), n=24):
    h = r / 2
    return arc_pts((c[0], c[1] - h), r, a_up[0], a_up[1], n), arc_pts((c[0], c[1] + h), r, 210, 330, n)


def garden():
    b = L.estate("earth-sanctuary")
    ys = [35.4 - k * 0.6 for k in range(0, 41)]
    A = [(7.0 * math.sin(2 * math.pi * (35.0 - y) / 22.0) * min(1.0, (y - 10.5) / 22.0), y) for y in ys if y >= 12.4]
    A.append((0.0, 11.0))
    g = L.Garden("bm-l61/landscape/earth-sanctuary", "Earth Sanctuary gardens", [b], (-62, -50, 62, 38), (A[3][0], A[3][1]),
                 "The crescent opens on three nested vesica piscis gardens: a swept-grass berm lens (r 33 m), a swale-planted lens (r 20.4 m) and a paved sunken-garden lens (r 12.6 m) around a fire circle. "
                 "Visitors arrive from uphill along a curved rammed-earth ramp; food comes from a terraced kitchen garden and a west orchard. Swales only, no open water. Concept study; slope and levels are set at siting.", AUTH)
    g.meadow("M1", rect(-62, -50, 62, 38), "native-meadow", "Native meadow")
    CL = (0.0, -25.5)
    # ---- nested vesicas
    g.bed("B-BERM", vesica_pts(CL, 33.0, 0, 28), {"deergrass": .35, "purple-needlegrass": .3, "buckwheat": .2, "ceanothus": .15}, "Berm lens (bunchgrass)")
    g.bed("B-SWALE", vesica_pts(CL, 20.4, 0, 28), {"juncus": .3, "carex-lawn": .3, "deergrass": .2, "yerba-mansa": .2}, "Swale lens")
    g.paving("P-SUNK", vesica_pts(CL, 12.6, 0, 28), "stabilised-dg", "Sunken-garden floor")
    g.geo("Vesica piscis", "B-BERM, B-SWALE, P-SUNK", "three nested lenses of generating radius 33.0 / 20.4 / 12.6 m; each length = sqrt(3) x width; centres 0.5 r apart")
    for rr in (20.4, 33.0):
        u2, l2 = lens_arcs(CL, rr, n=30)
        g.path(f"P-EDGE-{rr}U", u2, 0.4, "limestone-paving", f"Lens edge r {rr}"); g.path(f"P-EDGE-{rr}L", l2, 0.4, "limestone-paving", f"Lens edge r {rr}")
    up, lo = lens_arcs(CL, 12.6)
    up_l = [p for p in up if p[0] < -2.4 and abs(p[0]) < 10.8]; up_r = [p for p in up if p[0] > 2.4 and abs(p[0]) < 10.8]
    g.wall("W-SUNK-UL", up_l, 0.45, 0.5, "rammed-earth", "Sunken-garden wall"); g.wall("W-SUNK-UR", up_r, 0.45, 0.5, "rammed-earth", "Sunken-garden wall")
    lo = [p for p in lo if abs(p[0]) < 10.9]
    g.wall("W-SUNK-L", lo, 0.45, 0.5, "rammed-earth", "Sunken-garden wall")
    g.fire("F-1", CL, 0.9, 0.45, "Sunken fire circle")
    arc_bench(g, "S-FIRE-1", CL, 3.0, 112, 248, 0.55, "Fire-circle bench"); arc_bench(g, "S-FIRE-2", CL, 3.0, 292, 428, 0.55, "Fire-circle bench")
    for sx in (-1, 1): g.bed(f"B-TIP-{'W' if sx < 0 else 'E'}", vesica_pts((sx * 6.4, CL[1]), 2.4, 90, 16), {"cleveland-sage": .4, "yarrow": .3, "california-fuchsia": .3}, "Tip bed")
    # ---- crescent terrace in front of the south face
    T = [(-23, -9.6), (-19, -12.2), (-15, -9.5), (-11, -7.8), (-7, -6.8), (-3, -5.8), (1, -5.5), (5, -6.0), (9, -6.8), (13, -8.5), (17, -10.9), (21, -11.7), (25, -8.6)]
    g.path("P-TER", T, 3.8, "limestone-paving", "Crescent terrace")
    g.path("P-S", [(0, -6.0), (0, -19.4)], 2.4, "stabilised-dg", "Walk to the sunken garden")
    g.seat("S-TER-1", rect(-12.8, -10.9, -9.0, -10.4), name="Terrace bench"); g.seat("S-TER-2", rect(4.6, -9.3, 8.4, -8.8), name="Terrace bench")
    # ---- arrival ramp from uphill: sinuous walk with rammed-earth cheek walls
    g.path("P-ARR", A, 2.4, "stabilised-dg", "Arrival ramp")
    for sgn, nm in ((1, "L"), (-1, "R")):
        pts = [p for p in offset(A, sgn * 1.75) if p[1] > 13.0 and p[1] < 33.5]
        g.wall(f"W-RAMP-{nm}", pts, 0.8, 0.45, "rammed-earth", "Rammed-earth ramp cheek wall")
    g.paving("P-ENT", rect(-4.0, 11.4, 4.0, 14.6), "limestone-paving", "Entry court")
    
    # ---- compost near the arrival
    g.path("P-COM", [(-3.5, 13.0), (-16.0, 13.0), (-16.0, 17.0)], 1.8, "stabilised-dg", "Service walk")
    g.compost("K-1", rect(-19.6, 18.0, -16.2, 19.4)); g.compost("K-2", rect(-15.8, 18.0, -12.4, 19.4)); g.paving("P-COMP", rect(-19.6, 16.3, -12.4, 18.0), "stabilised-dg", "Compost apron")
    # ---- kitchen terrace (east) and west orchard
    g.paving("P-KT", rect(28.0, -27.5, 46.0, -13.5), "stabilised-dg", "Kitchen terrace")
    for i in range(3):
        for j in range(4):
            g.raised(f"R-KT-{i + 1}{j + 1}", rect(30.0 + i * 4.8, -25.8 + j * 3.0, 33.0 + i * 4.8, -24.6 + j * 3.0), {("annual-vegetables", "culinary-herbs", "annual-vegetables")[(i + j) % 3]: 1.0}, 0.6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisle")
    g.path("P-KL", [(25.0, -8.6), (36.0, -9.0), (37.0, -13.5)], 1.8, "stabilised-dg", "Kitchen-terrace walk")
    g.pergola("PG-KT", 42.5, -20.0, 46.0, -16.0, 2.7, 3.0, "steel-frame", True, "Harvest pergola")
    g.path("P-WO", [(-23.0, -9.6), (-41.0, -9.6), (-41.0, -38.0)], 1.8, "stabilised-dg", "Orchard walk")
    g.orchard("O-W1", rect(-54.0, -38.0, -42.6, -12.5), ["fig", "pomegranate", "citrus", "apple"], 4.8)
    g.orchard("O-W2", rect(-39.4, -38.0, -29.0, -14.0), ["olive", "stone-fruit", "fig"], 4.8)
    line_trees(g, "T-OAK", [(-40, 25), (-26, 28), (26, 28), (42, 25), (-54, 8), (54, 8)], "coast-live-oak")
    line_trees(g, "T-TOY", [(30, -38), (44, -40), (52, -26)], "toyon")
    # ---- destinations
    g.destination("D-ARR", "Rammed-earth arrival ramp", A[9], "sustainable-construction", "follow", "Rammed earth is local soil compacted in layers; thick walls store heat and release it slowly.")
    g.destination("D-TER", "Crescent terrace", (0.0, -5.5), "passive-design", "gather", "Earth cover on the north and glass on the south keep indoor temperatures steadier through the year.")
    g.destination("D-FIRE", "Sunken fire circle", (2.2, CL[1]), "fire-safety", "gather", "A non-combustible floor, a clear zone and a closed season for fires keep gatherings safe in dry weather.")
    g.destination("D-LENS", "Sunken garden floor", (-8.0, CL[1]), "native-ecology", "observe", "The three lenses step from bunchgrass berm to damp swale to a dry floor, each with plants suited to it.")
    g.destination("D-KIT", "Kitchen terrace", (37.5, -13.5), "regenerative-farming", "tend", "Raised beds at 0.6 m can be worked from a chair or standing.")
    g.destination("D-PER", "Harvest pergola", (40.0, -15.0), "passive-design", "gather", "A vine on a steel frame gives summer shade and leaf-fall sun in winter.")
    g.destination("D-ORCH", "West orchard", (-41.0, -25.0), "permaculture", "observe", "Mixed fruit trees spread the harvest over the year.")
    g.destination("D-COM", "Compost bays", (-16.0, 16.8), "regenerative-farming", "tend", "Kitchen scraps and prunings return to the beds as compost.")
    return g, (1, 0.0)
