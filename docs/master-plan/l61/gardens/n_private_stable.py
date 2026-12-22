"""Private stable: forecourt, wash bay, turnout paddocks with gated fences, manure compost, hay barn and shade trees."""
import landscape_l61 as L
from landscape_l61 import rect, disc

AUTH = "independently authorised concept in concept-register-l58; unplaced"


def garden():
    bs = L.package("n-private-stable")
    g = L.Garden("bm-l61/landscape/n-private-stable", "Private stable: yards, paddocks and hay barn", bs, (-46, -20, 48, 34), (0, -18),
                 "A working private stable: a paved forecourt and wash bay on the north, a gated turnout lane to three paddocks on the south and west, a manure compost yard and the hay barn kept apart on the east, and a visitor walk that looks over the paddock fence but never enters it.", AUTH)
    PV, DG = "permeable-paver", "stabilised-dg"
    g.meadow("M-EDGE", rect(-46, -20, 48, 34), "native-meadow", "Native meadow margin")
    # yards and tractor routes (at least 3.6 m); 12 m turning circles in each yard
    g.paving("Y-N", rect(-16, -20, 24, -7.2), PV, "Stable forecourt")
    g.paving("Y-S", rect(-14, 7.2, 12, 19), PV, "Turnout yard")
    g.paving("R-E", rect(18, -16, 22, 19), PV, "East service lane 4.0 m", width_m=4.0)
    g.paving("Y-HAY", rect(24, -14, 39, -5), PV, "Hay barn apron")
    g.paving("Y-COMP", rect(22, 6.5, 46, 18.5), PV, "Manure compost yard")
    g.paving("R-LANE", rect(-2, 18.5, 2, 33), DG, "Turnout lane 4.0 m", width_m=4.0)
    g.inlay("I-TURN", [((0, -13.6), 6.0), ((0, 13), 6.0), ((34, 12.5), 6.0)], "bronze joint 10 mm", "12 m turning circles in the three yards")
    # wash bay: steel-frame canopy over a sloped concrete pad draining to a rain garden
    g.paving("W-PAD", rect(12.4, -3.5, 17.6, 3.5), "concrete-broom", "Wash bay pad, falls to the rain garden")
    g.pergola("W-CANOPY", 12.4, -3.5, 17.6, 3.5, 3.2, 3.0, "steel-frame", False, "Wash bay canopy")
    g.bed("B-WASH", rect(13.2, 4.8, 17.4, 9.6), {"juncus": .4, "yerba-mansa": .3, "deergrass": .3}, "Wash-water rain garden")
    g.path("P-SIDE", [(11.4, -9), (11.4, 12)], 1.8, DG, "East side walk (visitors and handlers)")
    # paddocks: fences are solid, gates are 3.6 m gaps
    F = "timber-rail"
    g.fence("F-S1", [(-9, 19.5), (-30, 19.5), (-30, 33.5), (-3, 33.5), (-3, 27.6)], 1.35, F, "Paddock S1 fence")
    g.fence("F-S1b", [(-3, 24), (-3, 19.5), (-5.4, 19.5)], 1.35, F, "Paddock S1 fence")
    g.fence("F-S2", [(9, 19.5), (28, 19.5), (28, 33.5), (3, 33.5), (3, 27.6)], 1.35, F, "Paddock S2 fence")
    g.fence("F-S2b", [(3, 24), (3, 19.5), (5.4, 19.5)], 1.35, F, "Paddock S2 fence")
    g.fence("F-W1", [(-14, 12.6), (-14, 17), (-44, 17), (-44, -8), (-14, -8), (-14, 9)], 1.35, F, "Paddock W1 fence")
    g.paving("R-W1", rect(-14.2, 8.4, -11.8, 13.2), PV, "Paddock W1 gate link")
    g.fence("F-LANE", [(-2.1, 33.5), (2.1, 33.5)], 1.35, F, "Lane end rail")
    g.trough("TR-1", rect(-8, 31.6, -5, 32.6), 0.6, "Water trough S1"); g.trough("TR-2", rect(5, 31.6, 8, 32.6), 0.6, "Water trough S2"); g.trough("TR-3", rect(-30, 15.4, -27, 16.4), 0.6, "Water trough W1")
    g.tree("T-W1-1", (-38, 8), "coast-live-oak"); g.tree("T-W1-2", (-21, 1), "coast-live-oak"); g.tree("T-S1", (-17, 26), "coast-live-oak"); g.tree("T-S2", (16, 26), "coast-live-oak")
    # manure compost (bays kept 12 m from the hay barn)
    for i in range(3): g.compost(f"K-{i + 1}", rect(31.6 + i * 4.2, 18.5, 35.2 + i * 4.2, 22.3), 1.4, "Manure compost bay")
    g.bed("B-COMP", rect(24, 24, 46, 26), {"cleveland-sage": .5, "buckwheat": .5}, "Screen planting")
    # visitor walk over the W1 fence, then to the hay barn apron
    g.path("P-VIS", [(-16, -10), (-43, -10)], 1.8, DG, "Visitor walk beside paddock W1")
    g.seat("S-VIEW", rect(-30.5, -11.9, -26.5, -11.4), "oak-seat", 0.45, "Paddock viewing bench")
    g.hedge("H-VIS", [(-43, -13.5), (-17, -13.5)], "coffeeberry", .9, 1.5, "Hedge behind the viewing walk")
    g.geo("Working grid", "all", "plain 0.6 m module working grid, not a sacred-geometry plan: paddocks 27 x 14 m, lanes 4.0 m, gates 3.6 m (6 modules), yards 12 m deep for 12 m turning circles")
    d = g.destination
    d("D-FORE", "Stable forecourt", (6, -14), "regenerative-farming", "observe", "Horses are groomed and tacked on a hard, well-drained forecourt so paddock soil is spared.")
    d("D-WASH", "Wash bay and rain garden", (15, 1), "water-conservation", "observe", "Wash water drains to a planted basin and soaks in on site instead of running off.")
    d("D-VIEW", "Paddock viewing bench", (-28.5, -10), "native-ecology", "observe", "Paddock trees give shade and habitat; rotating paddocks lets grass recover.")
    d("D-YS", "Turnout yard", (0, 13), "community-stewardship", "gather", "Riders and handlers meet at the gated lane before turn-out.")
    d("D-HAY", "Hay barn", (31.5, -9), "sustainable-construction", "observe", "Hay is kept dry in a separate building, away from stalls, to reduce fire risk.")
    d("D-COMP", "Manure compost", (34, 14), "regenerative-farming", "tend", "Turned manure and bedding become compost to return to fields and gardens.")
    return g, (1, 0.0)
