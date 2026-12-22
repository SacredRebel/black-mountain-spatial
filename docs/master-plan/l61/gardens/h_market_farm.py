"""Market farm: crop blocks in rotation, pollinator hedgerows, wash/pack yard, compost yard, orchard and a learning loop."""
import landscape_l61 as L
from landscape_l61 import rect, disc

AUTH = "independently authorised concept in concept-register-l58; unplaced"


def garden():
    bs = L.package("h-market-farm")
    g = L.Garden("bm-l61/landscape/h-market-farm", "Market farm: barn, packing shed and greenhouses", bs, (-42, -29, 92, 67), (6, -22),
                 "A working market farm: a paved wash and pack yard north of the barn, crop blocks of 12.6 x 20.4 m in a four-block rotation, pollinator hedgerows, a compost yard, a cover-crop block, an orchard and a 1.8 m visitor loop that never shares the tractor lanes.", AUTH)
    PV, DG = "permeable-paver", "stabilised-dg"
    g.meadow("M-EDGE", rect(-42, -29, 92, 67), "native-meadow", "Native meadow margin")
    # --- yards (tractor routes at least 3.6 m, turning circles of 12 m)
    g.paving("Y-PACK", rect(-17, -26, 19, -9), PV, "Wash and pack yard (north)")
    g.paving("Y-SOUTH", rect(-18, 9, 17.5, 22), PV, "Loading yard (south)")
    g.paving("Y-CORR", rect(14.7, -9, 28.3, 8.2), PV, "Barn to shed corridor")
    g.paving("Y-SHED", rect(17, -16.5, 52, -6), PV, "Packing shed forecourt")
    g.paving("R-LANE-E", rect(16.5, -9, 20.5, 66), PV, "East service lane 4.0 m", width_m=4.0)
    g.paving("R-CONN", rect(20.4, 8, 42, 11.6), DG, "Field connector 3.6 m")
    g.paving("R-LANE-C", rect(38.4, 8, 42, 66), DG, "Central field lane 3.6 m")
    g.paving("R-HEAD-1", rect(20.4, 33, 92, 36.6), DG, "Mid headland 3.6 m")
    g.paving("R-HEAD-2", rect(20.4, 57, 56.8, 60.6), DG, "South headland 3.6 m")
    g.inlay("I-TURN", [((1, -17.5), 6.0), ((0, 15.5), 6.0)], "bronze joint 10 mm", "12 m turning circles, north and south yards")
    g.paving("Y-WASH", rect(-16, -21.5, -7, -13.5), "concrete-broom", "Wash pad, falls to rain garden")
    g.bed("B-RAIN", rect(-16, -27.5, -6, -23), {"juncus": .4, "yerba-mansa": .3, "deergrass": .3}, "Wash-water rain garden")
    # --- compost yard, north west
    g.paving("Y-COMP", rect(-37, -26, -19, -10), PV, "Compost yard")
    g.paving("R-COMP", rect(-20, -20, -16, -14), PV, "Compost yard lane")
    for i in range(4): g.compost(f"K-{i + 1}", rect(-35 + i * 4.2, -26, -31.4 + i * 4.2, -22.2), name="Compost bay")
    g.crop("C-COVER", rect(-36.6, 12, -24, 60), "cover-crop", .75, 90, "Cover-crop block (winter rain-fed)")
    # --- visitor loop, 1.8 m
    g.path("P-X", [(6, -22), (-18.5, -22), (-18.5, -10)], 1.8, "limestone-paving", "Visitor crossing of the yard")
    g.path("P-W", [(-18.5, -10), (-18.5, 65)], 1.8, DG, "West visitor walk")
    g.path("P-S", [(-18.5, 65), (43.1, 65)], 1.8, DG, "South visitor walk")
    g.path("P-E", [(43.1, 65), (43.1, 8)], 1.8, DG, "Block-side visitor walk")
    g.path("P-OR", [(43.1, 34.8), (70, 34.8)], 1.8, DG, "Orchard walk")
    g.path("P-COV", [(-18.5, 40), (-35, 40)], 1.8, DG, "Cover-crop walk")
    g.path("P-N", [(43.1, 9.8), (24, 9.8), (24, -9)], 1.8, "limestone-paving", "Walk to the shed")
    # --- crop blocks: 12.6 x 20.4 m (21 x 34 modules of 0.6 m, ratio 1.619)
    for k, (x0, y0, cr) in enumerate(((25.8, 12.6, "annual-vegetables"), (25.8, 36.6, "cover-crop"), (44.2, 12.6, "annual-vegetables"), (44.2, 36.6, "annual-vegetables"))):
        g.crop(f"C-{'ABCD'[k]}", rect(x0, y0, x0 + 12.6, y0 + 20.4), cr, .75, 0, f"Rotation block {'ABCD'[k]}", rotation="four-block, one block in cover crop each year")
    g.bed("B-GATE", rect(21.2, 12.6, 22.4, 33), {"yarrow": .4, "california-fuchsia": .3, "buckwheat": .3}, "Pollinator strip")
    # --- hedgerows with gaps at the headlands and crossing path
    g.hedge("H-1", [(23.5, 12.6), (23.5, 32.4)], "coffeeberry", .9, 1.8, "Pollinator hedgerow")
    g.hedge("H-2", [(23.5, 37.2), (23.5, 60)], "coffeeberry", .9, 1.8, "Pollinator hedgerow")
    g.hedge("H-3", [(-22, 12), (-22, 38.3)], "toyon", .9, 1.8, "Cover-crop hedgerow")
    g.hedge("H-4", [(-22, 41.7), (-22, 62)], "toyon", .9, 1.8, "Cover-crop hedgerow")
    g.hedge("H-5", [(58.5, 12.6), (58.5, 32)], "cleveland-sage", .9, 1.2, "Orchard-edge hedge")
    g.hedge("H-6", [(58.5, 37.5), (58.5, 57)], "cleveland-sage", .9, 1.2, "Orchard-edge hedge")
    g.bed("B-SOUTH", rect(-14, 23.5, 14, 26.8), {"buckwheat": .3, "yarrow": .3, "cleveland-sage": .4}, "Pollinator bed")
    # --- orchard (quincunx 4.8 m), shade trees
    g.orchard("O-N", rect(61, 12, 90, 32.4), ["apple", "stone-fruit", "pomegranate"], 4.8)
    g.orchard("O-S", rect(61, 37.2, 90, 58), ["citrus", "fig", "stone-fruit"], 4.8)
    g.tree("T-OAK-1", (-27, 0), "coast-live-oak"); g.tree("T-OAK-2", (61, 1), "coast-live-oak")
    g.seat("S-ORCH", rect(72, 32.8, 75, 33.3), name="Orchard bench"); g.seat("S-LOOP", rect(-20.8, 28, -20.3, 31), name="Loop bench")
    g.geo("Fibonacci module", "C-A..C-D, R-LANE-C, R-HEAD-1", "crop blocks 12.6 x 20.4 m = 21 x 34 modules of 0.6 m (ratio 1.619); lanes 3.6 m = 6 modules; yards on a plain working grid")
    d = g.destination
    d("D-PACK", "Wash and pack yard", (9, -17), "regenerative-farming", "observe", "Harvested crops are washed and cooled on a hard yard so soil stays on the field.")
    d("D-WASH", "Wash-water rain garden", (-11, -19), "water-conservation", "observe", "Wash water runs to a planted basin where soil and plants filter it before it soaks in.")
    d("D-COMP", "Compost yard", (-27, -18), "regenerative-farming", "tend", "Crop residues and manure are layered into bays and turned until crumbly.")
    d("D-HEDGE", "Pollinator hedgerow", (-18.5, 22), "native-ecology", "observe", "Native flowering shrubs give bees and other insects food and shelter beside the fields.")
    d("D-GH", "Greenhouse court", (-18.5, 46), "permaculture", "observe", "Greenhouses extend the growing season for seedlings and early crops.")
    d("D-COVER", "Cover-crop block", (-34, 40), "regenerative-farming", "observe", "A winter cover crop protects bare soil and returns organic matter.")
    d("D-ROT", "Rotation blocks", (43.1, 28), "regenerative-farming", "follow", "Moving crop families around four blocks breaks pest cycles and spreads nutrient demand.")
    d("D-ORCH", "Orchard", (73.5, 34.8), "permaculture", "gather", "Mixed fruit trees at 4.8 m spacing with a meadow floor between rows.")
    d("D-SHED", "Packing shed", (24, -5), "community-stewardship", "gather", "Growers and neighbours meet here to pack boxes for local markets.")
    return g, (1, 0.0)
