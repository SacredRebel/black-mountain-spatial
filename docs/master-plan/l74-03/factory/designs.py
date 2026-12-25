"""New in L74-03: concept designs for the programme types that have placements but no drawing anywhere in the repositories:
cluster home (64 records), accessory dwelling (4), resort hotel wing (2). Same authoring system as the L63 collection."""
import kit_l63 as K
from plan_l63 import OUTSIDE
REG = {}
rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def new(aid, name, cat, records):
    def w(fn): REG[aid] = dict(aid=aid, name=name, category=cat, build=fn, records=records); return fn
    return w
def gable(D, x0, y0, x1, y1, h, rise, m, ang=0, t=.25, over=.6, end=.4, **k):
    L, W = (x1 - x0, y1 - y0) if ang == 0 else (y1 - y0, x1 - x0); s = rise / (W / 2)
    D.roof("facets", m, facets=K.gable_facets((x0 + x1) / 2, (y0 + y1) / 2, L, W, ang, h + t, h + t + rise, over, end), t=t, **k)

@new("L74-CH-A", "Cluster Home Hearth", "eco_village", "cluster_home")
def a(D):
    D.m_ext = "rammed_earth"; h = 2.9
    D.room("LIV", "Living", rect(-6, -5, .8, .6), h=h, glass=True); D.room("KIT", "Kitchen and dining", rect(-6, .6, .8, 5), h=h, floor="travertine"); D.room("HALL", "Entry hall", rect(.8, -5, 2.4, 5), h=h, floor="travertine")
    D.room("B1", "Primary bedroom", rect(2.4, -5, 6, -1), h=h); D.room("BATH", "Bath", rect(2.4, -1, 6, 1.4), h=h, floor="travertine"); D.room("B2", "Bedroom 2", rect(2.4, 1.4, 6, 5), h=h)
    D.link("HALL", OUTSIDE, 1.05, at=(1.6, -5)); D.link("LIV", "HALL", 1.5, kind="opening"); D.link("LIV", "KIT", 1.8, kind="opening"); D.link("KIT", "HALL"); D.link("KIT", OUTSIDE, 1.6, at=(-3, 5))
    for r in ("B1", "BATH", "B2"): D.link("HALL", r)
    gable(D, -6, -5, 6, 5, h, 2.1, "zinc"); D.main = "LIV"

@new("L74-CH-B", "Cluster Home Porch", "eco_village", "cluster_home")
def b(D):
    D.m_ext = "cob"; h = 2.8
    D.room("POR", "Porch", rect(-6, -5, 6, -3), kind="open", floor="cedar", h=h); D.room("LIV", "Living and kitchen", rect(-6, -3, 1, 5), h=h, glass=True); D.room("HALL", "Entry hall", rect(1, -3, 2.4, 5), h=h, floor="travertine")
    D.room("B1", "Primary bedroom", rect(2.4, -3, 6, .5), h=h); D.room("BATH", "Bath", rect(2.4, .5, 6, 2.4), h=h, floor="travertine"); D.room("B2", "Bunk room", rect(2.4, 2.4, 6, 5), h=h)
    D.link("HALL", OUTSIDE, 1.05, at=(1.7, -3)); D.link("LIV", "HALL", 1.5, kind="opening"); D.link("LIV", OUTSIDE, 1.6, at=(-3, 5))
    for r in ("B1", "BATH", "B2"): D.link("HALL", r)
    for x in (-5.8, -2.9, 0, 2.9, 5.8): D.col(x, -4.8, .09, 0, 2.62)
    D.roof("facets", "sedum", facets=[[(-6.6, -5.6, 2.9), (6.6, -5.6, 2.9), (6.6, 5.6, 4.15), (-6.6, 5.6, 4.15)]], t=.25); D.main = "LIV"

@new("L74-CH-C", "Cluster Home Court", "eco_village", "cluster_home")
def c(D):
    D.m_ext = "limestone"; h = 2.9
    D.room("COURT", "Garden court", rect(-1.5, -5, 2.4, -.6), kind="court", floor="travertine", h=h); D.room("LIV", "Living", rect(-6, -5, -1.5, .9), h=h, glass=True); D.room("KIT", "Kitchen and dining", rect(-6, .9, -1.5, 5), h=h, floor="travertine")
    D.room("HALL", "Entry hall", rect(-1.5, -.6, 2.4, 1.2), h=h, floor="travertine", glass=True); D.room("STU", "Study", rect(-1.5, 1.2, 2.4, 5), h=h); D.room("B1", "Primary bedroom", rect(2.4, -5, 6, -.9), h=h); D.room("BATH", "Bath", rect(2.4, -.9, 6, 1.6), h=h, floor="travertine"); D.room("B2", "Bedroom 2", rect(2.4, 1.6, 6, 5), h=h)
    D.link("COURT", OUTSIDE, 1.4, at=(.4, -5)); D.link("HALL", "COURT", 1.05); D.link("LIV", "HALL", 1.0, kind="opening"); D.link("LIV", "KIT", 1.6, kind="opening"); D.link("HALL", "STU"); D.link("HALL", "BATH"); D.link("STU", "B2"); D.link("BATH", "B1"); D.link("B1", "COURT", 1.0); D.link("KIT", OUTSIDE, 1.6, at=(-3.7, 5))
    gable(D, -6, -5, -1.5, 5, h, 1.6, "terracotta", ang=90, over=.45); gable(D, 2.4, -5, 6, 5, h, 1.3, "terracotta", ang=90, over=.45); D.roof("facets", "sedum", facets=[[(-1.1, -1.1, 3.14), (2.0, -1.1, 3.14), (2.0, 5.4, 3.18), (-1.1, 5.4, 3.18)]], t=.24); D.main = "LIV"

@new("L74-ADU-A", "Garden Accessory Dwelling", "eco_village", "adu")
def d(D):
    D.m_ext = "cedar"; h = 2.7
    D.room("LIV", "Living and kitchen", rect(-5, -4, .6, 4), h=h, glass=True); D.room("B1", "Primary bedroom", rect(.6, -4, 5, .4), h=h); D.room("BATH", "Bath", rect(.6, .4, 3.1, 4), h=h, floor="travertine"); D.room("ST", "Laundry", rect(3.1, .4, 5, 4), h=h, floor="travertine")
    D.link("LIV", OUTSIDE, 1.05, at=(-1.2, -4)); D.link("LIV", "B1"); D.link("LIV", "BATH"); D.link("B1", "ST", .85); D.link("LIV", OUTSIDE, 1.6, at=(-5, 1))
    gable(D, -5, -4, 5, 4, h, 1.7, "zinc"); D.main = "LIV"

@new("L74-HW-A", "Resort Hotel Wing", "wellness", "hotel_wing")
def e(D):
    D.m_ext = "limestone"; h = 3.2; n = 12; b = 80 / n; X = lambda i: -40 + i * b
    for lv in (0, 1):
        D.room(f"COR{lv}", "Corridor", rect(-40, -1, 40, 1), level=lv, h=h, floor="oak_floor")
        for i in range(n):
            for sd in (-1, 1):
                x0, x1 = X(i), X(i + 1)
                if sd < 0 and i in (0, n - 1):
                    r = f"ST{i}_{lv}"; D.room(r, "Stair", rect(x0, -9, x1, -1), level=lv, h=h, floor="travertine"); D.link(f"COR{lv}", r, 1.1, at=(x1 - 1.4 if i == 0 else x0 + 1.4, -1))
                    if lv == 0: xs = x0 + 1.3 if i == 0 else x1 - 1.3; D.link(r, OUTSIDE, 1.1, at=((x1 - 1.6 if i == 0 else x0 + 1.6), -9)); D.stairs.append(dict(a=(xs, -8.2), b=(xs, -2.2), w=1.3, n=22, z0=0., z1=3.6))
                    continue
                if sd < 0 and i in (5, 6):
                    if i == 5:
                        r = f"LB{lv}"; D.room(r, "Reception and entry" if lv == 0 else "Library lounge", rect(X(5), -9, X(7), -1), level=lv, h=h, glass=True, floor="travertine" if lv == 0 else "oak_floor"); D.link(r, f"COR{lv}", 3.0, kind="opening", at=(0, -1))
                        if lv == 0: D.link(r, OUTSIDE, 1.9, at=(0, -9))
                    continue
                g = f"G{lv}{'S' if sd < 0 else 'N'}{i:02d}"; f = lambda P: P if sd > 0 else [(x, -y) for x, y in P]; m = i % 2; bx0, bx1 = (x0, x0 + 3.6) if m else (x1 - 3.6, x1); door = (x1 - 1.4 if m else x0 + 1.4, sd * 1.)
                D.room(g + "B", "Bath", f(rect(bx0, 1, bx1, 3.6)), level=lv, h=h, floor="travertine"); D.room(g, "Guest suite", f([(bx1, 1), (x1, 1), (x1, 9), (x0, 9), (x0, 3.6), (bx1, 3.6)] if m else [(x0, 1), (bx0, 1), (bx0, 3.6), (x1, 3.6), (x1, 9), (x0, 9)]), level=lv, h=h, glass=True)
                D.link(f"COR{lv}", g, 1.0, at=door); D.link(g, g + "B", .915)
    gable(D, -40, -9, 40, 9, 6.8, 3.0, "zinc", t=.3); D.main = "LB0"
