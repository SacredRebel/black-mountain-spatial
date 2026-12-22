"""B pods: a small home garden set out on one vesica, with a raised-bed kitchen court by the west door."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, arc_pts, vesica_pts
from _kit import curve, pol, arc_seat, dd


def garden():
    b = L.package("b-pods")
    g = L.Garden("bm-l61/landscape/b-pods", "B pods earth pod home garden", b, (-28, -22, 28, 15), (-2.0, -20.6),
                 "A vesica of 7.8 m radius makes the front terrace: a lens of paving round a lens of herbs, with the two front doors at its upper edge; a raised-bed kitchen court opens from the west door and a small pad looks east.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-28, -22, 28, 15), "native-meadow", "Native meadow")
    V = (-2.0, -15.0)
    g.path("P-IN", [(-2.0, -21.8), (-2.0, -18.0)], 1.8, "limestone-paving", "Arrival walk")
    g.paving("P-VES", vesica_pts(V, 7.8, 0), "limestone-paving", "Vesica terrace")
    g.bed("B-VES", vesica_pts(V, 4.4, 0), {"culinary-herbs": .5, "lavender": .3, "calming-herbs": .2}, "Vesica herb bed")
    g.path("P-D09", [(-4.5, -13.2), (-4.5, -9.0)], 1.8, "limestone-paving", "Front door walk"); g.path("P-D01", [(0.5, -13.2), (0.5, -9.0)], 1.8, "limestone-paving", "Front door walk")
    g.geo("Vesica piscis", "P-VES, B-VES", "two circles of radius 7.8 m with centres 7.8 m apart: lens 13.5 m long and 7.8 m wide; inner herb lens r 4.4 m (7.6 x 4.4 m) leaves a 1.7 m walk all round")
    g.tree("T-FRONT", (-12.0, -18.0), "toyon"); g.tree("T-SUN", (20.0, -4.0), "coast-live-oak", crown=4.0)
    # ---- east pad
    g.path("P-EAST", curve([(4.0, -15.0), (9.0, -15.2), (14.5, -14.0)]), 1.8, "stabilised-dg", "East walk")
    g.paving("P-PAD", disc((15.5, -13.5), 2.6, 24), "stabilised-dg", "Sun pad"); arc_seat(g, "S-PAD", (15.5, -13.5), 2.2, -50, 70, .5, "Pad bench")
    g.tree("T-FIG", (13.5, 3.0), "fig", crown=1.8); g.tree("T-CIT", (21.5, -14.0), "citrus")
    # ---- west door kitchen court
    g.path("P-D10", [(-8.8, 6.0), (-11.8, 6.0)], 1.8, "stabilised-dg", "West door walk")
    g.paving("P-KIT", rect(-20.4, 0.6, -11.4, 11.4), "stabilised-dg", "Kitchen court")
    cols = [(-19.2, -18.0), (-16.5, -15.3), (-13.8, -12.6)]; rows = [(1.8, 4.2), (7.8, 10.2)]; cr = ["annual-vegetables", "culinary-herbs", "annual-vegetables"]
    for i, (a, c) in enumerate(cols):
        for j, (d, e) in enumerate(rows): g.raised(f"R-K{i + 1}{j + 1}", rect(a, d, c, e), {cr[(i + j) % 3]: 1.0}, .6, "corten", "Kitchen raised bed", access="0.6 m high, 1.2 m wide: reached from either side; 1.5 m aisles")
    g.compost("K-1", rect(-23.4, 4.8, -21.0, 7.2), name="Compost bay"); g.paving("P-COMP", rect(-21.2, 4.8, -20.2, 7.2), "stabilised-dg", "Compost gate")
    g.trough("TR-1", rect(-20.0, 11.6 - .2, -17.6, 12.3), name="Rain trough")
    g.geo("Fibonacci module", "R-K11..R-K32", "beds 1.2 x 2.4 m, aisles 1.5 m (1.2 + 0.3), court 9.0 x 10.8 m")
    # ---- back planting and trees
    g.bed("B-BACK", band(curve([(-14.0, 12.8), (-6.0, 13.8), (2.0, 12.8), (10.0, 13.6), (17.0, 12.8)]), 2.2), {"purple-needlegrass": .3, "yarrow": .2, "cleveland-sage": .3, "buckwheat": .2}, "Back meadow bed")
    g.tree("T-B1", (-24.0, -8.0), "western-redbud"); g.tree("T-B2", (22.0, 8.0), "toyon")
    # ---- destinations
    g.destination("D-VES", "Vesica terrace", (-2.0, -18.4), "sustainable-construction", "observe", "Two overlapping circles of the same size make the lens: the terrace is set out with one cord and two pegs.")
    g.destination("D-HERB", "Vesica herb bed", (-7.2, -15.0), "permaculture", "tend", "Herbs a step from the kitchen door are picked daily and kept low and tight.")
    g.destination("D-KIT", "Kitchen court", (-16.5, 6.0), "regenerative-farming", "tend", "Raised beds at 0.6 m are worked standing or seated; scraps go to the compost bay at the gate.")
    g.destination("D-WATER", "Rain trough", (-18.8, 10.5), "water-conservation", "observe", "Roof water fills the trough; beds are hand-watered from it in the dry season.")
    g.destination("D-PAD", "Sun pad", (15.5, -13.5), "native-ecology", "observe", "A quiet seat facing the meadow, where grasses seed in June and gold by July.")
    g.review += ["Earth pod: any cob, earth or turf-roof wall detailing outside is by the building design; garden edges stay 1.5 m clear of the pod wall."]
    return g, (1, 0.0)
