"""Forest Sanctuary: a seed-of-life council glade (seven circles of r 4.8 m) in front of the great pavilion, oaks kept, woodland understorey, glade kitchen garden and orchard."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, arc_pts
from _common import AUTH, line_trees, arc_bench, curve, chain, blob


def garden():
    b = L.estate("forest-sanctuary")
    g = L.Garden("bm-l61/landscape/forest-sanctuary", "Forest Sanctuary gardens", [b], (-64, -52, 64, 36), (-46.0, 4.2),
                 "The existing oaks stay and the garden is made in the clearings between them. A seed-of-life council glade (seven circles of radius 4.8 m) opens in front of the great pavilion; "
                 "a woodland walk, a sauna deck, a glade kitchen garden and an orchard sit in other clearings. Understorey of sedge and shade perennials, leaf-litter floors beyond Zone 1, no grading under oak drip lines. Concept study; oak positions are indicative until surveyed.", AUTH)
    g.meadow("M1", rect(-64, -52, 64, 36), "native-meadow", "Native meadow")
    g.meadow("M2", blob((-9.5, -33.0), 16.0, 0.6, 48, 0.15), "carex-lawn", "Glade sedge floor")
    g.meadow("M3", blob((-34.0, 8.0), 9.0, 1.1, 48, 0.2), "carex-lawn", "Forecourt sedge floor")
    # ---- arrival from the west
    g.path("P-ARR", [(-47.0, 4.2), (-19.4, 4.2)], 2.4, "stabilised-dg", "Arrival walk")
    g.paving("P-FORE", rect(-26.0, 1.2, -19.4, 7.2), "limestone-paving", "Forecourt")
    g.seat("S-FORE", rect(-25.0, 7.2, -21.0, 7.7), name="Forecourt bench")
    # ---- seed-of-life council glade
    C = (-9.5, -33.0); r = 4.8
    pet = [(C[0] + r * math.cos(math.radians(a)), C[1] + r * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    for i, a in enumerate((0, 180, 240, 300)):
        p = pet[a // 60]
        g.bed(f"B-PET-{a}", disc(p, r, 40), {("carex-lawn", "white-sage-relative", "yerba-mansa", "white-sage-relative")[i]: .5, "deergrass": .2, "cleveland-sage": .3} if i % 2 == 0 else {"white-sage-relative": .5, "carex-lawn": .3, "california-fuchsia": .2}, "Petal glade (understorey)")
    for a in (60, 120): g.paving(f"P-PET-{a}", disc(pet[a // 60], r, 40), "stabilised-dg", "Petal nook")
    g.paving("P-SEED", disc(C, r, 40), "stone-setts", "Council floor")
    g.inlay("I-SEED", [(C, r)] + [(p, r) for p in pet], name="Seed-of-life setting-out circles")
    g.geo("Seed of life", "P-SEED, P-PET-60, P-PET-120, B-PET-*, I-SEED", "seven circles of radius 4.8 m: one centre and six petals at 60 degrees")
    arc_bench(g, "S-SEED-1", C, 3.0, 20, 70, 0.5, "Council bench"); arc_bench(g, "S-SEED-2", C, 3.0, 110, 160, 0.5, "Council bench"); arc_bench(g, "S-SEED-3", C, 3.0, 200, 340, 0.5, "Council bench")
    g.path("P-G", [(-9.5, -14.9), (-9.5, -26.0)], 2.4, "limestone-paving", "Great-glade walk")
    g.path("P-N", chain(curve((-30.0, 4.2), (-9.5, -17.0), -5.0, 18), [(-9.5, -14.9)]), 1.8, "stabilised-dg", "Woodland walk to the great glade")
    g.path("P-OAKW", [(-4.7, -33.0), (-1.0, -31.2), (1.5, -28.2)], 1.8, "stabilised-dg", "Walk to the oak viewpoint")
    g.bed("B-GN1", rect(-17.4, -11.4, -14.8, -5.0), {"white-sage-relative": .4, "carex-lawn": .3, "coffeeberry": .3}, "Pavilion understorey")
    g.bed("B-GN2", rect(-4.0, -12.0, -1.4, -4.4), {"white-sage-relative": .4, "carex-lawn": .3, "california-fuchsia": .3}, "Pavilion understorey")
    # ---- sauna deck and east door
    g.paving("P-DECK", rect(10.6, -12.5, 19.6, -6.1), "timber-deck", "Sauna deck"); g.seat("S-DECK", rect(11.0, -12.5, 17.0, -12.0), "oak-seat", 0.45, "Deck bench")
    g.path("P-E", chain([(19.4, -1.2)], curve((19.4, -1.2), (30.0, 12.0), -3.0, 12)[1:]), 1.8, "stabilised-dg", "East woodland walk")
    # ---- south glade: kitchen garden, pergola, compost
    g.path("P-S", chain(curve((-30.0, 4.2), (-8.0, 18.7), 4.0, 16)), 1.8, "stabilised-dg", "Walk to the kitchen garden")
    g.paving("P-KG", rect(-12.0, 18.5, 12.0, 28.5), "stabilised-dg", "Glade kitchen garden")
    for i in range(4):
        for j in range(3): g.raised(f"R-KG-{i + 1}{j + 1}", rect(-9.6 + i * 4.8, 20.0 + j * 3.0, -6.6 + i * 4.8, 21.2 + j * 3.0), {("annual-vegetables", "culinary-herbs", "annual-vegetables")[(i + j) % 3]: 1.0}, 0.6, "corten", "Kitchen raised bed", access="0.6 m high; 1.8 m aisle")
    g.paving("P-PER", rect(12.0, 18.5, 18.2, 24.5), "stabilised-dg", "Pergola floor")
    g.pergola("PG-KG", 12.0, 18.5, 18.0, 24.5, 2.7, 3.0, "steel-frame", True, "Harvest pergola"); g.seat("S-KG-1", rect(13.0, 20.5, 17.0, 21.0), name="Table bench"); g.seat("S-KG-2", rect(13.0, 22.2, 17.0, 22.7), name="Table bench")
    g.compost("K-1", rect(-9.0, 29.3, -5.4, 30.7)); g.compost("K-2", rect(-5.0, 29.3, -1.4, 30.7)); g.paving("P-COMP", rect(-9.2, 28.5, -1.2, 29.3), "stabilised-dg", "Compost apron")
    g.path("P-OR", [(30.0, 12.0), (30.0, 31.0)], 1.8, "stabilised-dg", "Orchard walk"); g.path("P-ORL", [(12.0, 26.0), (30.0, 26.0)], 1.8, "stabilised-dg", "Garden to orchard")
    g.orchard("O-A", rect(18.0, 11.5, 28.2, 24.0), ["apple", "stone-fruit", "fig"], 4.8); g.orchard("O-B", rect(31.8, 11.5, 44.0, 33.0), ["citrus", "pomegranate", "stone-fruit", "apple"], 4.8)
    # ---- existing oaks and understorey trees
    line_trees(g, "T-OAK", [(-28, -27), (6, -32), (30, -22), (48, -6), (-42, -12), (-44, 18), (-22, 30), (52, 22)], "coast-live-oak")
    line_trees(g, "T-TOY", [(-36, -2), (-14, -45), (8, -44), (20, -42)], "toyon"); line_trees(g, "T-RED", [(-40, 8), (22, 4), (-38, 28)], "western-redbud")
    # ---- destinations
    g.destination("D-ARR", "Forecourt among the oaks", (-23.0, 4.2), "native-ecology", "observe", "Coast live oaks keep their leaves all year and are best left with unpaved, unwatered roots in summer.")
    g.destination("D-GLADE", "Great glade", (-9.5, -20.0), "passive-design", "observe", "Large glass facing a clearing brings in daylight without direct summer sun from the trees' shade.")
    g.destination("D-SEED", "Seed-of-life council glade", C, "sustainable-construction", "gather", "Seven equal circles set out with one peg and a cord: the same radius repeated around a centre.")
    g.destination("D-PET", "Petal nook", pet[1], "native-ecology", "observe", "Understorey sedges and shade perennials hold soil and moisture under the oaks.")
    g.destination("D-OAK", "Oak viewpoint", (1.5, -28.2), "native-ecology", "observe", "A tree's roots spread at least as wide as its crown; paths stop outside the drip line.")
    g.destination("D-DECK", "Sauna deck", (15.0, -9.5), "fire-safety", "gather", "Ignition-resistant decking and a cleared zone around the building reduce ember risk.")
    g.destination("D-KIT", "Glade kitchen garden", (0.4, 22.1), "regenerative-farming", "tend", "Raised beds at 0.6 m can be worked from a chair or standing.")
    g.destination("D-PER", "Harvest pergola", (15.0, 21.6), "permaculture", "gather", "A vine on a steel frame shades the table in summer.")
    g.destination("D-COM", "Compost bays", (-5.0, 28.9), "regenerative-farming", "tend", "Kitchen scraps and prunings return to the beds as compost.")
    g.destination("D-ORCH", "Orchard", (30.0, 22.0), "permaculture", "observe", "Mixed fruit trees spread the harvest across the seasons.")
    return g, (1, 0.0)
