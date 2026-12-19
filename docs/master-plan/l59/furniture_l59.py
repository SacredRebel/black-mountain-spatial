"""L59 furniture audit and improved placement (L06 furniture / circulation lane).

    audit(m, furn)        -> {"rows": [...], "rooms": {...}}   per-item checks of an existing layout
    furnish_l59(m)        -> (furn, report)                     same shape as drawing_engine.furnish(m)
    python3 docs/master-plan/l59/furniture_l59.py                writes furniture-audit-l59.json / .csv

Checks (raster 0.05 m, room polygon to wall centrelines less a 0.06 m half interior wall):
  (a) path: free floor eroded by 0.4575 m (0.915 m clear path) and flood-filled from each door's approach
      point; each item's use side must touch the swept path. Bed: one long side 0.9 m clear (both in rooms
      named 'accessible'); wc / lavatory / desk / counter / table / wardrobe / shelving: 0.76 x 1.22 m front
      zone; sofa / armchair 0.76 x 0.6; seat / cushion 0.45 x 0.6 (sitting access).
  (b) turning: a 1.525 m circle reachable in rooms named accessible and in wet rooms >= 1.525 m both ways
      (the knee space under a lavatory may overlap, as CBC 11B-304.3 allows).
  (c) window: tall items (wardrobe, shelving) in front of any window; other items in front of windows with
      sill < 0.9 m.
  (d) items in stair, lift or circulation rooms.
Concept layout objectives only; a CASp verifies accessibility at design development.
Standard library only.
"""
from __future__ import annotations
import copy, csv, io, json, math, sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
L58 = HERE.parent / "l58"
sys.path.insert(0, str(L58)); sys.path.insert(0, str(HERE.parents[2] / "models" / "lemuria-language"))
import drawing_engine as E  # noqa: E402
import prototypes_l58 as PR  # noqa: E402

RES, HALF_WALL, PATH_R, TURN_R, ROW_R, ROW_MAX = 0.05, 0.06, 0.4575, 0.7625, 0.15, 4.5
NONBLOCK = {"rug", "turning-circle"}
TALL = {"wardrobe", "shelving"}
LOW = {"rug", "planter", "bench", "seat", "cushion"}   # below a 0.45 m sill: keep low seats at low windows
ESSENTIAL = {"wc", "lavatory", "shower", "bed", "counter"}   # never dropped: replanned or flagged
ZONES = {  # kind: (width, depth) of the front access zone
    "wc": (0.76, 1.22), "lavatory": (0.76, 1.22), "desk": (0.76, 1.22), "counter": (0.76, 1.22), "island": (0.76, 1.22),
    "table": (0.76, 1.22), "table6": (0.76, 1.22), "treatment-table": (0.76, 1.22), "wardrobe": (0.76, 1.22),
    "shelving": (0.76, 1.22), "bench": (0.76, 1.22), "sofa": (0.76, 0.6), "armchair": (0.76, 0.6), "seat": (0.45, 0.6), "cushion": (0.45, 0.6)}
SEATS = {"seat", "cushion"}
DROP_ORDER = ["rug", "planter", "armchair", "bench", "nightstand", "shelving", "sofa"]
C5 = [(-1, 0, 5), (0, -1, 5), (-1, -1, 7), (1, -1, 7), (-2, -1, 11), (-1, -2, 11), (1, -2, 11), (2, -1, 11)]


# ------------------------------------------------------------------ raster
class Raster:
    def __init__(self, poly):
        self.x0, self.y0, x1, y1 = E.bbox(poly)
        self.nx, self.ny = max(1, int(math.ceil((x1 - self.x0) / RES))), max(1, int(math.ceil((y1 - self.y0) / RES)))
        self.inside = bytearray(self.nx * self.ny); P = poly; n = len(P)
        for j in range(self.ny):
            y = self.y0 + (j + .5) * RES; xs = []
            for k in range(n):
                (ax, ay), (bx, by) = P[k], P[(k + 1) % n]
                if (ay <= y) != (by <= y): xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                i0, i1 = max(0, int(math.ceil((a - self.x0) / RES - .5))), min(self.nx - 1, int(math.floor((b - self.x0) / RES - .5)))
                for i in range(i0, i1 + 1): self.inside[j * self.nx + i] = 1

    def cells(self, bb):
        a, b, c, d = bb
        i0, i1 = max(0, int(math.ceil((a - self.x0) / RES - .5))), min(self.nx - 1, int(math.floor((c - self.x0) / RES - .5)))
        j0, j1 = max(0, int(math.ceil((b - self.y0) / RES - .5))), min(self.ny - 1, int(math.floor((d - self.y0) / RES - .5)))
        return [j * self.nx + i for j in range(j0, j1 + 1) for i in range(i0, i1 + 1)]

    def idx(self, x, y):
        i, j = int((x - self.x0) / RES), int((y - self.y0) / RES)
        return j * self.nx + i if 0 <= i < self.nx and 0 <= j < self.ny else None

    def dt(self, src):
        """Chamfer 5-7-11 distance (m) from every cell to the nearest cell where src is true."""
        nx, ny, BIG = self.nx, self.ny, 1 << 30
        D = [0 if s else BIG for s in src]
        for j in range(ny):
            for i in range(nx):
                k = j * nx + i; v = D[k]
                if not v: continue
                for di, dj, w in C5:
                    ii, jj = i + di, j + dj
                    if 0 <= ii < nx and 0 <= jj < ny and D[jj * nx + ii] + w < v: v = D[jj * nx + ii] + w
                D[k] = v
        for j in range(ny - 1, -1, -1):
            for i in range(nx - 1, -1, -1):
                k = j * nx + i; v = D[k]
                if not v: continue
                for di, dj, w in C5:
                    ii, jj = i - di, j - dj
                    if 0 <= ii < nx and 0 <= jj < ny and D[jj * nx + ii] + w < v: v = D[jj * nx + ii] + w
                D[k] = v
        return [v * RES / 5 for v in D]


def _blocking(it): return "bb" in it and it["kind"] not in NONBLOCK


# ------------------------------------------------------------------ geometry helpers
def _inward(d, rid):
    s = -1 if d["between"][0] == rid else 1
    return d["normal"][0] * s, d["normal"][1] * s


def _sides(bb, rb):
    """Gap from each item side to the room bbox: {'x0','y0','x1','y1'}."""
    return {"x0": bb[0] - rb[0], "y0": bb[1] - rb[1], "x1": rb[2] - bb[2], "y1": rb[3] - bb[3]}


def _zone(bb, side, w, dep, start=0.0, along=None):
    """Rectangle of depth dep in front of `side`; width w centred (or the span `along` = (lo, hi))."""
    a, b, c, d = bb
    if side in ("y0", "y1"):
        lo, hi = along or ((a + c) / 2 - w / 2, (a + c) / 2 + w / 2)
        return (lo, b - dep, hi, b) if side == "y0" else (lo, d, hi, d + dep)
    lo, hi = along or ((b + d) / 2 - w / 2, (b + d) / 2 + w / 2)
    return (a - dep, lo, a, hi) if side == "x0" else (c, lo, c + dep, hi)


OPP = {"x0": "x1", "x1": "x0", "y0": "y1", "y1": "y0"}


def use_zones(it, rb, accessible):
    """[(label, [zone, ...], need)]: need = number of zones that must pass (bed: 1 or 2)."""
    k, bb = it["kind"], it["bb"]; g = _sides(bb, rb)
    if k == "bed":
        long_x = (bb[2] - bb[0]) >= (bb[3] - bb[1])   # long dimension along x
        if long_x:
            head = "x0" if g["x0"] <= g["x1"] else "x1"; lo, hi = (bb[0] + 0.5, bb[2]) if head == "x0" else (bb[0], bb[2] - 0.5)
            zs = [_zone(bb, "y0", 0, 0.9, along=(lo, hi)), _zone(bb, "y1", 0, 0.9, along=(lo, hi))]
        else:
            head = "y0" if g["y0"] <= g["y1"] else "y1"; lo, hi = (bb[1] + 0.5, bb[3]) if head == "y0" else (bb[1], bb[3] - 0.5)
            zs = [_zone(bb, "x0", 0, 0.9, along=(lo, hi)), _zone(bb, "x1", 0, 0.9, along=(lo, hi))]
        return [("bed long side", zs, 2 if accessible else 1)]
    if k not in ZONES: return []
    w, dep = ZONES[k]
    walls_ = [s for s in g if g[s] <= 0.3]
    sides = [OPP[s] for s in walls_ if OPP[s] not in walls_] if walls_ and k not in SEATS else ["x0", "x1", "y0", "y1"]
    sides = sides or ["x0", "x1", "y0", "y1"]
    return [("front access", [_zone(bb, s, w, dep) for s in sides], 1)]


# ------------------------------------------------------------------ audit of one room
def audit_room(m, r, items, doors=None, windows=None):
    """Returns {'items': [result...], 'room': {...}} for items (list of engine items) in room r."""
    doors = doors if doors is not None else [d for d in m["doors"] if d["level"] == r["level"] and r["id"] in d["between"]]
    windows = windows if windows is not None else [w for w in m["windows"] if w["room"] == r["id"]]
    R = Raster(r["poly"]); N = R.nx * R.ny; rb = E.bbox(r["poly"])
    occ = bytearray(N)
    for it in items:
        if _blocking(it):
            for c in R.cells(it["bb"]): occ[c] = 1
    free = [R.inside[c] and not occ[c] for c in range(N)]
    D = R.dt([not f for f in free])
    P = bytearray(1 if free[c] and D[c] >= PATH_R + HALF_WALL else 0 for c in range(N))
    seeds = []
    for d in doors:
        ix, iy = _inward(d, r["id"])
        for t in (0.6, 0.9, 1.2):
            px, py = d["at"][0] + ix * t, d["at"][1] + iy * t
            hit = [c for c in R.cells((px - .35, py - .35, px + .35, py + .35)) if P[c]]
            if hit: seeds += hit; break
    reach = bytearray(N); q = deque()
    for s in seeds:
        if not reach[s]: reach[s] = 1; q.append(s)
    nx = R.nx
    while q:
        c = q.popleft(); i, j = c % nx, c // nx
        for cc in ((c - 1) if i else -1, (c + 1) if i + 1 < nx else -1, c - nx, c + nx):
            if 0 <= cc < N and P[cc] and not reach[cc]: reach[cc] = 1; q.append(cc)
    Dr = R.dt(reach) if seeds else [9e9] * N
    cover = [free[c] and Dr[c] <= PATH_R + RES for c in range(N)]
    # seating rows (assembly practice): from the 0.915 m path, a >= 0.3 m clear row leads at most ROW_MAX to each seat
    row = [0] * N; qq = deque(); rowd = [-1] * N
    for c in range(N):
        if cover[c]: rowd[c] = 0; qq.append(c)
    lim = int(ROW_MAX / RES)
    while qq:
        c = qq.popleft(); i = c % nx
        if rowd[c] >= lim: continue
        for cc in ((c - 1) if i else -1, (c + 1) if i + 1 < nx else -1, c - nx, c + nx):
            if 0 <= cc < N and rowd[cc] < 0 and free[cc] and D[cc] >= ROW_R + HALF_WALL * 0: rowd[cc] = rowd[c] + 1; qq.append(cc)
    rowcov = [rowd[c] >= 0 for c in range(N)]
    keep = _keep(m, r)
    acc = "accessible" in r["name"].lower()
    res = []
    for it in items:
        if "bb" not in it or it["kind"] in NONBLOCK:
            res.append({"kind": it["kind"], "checks": {}, "ok": True, "reasons": []}); continue
        chk, reasons = {}, []
        if r["kind"] in ("stair", "lift", "circulation"):
            chk["d_room"] = "in circulation"; reasons.append("in stair/lift/circulation room")
        for label, zs, need in use_zones(it, rb, acc):
            ok = 0
            for z in zs:
                zz = (z[0] + RES, z[1] + RES, z[2] - RES, z[3] - RES); cs = R.cells(zz)
                cv = rowcov if it["kind"] in SEATS else cover
                if cs and all(free[c] for c in cs) and sum(cv[c] for c in cs) >= 0.5 * len(cs): ok += 1
            chk["a_path"] = f"{label}: {ok}/{len(zs)} sides reachable (need {need})"
            if ok < need: reasons.append(f"{label} not reachable by a 0.915 m path" if seeds else "room has no door to reach from")
        if any(_ov(it["bb"], q) for q in keep):
            chk["door_zone"] = True; reasons.append("inside a door approach / swing zone")
        for w in windows:
            if it["kind"] in LOW or not (it["kind"] in TALL or w["sill_m"] < 0.9): continue
            (px, py), (wx, wy) = w["at"], w["normal"]; tx, ty = -wy, wx; h = w["width_m"] / 2
            span = [(px + tx * h, py + ty * h), (px - tx * h, py - ty * h), (px + tx * h - wx * .6, py + ty * h - wy * .6), (px - tx * h - wx * .6, py - ty * h - wy * .6)]
            zb = E.bbox(span); bb = it["bb"]
            if bb[0] < zb[2] - 1e-6 and bb[2] > zb[0] + 1e-6 and bb[1] < zb[3] - 1e-6 and bb[3] > zb[1] + 1e-6:
                chk["c_window"] = w["id"]; reasons.append(f"blocks window {w['id']} (sill {w['sill_m']} m)")
        adv = [x for x in reasons if x.startswith("in stair")]; reasons = [x for x in reasons if x not in adv]
        res.append({"kind": it["kind"], "checks": chk, "ok": not reasons, "reasons": reasons, "advisory": adv})
    need_turn = acc or (r["kind"] == "wet" and min(rb[2] - rb[0], rb[3] - rb[1]) >= 1.525)
    turn = None
    if need_turn:
        knee = bytearray(N)
        for it in items:
            if _blocking(it) and it["kind"] != "lavatory":
                for c in R.cells(it["bb"]): knee[c] = 1
        Dt = R.dt([not (R.inside[c] and not knee[c]) for c in range(N)])
        turn = any(Dt[c] >= TURN_R + HALF_WALL and (cover[c] or reach[c] or not seeds) for c in range(N))
    return {"items": res, "room": {"doors": len(doors), "reachable_cells": sum(reach), "turning_required": need_turn, "turning_ok": turn}}


def _room_ctx(m, r):
    return [d for d in m["doors"] if d["level"] == r["level"] and r["id"] in d["between"]], [w for w in m["windows"] if w["room"] == r["id"]]


def audit(m, furn):
    rows, rooms = [], {}
    for r in m["rooms"]:
        its = furn.get(r["id"]) or []
        if not its: continue
        a = audit_room(m, r, its, *_room_ctx(m, r)); rooms[r["id"]] = a["room"]
        for it, x in zip(its, a["items"]):
            if it["kind"] == "turning-circle": continue
            rows.append({"building": m["id"], "room": r["id"], "room_name": r["name"], "item": it["kind"], "bbox_m": [round(v, 3) for v in it.get("bb", [])],
                         "checks": x["checks"], "verdict": ("pass" if not x.get("advisory") else "flag") if x["ok"] else "fail", "reason": "; ".join(x["reasons"] + x.get("advisory", []))})
        if a["room"]["turning_required"] and not a["room"]["turning_ok"]:
            rows.append({"building": m["id"], "room": r["id"], "room_name": r["name"], "item": "(room)", "bbox_m": [], "checks": {"b_turning": False},
                         "verdict": "fail", "reason": "no reachable 1.525 m turning circle"})
    return {"rows": rows, "rooms": rooms}


# ------------------------------------------------------------------ improved placement
def _keep(m, r):
    return E._rect_items({**r, "poly": [list(p) for p in r["poly"]]}, [d for d in m["doors"] if d["level"] == r["level"]])[2]


def _ov(a, b): return a[0] < b[2] - 1e-6 and a[2] > b[0] + 1e-6 and a[1] < b[3] - 1e-6 and a[3] > b[1] + 1e-6


def _in_poly(pt, P):
    x, y = pt; ins = False
    for k in range(len(P)):
        (ax, ay), (bx, by) = P[k], P[(k + 1) % len(P)]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay): ins = not ins
    return ins


def _fits(bb, r, keep, others):
    P = r["poly"]
    if not all(_in_poly(p, P) for p in ((bb[0] + .05, bb[1] + .05), (bb[2] - .05, bb[1] + .05), (bb[2] - .05, bb[3] - .05), (bb[0] + .05, bb[3] - .05))): return False
    return not any(_ov(bb, q) for q in keep) and not any(_ov(bb, o["bb"]) for o in others if "bb" in o and o["kind"] not in NONBLOCK)


def _candidates(bb, r, step=0.15, inset=0.12):
    """Positions along every wall in both orientations, then local shifts, nearest to the original first."""
    x0, y0, x1, y1 = E.bbox(r["poly"]); w, d = bb[2] - bb[0], bb[3] - bb[1]; out = []
    for (a, b) in ((w, d), (d, w)):
        for k in range(int(max(0, (x1 - x0 - 2 * inset - a)) / step) + 1):
            xa = x0 + inset + k * step; out += [(xa, y0 + inset, xa + a, y0 + inset + b), (xa, y1 - inset - b, xa + a, y1 - inset)]
        for k in range(int(max(0, (y1 - y0 - 2 * inset - b)) / step) + 1):
            ya = y0 + inset + k * step; out += [(x0 + inset, ya, x0 + inset + a, ya + b), (x1 - inset - a, ya, x1 - inset, ya + b)]
    for dx in (-0.9, -0.6, -0.3, -0.15, 0, 0.15, 0.3, 0.6, 0.9):
        for dy in (-0.9, -0.6, -0.3, -0.15, 0, 0.15, 0.3, 0.6, 0.9):
            if dx or dy: out.append((bb[0] + dx, bb[1] + dy, bb[2] + dx, bb[3] + dy))
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    out = sorted({tuple(round(v, 4) for v in c) for c in out}, key=lambda c: (math.hypot((c[0] + c[2]) / 2 - cx, (c[1] + c[3]) / 2 - cy), c))
    return out


def _score(a):
    return sum(1 for x in a["items"] if not x["ok"]) + (0 if a["room"]["turning_ok"] in (None, True) else 1)


def _seat_aisles(m, r, items, keep):
    """Ring seating: clear a 1.2 m radial aisle from each door approach toward the room centre (assembly practice)."""
    seats = [it for it in items if it["kind"] in SEATS]
    if len(seats) < 12: return items, []
    cx, cy = sum(p[0] for p in r["poly"]) / len(r["poly"]), sum(p[1] for p in r["poly"]) / len(r["poly"]); removed = []
    for d in [d for d in m["doors"] if d["level"] == r["level"] and r["id"] in d["between"]]:
        ax, ay = d["at"]; L = math.hypot(cx - ax, cy - ay) or 1; ux, uy = (cx - ax) / L, (cy - ay) / L
        for it in list(items):
            if it["kind"] not in SEATS or it in removed: continue
            bx, by = (it["bb"][0] + it["bb"][2]) / 2, (it["bb"][1] + it["bb"][3]) / 2
            t = (bx - ax) * ux + (by - ay) * uy; off = abs((bx - ax) * uy - (by - ay) * ux)
            if 0 <= t <= L and off < 0.6 + 0.3: removed.append(it)
    return [it for it in items if it not in removed], removed


def _replan(m, r, items, keep, doors, wins, branch=6, budget=700):
    """Re-place every rectangular item of a small room (depth-first, largest and essential first, up to `branch`
    passing positions per item) so that every item passes; non-essential items may be left out."""
    fixed = [i for i in items if "bb" not in i or i["kind"] in NONBLOCK]
    todo = sorted([i for i in items if "bb" in i and i["kind"] not in NONBLOCK], key=lambda i: (i["kind"] not in ESSENTIAL, -(i["bb"][2] - i["bb"][0]) * (i["bb"][3] - i["bb"][1])))
    cnt = [0]; dp = [d["at"] for d in doors] or [[sum(p[0] for p in r["poly"]) / len(r["poly"]), sum(p[1] for p in r["poly"]) / len(r["poly"])]]
    def far(c): return -min(math.hypot((c[0] + c[2]) / 2 - x, (c[1] + c[3]) / 2 - y) for x, y in dp)
    cands = {id(it): sorted(_candidates(it["bb"], r), key=lambda c: (round(far(c), 1), c)) for it in todo}
    def go(k, placed):
        if k == len(todo):
            A = audit_room(m, r, fixed + placed, doors, wins)
            return (fixed + placed, A) if all(y["ok"] for y in A["items"]) and A["room"]["turning_ok"] is not False else None
        it = todo[k]; tried = 0
        for c in cands[id(it)]:
            if cnt[0] > budget or tried >= branch: break
            if not _fits(c, r, keep, placed): continue
            cnt[0] += 1; trial = placed + [{**it, "bb": list(c)}]; A = audit_room(m, r, fixed + trial, doors, wins)
            if all(y["ok"] for y in A["items"]):
                tried += 1; got = go(k + 1, trial)
                if got: return got
        return None if it["kind"] in ESSENTIAL else go(k + 1, placed)
    return go(0, [])


def _improve_room(m, r, items, log, budget=60):
    doors, wins = _room_ctx(m, r); keep = _keep(m, r)
    items = [dict(it) for it in items]
    items, rem = _seat_aisles(m, r, items, keep)
    for it in rem: log.append((it, "dropped", "radial aisle cleared through ring seating"))
    A = audit_room(m, r, items, doors, wins); replanned = False
    # (a)/(c): relocate failing items, else replan small rooms, else drop (window-only failures are kept and flagged)
    for idx in range(len(items)):
        x = A["items"][idx]
        if x["ok"] or "bb" not in items[idx]: continue
        it = items[idx]; others = items[:idx] + items[idx + 1:]; base = _score(A); found = None; n = 0
        if True:
            for c in _candidates(it["bb"], r):
                if not _fits(c, r, keep, others): continue
                n += 1
                if n > (budget // 3 if it["kind"] in SEATS else budget): break
                trial = items[:idx] + [{**it, "bb": list(c)}] + items[idx + 1:]
                At = audit_room(m, r, trial, doors, wins)
                if At["items"][idx]["ok"] and _score(At) < base: found = (trial, At, c); break
        if found:
            items, A, c = found; log.append((items[idx], "fixed", "; ".join(x["reasons"]) + f" -> moved to {[round(v, 2) for v in c]}"))
        elif all(s.startswith("blocks window") or s.startswith("in stair") for s in x["reasons"]):
            log.append((it, "flag", "; ".join(x["reasons"])))
        elif len([i for i in items if "bb" in i]) <= 8 and (rp := _replan(m, r, items, keep, doors, wins)):
            n0 = {}; [n0.__setitem__(i["kind"], n0.get(i["kind"], 0) + 1) for i in items if "bb" in i and i["kind"] not in NONBLOCK]
            n1 = {}; [n1.__setitem__(i["kind"], n1.get(i["kind"], 0) + 1) for i in rp[0] if "bb" in i and i["kind"] not in NONBLOCK]
            items, A = rp; log.append((it, "fixed", "; ".join(x["reasons"]) + " -> room layout replanned"))
            for k_, v_ in n0.items():
                for _ in range(v_ - n1.get(k_, 0)): log.append(({"kind": k_, "bb": []}, "dropped", "no compliant position when the room was replanned" + ("; provide built-in storage" if k_ in TALL else "")))
            replanned = True; break
        elif it["kind"] in ESSENTIAL:
            log.append((it, "flag", "; ".join(x["reasons"]) + " -> essential fixture kept; room needs replanning at DD"))
        else:
            items[idx] = {**it, "_drop": True}; log.append((it, "dropped", "; ".join(x["reasons"]) + " -> no compliant position"))
    items = [i for i in items if not i.get("_drop")]
    A = audit_room(m, r, items, doors, wins)
    # (b): restore a turning circle by moving, then dropping, low-priority items
    if A["room"]["turning_required"] and not A["room"]["turning_ok"]:
        for kind in DROP_ORDER:
            for it in [i for i in items if i["kind"] == kind]:
                k = items.index(it); others = items[:k] + items[k + 1:]; n = 0; done = False
                for c in _candidates(it["bb"], r):
                    if not _fits(c, r, keep, others): continue
                    n += 1
                    if n > budget // 2: break
                    trial = items[:k] + [{**it, "bb": list(c)}] + items[k + 1:]; At = audit_room(m, r, trial, doors, wins)
                    if At["room"]["turning_ok"] and all(y["ok"] for y in At["items"]): items, A, done = trial, At, True; log.append((items[k], "fixed", f"moved to give a 1.525 m turning circle")); break
                if done: break
                trial = others; At = audit_room(m, r, trial, doors, wins)
                if At["room"]["turning_ok"]: items, A = trial, At; log.append((it, "dropped", "removed to give a 1.525 m turning circle")); break
            if A["room"]["turning_ok"]: break
        if not A["room"]["turning_ok"]: log.append(({"kind": "(room)", "bb": []}, "flag", "no reachable 1.525 m turning circle: room dimensions (review at DD)"))
    for it, y in zip(items, A["items"]):
        if y.get("advisory"): log.append((it, "flag", "; ".join(y["advisory"]) + " (advisory: furniture in a circulation room; confirm it is a designed waiting / sitting area)"))
    return items, A


ENTRY = ("lobby", "reception", "foyer", "welcome")
LOUNGE = ("lounge", "living", "library", "relaxation")


def _upgrades(m, r, items, log):
    doors, wins = _room_ctx(m, r); keep = _keep(m, r); n = r["name"].lower(); x0, y0, x1, y1 = E.bbox(r["poly"])
    def ok_with(new):
        trial = items + new; A = audit_room(m, r, trial, doors, wins)
        return all(y["ok"] for y in A["items"]) and A["room"]["turning_ok"] in (None, True)
    ext = [d for d in doors if d["between"][1].startswith("ext:")]
    if ext and r["kind"] != "circulation" and any(s in n for s in ENTRY):
        main = next((d for d in ext if d["class"] in ("public", "double") or "main" in d.get("note", "")), ext[0])
        ix, iy = _inward(main, r["id"]); tx, ty = -iy, ix; h = max(0.75, main["width_m"] / 2 + 0.3) + 0.15
        pl = []
        for s in (1, -1):
            cx, cy = main["at"][0] + tx * s * (h + 0.25) + ix * 0.4, main["at"][1] + ty * s * (h + 0.25) + iy * 0.4
            pl.append({"kind": "planter", "bb": [cx - .25, cy - .25, cx + .25, cy + .25]})
        if all(_fits(p["bb"], r, keep, items + [q for q in pl if q is not p]) for p in pl) and ok_with(pl):
            items += pl; log += [(p, "added", "planter pair flanking the main entrance") for p in pl]
        for c in _candidates((0, 0, 1.5, 0.45), r):
            b = {"kind": "bench", "bb": list(c)}
            if _fits(c, r, keep, items) and ok_with([b]): items.append(b); log.append((b, "added", "entrance bench")); break
    if any(s in n for s in LOUNGE):
        sofas = [i for i in items if i["kind"] == "sofa"]
        for s in sofas[:2]:
            bb = s["bb"]; g = _sides(bb, (x0, y0, x1, y1)); back = min(g, key=g.get); fr = OPP[back]
            z = _zone(bb, fr, 2.4, 1.8)
            z = (max(z[0], x0 + .3), max(z[1], y0 + .3), min(z[2], x1 - .3), min(z[3], y1 - .3))
            if z[2] - z[0] < 1.6 or z[3] - z[1] < 1.2 or any(_ov(z, q) for q in keep): continue
            rug = {"kind": "rug", "bb": [round(v, 4) for v in z]}
            items.insert(0, rug); log.append((rug, "added", "rug under the seating group (floor finish, non-blocking)"))
    return items


def furnish_l59(m):
    """Improved layout: engine layout audited, failing items moved or dropped, entrance and lounge upgrades.
    Returns (furn, report) with the shape of drawing_engine.furnish plus 'log' and 'counts'."""
    furn0, rep0 = E.furnish(m); out = {}; log_all = []
    for r in m["rooms"]:
        its = furn0.get(r["id"]) or []
        log = []
        if its:
            its, _ = _improve_room(m, r, its, log)
        its = _upgrades(m, r, list(its), log) if r["kind"] not in ("stair", "lift", "void") else its
        out[r["id"]] = its
        log_all += [{"room": r["id"], "item": it.get("kind"), "bbox_m": [round(v, 3) for v in it.get("bb", [])], "action": a, "reason": why} for it, a, why in log]
    conflicts = 0
    for r in m["rooms"]:
        keep = _keep(m, r)
        conflicts += sum(1 for it in out.get(r["id"], []) if "bb" in it and any(_ov(it["bb"], q) for q in keep))
    cnt = {k: sum(1 for x in log_all if x["action"] == k) for k in ("fixed", "dropped", "added", "flag")}
    rep = {"rooms": rep0["rooms"], "items": sum(len(v) for v in out.values()), "items_l58": rep0["items"], "dropped": rep0["dropped"],
           "door_zone_conflicts": conflicts, "counts": cnt, "log": log_all}
    return out, rep


# ------------------------------------------------------------------ run over every drawn type
def models():
    """Every drawn type, deduplicated per package exactly as l58/build_all.py draws them."""
    for f in ("phase1-massing-v46.json", "phase2-designs-v46.json"):
        for p in json.loads((HERE.parent / f).read_text())["packages"]:
            seen = set()
            for b in p.get("buildings", []):
                m = E.from_facility(b, p["id"]); k = E.type_key(m)
                if k not in seen: seen.add(k); yield m
    for p in PR.packages():
        yield p["buildings"][0]["l58_model"]


def main():
    rows, per_b = [], []; before = after = 0; reasons = {}
    for m in models():
        f0, r0 = E.furnish(m); a0 = audit(m, f0)
        f1, r1 = furnish_l59(m); a1 = audit(m, f1)
        before += r0["items"]; after += r1["items"]
        fails0 = [x for x in a0["rows"] if x["verdict"] in ("fail", "flag")]
        for x in fails0:
            for s in x["reason"].split("; "):
                key = s.split(" -> ")[0].split(" (sill")[0].split(" W")[0]; reasons[key] = reasons.get(key, 0) + 1
        for x in a0["rows"]: rows.append({**x, "stage": "L58 audit"})
        for x in r1["log"]: rows.append({"building": m["id"], "room": x["room"], "room_name": "", "item": x["item"], "bbox_m": x["bbox_m"], "checks": {},
                                         "verdict": x["action"], "reason": x["reason"], "stage": "L59 action"})
        for x in a1["rows"]: rows.append({**x, "stage": "L59 audit"})
        per_b.append({"building": m["id"], "items_l58": r0["items"], "items_l59": r1["items"], "l58_fail": len(fails0),
                      "l59_fail": sum(1 for x in a1["rows"] if x["verdict"] == "fail"), **r1["counts"], "door_zone_conflicts_l59": r1["door_zone_conflicts"]})
        print(per_b[-1], flush=True)
    summ = {"items_before_l58": before, "items_after_l59": after, "buildings": len(per_b),
            "l58_failing_items": sum(b["l58_fail"] for b in per_b), "l59_failing_rows": sum(b["l59_fail"] for b in per_b),
            "fixed": sum(b["fixed"] for b in per_b), "dropped": sum(b["dropped"] for b in per_b), "added": sum(b["added"] for b in per_b),
            "flagged": sum(b["flag"] for b in per_b), "door_zone_conflicts_l59": sum(b["door_zone_conflicts_l59"] for b in per_b),
            "l58_failure_reasons": dict(sorted(reasons.items(), key=lambda t: -t[1]))}
    doc = {"schema": "bm-furniture-audit/1", "revision": "L59", "method": __doc__.strip().splitlines()[5:17], "summary": summ, "by_building": per_b, "rows": rows}
    (HERE / "furniture-audit-l59.json").write_text(json.dumps(doc, indent=1))
    buf = io.StringIO(); w = csv.writer(buf, lineterminator="\n")
    w.writerow(["stage", "building", "room", "room_name", "item", "verdict", "reason", "bbox_m", "checks"])
    for x in rows: w.writerow([x["stage"], x["building"], x["room"], x["room_name"], x["item"], x["verdict"], x["reason"], json.dumps(x["bbox_m"]), json.dumps(x["checks"])])
    (HERE / "furniture-audit-l59.csv").write_text(buf.getvalue())
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
