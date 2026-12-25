"""Parametric furniture, kitchens, bathrooms and light fittings. Local frame: centre at the origin, back at +y, front at
-y, floor at 0. `d` = detail (0 hero, 1 runtime). Sizes come from the drawings; only joinery and form are designed here:
solid oak, limestone, bronze and undyed cloth, rounded where a hand meets it."""
import math
from geom import G

def legs(g, w, d, h, m, r=.022, inset=.05, det=0):
    for x in (-w / 2 + inset, w / 2 - inset):
        for y in (-d / 2 + inset, d / 2 - inset):
            if det: g.box(x - r, y - r, 0, x + r, y + r, h, m, skip=("top", "bottom"))
            else: g.lathe((x, y, 0), [(r * .62, 0), (r, h)], m, 8, cap=False)

def bed(g, w, d, h, k):
    g.box(-w / 2 - .04, -d / 2, .10, w / 2 + .04, d / 2, .28, "timber"); g.box(-w / 2 - .10, d / 2 - .06, 0, w / 2 + .10, d / 2, 1.08, "timber_light")
    if not k:
        for i in range(1, 6): x = -w / 2 - .1 + (w + .2) * i / 6; g.box(x - .004, d / 2 - .068, .3, x + .004, d / 2 - .06, 1.05, "timber")
        for x in (-w / 2 + .1, w / 2 - .1):
            for y in (-d / 2 + .1, d / 2 - .2): g.box(x - .04, y - .04, 0, x + .04, y + .04, .1, "timber")
    f = g.soft if not k else (lambda *a, **q: g.box(*a[:7]))
    f(-w / 2, -d / 2 + .02, .28, w / 2, d / 2 - .07, h - .06, "linen", r=.06); f(-w / 2 - .035, -d / 2 - .01, h - .20, w / 2 + .035, d * .18, h, "wool" , r=.05)
    n = 2 if w > 1.2 else 1
    for i in range(n): cx = (i - (n - 1) / 2) * w / 2; f(cx - .33, d / 2 - .52, h - .06, cx + .33, d / 2 - .1, h + .09, "linen", r=.07)

def nightstand(g, w, d, h, k):
    g.box(-w / 2, -d / 2, .14, w / 2, d / 2, h, "timber"); legs(g, w, d, .14, "timber", det=k)
    if not k: g.box(-w / 2 + .02, -d / 2 - .012, .2, w / 2 - .02, -d / 2, h - .04, "timber_light"); g.tube((-.05, -d / 2 - .03, h - .15), (.05, -d / 2 - .03, h - .15), .006, "bronze")
    g.lathe((0, .03, h), [(.06, 0), (.07, .05), (.02, .13), (.012, .2)], "ceramic", 12 if not k else 6); g.lathe((0, .03, h + .19), [(.13, 0), (.085, .18)], "lamp", 14 if not k else 6)

def armchair(g, w, d, h, k):
    f = g.soft if not k else (lambda *a, **q: g.box(*a[:7])); t = .1
    f(-w / 2, -d / 2 + .06, .18, w / 2, d / 2, .42, "timber" if k else "wool", r=.04); f(-w / 2 + t, -d / 2 + .02, .40, w / 2 - t, d / 2 - .16, .47, "linen", r=.05); f(-w / 2 + .02, d / 2 - .18, .38, w / 2 - .02, d / 2, h, "wool", r=.07)
    for x in (-w / 2, w / 2 - t): f(x, -d / 2 + .06, .38, x + t, d / 2 - .1, .62, "wool", r=.04)
    legs(g, w, d, .18, "timber", inset=.09, det=k)

def sofa(g, w, d, h, k):
    f = g.soft if not k else (lambda *a, **q: g.box(*a[:7])); t = .14; n = max(1, round((w - 2 * t) / .75))
    f(-w / 2, -d / 2 + .04, .14, w / 2, d / 2, .36, "linen", r=.04); f(-w / 2, d / 2 - .2, .34, w / 2, d / 2, h - .08, "linen", r=.07)
    for x in (-w / 2, w / 2 - t): f(x, -d / 2 + .04, .34, x + t, d / 2 - .1, .60, "linen", r=.05)
    cw = (w - 2 * t) / n
    for i in range(n): x = -w / 2 + t + i * cw; f(x + .006, -d / 2, .35, x + cw - .006, d / 2 - .2, .48, "linen", r=.05); f(x + .02, d / 2 - .36, .47, x + cw - .02, d / 2 - .18, h, "wool" if i % 2 else "linen", r=.07)
    legs(g, w, d, .14, "timber", inset=.1, det=k)

def chair(g, k, m="timber"):
    legs(g, .44, .44, .43, m, .018, .03, k); g.box(-.22, -.22, .42, .22, .22, .455, "timber_light")
    if k: g.box(-.2, .19, .6, .2, .215, .84, m)
    else:
        for x in (-.19, .19): g.beam((x, .2, .42), (x, .245, .86), .03, .025, m)
        for z in (.62, .74, .85): g.beam((-.19, .2 + (z - .42) * .1, z), (.19, .2 + (z - .42) * .1, z), .02, .055, "timber_light")

def table6(g, w, d, h, k, seats=True):
    g.box(-w / 2, -d / 2, h - .04, w / 2, d / 2, h, "timber"); g.box(-w / 2 + .1, -d / 2 + .08, h - .11, w / 2 - .1, d / 2 - .08, h - .04, "timber", skip=("top",)); legs(g, w, d, h - .04, "timber", .035, .09, k)
    if not k: g.lathe((0, 0, h), [(.05, 0), (.16, .05), (.17, .07), (.155, .066), (.04, .015)], "ceramic", 18)
    if seats:
        n = max(1, int(w / .62))
        for i in range(n):
            x = (i - (n - 1) / 2) * w / n
            for s in (1, -1):
                from geom import rotz; c = G(); chair(c, k); import numpy as np; g.moved(c, rotz(0 if s > 0 else math.pi), np.array([x, s * (d / 2 + .13), 0]))

def desk(g, w, d, h, k):
    g.box(-w / 2, -d / 2, h - .035, w / 2, d / 2, h, "timber"); legs(g, w, d, h - .035, "timber", .025, .06, k); g.box(w / 2 - .5, -d / 2 + .04, h - .16, w / 2 - .06, d / 2 - .04, h - .035, "timber_light")
    c = G(); chair(c, k); from geom import rotz; import numpy as np; g.moved(c, rotz(math.pi), np.array([-.1, -d / 2 - .08, 0]))
    g.lathe((-w / 2 + .18, d / 2 - .15, h), [(.07, 0), (.07, .015), (.01, .02), (.01, .34)], "bronze", 10 if not k else 5); g.lathe((-w / 2 + .18, d / 2 - .15, h + .32), [(.09, 0), (.04, .1)], "lamp", 12 if not k else 6)

def wardrobe(g, w, d, h, k):
    g.box(-w / 2, -d / 2 + .02, 0, w / 2, d / 2, h, "timber_light"); n = max(2, round(w / .5)); cw = w / n
    for i in range(n):
        x = -w / 2 + i * cw; g.box(x + .004, -d / 2, .07, x + cw - .004, -d / 2 + .02, h - .03, "timber", grain=(0, 0, 1))
        if not k: hx = x + (cw - .05 if i % 2 == 0 else .05); g.tube((hx, -d / 2 - .025, h * .42), (hx, -d / 2 - .025, h * .60), .007, "bronze", 6)

def wc(g, w, d, h, k):
    n = 18 if not k else 8; g.box(-w / 2 + .04, d / 2 - .14, 0, w / 2 - .04, d / 2, .98, "ceramic")
    from geom import np
    pr = [(.10, 0), (.12, .05), (.13, .2), (.19, h - .06), (.195, h)]; q = G(); q.lathe((0, 0, 0), pr, "ceramic", n); q.lathe((0, 0, h), [(.2, 0), (.2, .025), (.19, .035)], "ceramic", n); g.moved(q, np.diag([1., 1.35, 1.]), np.array([0, -d / 2 + .29, 0])); g.box(-.13, -d / 2 + .35, 0, .13, d / 2 - .12, h - .04, "ceramic")
    if not k: g.box(-.06, d / 2 - .147, .86, .06, d / 2 - .14, .92, "bronze")

def lavatory(g, w, d, h, k):
    g.box(-w / 2, -d / 2 + .02, .45, w / 2, d / 2, h - .06, "timber"); g.box(-w / 2 - .01, -d / 2, h - .06, w / 2 + .01, d / 2, h - .02, "limestone")
    g.lathe((0, -.02, h - .02), [(.09, 0), (.17, .10), (.185, .13), (.172, .125), (.10, .03), (0, .02)], "ceramic", 20 if not k else 8, cap=False)
    g.tube((0, d / 2 - .06, h - .02), (0, d / 2 - .06, h + .22), .012, "bronze", 6); g.tube((0, d / 2 - .06, h + .22), (0, d / 2 - .2, h + .2), .01, "bronze", 6)
    g.box(-w / 2 + .03, d / 2 - .02, h + .3, w / 2 - .03, d / 2 - .004, h + 1.05, "mirror"); g.box(-w / 2 + .02, d / 2 - .05, h + 1.1, w / 2 - .02, d / 2, h + 1.14, "lamp")

def shower(g, w, d, h, k):
    g.box(-w / 2, -d / 2, .001, w / 2, d / 2, .012, "limestone"); g.box(-w / 2, -d / 2 + .7 if d > w else -d / 2, .012, -w / 2 + .01, d / 2, 2.05, "glass") if d > w else g.box(-w / 2 + .75, -d / 2, .012, w / 2, -d / 2 + .01, 2.05, "glass")
    g.tube((0, d / 2 - .03, 1.0), (0, d / 2 - .03, 2.15), .011, "bronze", 6); g.tube((0, d / 2 - .03, 2.15), (0, d / 2 - .35, 2.15), .011, "bronze", 6); g.lathe((0, d / 2 - .35, 2.12), [(.12, 0), (.12, .012), (.02, .03)], "bronze", 16 if not k else 6); g.box(-.05, d / 2 - .06, 1.05, .05, d / 2 - .02, 1.11, "bronze")

def tub(g, w, d, h, k):
    n = 24 if not k else 10; import numpy as np; q = G(); q.lathe((0, 0, 0), [(.40, 0), (.46, .1), (.5, h), (.465, h - .005), (.40, .14), (0, .12)], "ceramic", n, cap=False); g.moved(q, np.diag([w, d, 1.]), np.zeros(3)); g.tube((w / 2 + .06, 0, 0), (w / 2 + .06, 0, h + .3), .014, "bronze", 6); g.tube((w / 2 + .06, 0, h + .3), (w / 2 - .12, 0, h + .27), .012, "bronze", 6)

def counter(g, w, d, h, k, upper=True, hob=None):
    """A run of base cabinets with a stone top, splashback, sink or hob and, against a wall, open oak shelves."""
    g.box(-w / 2, -d / 2 + .06, 0, w / 2, d / 2, .1, "timber"); g.box(-w / 2, -d / 2 + .02, .1, w / 2, d / 2, h - .04, "timber"); g.box(-w / 2 - .01, -d / 2 - .015, h - .04, w / 2 + .01, d / 2, h, "limestone"); n = max(1, round(w / .6)); cw = w / n; hob = w > 2.4 if hob is None else hob
    for i in range(n):
        x = -w / 2 + i * cw; dr = i % 3 == 1; g.box(x + .004, -d / 2, .11, x + cw - .004, -d / 2 + .02, h - .05, "timber_light", grain=(0, 0, 1))
        if not k:
            if dr:
                for z in (.37, .62): g.box(x + .004, -d / 2 - .001, z - .003, x + cw - .004, -d / 2, z + .003, "timber")
            g.tube((x + cw / 2 - .08, -d / 2 - .022, h - .12), (x + cw / 2 + .08, -d / 2 - .022, h - .12), .006, "bronze", 6)
    sx = -w / 2 + cw * (.5 if n < 3 else 1.5) if n > 1 else 0
    if not k:
        g.box(sx - .24, -.16, h + .0005, sx + .24, .16, h + .004, "bronze"); g.box(sx - .21, -.13, h + .004, sx + .21, .13, h + .006, "steel_dark")
        g.tube((sx, .2, h), (sx, .2, h + .3), .012, "bronze", 8); g.tube((sx, .2, h + .3), (sx, .02, h + .28), .011, "bronze", 8)
    if hob:
        hx = w / 2 - cw * 1.5; g.box(hx - .3, -.22, h + .0005, hx + .3, .24, h + .012, "steel_dark"); g.box(hx - .28, -d / 2 - .004, .16, hx + .28, -d / 2, h - .2, "steel_dark")
        if upper: g.hexa([(hx - .35, d / 2 - .48, 1.62), (hx + .35, d / 2 - .48, 1.62), (hx + .35, d / 2, 1.62), (hx - .35, d / 2, 1.62)], [(hx - .14, d / 2 - .26, 2.3), (hx + .14, d / 2 - .26, 2.3), (hx + .14, d / 2, 2.3), (hx - .14, d / 2, 2.3)], "bronze")
    if upper:
        g.box(-w / 2, d / 2 - .012, h, w / 2, d / 2, h + .5, "limestone")
        x1 = w / 2 - (cw * 2.4 if hob else 0)
        if x1 > -w / 2 + .4:
            for z in (1.5, 1.85): g.box(-w / 2, d / 2 - .26, z, x1, d / 2, z + .03, "timber")
            if not k:
                for i in range(int((x1 + w / 2) / .22)): a = -w / 2 + .12 + i * .22; H = (.09, .14, .06)[i % 3]; g.lathe((a, d / 2 - .13, 1.53), [(.045, 0), (.06, H * .6), (.05, H)], "ceramic", 10)

def island(g, w, d, h, k):
    counter(g, w, d, h, k, upper=False, hob=False); g.box(-w / 2, d / 2, .1, w / 2, d / 2 + .02, h - .05, "timber_light", grain=(0, 0, 1))
    if not k:
        for i in range(int(w / .7)): stool(g, -w / 2 + .5 + i * .7, d / 2 + .3)
def stool(g, x, y):
    g.lathe((x, y, .62), [(.17, 0), (.18, .02), (.16, .045)], "timber_light", 16)
    for a in range(4): t = a * math.pi / 2 + .785; g.tube((x + .19 * math.cos(t), y + .19 * math.sin(t), 0), (x + .11 * math.cos(t), y + .11 * math.sin(t), .62), .014, "timber", 6)

def shelving(g, w, d, h, k):
    n = max(1, round(w / .9)); lv = 5
    for i in range(n + 1): x = -w / 2 + (w - .03) * i / n; g.box(x, -d / 2, 0, x + .03, d / 2, h, "timber")
    for j in range(lv + 1):
        z = .06 + (h - .09) * j / lv; g.box(-w / 2, -d / 2, z, w / 2, d / 2, z + .025, "timber")
        if j == lv: continue
        for i in range(n):
            x = -w / 2 + (w - .03) * i / n + .05; W = w / n - .1; q = (i * 3 + j) % 4
            if k: g.box(x, -d / 2 + .04, z + .025, x + W * (.5 + .12 * q), d / 2 - .02, z + .22, ("linen", "timber_light", "wool", "ceramic")[q]); continue
            if q < 3:
                a = x
                while a < x + W * (.55 + .13 * q): t = .022 + .016 * ((int(a * 1e3) * 7) % 5) / 4; H = .18 + .05 * ((int(a * 1e3) * 3) % 4) / 3; g.box(a, -d / 2 + .05, z + .025, a + t, -d / 2 + .05 + min(.2, d - .1), z + .025 + H, ("linen", "wool", "timber_light", "leather")[(int(a * 1e3) * 11) % 4]); a += t + .002
            else: g.lathe((x + W / 2, 0, z + .025), [(.05, 0), (.10, .08), (.05, .2), (.06, .23)], "ceramic", 12)

def seat(g, w, d, h, k): chair(g, k)
def cushion(g, w, d, h, k): (g.soft if not k else (lambda *a, **q: g.box(*a[:7])))(-w / 2, -d / 2, .005, w / 2, d / 2, h, "wool", r=.06)
def bench(g, w, d, h, k):
    g.box(-w / 2, -d / 2, h - .06, w / 2, d / 2, h, "timber"); n = max(2, int(w / 1.6) + 1)
    for i in range(n): x = -w / 2 + .15 + (w - .3) * i / (n - 1); g.box(x - .04, -d / 2 + .04, 0, x + .04, d / 2 - .04, h - .06, "limestone" if w > 3 else "timber")
def planter(g, w, d, h, k):
    r = min(w, d) / 2; g.lathe((0, 0, 0), [(r * .7, 0), (r, h * .9), (r, h), (r * .86, h), (r * .84, h - .05), (0, h - .05)], "terracotta_tile", 18 if not k else 8, cap=False); leaves(g, h - .06, r * 2.1, k)
def leaves(g, z, s, k, n=26):
    """Broad-leaved plant: folded blades on arching stems."""
    for i in range(n if not k else 7):
        a = i * 2.39996; e = .35 + .55 * ((i * 7) % 10) / 10; L = s * (.55 + .45 * ((i * 3) % 7) / 6); c, q = math.cos(a), math.sin(a); r0 = L * math.cos(e) * .5; z0 = z + L * math.sin(e) * .7; tip = (c * r0 * 1.9, q * r0 * 1.9, z0 + L * .12); mid = (c * r0, q * r0, z0); W = L * .16
        for sg in (1, -1): g.face([(0, 0, z), (mid[0] - sg * q * W, mid[1] + sg * c * W, z0 + .03), tip, mid][::sg], "leaf")
def treatment(g, w, d, h, k):
    f = g.soft if not k else (lambda *a, **q: g.box(*a[:7])); f(-w / 2, -d / 2, h - .12, w / 2, d / 2, h, "linen", r=.05); f(-.2, d / 2 - .34, h - .01, .2, d / 2 - .06, h + .06, "wool", r=.05); legs(g, w, d, h - .12, "timber", .03, .08, k); g.box(-w / 2 + .06, -d / 2 + .1, .2, w / 2 - .06, d / 2 - .1, .23, "timber")
def lounger(g, w, d, h, k):
    g.box(-w / 2, -d / 2, .2, w / 2, d / 2, .26, "timber"); legs(g, w, d, .2, "timber", .025, .1, k); f = g.soft if not k else (lambda *a, **q: g.box(*a[:7])); f(-w / 2 + .02, -d / 2 + .02, .26, w / 2 - .02, d * .18, h - .04, "linen", r=.04); g.hexa([(-w / 2 + .02, d * .18, .28), (w / 2 - .02, d * .18, .28), (w / 2 - .02, d / 2, .62), (-w / 2 + .02, d / 2, .62)], [(-w / 2 + .02, d * .18, .36), (w / 2 - .02, d * .18, .36), (w / 2 - .02, d / 2 - .04, .72), (-w / 2 + .02, d / 2 - .04, .72)], "linen")
def pool(g, w, d, h, k): basin(g, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], .45, k)
def basin(g, P, rim, k, wall=.2):
    """Raised basin: stone rim to sit on, water just below it. Depth below the floor is a drawing note, not a hole in the runtime floor."""
    from shapely.geometry import Polygon; p = Polygon(P); q = p.buffer(-wall, join_style=2)
    if q.is_empty: return
    g.prism(p.difference(q), 0, rim, "travertine", caps=("top",)); g.prism(q, rim - .06, rim - .06, "water", sides=False, caps=("top",))
def steam(g, w, d, h, k):
    g.box(-w / 2, d / 2 - .5, 0, w / 2, d / 2, .45, "travertine"); g.box(-w / 2, -d / 2, 0, -w / 2 + .5, d / 2 - .5, .45, "travertine")
def sauna(g, w, d, h, k):
    for i, (z, y) in enumerate(((.45, 0), (.9, .6))):
        y1 = d / 2 - (.6 - y); n = 6 if not k else 1
        for j in range(n): t = .6 / n; g.box(-w / 2, y1 - (j + 1) * t + .008, z - .04, w / 2, y1 - j * t, z, "timber_light")
        g.box(-w / 2, y1 - .58, 0, w / 2, y1 - .55, z - .04, "cedar")
    g.box(w / 2 - .45, -d / 2, 0, w / 2, -d / 2 + .45, .8, "steel_dark")
def rug(g, w, d, h, k): g.box(-w / 2, -d / 2, .0, w / 2, d / 2, .012, "wool", skip=("bottom",)); g.box(-w / 2 + .1, -d / 2 + .1, .012, w / 2 - .1, d / 2 - .1, .014, "linen", skip=("bottom",))
def coffee(g, w, d, h, k): g.lathe((0, 0, 0), [(.24, 0), (.2, .1), (.2, h - .06), (w / 2, h - .05), (w / 2, h)], "timber", 24 if not k else 10)
def hearth(g, w, d, h, k):
    g.box(-w / 2, -d / 2, 0, w / 2, d / 2, .3, "limestone"); g.box(-w / 2, d / 2 - .3, .3, w / 2, d / 2, h, "limestone"); g.box(-w / 2, -d / 2, .3, -w / 2 + .25, d / 2 - .3, 1.05, "limestone"); g.box(w / 2 - .25, -d / 2, .3, w / 2, d / 2 - .3, 1.05, "limestone"); g.box(-w / 2 - .05, -d / 2 - .03, 1.05, w / 2 + .05, d / 2 - .3, 1.15, "timber"); g.box(-w / 2 + .3, -.05, .3, w / 2 - .3, .1, .42, "lamp")
def workbench(g, w, d, h, k):
    g.box(-w / 2, -d / 2, h - .08, w / 2, d / 2, h, "timber_light"); legs(g, w, d, h - .08, "timber", .045, .09, k); g.box(-w / 2 + .05, -d / 2 + .05, .22, w / 2 - .05, d / 2 - .05, .25, "timber")
def growbench(g, w, d, h, k):
    workbench(g, w, d, h, k)
    for i in range(max(1, int(w / .5))): x = -w / 2 + .25 + i * .5; g.box(x - .2, -d / 2 + .06, h, x + .2, d / 2 - .06, h + .09, "terracotta_tile"); q = G(); leaves(q, 0, .3, 1, 9); from geom import np; g.moved(q, np.eye(3), np.array([x, 0, h + .08]))
def washer(g, w, d, h, k): g.box(-w / 2, -d / 2, 0, w / 2, d / 2, h, "ceramic"); g.lathe((0, 0, 0), [(.0, 0)], "steel_dark"); g.box(-.18, -d / 2 - .01, .3, .18, -d / 2, .66, "steel_dark")

KIND = {"seat": seat, "nightstand": nightstand, "armchair": armchair, "desk": desk, "bed": bed, "wardrobe": wardrobe, "wc": wc, "lavatory": lavatory, "sofa": sofa, "table6": table6, "shower": shower, "counter": counter, "shelving": shelving, "rug": rug, "cushion": cushion, "bench": bench,
        "planter": planter, "island": island, "treatment-table": treatment, "plunge": pool, "rest-lounger": lounger, "pool": pool, "steam": steam, "sauna-bench": sauna, "coffee": coffee, "hearth": hearth, "tub": tub, "workbench": workbench, "growbench": growbench, "washer": washer}
HEIGHT = {"bed": .55, "nightstand": .55, "armchair": .85, "sofa": .85, "table6": .75, "desk": .75, "wardrobe": 2.1, "wc": .42, "lavatory": .85, "shower": 2.05, "counter": .92, "island": .92, "shelving": 2., "bench": .45, "seat": .45, "coffee": .38, "hearth": 2.2, "tub": .58, "workbench": .9, "growbench": .85, "washer": .85, "rug": .01, "planter": .6, "cushion": .15, "treatment-table": .8, "sauna-bench": .9, "steam": .45, "rest-lounger": .4}
NO_OBSTACLE = {"rug", "shower"}

# --- light fittings: each returns the lamp point
def pendant(g, x, y, zc, drop, r, k):
    n = 24 if not k else 8; z = zc - drop; g.tube((x, y, z + .2), (x, y, zc), .005, "bronze", 4 if k else 6); g.lathe((x, y, zc - .025), [(.05, 0), (.05, .025)], "bronze", n); g.lathe((x, y, z), [(r, 0), (r * .92, .07), (r * .3, .2), (.02, .22)], "bronze", n, cap=False); g.lathe((x, y, z + .03), [(0, -.05), (r * .28, 0), (0, .06)], "lamp", max(6, n // 2), cap=False); return (x, y, z - .05)
def ceiling(g, x, y, zc, k): n = 20 if not k else 8; g.lathe((x, y, zc - .05), [(.13, 0), (.15, .03), (.15, .05)], "bronze", n, cap=False); g.lathe((x, y, zc - .055), [(.128, 0), (.128, .01)], "lamp", n); return (x, y, zc - .1)
def sconce(g, p, n, k):
    """Outer wall light: bronze shield, warm slot above and below."""
    import numpy as np; x, y, z = p; q = G(); q.box(-.06, -.09, -.14, .06, 0, .14, "bronze"); q.box(-.04, -.07, -.146, .04, -.02, -.14, "lamp"); q.box(-.04, -.07, .14, .04, -.02, .146, "lamp"); from geom import rotz; g.moved(q, rotz(math.atan2(n[1], n[0]) + math.pi / 2), np.array([x, y, z])); return (x + n[0] * .15, y + n[1] * .15, z - .2)
