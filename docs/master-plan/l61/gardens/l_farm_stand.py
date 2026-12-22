"""Farm stand: roadside pull-off, display beds, seating, bicycle parking and a small market garden behind."""
import landscape_l61 as L
from landscape_l61 import rect, disc

AUTH = "independently authorised concept in concept-register-l58; unplaced"


def garden():
    bs = L.package("l-farm-stand")
    g = L.Garden("bm-l61/landscape/l-farm-stand", "Farm stand: roadside market garden", bs, (-36, -21.7, 36, 21.7), (-0.8, -19),
                 "A small roadside market garden: a pull-off on the road edge, a limestone display court with raised display beds, a vine-shaded seating terrace, bicycle parking and eight market beds in golden-ratio blocks behind the stand.", AUTH)
    PV, DG, LS = "permeable-paver", "stabilised-dg", "limestone-paving"
    g.meadow("M-EDGE", rect(-36, -21.7, 36, 21.7), "native-meadow", "Native meadow")
    g.paving("Y-ROAD", rect(-20, -21.7, 22, -16), PV, "Roadside pull-off and parking")
    g.path("P-FRONT", [(-0.8, -16.5), (-0.8, -3)], 2.4, LS, "Front walk")
    g.paving("C-DISPLAY", rect(-10.8, -15.5, 9.2, -3.8), LS, "Display court")
    for side, x0 in (("W", -9.0), ("E", 2.6)):
        for j in range(3): g.raised(f"R-{side}{j + 1}", rect(x0, -13.7 + 3.0 * j, x0 + 4.8, -12.5 + 3.0 * j), {("annual-vegetables", "culinary-herbs", "annual-vegetables")[j]: 1.0}, .6, "corten", "Display bed", access="0.6 m high; 1.8 m aisle; displays the week's harvest")
    g.paving("T-TERR", rect(9.2, -13, 20.2, -4), LS, "Seating terrace")
    g.pergola("PG-SEAT", 10.8, -12, 18.6, -5, 2.9, 3.0, "heavy-timber", True, "Seating pergola")
    g.seat("TB-1", rect(12.4, -9.6, 16.8, -8.4), "oak-seat", .75, "Table"); g.seat("BN-1", rect(12.4, -10.6, 16.8, -10.1), "oak-seat", .45, "Bench"); g.seat("BN-2", rect(12.4, -7.9, 16.8, -7.4), "oak-seat", .45, "Bench")
    g.paving("B-PARK", rect(-20.4, -16, -10.8, -9.6), LS, "Bicycle parking")
    for i in range(4): g.structure(f"BR-{i + 1}", rect(-19 + i * 1.8, -13.2, -17.6 + i * 1.8, -13.05), 0.9, "steel-frame", "Bicycle rack")
    # market garden: beds 7.8 x 4.8 m (13 x 8 modules, ratio 1.625), aisles 1.8 m
    g.path("P-BACK", [(3.0, 2.2), (3.0, 6.8)], 1.8, DG, "Walk to the market garden")
    g.paving("G-AISLES", rect(-20, 6.5, 20, 20.6), DG, "Market garden aisles")
    for j in range(2):
        for i in range(4): g.crop(f"CB-{j + 1}{i + 1}", rect(-18.3 + 9.6 * i, 8.3 + 6.6 * j, -10.5 + 9.6 * i, 13.1 + 6.6 * j), "annual-vegetables" if (i + j) % 2 == 0 else "cover-crop", .6, 0, f"Market bed {j + 1}{i + 1}", rotation="rotate vegetables and cover crop yearly")
    g.hedge("H-S", [(-21, 21.1), (21, 21.1)], "coffeeberry", .9, 1.8, "Pollinator hedgerow"); g.hedge("H-W", [(-21, 8), (-21, 20.4)], "coffeeberry", .9, 1.5, "Pollinator hedgerow"); g.hedge("H-E", [(21, 8), (21, 20.4)], "coffeeberry", .9, 1.5, "Pollinator hedgerow")
    g.bed("B-ROAD", rect(-34, -21.2, -21, -17.5), {"deergrass": .4, "cleveland-sage": .3, "yarrow": .3}, "Roadside native planting"); g.bed("B-ROAD2", rect(23.5, -21.2, 34.5, -17.5), {"deergrass": .4, "buckwheat": .3, "california-fuchsia": .3}, "Roadside native planting")
    g.tree("T-O1", (-30, -8), "coast-live-oak"); g.tree("T-O2", (28, 0), "olive"); g.tree("T-O3", (-29, 12), "toyon"); g.tree("T-O4", (29, 13), "fig")
    g.geo("Golden proportion", "CB-11..CB-24", "market beds 7.8 x 4.8 m = 13 x 8 modules of 0.6 m (ratio 1.625, near phi); aisles 1.8 m = 3 modules")
    d = g.destination
    d("D-ARR", "Roadside pull-off", (-0.8, -19), "community-stewardship", "gather", "A pull-off keeps customers off the road and shortens the trip to the stand.")
    d("D-DISPLAY", "Display court", (-0.8, -9), "regenerative-farming", "observe", "Raised display beds show what is in season, picked the same day.")
    d("D-STAND", "Farm stand", (-0.8, -5), "community-stewardship", "gather", "Local produce sold direct keeps money and food close to home.")
    d("D-TERR", "Seating terrace", (14.6, -6.2), "permaculture", "gather", "A deciduous vine shades the terrace in summer and admits winter sun.")
    d("D-BIKE", "Bicycle parking", (-15, -11), "sustainable-construction", "observe", "Bicycle racks near the door make a car-free visit easy.")
    d("D-GARDEN", "Market garden", (0, 15.5), "regenerative-farming", "follow", "Beds alternate vegetables and cover crop each year so soil is rebuilt as it is used.")
    return g, (1, 0.0)
