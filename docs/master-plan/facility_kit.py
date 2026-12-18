"""V46-A facility kit: concept plans, openings, elevations, massing and checks for program buildings.

Shared by phase1_massing_v46.py (task A5) and phase2_designs_v46.py (task A4). Blender-free and
dependency-light (numpy; matplotlib only for review sheets). It does NOT replace the Oak generator or
bmprod: it turns an approved-for-review room schedule into a rectangular concept plan that Codex can
rebuild, and it checks that plan.

Frames
  building local : metres, Z up, origin at the footprint centre, +X along the length, front facade at
                   y = -D/2 facing -Y ("front"). glTF (Y up) = (x, z, -y).
  package local  : metres, Z up, origin at the package datum; each building has (x, y, rot_deg) with
                   rot_deg in {0, 90, 180, 270}. Nothing here is a parcel or geographic placement.

Layout grammar (per level): a building is a W x D rectangle cut into STRIPS along X. A strip has a width
w and a stack of rooms along Y (front to back), room depth = area / w. Doors are explicit design intent:
(room, room) puts a door on the shared wall; (room, "ext:front|back|left|right") puts it on the facade.

Checks (all fail closed, reported per building):
  area      plan area of every room equals its schedule within AREA_TOL; level gross recomputed
  dims      every habitable/occupied room has a minimum dimension >= MIN_DIM (accessible turning)
  doors     every door fits its wall with 0.3 m returns; clear width >= its class minimum
  approach  a 1.5 x 1.5 m clear zone on both sides of every door lies inside the room it serves
  reach     every room on every level is reachable from an exterior door (stairs/lift join levels)
  step-free every ground-level room is reachable without a stair from the accessible entrance
"""
from __future__ import annotations
import json, math
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np

AREA_TOL = 0.03
MIN_DIM = 1.525          # 60 in turning circle (ADA 304.3 / CBC 11B-304.3), concept objective only
DOOR_MIN = {"standard": 0.915, "accessible": 0.915, "public": 1.83, "double": 1.83, "vehicle": 3.6, "barn": 4.5, "stall": 1.22, "open": 1.2, "aisle": 3.0}
APPROACH = 1.5
RETURN = 0.3
EXT = ("ext:front", "ext:back", "ext:left", "ext:right")


@dataclass
class Room:
    id: str
    name: str
    area: float           # schedule area, m2
    kind: str = "room"    # room | circulation | service | stair | lift | wet | cold | open
    note: str = ""
    rect: tuple = None    # (x0, y0, x1, y1) after layout
    level: int = 0


@dataclass
class Building:
    id: str
    name: str
    depth: float
    strips: list                      # per level: [[(width or None, [Room...]), ...], ...]
    doors: list                       # (room_a, room_b_or_ext, class, leaf, note)
    roof: str = "gable"               # gable | shed | flat | vault | butterfly | dome | none
    floor_to_floor: float = 3.4
    eave: float = None
    ridge: float = None
    pos: tuple = (0.0, 0.0, 0)        # package local x, y, rot_deg
    materials: list = field(default_factory=list)
    porch: list = field(default_factory=list)   # (side, length, depth, note): covered, not enclosed
    open_structures: list = field(default_factory=list)  # (name, w, d, dx, dy, note): roofs without walls
    use: str = ""
    glazing: str = "punched"          # punched | clerestory | full | none
    walls: bool = True                # False: platform, posts and roof only (open shelters)


def layout(b: Building):
    """Assign rectangles. Strip width = sum(area)/depth unless given; rooms stacked front to back."""
    levels = []
    for li, strips in enumerate(b.strips):
        widths = [w if w else sum(r.area for r in rooms) / b.depth for w, rooms in strips]
        W = sum(widths); x = -W / 2; out = []
        for w, (_, rooms) in zip(widths, strips):
            y = -b.depth / 2; tot = sum(r.area for r in rooms)
            for r in rooms:
                d = b.depth * r.area / tot if tot else b.depth
                r.rect = (round(x, 4), round(y, 4), round(x + w, 4), round(y + d, 4)); r.level = li; y += d; out.append(r)
            x += w
        levels.append({"W": W, "rooms": out})
    b.W = max(l["W"] for l in levels); b.levels = levels
    b.eave = b.eave or b.floor_to_floor * len(levels) - 0.2
    b.ridge = b.ridge or (b.eave + (b.depth / 2) * 0.42 if b.roof == "gable" else b.eave + (b.depth * 0.25 if b.roof in ("shed", "vault") else 0.4))
    return b


def rooms_of(b):
    return {r.id: r for l in b.levels for r in l["rooms"]}


def _shared(a, c):
    """Shared wall segment between two axis-aligned rects -> (axis, coord, lo, hi) or None."""
    ax0, ay0, ax1, ay1 = a; cx0, cy0, cx1, cy1 = c; e = 1e-3
    for (p, q) in ((ax1, cx0), (ax0, cx1)):
        if abs(p - q) < e:
            lo, hi = max(ay0, cy0), min(ay1, cy1)
            if hi - lo > e: return ("x", p, lo, hi)
    for (p, q) in ((ay1, cy0), (ay0, cy1)):
        if abs(p - q) < e:
            lo, hi = max(ax0, cx0), min(ax1, cx1)
            if hi - lo > e: return ("y", p, lo, hi)
    return None


def place_doors(b):
    R = rooms_of(b); W, D = b.W, b.depth; out, errs = [], []
    for k, door in enumerate(b.doors):
        a, t, cls, leaf, note = door[:5]; pos = door[5] if len(door) > 5 else 0.5
        ra = R[a]; w = DOOR_MIN[cls]; did = f"{b.id}:D{k + 1:02d}"
        if t in EXT:
            x0, y0, x1, y1 = ra.rect
            seg = {"ext:front": ("y", y0, x0, x1, (0, -1)), "ext:back": ("y", y1, x0, x1, (0, 1)),
                   "ext:left": ("x", x0, y0, y1, (-1, 0)), "ext:right": ("x", x1, y0, y1, (1, 0))}[t]
            axis, c, lo, hi, n = seg
            onfacade = {"ext:front": abs(y0 + D / 2) < 1e-3, "ext:back": abs(y1 - D / 2) < 1e-3,
                        "ext:left": abs(x0 + W / 2) < 1e-3, "ext:right": abs(x1 - W / 2) < 1e-3}[t]
            if not onfacade: errs.append(f"{did}: {a} does not touch {t}")
        else:
            s = _shared(ra.rect, R[t].rect)
            if s is None or R[t].level != ra.level: errs.append(f"{did}: {a} and {t} share no wall"); continue
            axis, c, lo, hi = s
            # normal points from a into t
            n = (1 if R[t].rect[0] >= ra.rect[2] - 1e-3 else -1, 0) if axis == "x" else (0, 1 if R[t].rect[1] >= ra.rect[3] - 1e-3 else -1)
        L = hi - lo; mid = lo + pos * L
        if min(mid - lo, hi - mid) < w / 2 + RETURN - 1e-6: errs.append(f"{did}: wall {L:.2f} m < door {w} + returns")
        at = [c, mid] if axis == "x" else [mid, c]
        out.append({"id": did, "between": [a, t], "class": cls, "leaf": leaf, "clear_width_m": w,
                    "clear_height_m": 2.1 if cls not in ("vehicle", "barn") else 4.3, "at_xy": [round(at[0], 3), round(at[1], 3)],
                    "normal": [n[0], n[1]], "level": ra.level, "note": note})
    b.door_list = out
    return errs


def check(b, schedule=None):
    """Run every check; returns (report, errors)."""
    errs = []; R = rooms_of(b)
    for r in R.values():
        x0, y0, x1, y1 = r.rect; a = (x1 - x0) * (y1 - y0)
        if r.area and abs(a / r.area - 1) > AREA_TOL: errs.append(f"{b.id}/{r.id}: plan {a:.1f} vs schedule {r.area}")
        if r.kind == "void": continue
        if r.kind not in ("open",) and min(x1 - x0, y1 - y0) < MIN_DIM: errs.append(f"{b.id}/{r.id}: min dimension {min(x1 - x0, y1 - y0):.2f} < {MIN_DIM}")
    errs += place_doors(b)
    for d in b.door_list:
        for side, rid in ((-1, d["between"][0]), (1, d["between"][1])):
            if rid in EXT: continue
            x0, y0, x1, y1 = R[rid].rect; n = d["normal"]; s = side * -1 if rid == d["between"][0] else 1
            # zone in the room: from the wall APPROACH deep, APPROACH wide
            if n[0]: ok = (x1 - x0) >= APPROACH - 1e-6 and (y1 - y0) >= APPROACH - 1e-6
            else: ok = (y1 - y0) >= APPROACH - 1e-6 and (x1 - x0) >= APPROACH - 1e-6
            if not ok and R[rid].kind not in ("stair",): errs.append(f"{d['id']}: no {APPROACH} m approach zone in {rid}")
    # reachability
    adj = {k: set() for k in R}; ext = set(); acc_ext = set(); step = {k: set() for k in R}
    for d in b.door_list:
        a, t = d["between"]
        if t in EXT:
            ext.add(a)
            if d["class"] in ("accessible", "public", "double", "barn", "vehicle", "open", "aisle") or d["leaf"] == "none": acc_ext.add(a)
        else: adj[a].add(t); adj[t].add(a); step[a].add(t); step[t].add(a)
    stairs = [r for r in R.values() if r.kind in ("stair", "lift")]
    for s in stairs:
        for o in stairs:
            if o is not s and o.name == s.name and o.level != s.level:
                adj[s.id].add(o.id)
                if s.kind == "lift": step[s.id].add(o.id)
    def bfs(start, g):
        seen = set(start); q = list(start)
        while q:
            u = q.pop()
            for v in g[u]:
                if v not in seen: seen.add(v); q.append(v)
        return seen
    reach = bfs(ext, adj); unreached = sorted(k for k in set(R) - reach if R[k].kind != "void")
    if unreached: errs.append(f"{b.id}: unreachable {unreached}")
    sf = bfs(acc_ext, step); ground_not_sf = sorted(r.id for r in R.values() if r.level == 0 and r.id not in sf and r.kind not in ("open", "void"))
    if not acc_ext: errs.append(f"{b.id}: no accessible entrance")
    if ground_not_sf: errs.append(f"{b.id}: ground rooms not step-free {ground_not_sf}")
    upper_sf = sorted(r.id for r in R.values() if r.level > 0 and r.id in sf)
    gross = [round(l["W"] * b.depth, 1) for l in b.levels]
    named = [round(sum(r.area for r in l["rooms"] if r.kind != "void"), 1) for l in b.levels]
    rep = {"W_m": round(b.W, 2), "D_m": b.depth, "levels": len(b.levels), "gross_m2_by_level": gross, "schedule_m2_by_level": named,
           "exterior_doors": len([d for d in b.door_list if d["between"][1] in EXT]), "doors": len(b.door_list),
           "unreachable": unreached, "ground_step_free": not ground_not_sf, "upper_step_free_rooms": upper_sf, "ok": not errs}
    return rep, errs


def openings(b):
    """Concept windows: one per exterior wall of each occupied room (doors listed separately)."""
    W, D = b.W, b.depth; win = []
    for r in rooms_of(b).values():
        if r.kind in ("stair", "lift", "cold", "service", "wet", "void") or b.glazing == "none": continue
        x0, y0, x1, y1 = r.rect; z = r.level * b.floor_to_floor
        for side, on, L, c in (("front", abs(y0 + D / 2) < 1e-3, x1 - x0, (x0 + x1) / 2), ("back", abs(y1 - D / 2) < 1e-3, x1 - x0, (x0 + x1) / 2),
                               ("left", abs(x0 + W / 2) < 1e-3, y1 - y0, (y0 + y1) / 2), ("right", abs(x1 - W / 2) < 1e-3, y1 - y0, (y0 + y1) / 2)):
            if not on: continue
            if b.glazing == "full": w, sill, head = L - 0.4, 0.0, b.eave - 0.3
            elif b.glazing == "clerestory": w, sill, head = min(L * .6, 6.0), 2.4, min(3.2, b.floor_to_floor - .2)
            else: w, sill, head = min(L * .4, 2.4), 0.9, 2.4
            if w < 0.6: continue
            win.append({"room": r.id, "facade": side, "centre": round(c, 2), "width_m": round(w, 2), "sill_m": round(z + sill, 2), "head_m": round(z + head, 2)})
    return win


# ------------------------------------------------------------------ geometry
def _rot(x, y, deg):
    t = math.radians(deg); return x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)


def massing_tris(b):
    """Triangles in PACKAGE local frame, by part kind."""
    px, py, rd = b.pos; W, D = b.W, b.depth; parts = []
    def P(x, y, z): xx, yy = _rot(x, y, rd); return [px + xx, py + yy, z]
    def box(x0, y0, x1, y1, z0, z1, kind, top=True):
        c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; T = []
        for i in range(4):
            (ax, ay), (bx, by) = c[i], c[(i + 1) % 4]
            T += [[P(ax, ay, z0), P(bx, by, z0), P(bx, by, z1)], [P(ax, ay, z0), P(bx, by, z1), P(ax, ay, z1)]]
        if top: T += [[P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1)], [P(x0, y0, z1), P(x1, y1, z1), P(x0, y1, z1)]]
        T += [[P(x0, y0, z0), P(x1, y1, z0), P(x1, y0, z0)], [P(x0, y0, z0), P(x0, y1, z0), P(x1, y1, z0)]]
        parts.append((kind, T))
    for l in b.levels:  # upper levels may be shorter: use their own W
        pass
    for li, l in enumerate(b.levels):
        Wl = l["W"]; z0 = li * b.floor_to_floor; z1 = b.eave if li == len(b.levels) - 1 else (li + 1) * b.floor_to_floor
        x0 = -W / 2
        if b.walls: box(x0, -D / 2, x0 + Wl, D / 2, z0, z1, "greenhouse" if b.glazing == "full" else "wall", top=(b.roof == "flat" or li < len(b.levels) - 1))
        else:
            box(x0, -D / 2, x0 + Wl, D / 2, -.3, 0.05, "platform")
            for cx in (x0 + .2, x0 + Wl - .2):
                for cy in (-D / 2 + .2, D / 2 - .2): box(cx - .1, cy - .1, cx + .1, cy + .1, 0.05, z1, "post")
    e, r = b.eave, b.ridge; T = []
    if b.roof in ("gable", "vault", "butterfly", "shed"):
        o = 0.6  # overhang
        if b.roof == "gable": prof = [(-D / 2 - o, e - .25), (0, r), (D / 2 + o, e - .25)]
        elif b.roof == "shed": prof = [(-D / 2 - o, r), (D / 2 + o, e - .25)]
        elif b.roof == "butterfly": prof = [(-D / 2 - o, r), (0, e - .1), (D / 2 + o, r)]
        else: prof = [(D / 2 * math.cos(t), e + (r - e) * math.sin(t)) for t in np.linspace(math.pi, 0, 9)]
        xa, xb = -W / 2 - o, W / 2 + o
        for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]):
            T += [[P(xa, ya, za), P(xb, ya, za), P(xb, yb, zb)], [P(xa, ya, za), P(xb, yb, zb), P(xa, yb, zb)]]
        for x in (-W / 2, W / 2):  # gable ends
            for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]):
                if b.roof == "vault": T += [[P(x, ya, e), P(x, yb, e), P(x, yb, zb)], [P(x, ya, e), P(x, yb, zb), P(x, ya, za)]]
                else: T += [[P(x, max(ya, -D / 2), e), P(x, min(yb, D / 2), e), P(x, min(yb, D / 2), zb if abs(yb) <= D / 2 else e)]]
        parts.append(("roof", T))
    elif b.roof == "dome":
        n = 16; R0 = min(W, D) / 2; T = []
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            for j in range(4):
                p0, p1 = math.pi / 2 * j / 4, math.pi / 2 * (j + 1) / 4
                q = lambda a, p: P(R0 * math.cos(p) * math.cos(a), R0 * math.cos(p) * math.sin(a), e + (r - e) * math.sin(p))
                T += [[q(a0, p0), q(a1, p0), q(a1, p1)], [q(a0, p0), q(a1, p1), q(a0, p1)]]
        parts.append(("roof", T))
    for side, L, dd, _ in b.porch:
        y = -D / 2 if side == "front" else D / 2; s = -1 if side == "front" else 1
        box(-L / 2, min(y, y + s * dd), L / 2, max(y, y + s * dd), b.floor_to_floor - .35, b.floor_to_floor - .15, "porch")
        for x in np.linspace(-L / 2 + .2, L / 2 - .2, max(2, int(L / 3) + 1)): box(x - .1, y + s * dd - .1 - (0 if s > 0 else -.2), x + .1, y + s * dd + .1 - (0 if s > 0 else -.2), 0, b.floor_to_floor - .35, "post")
    for name, w, d, dx, dy, _ in b.open_structures:
        box(dx - w / 2, dy - d / 2, dx + w / 2, dy + d / 2, 2.8, 3.0, "porch")
        for cx, cy in ((dx - w / 2 + .2, dy - d / 2 + .2), (dx + w / 2 - .2, dy - d / 2 + .2), (dx - w / 2 + .2, dy + d / 2 - .2), (dx + w / 2 - .2, dy + d / 2 - .2)):
            box(cx - .12, cy - .12, cx + .12, cy + .12, 0, 2.8, "post")
    return parts


def write_obj(path, buildings, header):
    vi = 1
    with open(path, "w") as f:
        f.write(f"# {header}\n# concept massing, Z up, metres, package local frame; not a parcel placement\n")
        for b in buildings:
            for kind, T in massing_tris(b):
                T = np.asarray(T).reshape(-1, 3, 3)
                f.write(f"o {b.id.split('/')[-1]}.{kind}\n")
                f.write("".join("v %.3f %.3f %.3f\n" % tuple(v) for v in T.reshape(-1, 3)))
                f.write("".join("f %d %d %d\n" % (vi + 3 * k, vi + 3 * k + 1, vi + 3 * k + 2) for k in range(len(T)))); vi += 3 * len(T)


def footprint(b, pad=0.0):
    px, py, rd = b.pos; W, D = b.W + 2 * pad, b.depth + 2 * pad
    extra = max([dd for _, _, dd, _ in b.porch] or [0])
    pts = [(-W / 2, -D / 2 - (extra if any(p[0] == "front" for p in b.porch) else 0)), (W / 2, -D / 2 - (extra if any(p[0] == "front" for p in b.porch) else 0)),
           (W / 2, D / 2 + (extra if any(p[0] == "back" for p in b.porch) else 0)), (-W / 2, D / 2 + (extra if any(p[0] == "back" for p in b.porch) else 0))]
    return [[round(px + _rot(x, y, rd)[0], 2), round(py + _rot(x, y, rd)[1], 2)] for x, y in pts]


def to_record(b, rep):
    R = rooms_of(b)
    return {"id": b.id, "name": b.name, "use": b.use, "frame": "building local: m, Z up, origin footprint centre, front = -Y; glTF = (x, z, -y)",
            "package_position": {"x": b.pos[0], "y": b.pos[1], "rot_deg": b.pos[2]},
            "exterior_m": {"length_W": round(b.W, 2), "depth_D": b.depth, "eave": round(b.eave, 2), "ridge": round(b.ridge, 2), "floor_to_floor": b.floor_to_floor},
            "roof": b.roof, "glazing": b.glazing, "materials": b.materials,
            "rooms": [{"id": r.id, "name": r.name, "kind": r.kind, "level": r.level, "area_m2": r.area,
                       "rect_m": [round(v, 3) for v in r.rect], "plan_area_m2": round((r.rect[2] - r.rect[0]) * (r.rect[3] - r.rect[1]), 2), "note": r.note} for r in R.values()],
            "doors": b.door_list, "windows": openings(b),
            "covered_not_enclosed": [{"side": s, "length_m": L, "depth_m": d, "area_m2": round(L * d, 1), "note": n} for s, L, d, n in b.porch] +
                                    [{"name": n, "w_m": w, "d_m": d, "at": [dx, dy], "area_m2": round(w * d, 1), "note": nt} for n, w, d, dx, dy, nt in b.open_structures],
            "footprint_package_xy": footprint(b), "checks": rep}


def sheet(path, title, buildings, cols=None):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    n = sum(len(b.levels) + 1 for b in buildings); cols = cols or min(4, n); rows = math.ceil(n / cols)
    fig, axs = plt.subplots(rows, cols, figsize=(4.2 * cols, 3.9 * rows)); axs = np.atleast_1d(axs).ravel(); k = 0
    colour = {"void": "#ffffff", "room": "#efe4cf", "circulation": "#e2e2dc", "service": "#d8d2c4", "stair": "#c9bfae", "lift": "#c9bfae", "wet": "#cfe0e3", "cold": "#d5e6f0", "open": "#f6f2e8"}
    for b in buildings:
        for li, l in enumerate(b.levels):
            ax = axs[k]; k += 1
            for r in l["rooms"]:
                x0, y0, x1, y1 = r.rect
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=colour.get(r.kind, "#eee"), ec="#333", lw=1.2))
                ax.text((x0 + x1) / 2, (y0 + y1) / 2, f"{r.name[:22]}\n{r.area:g} m²", ha="center", va="center", fontsize=6)
            for _, L, d, _ in b.porch: pass
            for d in b.door_list:
                if d["level"] != li: continue
                x, y = d["at_xy"]; w = d["clear_width_m"]; n = d["normal"]
                if n[0]: ax.plot([x, x], [y - w / 2, y + w / 2], color="#b5452a", lw=3)
                else: ax.plot([x - w / 2, x + w / 2], [y, y], color="#b5452a", lw=3)
                ax.annotate("", (x + n[0] * .9, y + n[1] * .9), (x, y), arrowprops=dict(arrowstyle="->", color="#b5452a", lw=.7))
            ax.set_aspect("equal"); ax.set_xlim(-b.W / 2 - 2, b.W / 2 + 2); ax.set_ylim(-b.depth / 2 - 3, b.depth / 2 + 2)
            ax.set_title(f"{b.name} — L{li}\n{b.W:.1f} × {b.depth:.1f} m", fontsize=8); ax.tick_params(labelsize=6)
            ax.text(0, -b.depth / 2 - 2.2, "front ↓", ha="center", fontsize=6, color="#666")
        ax = axs[k]; k += 1  # front elevation
        ax.add_patch(Rectangle((-b.W / 2, 0), b.W, b.eave, fc="#e9dcc3", ec="#333"))
        if b.roof == "gable": ax.plot([-b.W / 2 - .6, b.W / 2 + .6], [b.eave, b.eave], color="#555"); ax.text(0, b.ridge + .2, f"ridge {b.ridge:.1f}", ha="center", fontsize=6)
        if b.roof in ("gable",): ax.add_patch(Rectangle((-b.W / 2 - .6, b.eave - .1), b.W + 1.2, (b.ridge - b.eave), fc="#8a7f72", ec="#333", alpha=.6))
        elif b.roof in ("vault", "dome", "shed", "butterfly"): ax.add_patch(Rectangle((-b.W / 2 - .6, b.eave), b.W + 1.2, b.ridge - b.eave, fc="#8a7f72", ec="#333", alpha=.6))
        for w in openings(b):
            if w["facade"] == "front": ax.add_patch(Rectangle((w["centre"] - w["width_m"] / 2, w["sill_m"]), w["width_m"], w["head_m"] - w["sill_m"], fc="#a9c6c9", ec="#333", lw=.6))
        for d in b.door_list:
            if d["between"][1] == "ext:front":
                x = d["at_xy"][0] + d["level"] * 0; z = d["level"] * b.floor_to_floor
                ax.add_patch(Rectangle((x - d["clear_width_m"] / 2, z), d["clear_width_m"], d["clear_height_m"], fc="#6b5a48", ec="#333", lw=.6))
        ax.axhline(0, color="#333", lw=1); ax.set_aspect("equal"); ax.set_xlim(-b.W / 2 - 2, b.W / 2 + 2); ax.set_ylim(-1, max(b.ridge + 1.5, 6))
        ax.set_title(f"{b.name} — front elevation (eave {b.eave:.1f} m)", fontsize=8); ax.tick_params(labelsize=6)
    for a in axs[k:]: a.set_axis_off()
    fig.suptitle(title, fontsize=11); fig.tight_layout(); fig.savefig(path, dpi=80); plt.close(fig)


# ------------------------------------------------------------------ experience / education / placement helpers
TOPICS = json.loads((Path(__file__).resolve().parent / "education-topics-v46.json").read_text())["topics"] if (Path(__file__).resolve().parent / "education-topics-v46.json").exists() else []
TOPIC_IDS = {t["id"] for t in TOPICS}


def placement(buildings, slope_max_pct, ground, access, restrictions, landscape, fire_ring_m=30.5):
    xs = [p[0] for b in buildings for p in footprint(b)]; ys = [p[1] for b in buildings for p in footprint(b)]
    bb = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]
    return {"frame": "package local, m, Z up; NOT georeferenced", "footprint_bbox_m": bb,
            "pad_bbox_m": [bb[0] - 3, bb[1] - 3, bb[2] + 3, bb[3] + 3],
            "building_footprint_m2": round(sum(b.W * b.depth for b in buildings), 1),
            "defensible_space": f"Zone 0 0-1.5 m non-combustible, Zone 1 to 9 m, Zone 2 to {fire_ring_m} m (100 ft) from each structure",
            "fire_ring_bbox_m": [bb[0] - fire_ring_m, bb[1] - fire_ring_m, bb[2] + fire_ring_m, bb[3] + fire_ring_m],
            "ground_contact": ground, "max_pad_slope_pct": slope_max_pct, "accessible_route_max_running_slope_pct": 5.0,
            "ramp_max_slope_pct": 8.33, "access": access, "outdoor_circulation": "accessible route from parking to every entrance; see experience.routes",
            "landscape_assumptions": landscape, "placement_restrictions": restrictions,
            "status": "no site placement; parcel, acreage, water, wildfire, geotechnical and entitlement items remain open"}


def to_pkg(b, x, y):
    xx, yy = _rot(x, y, b.pos[2]); return [round(b.pos[0] + xx, 2), round(b.pos[1] + yy, 2)]


def experience(buildings, arrival_xy, arrival_sequence, landmarks, interactions, education, storytelling, camera_labels=(), lighting=""):
    """Design-side requirements for the existing Lemuria Worlds consumers (bm-arch-handoff/1 'experience' block).
    Coordinates are package local (m, Z up). Nothing here is a game system: anchors are hints for the owners."""
    errs = []; ent, routes, cams, conns, stairs, ia, ed = [], [], [], [], [], [], []
    byroom = {r.id: (b, r) for b in buildings for r in rooms_of(b).values()}
    for b in buildings:
        exts = [d for d in b.door_list if d["between"][1] in EXT]
        main = next((d for d in exts if d["class"] in ("public", "double", "accessible", "open", "aisle", "barn")), exts[0] if exts else None)
        if not main: errs.append(f"{b.id}: no entrance"); continue
        p = to_pkg(b, *main["at_xy"]); n = _rot(*main["normal"], b.pos[2]); n = [round(n[0], 3), round(n[1], 3)]
        ent.append({"building": b.id, "door": main["id"], "at": p, "outward_normal": n, "accessible": main["class"] != "standard" or main["leaf"] == "none"})
        fore = [round(p[0] + 6 * n[0], 2), round(p[1] + 6 * n[1], 2)]
        routes.append({"id": f"route:{b.id.split('/')[-1]}", "from": "arrival", "points": [list(arrival_xy), fore, p], "objective": "accessible route, <= 5 % running slope, <= 2 % cross slope, 1.5 m wide min"})
        cams.append({"id": f"cam:{b.id.split('/')[-1]}:approach", "pos": [round(p[0] + 22 * n[0], 2), round(p[1] + 22 * n[1], 2), 1.7], "target": [p[0], p[1], 1.8], "fov_deg": 50})
        occ = sorted([r for r in rooms_of(b).values() if r.kind in ("room", "open")], key=lambda r: -r.area)[:2]
        for r in occ:
            d = next((d for d in b.door_list if r.id in d["between"]), None)
            if not d: continue
            nn = [-d["normal"][0], -d["normal"][1]] if d["between"][0] == r.id else d["normal"]   # normal points a -> b
            x, y = d["at_xy"]; cx, cy = (r.rect[0] + r.rect[2]) / 2, (r.rect[1] + r.rect[3]) / 2
            cams.append({"id": f"cam:{b.id.split('/')[-1]}:{r.id}", "pos": to_pkg(b, x + .8 * nn[0], y + .8 * nn[1]) + [round(r.level * b.floor_to_floor + 1.6, 2)],
                         "target": to_pkg(b, cx, cy) + [round(r.level * b.floor_to_floor + 1.4, 2)], "fov_deg": 70})
        for d in b.door_list:
            conns.append([d["between"][0], d["between"][1], d["id"]])
        for r in rooms_of(b).values():
            if r.kind in ("stair", "lift"): stairs.append({"room": r.id, "kind": r.kind, "level": r.level, "centre": to_pkg(b, (r.rect[0] + r.rect[2]) / 2, (r.rect[1] + r.rect[3]) / 2)})
    for k, c in enumerate(cams):
        c["label"] = camera_labels[k] if k < len(camera_labels) else None
    def anchor(target):
        if target in byroom:
            b, r = byroom[target]; return to_pkg(b, (r.rect[0] + r.rect[2]) / 2, (r.rect[1] + r.rect[3]) / 2) + [round(r.level * b.floor_to_floor + 0.9, 2)]
        if isinstance(target, (list, tuple)): return [*target[:2], target[2] if len(target) > 2 else 0.9]
        errs.append(f"anchor target {target} not found"); return None
    for tgt, kind, text in interactions:
        ia.append({"target": tgt if isinstance(tgt, str) else "exterior", "kind": kind, "description": text, "anchor": anchor(tgt)})
    for topic, tgt, comp, text in education:
        if TOPIC_IDS and topic not in TOPIC_IDS: errs.append(f"unknown topic {topic}")
        ed.append({"topic": topic, "target": tgt if isinstance(tgt, str) else "exterior", "component": comp, "point_of_interest": text, "anchor": anchor(tgt)})
    return {"frame": "package local, m, Z up", "arrival_sequence": arrival_sequence, "arrival_point": list(arrival_xy), "entrances": ent,
            "routes": routes, "room_connections": conns, "stairs_and_lifts": stairs, "cameras": cams, "landmarks": landmarks,
            "interaction_opportunities": ia, "education": ed, "storytelling": storytelling, "lighting": lighting,
            "identity_rule": "architectural ids only; no worlds-residence/* or game identity crosswalk"}, errs
