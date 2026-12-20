"""L60 roof assembly: per-wing roofs for the founding estates, added to the L58 engine without changing it.

roof = {"type": "assembly", "items": [...]} where an item is
  {"type": "pitched", "rect": [x0, y0, x1, y1], "profile": "gable|shed|butterfly|sawtooth", "span": "x|y",
   "eave": z, "ridge": z, "overhang": m, "teeth": n (sawtooth), "rise": +1|-1 (shed: high side), "planted": bool}
  {"type": "flat", "rect" | "poly", "z": z, "planted": bool}       flat or planted roof (parapet height in z)
  {"type": "oculus", "c": [x, y], "r": m, "z": z}                  glazed oculus disc
  any L58 composite item (pyramid / band) is passed through unchanged.
Gable-end infill walls are emitted for pitched items. All faces are planar polygons.
"""
from __future__ import annotations
import math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58"))
import drawing_engine as E  # noqa: E402

_ORIG = E.roof_faces


def _profile(it, S):
    e, r = it["eave"], it["ridge"]; o = it.get("overhang", E.OVERHANG); p = it["profile"]
    if p == "gable":
        sl = (r - e) / (S / 2); return [(-S / 2 - o, e - sl * o), (0, r), (S / 2 + o, e - sl * o)]
    if p == "shed":
        sl = (r - e) / S; lo, hi = (-S / 2 - o, e - sl * o), (S / 2 + o, r + sl * o)
        return [lo, hi] if it.get("rise", 1) > 0 else [(-S / 2 - o, r + sl * o), (S / 2 + o, e - sl * o)]
    if p == "butterfly":
        sl = (r - e) / (S / 2); return [(-S / 2 - o, r + sl * o), (0, e), (S / 2 + o, r + sl * o)]
    if p == "sawtooth":
        n = it.get("teeth", 4); w = S / n; out = []
        for k in range(n):
            x0 = -S / 2 + k * w
            out += [(x0, e), (x0 + w * 0.8, r)] if k else [(x0 - o, e), (x0 + w * 0.8, r)]
            out += [(x0 + w * 0.8 + 1e-3, e)] if k < n - 1 else [(x0 + w + o, e)]
        return out
    raise ValueError(p)


def pitched(it):
    x0, y0, x1, y1 = it["rect"]; o = it.get("overhang", E.OVERHANG)
    if it.get("span", "y") == "y":   # slope runs along y, ridge parallel to x
        S, T, cs, ct = y1 - y0, x1 - x0, (y0 + y1) / 2, (x0 + x1) / 2
        P = lambda s, t, z: [ct + t, cs + s, z]
    else:
        S, T, cs, ct = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
        P = lambda s, t, z: [cs + s, ct + t, z]
    prof = _profile(it, S); F = []; ta, tb = -T / 2 - o, T / 2 + o
    if it["profile"] == "gable" and it.get("gable_overhang") == 0: ta, tb = -T / 2, T / 2
    kind = "roof"
    for (sa, za), (sb, zb) in zip(prof[:-1], prof[1:]):
        if abs(sb - sa) < 0.01: continue      # vertical sawtooth glazing handled below
        F.append({"kind": kind, "pts3": [P(sa, ta, za), P(sb, ta, zb), P(sb, tb, zb), P(sa, tb, za)], "item": it.get("id")})
    if it["profile"] == "sawtooth":            # vertical north glazing of each tooth
        for (sa, za), (sb, zb) in zip(prof[:-1], prof[1:]):
            if abs(sb - sa) < 0.01 and zb < za:
                F.append({"kind": "glass", "pts3": [P(sa, -T / 2, zb), P(sa, T / 2, zb), P(sa, T / 2, za), P(sa, -T / 2, za)], "item": it.get("id")})
    # end infill (gable ends) on the wall line between eave and profile
    def zat(s):
        for (sa, za), (sb, zb) in zip(prof[:-1], prof[1:]):
            if min(sa, sb) - 1e-9 <= s <= max(sa, sb) + 1e-9 and abs(sb - sa) > 1e-6: return za + (zb - za) * (s - sa) / (sb - sa)
        return it["eave"]
    ss = sorted({-S / 2, S / 2} | {s for s, _ in prof if -S / 2 < s < S / 2})
    base = min(it["eave"], it.get("wall_top", it["eave"]))
    for t in (-T / 2, T / 2):
        pts = [P(s, t, base) for s in ss] + [P(s, t, zat(s)) for s in reversed(ss)]
        if max(p[2] for p in pts) - base > 0.05: F.append({"kind": "wall", "pts3": pts, "ext": True})
    # long-side infill where the profile rises above the eave at the wall line (shed / butterfly high sides)
    for s in (-S / 2, S / 2):
        z = zat(s)
        if z - base > 0.05:
            F.append({"kind": "wall", "pts3": [P(s, -T / 2, base), P(s, T / 2, base), P(s, T / 2, z), P(s, -T / 2, z)], "ext": True})
    return F


def roof_faces(m):
    R = m["roof"]
    if R.get("type") != "assembly": return _ORIG(m)
    F = []
    for it in R["items"]:
        t = it["type"]
        if t == "pitched": F += pitched(it)
        elif t == "flat":
            ov = it.get("overhang", 0.0)
            pts = it.get("poly") or [[it["rect"][0] - ov, it["rect"][1] - ov], [it["rect"][2] + ov, it["rect"][1] - ov], [it["rect"][2] + ov, it["rect"][3] + ov], [it["rect"][0] - ov, it["rect"][3] + ov]]
            F.append({"kind": "roof", "pts3": [[x, y, it["z"]] for x, y in pts], "item": it.get("id"), "planted": it.get("planted", False)})
            if it.get("fascia_from") is not None:     # vertical fascia band from the lower tier up to this tier
                z0 = it["fascia_from"]
                for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                    F.append({"kind": "wall", "pts3": [[ax, ay, z0], [bx, by, z0], [bx, by, it["z"]], [ax, ay, it["z"]]], "ext": True})
        elif t == "oculus":
            c, r, z = it["c"], it["r"], it["z"]
            F.append({"kind": "glass", "pts3": [[c[0] + r * math.cos(2 * math.pi * k / 24), c[1] + r * math.sin(2 * math.pi * k / 24), z] for k in range(24)], "item": it.get("id")})
        else:
            F += _ORIG({**m, "roof": {"type": "composite", "items": [it]}})
    return F


def install():
    E.roof_faces = roof_faces
