"""L60 plan builder: turns a wing-and-spine layout description into an L58 polygon model.

Every room rectangle is sized from its scheduled area (width along the wing = area / depth), so plan areas equal
the V41 schedule by construction. Doors are resolved after all rooms are placed, on the exact shared wall piece the
L58 engine computes, so every door passes the engine's 'inside a single wall piece' validation. Windows are placed
on exterior wall pieces by room use.

Frames as L58: building local, metres, Z up, front = -Y. Standard library only.
"""
from __future__ import annotations
import math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58"))
import drawing_engine as E  # noqa: E402


def R(p, q=3): return [round(p[0], q), round(p[1], q)]


class Plan:
    def __init__(self, pid, name):
        self.id = pid; self.name = name; self.rooms = []; self.door_req = []; self.windows = []; self.doors = []
        self.no_window = set(); self.win_rules = {}; self.additions = {}

    def add(self, rid, name, kind, area, furnish_as=None, door="auto", why="L60 addition inside the V41 walls-and-circulation factor 1.177"):
        """Room not in the V41 schedule (circulation, stair landing, store): tuple for wing(), registered as an addition."""
        self.additions[rid] = why; return (rid, name, kind, area, furnish_as, door)

    # ------------------------------------------------------------------ rooms
    def room(self, rid, name, kind, level, poly, schedule=None, furnish_as=None, wall_top=None, note="", addition=False, ceiling=None):
        r = {"id": rid, "name": name, "kind": kind, "level": level, "poly": [R(p, 4) for p in poly], "schedule_m2": schedule, "note": note}
        if furnish_as: r["furnish_as"] = furnish_as
        if wall_top is not None: r["wall_top"] = round(wall_top, 3)
        if addition or rid in self.additions: r["l60_addition"] = True; r["schedule_m2"] = None
        if ceiling: r["ceiling_m"] = ceiling
        self.rooms.append(r); return r

    def rect(self, rid, name, kind, level, x0, y0, w=None, d=None, area=None, **kw):
        """Rectangle from a corner and either w or d plus area (the other side is area / given side)."""
        if area is not None and w is not None and d is None: d = area / w
        if area is not None and d is not None and w is None: w = area / d
        x1, y1 = x0 + w, y0 + d
        lo_x, hi_x = sorted((x0, x1)); lo_y, hi_y = sorted((y0, y1))
        return self.room(rid, name, kind, level, [[lo_x, lo_y], [hi_x, lo_y], [hi_x, hi_y], [lo_x, hi_y]], schedule=kw.pop("schedule", area), **kw)

    def wing(self, level, o, u, v, cols, depth=None, spine=None, far=None, wall_top=None, L=None, filler=None):
        """A bar of rooms along u. cols: list of columns; a column is a room tuple or a list of room tuples stacked
        across v (first nearest the spine). Room tuple: (id, name, kind, area[, furnish_as[, door]]) where door is
        'auto' (default: to the spine, or to the room before in the stack), None (no automatic door) or a room id.
        spine: (id, name, width_or_None, area_or_None[, addition]) strip at v in [0, w]; rooms at v in [w, w + depth].
        L: fixed wing length. Columns are scaled uniformly when the schedule is within 3 % of L x depth; a shortfall
        larger than that is closed with a filler room (id, name, kind) marked as an L60 addition.
        far: optional second bank on the far side of the spine (v negative), depth = sum / L."""
        ox, oy = o; ux, uy = u; vx, vy = v
        P = lambda U, V: [ox + ux * U + vx * V, oy + uy * U + vy * V]
        tot = lambda c: sum(x[3] for x in (c if isinstance(c, list) else [c]))
        S = sum(tot(c) for c in cols)
        if L is None: L = S / depth
        if depth is None: depth = S / L
        scale = 1.0; fill = 0.0
        if abs(S / (L * depth) - 1) <= 0.03: scale = L * depth / S
        elif S < L * depth:
            if not filler: raise ValueError(f"{self.id}: wing short by {L * depth - S:.1f} m2 and no filler")
            fill = L * depth - S
        else: raise ValueError(f"{self.id}: wing over by {S - L * depth:.1f} m2")
        sw = 0.0
        if spine:
            sid, sname, swid, sarea = spine[:4]; add = len(spine) > 4 and spine[4]
            sw = swid if swid else sarea / L
            self.room(sid, sname, "circulation", level, [P(0, 0), P(L, 0), P(L, sw), P(0, sw)], schedule=(sarea if sarea and not add else None), wall_top=wall_top, addition=add,
                      note="" if not add else "L60 circulation; inside the V41 walls-and-circulation factor 1.177")
        def bank(columns, vstart, sign, dep, sc):
            Uc = 0.0
            for c in columns:
                c = c if isinstance(c, list) else [c]; w = tot(c) * sc / dep; Vc = 0.0; prev = spine[0] if spine else None
                for k, rt in enumerate(c):
                    rid, name, kind, a = rt[:4]; fa = rt[4] if len(rt) > 4 else None; dr = rt[5] if len(rt) > 5 else "auto"
                    dd = a * sc / w
                    va, vb = vstart + sign * Vc, vstart + sign * (Vc + dd)
                    self.room(rid, name, kind, level, [P(Uc, va), P(Uc + w, va), P(Uc + w, vb), P(Uc, vb)], schedule=(None if rid in self.additions else a), furnish_as=fa, wall_top=wall_top,
                              addition=rid in self.additions, note=self.additions.get(rid, ""))
                    if dr == "auto" and prev: self.door(prev, rid)
                    elif dr not in (None, "auto"): self.door(dr, rid)
                    prev = rid; Vc += dd
                Uc += w
            return Uc
        used = bank(cols, sw, 1, depth, scale)
        if fill:
            fid, fname, fkind = filler
            self.room(fid, fname, fkind, level, [P(used, sw), P(L, sw), P(L, sw + depth), P(used, sw + depth)], wall_top=wall_top, addition=True,
                      note="L60 addition: fills the bay; inside the V41 walls-and-circulation factor")
            if spine: self.door(spine[0], fid)
        if far:
            bank(far, 0.0, -1, sum(tot(c) for c in far) / L, 1.0)
        return L


    # ------------------------------------------------------------------ openings (resolved later)
    def door(self, a, b, cls="accessible", leaf="hinged", w=0.915, t=0.5, note=""):
        self.door_req.append((a, b, cls, leaf, w, t, note))

    def ext(self, room, side, cls="accessible", leaf="hinged", w=0.915, t=0.5, note="", name=None):
        self.door_req.append((room, f"ext:{name or 'garden'}", cls, leaf, w, t, note, side))

    def resolve(self, m):
        pieces = {lv: E.walls(m, lv) for lv in range(m["levels"])}
        byid = {r["id"]: r for r in m["rooms"]}
        out = []; k = 0
        for req in self.door_req:
            a, b, cls, leaf, w, t, note = req[:7]; ra = byid[a]; lv = ra["level"]
            if b.startswith("ext:"):
                side = req[7]
                cands = [p for p in pieces[lv] if p["ext"] and p["rooms"] == [a]]
                def score(p):
                    n = outward(p, ra); L = math.dist(p["a"], p["b"])
                    return (n[0] * side[0] + n[1] * side[1]) + (0 if L >= w + 0.4 else -5) + L * 1e-3
                p = max(cands, key=score); n = outward(p, ra)
            else:
                cands = [p for p in pieces[lv] if sorted(p["rooms"]) == sorted([a, b])]
                if not cands:
                    m.setdefault("l60_door_errors", []).append(f"no shared wall between {a} and {b}"); continue
                p = max(cands, key=lambda p: math.dist(p["a"], p["b"])); n = outward(p, ra)
            (ax, ay), (bx, by) = p["a"], p["b"]; L = math.dist(p["a"], p["b"])
            if L < w + 0.3:
                if L >= 0.815 + 0.3 and not b.startswith("ext:"): w = round(L - 0.3, 3)
                else: m.setdefault("l60_door_errors", []).append(f"wall {a}/{b} {L:.2f} m too short for a {w} m door"); continue
            h = w / 2 + 0.15; tt = min(max(t, h / L), 1 - h / L) if L > 2 * h else 0.5
            at = [round(ax + (bx - ax) * tt, 4), round(ay + (by - ay) * tt, 4)]
            k += 1
            out.append({"id": f"D{k:02d}", "source_id": None, "between": [a, b], "class": cls, "leaf": leaf, "width_m": w, "height_m": 2.4 if lv == 0 or cls != "standard" else 2.1,
                        "at": at, "normal": [round(n[0], 6), round(n[1], 6)], "level": lv, "note": note})
        m["doors"] = out
        # windows
        ws = []; wi = 0
        for lv in range(m["levels"]):
            for p in pieces[lv]:
                if not p["ext"] or len(p["rooms"]) != 1: continue
                r = byid[p["rooms"][0]]
                if r["id"] in self.no_window or r["kind"] in ("stair", "lift", "void", "cold"): continue
                L = math.dist(p["a"], p["b"]); n = outward(p, r)
                rule = self.win_rules.get(r["id"]) or default_rule(r)
                if not rule: continue
                width, sill, head, maxn = rule
                drs = [d for d in out if d["level"] == lv and r["id"] in d["between"] and d["between"][1].startswith("ext:") and _on(d["at"], p)]
                usable = L - 0.9
                if usable < 0.9: continue
                nwin = max(1, min(maxn, int(usable // (width + 0.6)))) if usable >= width else 1
                ww = min(width, usable / nwin - (0.3 if nwin > 1 else 0))
                if ww < 0.6: continue
                for j in range(nwin):
                    t = (j + 0.5) / nwin; at = [p["a"][0] + (p["b"][0] - p["a"][0]) * t, p["a"][1] + (p["b"][1] - p["a"][1]) * t]
                    if any(math.dist(at, d["at"]) < (ww + d["width_m"]) / 2 + 0.3 for d in drs): continue
                    wi += 1
                    ws.append({"id": f"W{wi:02d}", "room": r["id"], "level": lv, "facade": f"n({n[0]:.2f},{n[1]:.2f})", "at": [round(at[0], 4), round(at[1], 4)],
                               "normal": [round(n[0], 6), round(n[1], 6)], "width_m": round(ww, 3), "sill_m": sill, "head_m": head})
        m["windows"] = ws
        return m


def _on(pt, p, eps=0.02):
    (ax, ay), (bx, by) = p["a"], p["b"]; L = math.dist(p["a"], p["b"])
    if L < 1e-6: return False
    d = abs((bx - ax) * (pt[1] - ay) - (by - ay) * (pt[0] - ax)) / L
    t = ((pt[0] - ax) * (bx - ax) + (pt[1] - ay) * (by - ay)) / L ** 2
    return d < eps and -0.01 <= t <= 1.01


def pip(pt, poly):
    x, y = pt; c = False; n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
    return c


def outward(p, room):
    """Unit normal of wall piece p pointing out of `room` (doors: from between[0] towards between[1])."""
    (ax, ay), (bx, by) = p["a"], p["b"]; L = math.dist(p["a"], p["b"]); n = ((by - ay) / L, -(bx - ax) / L)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    if pip((mx + n[0] * 0.05, my + n[1] * 0.05), room["poly"]): n = (-n[0], -n[1])
    return n


def default_rule(r):
    """(max width, sill, head, max count per wall piece) by use."""
    n = (r.get("furnish_as") or r["name"]).lower(); k = r["kind"]
    if k == "circulation": return (2.4, 0.0, 2.4, 6) if any(s in n for s in ("gallery", "bridge", "walkway", "cloister")) else (1.2, 0.6, 2.4, 2)
    if k == "wet" or any(s in n for s in ("bath", "powder", "wc", "shower", "steam")): return (0.9, 1.5, 2.1, 1)
    if k in ("service",):
        if "greenhouse" in n: return None
        return (0.9, 1.2, 2.1, 1)
    if any(s in n for s in ("great", "living", "gathering", "hall", "pool", "wellness", "lounge")): return (3.6, 0.0, 2.7, 4)
    if any(s in n for s in ("bed", "suite", "sleep")): return (2.4, 0.45, 2.4, 2)
    return (2.4, 0.6, 2.4, 2)


def to_model(P, *, package, use, levels, ftf, eave, ridge, roof, materials, source, geometry=None, overlay=(), notes=(), covered=(), extra=None):
    xs = [p[0] for r in P.rooms for p in r["poly"]]; ys = [p[1] for r in P.rooms for p in r["poly"]]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    # re-centre on the footprint centre (L58 frame)
    for r in P.rooms: r["poly"] = [[round(x - cx, 4), round(y - cy, 4)] for x, y in r["poly"]]
    shift = lambda pts: [[round(x - cx, 4), round(y - cy, 4)] for x, y in pts]
    roof = _shift_roof(roof, cx, cy); overlay = [_shift_prim(p, cx, cy) for p in overlay]
    m = {"id": P.id, "package": package, "name": P.name, "use": use, "source": source, "floor_to_floor": ftf, "levels": levels, "eave": eave, "ridge": ridge,
         "W": round(max(xs) - min(xs), 3), "D": round(max(ys) - min(ys), 3), "roof": roof, "glazing": "punched", "materials": list(materials),
         "rooms": P.rooms, "doors": [], "windows": [], "covered": [dict(c, at=[round(c["at"][0] - cx, 4), round(c["at"][1] - cy, 4)]) if "at" in c else c for c in covered], "walls": True, "geometry_overlay": overlay,
         "geometry": geometry or {}, "geometry_notes": list(notes), "l60_shift": [round(cx, 4), round(cy, 4)]}
    if extra: m.update({k: (_shift_any(v, cx, cy) if k in ("landscape_features", "anchors_local") else v) for k, v in extra.items()})
    return P.resolve(m)


def _shift_any(v, cx, cy):
    if isinstance(v, list) and v and isinstance(v[0], (int, float)) and len(v) == 2: return [round(v[0] - cx, 4), round(v[1] - cy, 4)]
    if isinstance(v, list): return [_shift_any(x, cx, cy) for x in v]
    if isinstance(v, dict): return {k: (_shift_any(x, cx, cy) if k in ("poly", "c", "at", "pts", "points") else x) for k, x in v.items()}
    return v


def _shift_prim(p, cx, cy):
    q = dict(p)
    if "c" in q: q["c"] = [q["c"][0] - cx, q["c"][1] - cy]
    if "pts" in q: q["pts"] = [[x - cx, y - cy] for x, y in q["pts"]]
    return q


def _shift_roof(roof, cx, cy):
    out = {"type": roof["type"], "items": []}
    for it in roof["items"]:
        it = dict(it)
        if "rect" in it: x0, y0, x1, y1 = it["rect"]; it["rect"] = [round(x0 - cx, 4), round(y0 - cy, 4), round(x1 - cx, 4), round(y1 - cy, 4)]
        if "poly" in it: it["poly"] = [[round(x - cx, 4), round(y - cy, 4)] for x, y in it["poly"]]
        if "c" in it: it["c"] = [round(it["c"][0] - cx, 4), round(it["c"][1] - cy, 4)]
        out["items"].append(it)
    return out
