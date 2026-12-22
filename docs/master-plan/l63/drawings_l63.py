"""L63 drawings: dimensioned plans, cut sections from the 3D model, rendered elevations with dimensions,
construction diagrams, data sheets (SVG, A1) and plan DXF. Units on sheets: millimetres; model: metres."""
import math, html
import numpy as np
from kit_l63 import MATERIALS, MAT_KEYS, DXF, area, centroid, ccw
from plan_l63 import LEVEL_Z

E = lambda t: html.escape(str(t), quote=True)
INK, GREY, LIGHT, RED = "#1d1b18", "#8a857c", "#d8d3c8", "#b3261e"
FILL = {"room": "#f6efe1", "open": "#ebe6da", "court": "#e3ead2", "pool": "#cfe2e8", "walled": "#e6ecd6"}
SCALES = [20, 50, 100, 150, 200, 250, 300, 400, 500, 750, 1000, 1250, 1500, 2000]


def pick_scale(extent_m, panel_mm):
    for s in SCALES:
        if extent_m * 1000 / s <= panel_mm: return s
    return SCALES[-1]


class Sheet:
    def __init__(s, w=841, h=594): s.w, s.h, s.el = w, h, []
    def add(s, x): s.el.append(x)
    def text(s, x, y, t, size=2.5, anchor="start", weight="normal", fill=INK, style=""):
        s.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" font-family="Helvetica, Arial, sans-serif" {style}>{E(t)}</text>')
    def para(s, x, y, t, width_mm, size=2.4, lh=1.35, **kw):
        cpl = max(10, int(width_mm / (size * .5)))
        lines = []
        for p in str(t).split("\n"):
            words, cur = p.split(), ""
            for w in words:
                if len(cur) + len(w) + 1 > cpl: lines.append(cur); cur = w
                else: cur = (cur + " " + w).strip()
            lines.append(cur)
        for i, l in enumerate(lines): s.text(x, y + i * size * lh, l, size, **kw)
        return y + len(lines) * size * lh
    def svg(s):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{s.w}mm" height="{s.h}mm" viewBox="0 0 {s.w} {s.h}">'
                f'<rect width="{s.w}" height="{s.h}" fill="#fff"/>' + "".join(s.el) + "</svg>")


def pts_attr(pts): return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def dim(sh, a, b, off, label=None, size=2.2, color=INK):
    """Linear dimension between sheet points a and b, offset perpendicular by off (mm)."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d)
    if L < 1e-6: return
    n = np.array([-d[1], d[0]]) / L * off
    A, B = a + n, b + n
    sh.add(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{A[0] + n[0] * .15:.2f}" y2="{A[1] + n[1] * .15:.2f}" stroke="{color}" stroke-width=".12"/>')
    sh.add(f'<line x1="{b[0]:.2f}" y1="{b[1]:.2f}" x2="{B[0] + n[0] * .15:.2f}" y2="{B[1] + n[1] * .15:.2f}" stroke="{color}" stroke-width=".12"/>')
    sh.add(f'<line x1="{A[0]:.2f}" y1="{A[1]:.2f}" x2="{B[0]:.2f}" y2="{B[1]:.2f}" stroke="{color}" stroke-width=".18"/>')
    u = d / L
    for P in (A, B):
        t = np.array([u[0] + u[1], u[1] - u[0]]) * .9
        sh.add(f'<line x1="{P[0] - t[0]:.2f}" y1="{P[1] - t[1]:.2f}" x2="{P[0] + t[0]:.2f}" y2="{P[1] + t[1]:.2f}" stroke="{color}" stroke-width=".3"/>')
    m = (A + B) / 2 + n / max(np.linalg.norm(n), 1e-9) * 1.4
    ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90 or ang < -90: ang += 180
    sh.add(f'<text x="{m[0]:.2f}" y="{m[1]:.2f}" font-size="{size}" text-anchor="middle" fill="{color}" font-family="Helvetica, Arial, sans-serif" transform="rotate({ang:.1f} {m[0]:.2f} {m[1]:.2f})">{E(label)}</text>')


# ------------------------------------------------------------------ plan
def draw_plan(sh, D, PD, level, x0, y0, wmm, hmm, scale=None, title=None):
    rooms = [r for r in D.rooms if r["level"] == level]
    allp = [p for r in D.rooms for p in r["poly"]] + [p for pp, _ in D.pools for p in pp] + [p for pp, _, _ in D.terraces for p in pp] + [p for pp, _ in D.gardens for p in pp]
    for rf in D.roofs:
        for f in rf.get("facets", []): allp += [(q[0], q[1]) for q in f]
    A = np.array(allp); mn, mx = A.min(0) - 1.0, A.max(0) + 1.0
    ext = max((mx - mn)[0] * hmm / wmm, (mx - mn)[1]) if False else max((mx - mn)[0] / wmm, (mx - mn)[1] / hmm) * 1.0
    s = scale or pick_scale(ext * max(wmm, hmm) * 1.12, max(wmm, hmm))
    k = 1000 / s
    cx, cy = (mn + mx) / 2
    def P(p): return (x0 + wmm / 2 + (p[0] - cx) * k, y0 + hmm / 2 - (p[1] - cy) * k)
    g = []
    # landscape
    for poly, kind in D.gardens: sh.add(f'<polygon points="{pts_attr(map(P, poly))}" fill="#e4ecd4" stroke="#9fb07f" stroke-width=".15"/>')
    for poly, m, z in D.terraces: sh.add(f'<polygon points="{pts_attr(map(P, poly))}" fill="#efe9dc" stroke="{GREY}" stroke-width=".12"/>')
    for poly, d in D.pools:
        sh.add(f'<polygon points="{pts_attr(map(P, poly))}" fill="#cfe3ea" stroke="#5c8796" stroke-width=".3"/>')
    for x, y, h, kind in D.trees:
        X, Y = P((x, y)); sh.add(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="{h * .38 * k:.2f}" fill="none" stroke="#7f9a5f" stroke-width=".2" stroke-dasharray="1 .6"/><circle cx="{X:.2f}" cy="{Y:.2f}" r=".5" fill="#7f9a5f"/>')
    # rooms
    for r in rooms:
        sh.add(f'<polygon points="{pts_attr(map(P, r["poly"]))}" fill="{FILL.get(r["kind"], "#fff")}" stroke="none"/>')
    # roof outline (dashed)
    for rf in D.roofs:
        for f in rf.get("facets", []):
            if level == 0 and max(q[2] for q in f) > 0:
                sh.add(f'<polygon points="{pts_attr(P(q[:2]) for q in f)}" fill="none" stroke="{GREY}" stroke-width=".1" stroke-dasharray="1.2 .8"/>')
        if rf["kind"] == "dome":
            X, Y = P((rf["cx"], rf["cy"])); sh.add(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="{rf["r"] * k:.2f}" fill="none" stroke="{GREY}" stroke-width=".12" stroke-dasharray="1.2 .8"/>')
    # walls
    for w in PD["walls"]:
        if w["level"] != level: continue
        p, q = np.array(w["p"]), np.array(w["q"]); L = np.linalg.norm(q - p); d = (q - p) / L; nl = np.array([-d[1], d[0]]) * w["t"] / 2
        cuts = [(0, 0)] + sorted([(o["s0"], o["s1"]) for o in w["openings"] if o["kind"] not in ("clerestory",) and o["sill"] < 1.2]) + [(L, L)]
        for (a0, a1), (b0, b1) in zip(cuts, cuts[1:]):
            if b0 - a1 < 1e-3: continue
            A_, B_ = p + d * a1, p + d * b0
            poly = [A_ - nl, B_ - nl, B_ + nl, A_ + nl]
            sh.add(f'<polygon points="{pts_attr(map(P, poly))}" fill="{INK if w["ext"] else "#5a554d"}" stroke="none"/>')
        for o in w["openings"]:
            A_, B_ = p + d * o["s0"], p + d * o["s1"]
            if o["kind"] in ("window", "glazing", "aperture"):
                for off in ((-.5, .5) if o["kind"] != "aperture" else (-.5, .5)):
                    pass
                for f_ in (-.35, 0, .35):
                    a2, b2 = A_ + nl * 2 * f_, B_ + nl * 2 * f_
                    if o["kind"] == "aperture" and f_ == 0: continue
                    sh.add(f'<line x1="{P(a2)[0]:.2f}" y1="{P(a2)[1]:.2f}" x2="{P(b2)[0]:.2f}" y2="{P(b2)[1]:.2f}" stroke="{INK}" stroke-width="{.25 if f_ == 0 else .12}"/>')
            elif o["kind"] in ("door", "glass", "opening"):
                if o["kind"] == "door":
                    # leaf swings into the room on the left side of the wall
                    hinge = A_; leaf = hinge + np.array([-d[1], d[0]]) * (o["s1"] - o["s0"])
                    sh.add(f'<line x1="{P(hinge)[0]:.2f}" y1="{P(hinge)[1]:.2f}" x2="{P(leaf)[0]:.2f}" y2="{P(leaf)[1]:.2f}" stroke="{INK}" stroke-width=".2"/>')
                    r_ = (o["s1"] - o["s0"]) * k
                    sh.add(f'<path d="M {P(leaf)[0]:.2f} {P(leaf)[1]:.2f} A {r_:.2f} {r_:.2f} 0 0 {1 if True else 0} {P(B_)[0]:.2f} {P(B_)[1]:.2f}" fill="none" stroke="{GREY}" stroke-width=".12"/>')
                else:
                    sh.add(f'<line x1="{P(A_)[0]:.2f}" y1="{P(A_)[1]:.2f}" x2="{P(B_)[0]:.2f}" y2="{P(B_)[1]:.2f}" stroke="{INK}" stroke-width=".2" stroke-dasharray=".8 .5"/>')
    for x, y, r, z0, z1, m in D.cols:
        if (level == 0 and z0 < 1) or (level == 1 and z1 > 4):
            X, Y = P((x, y)); sh.add(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="{max(r * k, .5):.2f}" fill="{INK}"/>')
    for st in D.stairs:
        if LEVEL_Z.get(level, 0) - .1 <= st["z0"] <= LEVEL_Z.get(level, 0) + .1 or (level == 1 and st["z1"] > 3):
            a, b = np.array(st["a"]), np.array(st["b"]); d = (b - a) / st["n"]; nl = np.array([-d[1], d[0]]); nl = nl / np.linalg.norm(nl) * st["w"] / 2
            for i in range(st["n"] + 1):
                c = a + d * i; sh.add(f'<line x1="{P(c - nl)[0]:.2f}" y1="{P(c - nl)[1]:.2f}" x2="{P(c + nl)[0]:.2f}" y2="{P(c + nl)[1]:.2f}" stroke="{INK}" stroke-width=".12"/>')
            sh.add(f'<line x1="{P(a)[0]:.2f}" y1="{P(a)[1]:.2f}" x2="{P(b)[0]:.2f}" y2="{P(b)[1]:.2f}" stroke="{RED}" stroke-width=".15" marker-end="url(#arr)"/>')
    # labels
    for r in rooms:
        if r["kind"] in ("pool",): continue
        c = P(centroid(r["poly"])); a = area(r["poly"])
        sz = 2.6 if a > 30 else 2.0 if a > 8 else 1.6
        if a * k * k < 60: continue
        sh.text(c[0], c[1] - .6, r["name"], sz, "middle", "bold" if r["kind"] == "room" else "normal")
        sh.text(c[0], c[1] + sz * 1.05, f"{a:.1f} m²" + ("" if r["kind"] == "room" else " (outdoor)"), sz * .82, "middle", fill=GREY)
    # dimensions: overall
    R = np.array([p for r in rooms for p in r["poly"]]) if rooms else A
    rmn, rmx = R.min(0), R.max(0)
    dim(sh, P((rmn[0], rmn[1])), P((rmx[0], rmn[1])), 9, f"{(rmx[0] - rmn[0]) * 1000:.0f}")
    dim(sh, P((rmx[0], rmn[1])), P((rmx[0], rmx[1])), 9, f"{(rmx[1] - rmn[1]) * 1000:.0f}")
    # dimensions: per exterior wall chain along the front-most edge set (south)
    ys = rmn[1]; front = sorted({round(p[0], 3) for r in rooms for p in r["poly"] if abs(p[1] - ys) < .05})
    if 2 < len(front) < 12:
        for a, b in zip(front, front[1:]):
            if b - a > .6: dim(sh, P((a, ys)), P((b, ys)), 4.5, f"{(b - a) * 1000:.0f}", 1.8)
    # key radii
    for c in D.cons:
        if c[0] == "circle" and c[3]:
            X, Y = P(c[1]); r_ = c[2] * k
            sh.add(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="{r_:.2f}" fill="none" stroke="{RED}" stroke-width=".1" stroke-dasharray="2 1 .4 1"/>')
            ang = math.radians(-35 - 20 * (D.cons.index(c) % 3))
            ex, ey = X + r_ * math.cos(ang), Y + r_ * math.sin(ang)
            sh.add(f'<line x1="{X:.2f}" y1="{Y:.2f}" x2="{ex:.2f}" y2="{ey:.2f}" stroke="{RED}" stroke-width=".15"/>')
            sh.text(ex + 1, ey, f"R {c[2] * 1000:.0f}", 1.9, fill=RED)
    # north arrow + scale bar
    nx, ny = x0 + wmm - 12, y0 + 12
    sh.add(f'<circle cx="{nx}" cy="{ny}" r="5" fill="none" stroke="{INK}" stroke-width=".2"/><path d="M {nx} {ny - 6} L {nx - 2} {ny + 3} L {nx} {ny + 1.5} L {nx + 2} {ny + 3} Z" fill="{INK}"/>')
    sh.text(nx, ny - 7, "N", 2.5, "middle", "bold")
    bar = 10 if s <= 200 else 20 if s <= 500 else 50 if s <= 1000 else 100
    bx, by = x0 + 6, y0 + hmm - 6
    for i in range(5):
        sh.add(f'<rect x="{bx + i * bar * k / 5:.2f}" y="{by:.2f}" width="{bar * k / 5:.2f}" height="1.2" fill="{INK if i % 2 == 0 else "#fff"}" stroke="{INK}" stroke-width=".1"/>')
    sh.text(bx, by - 1.2, "0", 1.8); sh.text(bx + bar * k, by - 1.2, f"{bar} m", 1.8, "middle")
    sh.text(x0 + 6, y0 + 6, title or f"PLAN, LEVEL {level}  (FFL +{LEVEL_Z[level]:.2f})   1:{s}", 3.2, weight="bold")
    return s, P


# ------------------------------------------------------------------ section from the model
def slice_mesh(M, y0, objects_keep):
    P, N, UV, T, O = M.arrays()
    keep = np.array([objects_keep(M.objects[o]) for o in range(len(M.objects))])
    sel = keep[O]
    tri = P[T[sel, :3]]; mats = T[sel, 3]
    d = tri[:, :, 1] - y0
    segs = []
    for t, dd, m in zip(tri, d, mats):
        s = np.sign(dd)
        if (s > 0).all() or (s < 0).all(): continue
        pts = []
        for i in range(3):
            a, b = i, (i + 1) % 3
            if dd[a] == 0: pts.append(t[a])
            if dd[a] * dd[b] < 0:
                u = dd[a] / (dd[a] - dd[b]); pts.append(t[a] + (t[b] - t[a]) * u)
        if len(pts) >= 2: segs.append((pts[0][[0, 2]], pts[1][[0, 2]], MAT_KEYS[m]))
    return segs


def draw_section(sh, D, M, x0, y0, wmm, hmm, ycut=None, title=None, scale=None):
    keep = lambda o: o.get("bm_component") in ("wall", "floor", "roof", "column", "stair", "pool", "terrace", "detail")
    (bx0, by0), (bx1, by1) = D.footprint_bbox()
    ycut = ycut if ycut is not None else (by0 + by1) / 2 + .01
    segs = slice_mesh(M, ycut, keep)
    if not segs: return None
    X = np.array([p for s in segs for p in (s[0], s[1])])
    xmn, xmx = X[:, 0].min() - 2, X[:, 0].max() + 2; zmn, zmx = min(-1.5, X[:, 1].min()), X[:, 1].max() + 1.5
    s = scale or pick_scale(max((xmx - xmn) / wmm, (zmx - zmn) / (hmm - 14)) * 1000 * 1.0, 1000)
    k = 1000 / s
    def P(x, z): return (x0 + wmm / 2 + (x - (xmn + xmx) / 2) * k, y0 + hmm - 8 - (z - zmn) * k)
    # ground
    gx0, gx1 = P(xmn - 3, -.15), P(xmx + 3, -.15)
    sh.add(f'<line x1="{gx0[0]:.2f}" y1="{gx0[1]:.2f}" x2="{gx1[0]:.2f}" y2="{gx1[1]:.2f}" stroke="{INK}" stroke-width=".5"/>')
    col = {"glass": "#5c8796", "water": "#5c8796", "zinc": INK, "sedum": "#5a7a3a", "cedar": "#7a4a22", "glulam": "#7a4a22"}
    for a, b, m in segs:
        w = .45 if m in ("rammed_earth", "limestone", "lime", "cob", "sedum", "zinc", "copper", "terracotta", "oak_floor", "travertine") else .25
        sh.add(f'<line x1="{P(*a)[0]:.2f}" y1="{P(*a)[1]:.2f}" x2="{P(*b)[0]:.2f}" y2="{P(*b)[1]:.2f}" stroke="{col.get(m, INK)}" stroke-width="{w}" stroke-linecap="round"/>')
    # levels
    hz = D.max_height(); lv = sorted({0.0} | {LEVEL_Z[r["level"]] for r in D.rooms})
    marks = [(z, f"FFL +{z:.2f}") for z in lv] + [(hz, f"TOP +{hz:.2f}")]
    for z, lab in marks:
        a, b = P(xmx + .5, z), P(xmx + 4, z)
        sh.add(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="{RED}" stroke-width=".15"/><path d="M {b[0]:.2f} {b[1]:.2f} l -1 -1.4 l 2 0 z" fill="{RED}"/>')
        sh.text(b[0] + 1.5, b[1] + .8, lab, 1.9, fill=RED)
    dim(sh, P(xmn + 1, -.15), P(xmn + 1, hz), 6, f"{(hz + .15) * 1000:.0f}", 1.9)
    sh.text(x0 + 2, y0 + 5, title or f"SECTION A-A (cut at y = {ycut:.2f} m, looking north)   1:{s}", 3.0, weight="bold")
    return s


def draw_construction(sh, D, x0, y0, wmm, hmm):
    pts = []
    for c in D.cons:
        if c[0] == "circle": pts += [(c[1][0] - c[2], c[1][1] - c[2]), (c[1][0] + c[2], c[1][1] + c[2])]
        elif c[0] == "poly": pts += list(c[1])
        else: pts += [c[1], c[2]]
    if not pts: return
    A = np.array(pts); mn, mx = A.min(0), A.max(0); k = min(wmm / (mx - mn)[0], (hmm - 8) / (mx - mn)[1]) * .9
    def P(p): return (x0 + wmm / 2 + (p[0] - (mn[0] + mx[0]) / 2) * k, y0 + 4 + (hmm - 4) / 2 - (p[1] - (mn[1] + mx[1]) / 2) * k)
    for c in D.cons:
        if c[0] == "circle":
            X, Y = P(c[1]); sh.add(f'<circle cx="{X:.2f}" cy="{Y:.2f}" r="{c[2] * k:.2f}" fill="none" stroke="{RED}" stroke-width=".18"/>')
        elif c[0] == "poly":
            tag = "polygon" if c[2] else "polyline"
            sh.add(f'<{tag} points="{pts_attr(map(P, c[1]))}" fill="none" stroke="{INK}" stroke-width=".15"/>')
        else:
            a, b = P(c[1]), P(c[2]); sh.add(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="{GREY}" stroke-width=".12"/>')
    sh.text(x0, y0 + 2, "SETTING-OUT GEOMETRY (peg and cord)", 2.6, weight="bold")


def image(sh, href, x, y, w, h, label=None):
    sh.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" xlink:href="{E(href)}"/>')
    sh.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width=".2"/>')
    if label: sh.add(f'<rect x="{x}" y="{y + h - 6}" width="{len(label) * 1.25 + 4}" height="6" fill="#fff" opacity=".85"/>'); sh.text(x + 2, y + h - 1.8, label, 2.3)


def elevation_overlay(sh, D, x, y, w, h, ext, title):
    """Dimensions over the orthographic render. ext = (xmin, xmax, zmin, zmax) of the image in metres."""
    xmn, xmx, zmn, zmx = ext; k = w / (xmx - xmn)
    def P(X, Z): return (x + (X - xmn) * k, y + h - (Z - zmn) * k)
    (bx0, _), (bx1, _) = D.footprint_bbox(); hz = D.max_height()
    dim(sh, P(bx0, zmn + .2), P(bx1, zmn + .2), -5, f"{(bx1 - bx0) * 1000:.0f}", 1.9)
    for z, lab in ((0.0, "FFL ±0.00"), (hz, f"TOP +{hz:.2f}")):
        a = P(bx1 + .3, z); sh.add(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{a[0] + 8:.2f}" y2="{a[1]:.2f}" stroke="{RED}" stroke-width=".15"/>'); sh.text(a[0] + 9, a[1] + .8, lab, 1.9, fill=RED)
    sh.text(x + 2, y + 5, title, 3.0, weight="bold")


# ------------------------------------------------------------------ DXF
def plan_dxf(D, PD, path):
    X = DXF()
    for n, c in (("A-WALL", 7), ("A-WALL-INT", 8), ("A-GLAZ", 4), ("A-DOOR", 3), ("A-ROOM", 9), ("A-ANNO", 2), ("A-ROOF", 8), ("A-COLS", 7),
                 ("L-POOL", 5), ("L-PLNT", 3), ("L-PAVE", 8), ("G-CONS", 1), ("A-WALL-L1", 6), ("A-ROOM-L1", 9)):
        X.layer(n, c)
    for r in D.rooms:
        lay = "A-ROOM" if r["level"] == 0 else "A-ROOM-L1"
        X.poly(r["poly"], lay); c = centroid(r["poly"]); X.text(c, .25, f'{r["id"]} {r["name"]} {area(r["poly"]):.1f} m2 L{r["level"]}', "A-ANNO")
    for w in PD["walls"]:
        p, q = np.array(w["p"]), np.array(w["q"]); L = np.linalg.norm(q - p); d = (q - p) / L; nl = np.array([-d[1], d[0]]) * w["t"] / 2
        lay = ("A-WALL" if w["ext"] else "A-WALL-INT") if w["level"] == 0 else "A-WALL-L1"
        cuts = [(0, 0)] + sorted([(o["s0"], o["s1"]) for o in w["openings"] if o["kind"] != "clerestory" and o["sill"] < 1.2]) + [(L, L)]
        for (a0, a1), (b0, b1) in zip(cuts, cuts[1:]):
            if b0 - a1 > 1e-3: X.poly([tuple(p + d * a1 - nl), tuple(p + d * b0 - nl), tuple(p + d * b0 + nl), tuple(p + d * a1 + nl)], lay)
        for o in w["openings"]:
            A_, B_ = p + d * o["s0"], p + d * o["s1"]
            if o["kind"] in ("window", "glazing", "aperture", "clerestory"): X.line(tuple(A_), tuple(B_), "A-GLAZ")
            else:
                leaf = A_ + np.array([-d[1], d[0]]) * (o["s1"] - o["s0"]); X.line(tuple(A_), tuple(leaf), "A-DOOR")
    for x, y, r, z0, z1, m in D.cols: X.circle((x, y), r, "A-COLS")
    for rf in D.roofs:
        for f in rf.get("facets", []): X.poly([q[:2] for q in f], "A-ROOF")
        if rf["kind"] == "dome": X.circle((rf["cx"], rf["cy"]), rf["r"], "A-ROOF")
    for poly, d in D.pools: X.poly(poly, "L-POOL")
    for poly, k in D.gardens: X.poly(poly, "L-PLNT")
    for poly, m, z in D.terraces: X.poly(poly, "L-PAVE")
    for x, y, h, k in D.trees: X.circle((x, y), h * .38, "L-PLNT")
    for c in D.cons:
        if c[0] == "circle": X.circle(c[1], c[2], "G-CONS")
        elif c[0] == "poly": X.poly(c[1], "G-CONS", c[2])
        else: X.line(c[1], c[2], "G-CONS")
    X.save(path)
