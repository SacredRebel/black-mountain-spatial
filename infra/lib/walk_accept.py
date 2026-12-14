"""Navigation, collision and dynamic-door acceptance on the actual collision GLB (V44-C).

Consumer-side check of what an application walker would experience, measured on the
delivered bytes with node transforms applied (gltf_integrity.GLB.triangles):

  spawn     every spawn anchor stands on a collision floor within reach below it.
  routes    every navigation route (bmprod.navigation shapes) is sampled every `step_m`;
            each sample must have floor support, consecutive floors may not rise or fall
            more than `max_step_m`, and a body of radius `radius_m` swept just above step
            height, at knee and at chest height may not hit collision between samples.
  doors     each door anchor is tested in two states:
              open   door-leaf nodes removed: the doorway is passable both directions,
                     floor on both sides, clear width >= min_door_width_m;
              closed door-leaf nodes present: the leaf must block the doorway (proves the
                     dynamic leaf is aligned with its opening).
            A door anchor with no leaf mesh near it fails unless the handoff declares it an
            open threshold ("dynamic": false). That is the V42-B Living Water question:
            open thresholds are accepted only when declared, never inferred.

Glossary: up is +Y (glTF). Distances are metres. This is a static geometric probe, not
a physics engine or gameplay acceptance; the receipt records it as such.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gltf_integrity import GLB  # noqa: E402

DEFAULTS = {"step_m": 0.2, "max_step_m": 0.35, "radius_m": 0.25, "knee_m": 0.5, "chest_m": 1.4,
            "probe_up_m": 0.6, "max_drop_m": 2.4, "door_probe_m": 0.8, "min_door_width_m": 0.74,
            "leaf_search_m": 1.5, "door_leaf_pattern": r"(?i)(door|leaf|gate)(?!.*(frame|jamb|casing|threshold))"}


class Mesh:
    """Triangle soup with a 2 m XZ grid for fast segment queries."""

    def __init__(self, tris: np.ndarray, names: list[str], cell=2.0):
        self.t = tris
        self.names = names
        self.cell = cell
        self.lo = tris.min(1) if len(tris) else np.zeros((0, 3))
        self.hi = tris.max(1) if len(tris) else np.zeros((0, 3))
        self.grid: dict[tuple, np.ndarray] = {}
        if len(tris):
            cx0 = np.floor(self.lo[:, 0] / cell).astype(int)
            cx1 = np.floor(self.hi[:, 0] / cell).astype(int)
            cz0 = np.floor(self.lo[:, 2] / cell).astype(int)
            cz1 = np.floor(self.hi[:, 2] / cell).astype(int)
            buckets: dict[tuple, list] = {}
            for i in range(len(tris)):
                for gx in range(cx0[i], cx1[i] + 1):
                    for gz in range(cz0[i], cz1[i] + 1):
                        buckets.setdefault((gx, gz), []).append(i)
            self.grid = {k: np.array(v, dtype=np.int64) for k, v in buckets.items()}

    def candidates(self, a, b):
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        keys = [(gx, gz) for gx in range(int(math.floor(lo[0] / self.cell)), int(math.floor(hi[0] / self.cell)) + 1)
                for gz in range(int(math.floor(lo[2] / self.cell)), int(math.floor(hi[2] / self.cell)) + 1)]
        parts = [self.grid[k] for k in keys if k in self.grid]
        if not parts:
            return np.zeros(0, dtype=np.int64)
        idx = np.unique(np.concatenate(parts))
        m = np.all(self.lo[idx] <= hi + 1e-6, axis=1) & np.all(self.hi[idx] >= lo - 1e-6, axis=1)
        return idx[m]

    def segment(self, a, b):
        """Nearest hit along segment a->b: (distance, triangle index) or (None, None)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        length = float(np.linalg.norm(d))
        if length == 0:
            return None, None
        d /= length
        idx = self.candidates(a, b)
        if not len(idx):
            return None, None
        t = self.t[idx]
        e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        p = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, p)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        s = a - t[:, 0]
        u = np.einsum("ij,ij->i", s, p) * inv
        q = np.cross(s, e1)
        v = (q @ d) * inv
        dist = np.einsum("ij,ij->i", e2, q) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (dist > 1e-6) & (dist <= length)
        if not hit.any():
            return None, None
        k = int(np.argmin(np.where(hit, dist, np.inf)))
        return float(dist[k]), int(idx[k])


def floor_at(mesh: Mesh, p, cfg):
    """Highest surface below the point that a walker standing there could be on: searched from
    probe_up_m above the point down to max_drop_m below it, skipping anything higher than one
    step above the point itself (a lintel or ceiling over an eye-height route point)."""
    top = np.array([p[0], p[1] + cfg["probe_up_m"], p[2]], float)
    bottom_y = p[1] - cfg["max_drop_m"]
    start = top.copy()
    for _ in range(16):
        if start[1] <= bottom_y:
            return None
        dist, _ = mesh.segment(start, np.array([p[0], bottom_y, p[2]]))
        if dist is None:
            return None
        y = float(start[1] - dist)
        if y <= p[1] + cfg["max_step_m"]:
            return y
        start = np.array([p[0], y - 1e-4, p[2]])
    return None


def sweep(mesh: Mesh, a, b, floor_a, floor_b, cfg):
    """Body sweep from a to b at knee/chest height, centre and both sides. Returns hit node or None."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    d[1] = 0
    n = float(np.linalg.norm(d))
    if n == 0:
        return None
    d /= n
    side = np.array([-d[2], 0, d[0]]) * cfg["radius_m"]
    for h in (cfg["max_step_m"] + 0.05, cfg["knee_m"], cfg["chest_m"]):  # anything taller than a step blocks
        for off in (np.zeros(3), side, -side):
            pa = np.array([a[0], floor_a + h, a[2]]) + off
            pb = np.array([b[0], floor_b + h, b[2]]) + off + d * cfg["radius_m"]
            dist, k = mesh.segment(pa, pb)
            if dist is not None:
                return mesh.names[k]
    return None


def walk_route(mesh: Mesh, pts, cfg):
    samples = []
    for p, q in zip(pts, pts[1:]):
        p, q = np.asarray(p, float), np.asarray(q, float)
        n = max(1, int(math.ceil(np.linalg.norm((q - p)[[0, 2]]) / cfg["step_m"])))
        samples.extend(p + (q - p) * (i / n) for i in range(n))
    samples.append(np.asarray(pts[-1], float))
    floors = [floor_at(mesh, s, cfg) for s in samples]
    problems = []
    for i, f in enumerate(floors):
        if f is None:
            problems.append({"kind": "no-floor", "at": [round(x, 3) for x in samples[i]]})
    for i in range(len(samples) - 1):
        fa, fb = floors[i], floors[i + 1]
        if fa is None or fb is None:
            continue
        if abs(fb - fa) > cfg["max_step_m"]:
            problems.append({"kind": "step", "rise_m": round(fb - fa, 3), "at": [round(x, 3) for x in samples[i]]})
            continue
        hit = sweep(mesh, samples[i], samples[i + 1], fa, fb, cfg)
        if hit:
            problems.append({"kind": "blocked", "by": hit, "at": [round(x, 3) for x in samples[i]]})
    return {"samples": len(samples), "problems": problems[:20], "problem_count": len(problems)}


def door_check(full: Mesh, open_mesh: Mesh, leaf_mesh: Mesh, anchor, cfg):
    p = np.asarray(anchor["position"], float)
    declared_threshold = anchor.get("dynamic") is False
    axes = [np.asarray(anchor["normal"], float)] if anchor.get("normal") else [np.array([1.0, 0, 0]), np.array([0, 0, 1.0])]
    res = {"id": anchor["id"], "declared_open_threshold": declared_threshold}
    best = None
    for ax in axes:
        ax = ax.copy()
        ax[1] = 0
        if np.linalg.norm(ax) == 0:
            continue
        ax /= np.linalg.norm(ax)
        a, b = p - ax * cfg["door_probe_m"], p + ax * cfg["door_probe_m"]
        fa, fb, fp = floor_at(open_mesh, a, cfg), floor_at(open_mesh, b, cfg), floor_at(open_mesh, p, cfg)
        if None in (fa, fb, fp):
            cand = {"axis": ax.round(3).tolist(), "open": False, "reason": "no floor on both sides"}
        else:
            fwd = sweep(open_mesh, a, p, fa, fp, cfg) or sweep(open_mesh, p, b, fp, fb, cfg)
            back = sweep(open_mesh, b, p, fb, fp, cfg) or sweep(open_mesh, p, a, fp, fa, cfg)
            side = np.array([-ax[2], 0, ax[0]])
            c = np.array([p[0], fp + 1.0, p[2]])
            w = sum((open_mesh.segment(c, c + s * 3.0)[0] or 3.0) for s in (side, -side))
            cand = {"axis": ax.round(3).tolist(), "open": not fwd and not back, "blocked_by": fwd or back,
                    "clear_width_m": round(w, 3), "floors": [round(fa, 3), round(fp, 3), round(fb, 3)]}
            if cand["open"] and w < cfg["min_door_width_m"]:
                cand["open"] = False
                cand["reason"] = f"clear width {w:.2f} m < {cfg['min_door_width_m']} m"
            if cand["open"]:
                closed = sweep(full, a, b, fa, fb, cfg)
                cand["closed_blocks"] = bool(closed) and bool(re.search(cfg["door_leaf_pattern"], closed or ""))
        if best is None or (cand.get("open") and not best.get("open")):
            best = cand
    res.update(best or {"open": False, "reason": "no usable axis"})
    near_leaf = False
    if len(leaf_mesh.t):
        d = np.linalg.norm(((leaf_mesh.lo + leaf_mesh.hi) / 2 - p)[:, [0, 2]], axis=1)
        near_leaf = bool((d < cfg["leaf_search_m"]).any())
    res["leaf_present"] = near_leaf
    if not res.get("open"):
        res["status"] = "failed"
    elif near_leaf:
        res["status"] = "passed" if res.get("closed_blocks") else "failed"
        if not res.get("closed_blocks"):
            res["reason"] = "door leaf present but the closed state does not block the doorway (leaf misaligned)"
    elif declared_threshold:
        res["status"] = "passed"
        res["note"] = "declared open threshold (dynamic: false); no leaf to toggle"
    else:
        res["status"] = "failed"
        res["reason"] = "no door leaf near anchor and not declared an open threshold (dynamic: false)"
    return res


def accept(collision_glb: Path, anchors: list, routes: dict, cfg_over: dict | None = None) -> dict:
    cfg = {**DEFAULTS, **(cfg_over or {})}
    glb = GLB(collision_glb)
    pat = re.compile(cfg["door_leaf_pattern"])
    tris, names = glb.triangles()
    full = Mesh(tris, names)
    keep = np.array([not pat.search(n) for n in names], dtype=bool) if names else np.zeros(0, bool)
    open_mesh = Mesh(tris[keep], [n for n, k in zip(names, keep) if k])
    leaf_mesh = Mesh(tris[~keep], [n for n, k in zip(names, keep) if not k])
    out = {"collision_triangles": int(len(tris)), "door_leaf_triangles": int((~keep).sum()), "config": cfg,
           "spawn": [], "routes": {}, "doors": []}
    for a in anchors:
        if a.get("kind") == "spawn":
            f = floor_at(open_mesh, a["position"], cfg)
            out["spawn"].append({"id": a["id"], "status": "passed" if f is not None else "failed", "floor_y": f})
    for name, pts in routes.items():
        if len(pts) < 2:
            continue
        r = walk_route(open_mesh, pts, cfg)
        r["status"] = "passed" if not r["problem_count"] else "failed"
        out["routes"][name] = r
    for a in anchors:
        if a.get("kind") == "door":
            out["doors"].append(door_check(full, open_mesh, leaf_mesh, a, cfg))
    parts = out["spawn"] + list(out["routes"].values()) + out["doors"]
    out["summary"] = {
        "spawn": f"{sum(s['status'] == 'passed' for s in out['spawn'])}/{len(out['spawn'])}",
        "routes": f"{sum(r['status'] == 'passed' for r in out['routes'].values())}/{len(out['routes'])}",
        "doors": f"{sum(d['status'] == 'passed' for d in out['doors'])}/{len(out['doors'])}",
    }
    out["collision"] = "passed" if out["spawn"] and all(s["status"] == "passed" for s in out["spawn"]) and len(tris) else "failed"
    out["navigation"] = "passed" if out["routes"] and all(r["status"] == "passed" for r in out["routes"].values()) else "failed"
    out["dynamic_doors"] = "passed" if out["doors"] and all(d["status"] == "passed" for d in out["doors"]) else "failed"
    out["status"] = "passed" if parts and all(p["status"] == "passed" for p in parts) and out["routes"] else "failed"
    return out
