"""Gardens pavilion: the ranch's main public teaching garden - flower-of-life mandala, hexagonal sensory garden, pond, seed library,
herb spiral, propagation court between the greenhouses and a food forest with an outdoor classroom."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, ngon, sector, vesica_pts, spiral_band, PHI

AUTH = "independently authorised concept in concept-register-l58; unplaced"


def garden():
    bs = L.package("p-gardens")
    g = L.Garden("bm-l61/landscape/p-gardens", "Gardens pavilion: the public teaching garden", bs, (-76, -45, 76, 60), (0, -42),
                 "The main public teaching garden: a flower-of-life mandala on the entry axis, a hexagonal sensory garden to the west, a vesica pond to the east, a seed library and golden-spiral herb walk south of the pavilion, a propagation court between the greenhouses and a food forest ending in an outdoor classroom.", AUTH)
    DG, LS, SE = "stabilised-dg", "limestone-paving", "stone-setts"
    g.meadow("M-EDGE", rect(-76, -45, 76, 60), "native-meadow", "Native meadow")
    # ---- arrival plaza and flower-of-life mandala. Lattice circle r = 4.8 m (8 modules of 0.6 m), outer envelope R = 3 r = 14.4 m
    C = (0, -24.0); r = 4.8; R = 3 * r
    g.paving("P-ARR", rect(-9, -45, 9, -36), LS, "Arrival plaza")
    g.paving("P-MAND", disc(C, R, 72), SE, "Mandala court")
    lat = [(C[0] + r * (q + s / 2), C[1] + r * math.sqrt(3) / 2 * s) for q in range(-2, 3) for s in range(-2, 3) if abs(q + s) <= 2]
    g.inlay("I-FOL", [(c, r) for c in lat] + [(C, R)], name="Flower-of-life setting-out circles")
    for k in range(6):
        a = 60 * k; c = (C[0] + r * math.cos(math.radians(a)), C[1] + r * math.sin(math.radians(a)))
        g.bed(f"B-PET1-{k + 1}", vesica_pts(c, 2.9, a), {"cleveland-sage": .4, "yarrow": .3, "california-fuchsia": .3} if k % 2 == 0 else {"lavender": .4, "buckwheat": .3, "deergrass": .3}, "Inner petal bed")
        a = 60 * k; c = (C[0] + 10.6 * math.cos(math.radians(a)), C[1] + 10.6 * math.sin(math.radians(a)))
        g.bed(f"B-PET2-{k + 1}", vesica_pts(c, 3.4, a), {"culinary-herbs": .4, "calming-herbs": .3, "rosemary": .3} if k % 2 == 0 else {"deergrass": .4, "purple-needlegrass": .3, "california-fuchsia": .3}, "Outer petal bed")
    g.water("W-MAND", disc(C, 1.0, 32), .3, "Still pool")
    g.paving("P-AX-N", rect(-1.8, -9.8, 1.8, -7), LS, "Axis to the pavilion")
    g.geo("Flower of life", "P-MAND, I-FOL", f"19-circle lattice of radius {r} m (8 modules of 0.6 m); envelope R = {R:.1f} m")
    g.geo("Vesica piscis", "B-PET1-1..6, B-PET2-1..6", "each petal bed is a vesica of two circles whose centres are one radius apart, laid on the six-fold axes of the lattice")
    for sx in (-1, 1):
        g.tree(f"T-ARR-{'W' if sx < 0 else 'E'}", (sx * 26, -39.5), "coast-live-oak"); g.tree(f"T-MAND-{'W' if sx < 0 else 'E'}", (sx * 12, -41), "olive")
    g.seat("S-MAND-W", sector(C, 15.6, 16.3, 170, 190, 8), name="Mandala bench"); g.seat("S-MAND-E", sector(C, 15.6, 16.3, -10, 10, 8), name="Mandala bench")
    # ---- west: hexagonal sensory garden (R = 14 m hexagon; six wedge beds, 2.0 m aisles along the spokes)
    H = (-44.0, -16.8); Rh = 14.0
    g.path("P-HEX-LINK", [(-12.5, -16.8), (-33, -16.8)], 1.8, DG, "Link to the sensory garden")
    g.paving("P-HEX", ngon(H, Rh, 6, 0), DG, "Sensory garden hexagon")
    V = ngon(H, Rh, 6, 0); sens = [{"lavender": .4, "rosemary": .3, "cleveland-sage": .3}, {"deergrass": .5, "purple-needlegrass": .5}, {"succulents": .6, "white-sage-relative": .4},
                                   {"culinary-herbs": 1.0}, {"calming-herbs": .6, "yarrow": .4}, {"california-fuchsia": .4, "buckwheat": .3, "ceanothus": .3}]
    names = ["Scent bed", "Sound and movement bed", "Texture bed", "Taste bed", "Tea herb bed", "Colour and pollinator bed"]
    for k in range(6):
        tri = [H, V[k], V[(k + 1) % 6]]; cx, cy = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3
        g.bed(f"B-HEX-{k + 1}", [(cx + (p[0] - cx) * .68, cy + (p[1] - cy) * .68) for p in tri], sens[k], names[k])
    g.seat("S-HEX", disc(H, 0.7, 12), name="Central stone seat")
    g.geo("Hexagon", "P-HEX, B-HEX-1..6", f"regular hexagon of side {Rh:.0f} m split into six equilateral wedges; aisles 2.6 m along the spokes")
    for i, a in enumerate((90, 150, 210, 270)):
        g.tree(f"T-HEX-{i + 1}", (H[0] + 18.0 * math.cos(math.radians(a)), H[1] + 18.0 * math.sin(math.radians(a))), "western-redbud")
    # ---- east: vesica pond, deck, wetland edge
    P = (38.0, -16.8)
    g.path("P-POND-LINK", [(12.5, -16.8), (27, -16.8)], 1.8, DG, "Link to the pond")
    g.paving("D-POND", rect(26, -19.8, 30.2, -13.8), "timber-deck", "Pond viewing deck")
    g.bed("B-WET", vesica_pts(P, 9.6, 0), {"juncus": .4, "yerba-mansa": .3, "deergrass": .3}, "Wetland edge")
    g.water("W-POND", vesica_pts(P, 8.0, 0), .35, "Vesica pond", note="recirculated; depth 0.35 m so no pool barrier is triggered")
    g.geo("Vesica piscis", "W-POND, B-WET", "pond = two arcs of radius 8.0 m; length 13.9 m = sqrt(3) x width 8.0 m")
    g.tree("T-POND-1", (54, -16.8), "western-sycamore"); g.tree("T-POND-2", (38, -32), "western-redbud"); g.tree("T-POND-3", (38, -6), "desert-willow")
    # ---- pavilion east door: rain-garden demonstration
    g.path("P-E", [(12, 5.5), (27, 5.5)], 1.8, DG, "Walk to the rain-garden demonstration")
    g.bed("B-RAINDEMO", rect(21, 8.4, 36, 14), {"juncus": .3, "deergrass": .4, "yarrow": .3}, "Rain-garden demonstration basin")
    g.paving("P-RAIN", rect(26, 3.8, 30.5, 7.2), DG, "Rain-garden viewing stop")
    # ---- south court: central axis, seed library (5 x 4 raised beds), golden-spiral herb walk
    g.paving("P-AX-S", rect(-1.8, 8, 1.8, 25.5), LS, "Southern axis")
    g.paving("P-SEEDS", rect(-34, 9.4, -9, 23), DG, "Seed library court")
    fam = ["annual-vegetables", "culinary-herbs", "annual-vegetables", "calming-herbs", "annual-vegetables"]
    for j in range(4):
        for i in range(5): g.raised(f"R-SEED-{j + 1}{i + 1}", rect(-33 + 4.8 * i, 11.0 + 3.0 * j, -30 + 4.8 * i, 12.2 + 3.0 * j), {fam[(i + j) % 5]: 1.0}, .6, "corten", "Seed library bed", access="0.6 m high; 1.8 m aisles")
    g.path("P-SEED-LINK", [(-9.5, 16.7), (-1.8, 16.7)], 1.8, DG, "Link to the seed library")
    S = (15.5, 16.7); g.paving("P-SPI", disc(S, 7.2, 60), DG, "Spiral herb court")
    g.bed("B-SPI", spiral_band(S, 6.2 / PHI ** 4, 6.2, 0.9, 1.0, 20, 90), {"culinary-herbs": .5, "calming-herbs": .3, "rosemary": .2}, "Golden-spiral herb bed")
    g.path("P-SPI-LINK", [(1.8, 16.7), (8.3, 16.7)], 1.8, DG, "Link to the herb spiral")
    g.geo("Golden spiral", "B-SPI", "logarithmic spiral, radius grows by phi each quarter turn from 0.90 to 6.2 m")
    g.geo("Fibonacci module", "R-SEED-11..45", "5 x 4 raised beds of 3.0 x 1.2 m on 4.8 m x 3.0 m centres; 4.8 m is 8 modules of 0.6 m")
    # ---- propagation court between the greenhouses
    g.paving("P-GAP", rect(-5, 25.5, 5, 34.5), LS, "Propagation court")
    g.paving("P-GAP-S", rect(-1.8, 34.4, 1.8, 36), LS, "Axis south")
    g.paving("P-SOUTH", rect(-37.5, 35.8, 37.5, 38.2), DG, "Greenhouse south walk")
    g.path("P-GW", [(-37.5, 37), (-37.5, 30), (-36, 30)], 1.8, DG, "West greenhouse door walk"); g.path("P-GE", [(37.5, 37), (37.5, 30), (36, 30)], 1.8, DG, "East greenhouse door walk")
    g.path("P-GW2", [(-37.5, 30), (-37.5, 25.2)], 1.8, DG, "West walk to the greenhouse"); g.path("P-GE2", [(37.5, 30), (37.5, 25.2)], 1.8, DG, "East walk")
    g.seat("S-GAP-W", rect(-3.2, 27, -2.6, 33), "oak-seat", .45, "Propagation bench"); g.seat("S-GAP-E", rect(2.6, 27, 3.2, 33), "oak-seat", .45, "Propagation bench")
    # ---- food forest and outdoor classroom
    g.path("P-SPINE", [(0, 38), (0, 52)], 2.4, DG, "Food-forest spine")
    for nm, poly in (("W", rect(-58, 39.5, -2.5, 58.5)), ("E", rect(2.5, 39.5, 58, 58.5))):
        g.orchard(f"O-{nm}", poly, ["fig", "apple", "stone-fruit", "pomegranate", "citrus", "olive"] if nm == "W" else ["citrus", "pomegranate", "stone-fruit", "apple", "fig", "olive"], 6.0, skip=((0, 53.5, 7.5),))
    g.bed("B-FF-W", rect(-58, 38.8, -3, 39.4), {"culinary-herbs": .3, "yarrow": .3, "california-fuchsia": .4}, "Understory strip"); g.bed("B-FF-E", rect(3, 38.8, 58, 39.4), {"culinary-herbs": .3, "yarrow": .3, "california-fuchsia": .4}, "Understory strip")
    K = (0.0, 53.5); g.paving("P-CLASS", disc(K, 6.0, 48), SE, "Outdoor classroom")
    for i, (a0, a1) in enumerate(((-40, 40), (60, 140), (160, 240))): g.seat(f"S-CLASS-{i + 1}", sector(K, 4.4, 5.0, a0, a1, 12), name="Classroom bench")
    g.geo("Working grid", "O-W, O-E, P-SOUTH", "food forest on a quincunx of 6.0 m (10 modules); greenhouse and walk dimensions follow the building grid, not a sacred-geometry figure")
    # ---- boundary hedgerows and shade
    g.hedge("H-W", [(-72, -40), (-72, 55)], "coffeeberry", .9, 1.8, "West pollinator hedgerow"); g.hedge("H-E", [(72, -40), (72, 55)], "coffeeberry", .9, 1.8, "East pollinator hedgerow")
    g.tree("T-W-1", (-62, 10), "coast-live-oak"); g.tree("T-E-1", (62, 10), "coast-live-oak")
    d = g.destination
    d("D-ARR", "Arrival plaza", (0, -40), "community-stewardship", "gather", "A shared entry court welcomes visitors before the garden opens along the axis.")
    d("D-FOL", "Flower-of-life mandala", (2.6, -22.5), "sustainable-construction", "observe", "A hexagonal lattice of equal circles sets out a whole court with a peg and a cord.")
    d("D-HEX", "Sensory garden", (-37, -16.8), "permaculture", "tend", "Six beds of scent, sound, texture, taste, colour and tea herbs invite slow, hands-on learning.")
    d("D-POND", "Vesica pond", (28, -16.8), "native-ecology", "observe", "A planted pond edge gives dragonflies, birds and amphibians water in a dry landscape.")
    d("D-RAIN", "Rain-garden demonstration", (28.5, 5.5), "water-conservation", "observe", "A shallow basin collects roof water and lets it soak in instead of running off.")
    d("D-SEED", "Seed library", (-21, 16.7), "regenerative-farming", "tend", "Saving seed from open-pollinated crops keeps locally adapted varieties available.")
    d("D-SPI", "Golden-spiral herb walk", (15.5, 11.5), "permaculture", "follow", "Follow the spiral inward: a compact bed puts many herbs within a short reach.")
    d("D-GAP", "Propagation court", (0, 30), "regenerative-farming", "observe", "Seedlings are started under glass and hardened off here before planting out.")
    d("D-GH", "Greenhouse door", (-38, 33), "sustainable-construction", "observe", "Passive solar glazing and vents warm and cool the greenhouses without mechanical heating.")
    d("D-FOOD", "Food forest", (0, 46), "permaculture", "follow", "Fruit trees, shrubs, herbs and groundcovers are layered so they support each other.")
    d("D-CLASS", "Outdoor classroom", (0, 53.5), "community-stewardship", "gather", "A circle of benches in the food forest holds a class of about twenty.")
    return g, (1, 0.0)
