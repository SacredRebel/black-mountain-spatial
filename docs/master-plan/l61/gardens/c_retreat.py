"""C retreat: lodge terrace of rising rings, vesica spa water garden, and twelve cabins on a looped walk with a rosary of six round courts."""
import math
import landscape_l61 as L
from landscape_l61 import rect, disc, sector, band, rot, arc_pts, vesica_pts
from _kit import curve, pol, arc_seat, dd

XC = (-50, -30, -10, 10, 30, 50)


def garden():
    b = L.package("c-retreat")
    g = L.Garden("bm-l61/landscape/c-retreat", "C retreat lodge, spa and cabin gardens", b, (-76, -26.5, 80, 80), (-8.2, -25.2),
                 "A lodge terrace of rising rings, a vesica water garden beside the spa, and twelve cabins around a looped walk: between each facing pair of cabins a round court of 4.8 m radius, six courts strung on one gently bending spine, so every cabin door has a firm, level approach.",
                 "independently authorised concept in concept-register-l58; unplaced")
    g.meadow("M1", rect(-76, -26.5, 80, 80), "native-meadow", "Native meadow")
    # ---- lodge terrace: half-disc of rising rings
    T = (-8.2, -9.6)
    g.path("P-DRIVE", [(-8.2, -26.0), (-8.2, -20.0)], 3.0, "limestone-paving", "Arrival walk")
    g.paving("P-TERR", sector(T, 0, 12.6, 180, 360, 60), "limestone-paving", "Lodge terrace"); g.paving("P-TERR2", sector(T, 0, 7.8, 180, 360, 48), "stone-setts", "Inner terrace")
    g.inlay("I-TERR", [(T, r) for r in (3.0, 4.8, 7.8, 12.6)], name="Terrace rings")
    g.geo("Fibonacci module", "P-TERR, I-TERR", "half-disc terrace with rings at 3.0, 4.8, 7.8 and 12.6 m from the lodge door")
    arc_seat(g, "S-TERR-1", T, 11.6, 200, 250, .55, "Terrace bench"); arc_seat(g, "S-TERR-2", T, 11.6, 290, 340, .55, "Terrace bench"); arc_seat(g, "S-TERR-3", T, 6.0, 215, 245, .5, "Terrace bench"); arc_seat(g, "S-TERR-4", T, 6.0, 295, 325, .5, "Terrace bench")
    g.path("P-WDOOR", curve([(-28.6, -3.5), (-33.0, -8.0), (-28.0, -14.0), (-17.5, -15.0)]), 1.8, "stabilised-dg", "West door walk")
    g.paving("P-WNOOK", disc((-33.4, -8.0), 2.6, 24), "stabilised-dg", "West nook"); arc_seat(g, "S-WNOOK", (-33.4, -8.0), 3.1, 110, 250, .5, "Nook bench")
    for k, p in enumerate(((-19, -22), (4, -22), (-30, -24))): g.tree(f"T-LOD-{k + 1}", p, "coast-live-oak" if k < 2 else "toyon", **({"crown": 4.2} if k < 2 else {}))
    # ---- lodge garden court and link north to the loop
    G = (-16.5, 21.0)
    g.path("P-LN", curve([(-20.2, 9.6), (-19.2, 15.0), (-16.5, 21.0), (-13.0, 29.0), (-8.2, 37.0)]), 1.8, "stabilised-dg", "Lodge north walk")
    g.paving("P-LGARD", disc(G, 4.8, 36), "limestone-paving", "Lodge garden court"); g.water("W-LG", disc(G, .8, 20), .15, "Still bowl", material_edge="limestone")
    for k, (a0, a1) in enumerate(((115, 160), (175, 215), (295, 335))): arc_seat(g, f"S-LG-{k + 1}", G, 3.7, a0, a1, .5, "Court bench")
    for k, a in enumerate((110, 190, 290, 20)): g.bed(f"B-LG-{k + 1}", sector(G, 5.8, 7.4, a - 25, a + 25, 12), {"cleveland-sage": .4, "california-fuchsia": .3, "yarrow": .3}, "Court edge bed")
    # ---- east door and spa front walk
    g.path("P-FRONT", curve([(4.0, -12.0), (20.0, -13.5), (36.0, -13.0), (66.0, -12.5)]), 2.4, "stabilised-dg", "Spa front walk")
    g.path("P-D08", curve([(28.6, 2.2), (32.0, -2.0), (33.0, -9.0), (33.0, -13.0)]), 1.8, "stabilised-dg", "East door walk")
    for x in (40.0, 54.0, 63.8): g.path(f"P-SPA-{int(x * 10)}", [(x, -8.4), (x, -12.5)], 1.8, "stabilised-dg", "Spa door stub")
    for x in (48.5, 63.8): g.path(f"P-SPAN-{int(x * 10)}", [(x, 12.4), (x, 15.6)], 1.8, "stabilised-dg", "Spa north stub")
    g.path("P-SPAN", [(44.0, 15.6), (70.0, 15.6)], 2.0, "stabilised-dg", "Spa north walk")
    # ---- vesica spa water garden
    V = (52.0, 26.5)
    g.path("P-VAP", [(52.0, 15.6), (52.0, 21.0)], 2.4, "stabilised-dg", "Water garden approach")
    g.paving("P-VES", vesica_pts(V, 12.6, 0), "limestone-paving", "Vesica water garden"); g.water("W-VES", vesica_pts(V, 7.4, 0), .3, "Vesica pool", material_edge="limestone")
    for k, (x, y, w, h) in enumerate(((43.9, 28.9, 2.6, .55), (60.1, 28.9, 2.6, .55), (43.9, 24.1, 2.6, .55), (60.1, 24.1, 2.6, .55))): g.seat(f"S-VES-{k + 1}", rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), name="Pool-edge bench")
    g.geo("Vesica piscis", "P-VES, W-VES", "paved vesica r 12.6 m (21.8 m long, 12.6 m wide) round a concentric pool of r 7.4 m; the spa's own width of 32 m = 2.54 x the long axis")
    for sx in (-1, 1): g.bed(f"B-VES-{sx}", vesica_pts((V[0] + sx * 17.0, V[1]), 5.0, 90), {"juncus": .3, "yerba-mansa": .3, "california-fuchsia": .4}, "Vesica bed")
    g.path("P-VSOUTH", [(52.0, 32.0), (52.0, 37.0)], 2.4, "stabilised-dg", "Spa to loop")
    for k, p in enumerate(((38, 36), (66, 38), (74, 6), (74, 22))): g.tree(f"T-SPA-{k + 1}", p, "western-redbud" if k % 2 else "desert-willow")
    # ---- cabin loop: racetrack of straights and semicircles
    ring = [(-52 + 4.0 * i, 37.0) for i in range(27)] + arc_pts((52, 55.5), 18.5, -90, 90, 30) + [(52 - 4.0 * i, 74.0) for i in range(27)] + arc_pts((-52, 55.5), 18.5, 90, 270, 30) + [(-52.0, 37.0)]
    g.path("P-LOOP", dd(ring), 1.8, "stabilised-dg", "Looped cabin walk")
    g.geo("Concentric mandala", "P-LOOP", "racetrack loop: two straights of 104 m and two semicircles of radius 18.5 m about y = 55.5 m; circuit about 324 m")
    # ---- spine and six round courts
    pts = [(-70.5, 55.5), (-60.0, 55.4)]
    for i, x in enumerate(XC):
        pts += [(x - 6.0, 55.4), (x, 55.4), (x + 6.0, 55.4)]
        if i < 5: pts.append((x + 10.0, 57.4 if i % 2 == 0 else 53.4))
    pts += [(60.0, 55.4), (70.5, 55.5)]
    g.path("P-SPINE", curve(pts, 2), 1.8, "stabilised-dg", "Cabin court spine")
    for i, x in enumerate(XC):
        c = (x, 55.4); g.paving(f"P-CRT-{i + 1}", disc(c, 4.8, 36), "stabilised-dg", f"Cabin court {i + 1}")
        g.path(f"P-CS{i + 1}", [(x - 1.8, 47.6), (x - 1.8, 50.8)], 1.8, "stabilised-dg", "Cabin door spur"); g.path(f"P-CN{i + 1}", [(x + 2.7, 63.2), (x + 2.7, 60.0)], 1.8, "stabilised-dg", "Cabin door spur")
        g.path(f"P-OS{i + 1}", [(x + 2.7, 41.2), (x + 2.7, 37.0)], 1.8, "stabilised-dg", "Cabin front spur"); g.path(f"P-ON{i + 1}", [(x - 1.8, 69.6), (x - 1.8, 74.0)], 1.8, "stabilised-dg", "Cabin back spur")
        arc_seat(g, f"S-CRTA-{i + 1}", c, 3.6, 40, 80, .5, "Court seat"); arc_seat(g, f"S-CRTB-{i + 1}", c, 3.6, 215, 250, .5, "Court seat")
        if i % 2: g.raised(f"R-CRT-{i + 1}", disc(c, 1.0, 20), {"culinary-herbs": 1.0}, .5, "corten", "Court herb bed")
        else: g.water(f"W-CRT-{i + 1}", disc(c, .7, 16), .15, "Court bowl", material_edge="limestone")
    g.geo("Fibonacci module", "P-CRT-1..6", "six courts of 4.8 m radius at the 20 m cabin pitch, joined by a spine that bends 1.8 m either side of the axis")
    for i, x in enumerate((-40, -20, 0, 20, 40)):
        up = i % 2 == 0
        g.bed(f"B-SP-{i + 1}", disc((x, 52.0 if up else 59.0), 2.2, 20), {"deergrass": .4, "cleveland-sage": .3, "california-fuchsia": .3}, "Spine bed")
        g.tree(f"T-SP-{i + 1}", (x + 0.5, 52.2 if not up else 58.6), "western-redbud" if i % 2 else "toyon")
    for k, p in enumerate(((-71.5, 10), (-70, 30), (-71.5, 75), (74, 66), (75.5, 45))): g.tree(f"T-OUT-{k + 1}", p, "coast-live-oak" if k % 2 == 0 else "toyon", **({"crown": 4.2} if k % 2 == 0 else {}))
    # ---- destinations
    g.destination("D-TERR", "Lodge terrace", pol(T, 9.3, 270), "community-stewardship", "gather", "A half-circle faces the sun and the arrival, so a large group can sit without turning its back on anyone.")
    g.destination("D-RINGS", "Terrace rings", pol(T, 3.9, 270), "sustainable-construction", "observe", "Rings of 3.0, 4.8, 7.8 and 12.6 m: each is the sum of the two before, so stone courses can be cut to few sizes.")
    g.destination("D-LGARD", "Lodge garden court", (-16.5, 17.8), "permaculture", "observe", "Edge beds of natives frame the court and cost little water once rooted.")
    g.destination("D-SPA", "Vesica water garden", (52.0, 21.6), "water-conservation", "observe", "A shallow pool shaded by its own walls loses little water; make-up water comes from a rainwater tank.")
    g.destination("D-SPAREED", "Reed and rush bed", (52.0, 32.6), "native-ecology", "observe", "Rushes and sedges clean and shade water edges and give nesting cover.")
    g.destination("D-COURT1", "Cabin court 1", (-50.0, 59.0), "community-stewardship", "gather", "Two facing cabins share one court, so neighbours meet by chance rather than by appointment.")
    g.destination("D-SPINE", "Spine meadow bed", (-20.0, 53.6), "native-ecology", "observe", "Grasses and sages along the spine are cut back each winter so fire has no ladder to the cabins.")
    g.destination("D-LOOP", "Looped walk north", (0.0, 74.0), "renewable-energy", "observe", "The loop walk keeps cabins on the sunny side of the path and leaves winter sun on their south walls.")
    g.destination("D-WNOOK", "West nook", (-33.4, -8.0), "community-stewardship", "gather", "A bench for one or two, tucked away from the main terrace.")
    g.review += ["Looped walk and spine are drawn at grade on level ground; at placement they follow contours (5 percent maximum walk slope, 8.3 percent ramps) and the cabin pad levels are set from the survey.",
                 "Spa water garden: pool, pump and any heated feature are for the mechanical designer; no water-quality or wellness claim is made."]
    return g, (1, 0.0)
