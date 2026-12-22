"""J partner: a squared-circle shared court before the hall and a Fibonacci-grid teaching garden behind it."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, arc_pts, ngon
from _kit import curve, pol, arc_seat, dd


def garden():
    b = L.package("j-partner")
    g = L.Garden("bm-l61/landscape/j-partner", "J partner hall court and teaching garden", b, (-41, -25.6, 41, 28.5), (-6.0, -24.4),
                 "In front of the hall, one court squares the circle: a 12.6 m square holds a 12.6 m circle, a 6.0 m ring and a 4.0 m square turned 45 degrees. Behind it a teaching garden of sixteen 4.8 x 1.8 m raised beds on a 1.8 m aisle grid serves classes and partners.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-41, -25.6, 41, 28.5), "native-meadow", "Native meadow")
    # ---- shared court
    C = (-6.0, -15.8)
    g.path("P-IN", [(-6.0, -25.3), (-6.0, -22.0)], 2.4, "limestone-paving", "Arrival walk")
    g.paving("P-SQ", rect(C[0] - 6.3, C[1] - 6.3, C[0] + 6.3, C[1] + 6.3), "limestone-paving", "Shared court (12.6 m square)")
    g.paving("P-CIR", disc(C, 6.0, 48), "stone-setts", "Court circle"); g.paving("P-CEN", ngon(C, 2.8, 4, 45), "limestone-paving", "Centre square")
    g.inlay("I-SQ", [(C, 6.3), (C, 3.9), (C, 2.0)], name="Court setting-out circles")
    g.geo("Squared circle", "P-SQ, P-CIR, P-CEN, I-SQ", "square of side 12.6 m with a circle of diameter 12.6 m inscribed; inside it a 4.0 m square turned 45 degrees (diagonal 5.6 m) and rings of 2.0 and 3.9 m (Fibonacci / golden)")
    for k, (a0, a1) in enumerate(((130, 164), (196, 228), (236, 256), (284, 304), (316, 344), (16, 44))): arc_seat(g, f"S-SQ-{k + 1}", C, 5.2, a0, a1, .55, "Court seat")
    for k, p in enumerate(((-19.5, -20.5), (7.5, -20.5))): g.tree(f"T-SQ-{k + 1}", p, "coast-live-oak", crown=4.0)
    g.tree("T-SQ-3", (-24.0, -5.0), "olive");
    # ---- east lawn court
    E = (15.0, -17.0)
    g.path("P-EW", curve([(0.3, -15.8), (4.0, -16.5), (10.5, -17.0)]), 2.4, "stabilised-dg", "Court to lawn walk")
    g.paving("P-ELAWN", disc(E, 6.2, 36), "stabilised-dg", "Lawn ring"); g.meadow("M-ELAWN", disc(E, 3.6, 28), "carex-lawn", "Sedge lawn")
    for k, (a0, a1) in enumerate(((20, 80), (100, 150), (210, 260), (290, 340))): arc_seat(g, f"S-EL-{k + 1}", E, 4.7, a0, a1, .5, "Lawn seat")
    g.tree("T-E1", (27.0, -10.0), "toyon"); g.tree("T-E2", (28.0, -21.5), "western-redbud"); g.tree("T-E3", (27.0, 8.0), "coast-live-oak", crown=4.0)
    # ---- west orchard strip
    g.path("P-WO", curve([(-10.0, -15.8), (-13.0, -15.8), (-20.0, -17.0), (-27.0, -16.0)]), 1.8, "stabilised-dg", "West orchard walk")
    g.orchard("O-W", rect(-40.0, -25.0, -23.0, -6.0), ["apple", "stone-fruit", "fig"], 4.8, skip=[(x, -16.5, 2.4) for x in range(-30, -22, 2)] + [(-32.5, -16.5, 4.2)])
    g.paving("P-WP", disc((-32.5, -16.5), 2.3, 24), "stabilised-dg", "Orchard pause"); g.path("P-WO2", [(-27.0, -16.2), (-31.0, -16.5)], 1.8, "stabilised-dg", "Orchard walk end")
    # ---- teaching garden, behind the hall
    g.paving("P-TG", rect(-25.1, 10.6, 3.1, 26.8), "stabilised-dg", "Teaching garden court")
    g.path("P-D03", [(-11.0, 8.2), (-11.0, 10.8)], 1.8, "limestone-paving", "North door walk")
    cols = [(-23.3, -18.5), (-16.7, -11.9), (-10.1, -5.3), (-3.5, 1.3)]; rows = [(12.4, 14.2), (16.0, 17.8), (19.6, 21.4), (23.2, 25.0)]
    crops = ["annual-vegetables", "culinary-herbs", "calming-herbs", "cover-crop"]
    for i, (a, c) in enumerate(cols):
        for j, (d, e) in enumerate(rows):
            g.raised(f"R-T{i + 1}{j + 1}", rect(a, d, c, e), {crops[(i + j) % 4]: 1.0}, .6, "corten", "Teaching bed", access="0.6 m high; 1.8 wide at 1.8 m aisles, reached from either side; 4.8 m long")
    g.geo("Fibonacci module", "R-T11..R-T44, P-TG", "beds 4.8 x 1.8 m on 1.8 m aisles: module 0.6 m x 3 and x 8; grid pitch 6.6 m x 3.6 m")
    g.compost("K-1", rect(5.8, 22.8, 8.2, 25.2), name="Compost bay"); g.compost("K-2", rect(8.8, 22.8, 11.2, 25.2), name="Compost bay"); g.paving("P-COMP", rect(2.6, 21.8, 12.0, 26.2), "stabilised-dg", "Compost apron")
    g.trough("TR-1", rect(-24.6, 11.2, -22.4, 11.9), name="Wash trough")
    g.path("P-CLS", [(3.0, 14.0), (7.5, 14.0)], 1.8, "stabilised-dg", "Classroom walk"); g.paving("P-CLSF", rect(6.6, 12.0, 15.6, 18.0), "stabilised-dg", "Outdoor classroom floor")
    g.pergola("PG-CLS", 6.6, 12.0, 15.6, 18.0, 2.7, 3.0, vine=True, name="Outdoor classroom arbor")
    for k, x in enumerate((8.0, 11.2, 14.0)): g.seat(f"S-CLS-{k + 1}", rect(x - .7, 15.2, x + .7, 15.75), name="Class bench")
    g.path("P-PL", [(-25.1, 18.0), (-28.5, 18.0)], 1.8, "stabilised-dg", "Pollinator hedge path")
    g.hedge("H-1", [(-30.5, 12.5), (-30.5, 26.0)], "coffeeberry", 1.2, 1.4, "Pollinator and bird hedge")
    g.tree("T-TG3", (22.0, 22.0), "coast-live-oak", crown=4.0); g.tree("T-TG4", (-34.0, 6.0), "toyon")
    # ---- destinations
    g.destination("D-SQ", "Squared-circle court", C, "sustainable-construction", "observe", "A square, a circle and a turned square set out from one centre with a cord and a peg: no instruments needed.")
    g.destination("D-LAWN", "Lawn ring", (E[0], E[1] - 4.6), "community-stewardship", "gather", "A small lawn ring for partners to meet outside a formal meeting.")
    g.destination("D-ORCH", "Orchard pause", (-32.5, -16.5), "regenerative-farming", "observe", "Apple, stone fruit and fig on a staggered grid fruit across the whole summer.")
    g.destination("D-BEDS", "Teaching beds", (-11.0, 15.1), "regenerative-farming", "tend", "Raised beds at 0.6 m and 1.8 m wide let a class of ten work one bed together, standing or seated.")
    g.destination("D-SOIL", "Compost bays", (4.4, 24.0), "regenerative-farming", "tend", "Garden waste and kitchen scraps turn into compost over a season; two bays, one filling, one resting.")
    g.destination("D-CLASS", "Outdoor classroom", (11.2, 13.2), "community-stewardship", "gather", "A vine arbor gives summer shade and winter light for open-air teaching.")
    g.destination("D-WATER", "Wash trough", (-23.5, 13.0), "water-conservation", "observe", "Water for washing hands and tools runs on to the beds rather than to waste.")
    g.destination("D-POLL", "Pollinator hedge", (-28.5, 18.0), "native-ecology", "observe", "A coffeeberry hedge flowers early and feeds insects and birds before the beds do.")
    return g, (1, 0.0)
