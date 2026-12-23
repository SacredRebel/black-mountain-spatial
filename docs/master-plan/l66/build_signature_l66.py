"""L66: Blender master of the Lemuria Signature Estate ("Ceremonial Axis"), built from the committed L61 geometry contract.

A RECONSTRUCTION from the project's own drawings, not a recovered L08 master. Rooms, walls, doors, windows, skylights and
furniture stand where production-l61.json puts them; gardens where the L61 landscape file puts them. What the drawings do not
fix (joinery, finishes, light fittings, some furniture) is L66 design development, and every such item is written to
design-development-l66.json. Concept design: not surveyed, engineered, approved, placed or permitted.

Usage: python build_signature_l66.py OUT_DIR TEXTURE_DIR
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[2]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from PIL import Image  # noqa: E402

import revisions_l66 as RV  # noqa: E402
import kit_l66 as K  # noqa: E402
import plants_l66 as PL  # noqa: E402
from kit_l66 import Part, coll  # noqa: E402

KEY = "lemuria-signature-estate"
SRC = ROOT / "docs/master-plan/l61/production" / KEY / "production-l61.json"
LAND = ROOT / "docs/master-plan/l61/drawings" / KEY / "production-landscape-l61.json"
SITE = {"x": 5860, "y": 2250, "rot": 0}      # site_signature.mjs, gentlest candidate; a view context, not a placement
EPS = .02
ADDED, CHANGED, REVIEW = [], [], []


def add(what, why, ref=None): ADDED.append({"what": what, "why": why, **({"ref": ref} if ref else {})})
def change(what, was, now): CHANGED.append({"element": what, "drawing": was, "l66": now})


def inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


class Estate:
    def __init__(self):
        self.d = RV.apply(json.loads(SRC.read_text()))
        self.land = json.loads(LAND.read_text())
        self.items = self.d["envelope"]["roof"]["items"]
        self.poly = {r["id"]: r["poly_m"] for r in self.d["floors"][0]["rooms"]}
        self.meta = {r["id"]: r for r in self.d["rooms"]}
        self.colliders, self.door_state = [], {}
        self.C = {k: coll(k) for k in ("Architecture", "Interior", "Landscape", "Site context", "Lights", "Cameras")}
        for k in ("Enclosed floors", "Walls", "Roofs", "Ceilings", "Openings", "Joinery"):
            self.C[k] = coll(k, self.C["Architecture"])
        for r in self.d["rooms"]:
            self.C[r["id"]] = coll(f"{r['id']} {r['name']}", self.C["Interior"])
        for k in ("Paving", "Walls and seats", "Water", "Trees", "Planting"):
            self.C["L " + k] = coll("L " + k, self.C["Landscape"])

    # ---- helpers
    def room_at(self, x, y):
        return next((k for k, p in self.poly.items() if inside(p, x, y)), None)

    def roof_z(self, x, y):
        return max((i["z"] for i in self.items if i["rect"][0] - EPS <= x <= i["rect"][2] + EPS and i["rect"][1] - EPS <= y <= i["rect"][3] + EPS), default=None)

    def thickness(self, w):
        """A partition that carries on the line of a stone wall, or stands under the clerestory, takes the stone wall's thickness."""
        if w["type"] == "exterior":
            return w["thickness_m"]
        if "LS-GREAT" in w["rooms"]:
            return .35
        a, b = Vector(w["a"]), Vector(w["b"])
        for v in self.d["walls"]:
            if v["type"] == "exterior":
                c, d = Vector(v["a"]), Vector(v["b"])
                if abs((d - c).normalized().dot((b - a).normalized())) > .99 and min((p - q).length for p in (a, b) for q in (c, d)) < EPS:
                    return .35
        return w["thickness_m"]

    # ---- walls
    def walls(self):
        W, great = self.d["walls"], next(i for i in self.items if i["id"] == "R-GREAT")
        cap = great["fascia_from"]
        openings = self.d["wall_holes"]
        for k, w in enumerate(W):
            a, b, t = Vector(w["a"]), Vector(w["b"]), self.thickness(w)
            L = (b - a).length
            u = (b - a) / L
            n = Vector((-u.y, u.x))
            ext = w["type"] == "exterior"
            mine = []
            for o in openings:
                q = Vector(o["at_xy"]) - a
                if abs(q.dot(n)) < .05 and -EPS < q.dot(u) < L + EPS:
                    mine.append((q.dot(u), o))
            joined = [False, False]                                      # a wall that runs on in line needs no corner overlap
            for j, v in enumerate(W):
                if j == k:
                    continue
                va, vb = Vector(v["a"]), Vector(v["b"])
                if abs((vb - va).normalized().dot(u)) > .99:
                    for e, p in enumerate((a, b)):
                        joined[e] |= min((va - p).length, (vb - p).length) < EPS
            s0, s1 = (0 if joined[0] else -(t / 2 - .002)) if ext else 0, (L if joined[1] else L + t / 2 - .002) if ext else L
            # wall heads follow the roof above them; the great room stops at the clerestory sill
            step, tops = .05, []
            for i in range(int(L / step) + 1):
                s = min(L - .01, max(.01, i * step))
                zs = [self.roof_z(*(a + u * s + n * e)) for e in (-.06, .06)]
                tops.append(min(cap, max(z for z in zs if z is not None)))
            seg, cur = [], 0
            for i in range(1, len(tops) + 1):
                if i == len(tops) or tops[i] != tops[cur]:
                    seg.append((s0 if cur == 0 else cur * step, s1 if i == len(tops) else i * step, tops[cur]))
                    cur = i
            z0 = -.35 if ext else 0
            out = [(s0, z0)]
            holes = []
            for s, o in sorted(mine, key=lambda x: x[0]):
                hw, zt = o["width_m"] / 2, o["z1_m"]
                arc = next((e["transom"]["rise_m"] for e in self.d["entrances"] if e["door"] == o["id"] and o["width_m"] > 1.5), 0)
                head = [(s + hw, zt), (s - hw, zt)]
                if arc:
                    head = [(s + hw * math.cos(th) * 1.0, zt + arc * math.sin(th) ** .9) for th in np.linspace(0, math.pi, 25)]
                if o["z0_m"] <= .001 and not ext:
                    out += [(s - hw, z0)]
                    out += head[::-1] if head[0][0] > head[-1][0] else head
                    out += [(s + hw, z0)]
                else:
                    zb = o["z0_m"] if o["z0_m"] > .001 else -.004       # floor-level sills sit 4 mm under the floor finish
                    holes.append([(s - hw, zb), (s + hw, zb), *head])
            out.append((s1, z0))
            for x0, x1, z in reversed(seg):
                out += [(x1, z), (x0, z)]
            clean = [p for i, p in enumerate(out) if (Vector(p) - Vector(out[i - 1])).length > 1e-5]
            mid = a + u * (L / 2)
            plus_in, minus_in = (self.room_at(*(mid + n * e)) for e in (.3, -.3))
            st, pl = "limestone", "plaster"
            mats = (pl if minus_in else st, pl if plus_in else st, st) if ext else (pl, pl, pl)
            o = Part().prism([clean, *holes], lambda x, z, dd: (*(a + u * x + n * dd), z), -t / 2, t / 2, mats)
            o.obj(f"WALL {k:03d} {w['type']} {'+'.join(w['rooms'])}", self.C["Walls"], props={"l61_wall": k, "thickness_m": t})
            spans, x = [], s0
            for s, op in sorted(mine, key=lambda q: q[0]):
                if op["type"] == "door" or op.get("door_m"):
                    hw = op.get("door_m", op["width_m"]) / 2
                    spans.append((x, s - hw))
                    x = s + hw
            spans.append((x, s1))
            for x0, x1 in spans:
                if x1 - x0 > .02:
                    self.colliders.append({"a": [round(c, 3) for c in a + u * x0], "b": [round(c, 3) for c in a + u * x1], "t": t, "z0": 0, "z1": tops[0]})
        change("envelope_faces EF-001 to EF-008 (high walls drawn at the eaves line)", "1.2 m and 1.8 m stone bands hung 0.65 m outside the walls", "walls run up to their own roof on the wall line, so the stepped roofs float over them; no band in the air")
        change("partitions round the great room and at the link, hall and gallery doors", "0.12 m, set back from the 0.35 m stone walls on the same line", "0.35 m, so wall faces run through; they also carry the clerestory")
        # clerestory of the great room
        x0, y0, x1, y1 = great["rect"]
        zb, zt, t = cap, great["z"], .30
        P, G = Part(), Part()
        for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            a, b = Vector((ax, ay)), Vector((bx, by))
            L, u = (b - a).length, (b - a).normalized()
            n = Vector((u.y, -u.x))                                       # outward for this order
            F = lambda s, z, d: (*(a + u * s + n * d), z)
            P.prism([[(-t / 2, zb - .02), (L + t / 2, zb - .02), (L + t / 2, zb + .55), (-t / 2, zb + .55)]], F, -t / 2, t / 2, ("plaster", "limestone", "limestone"))
            P.prism([[(-t / 2, zt - .16), (L + t / 2, zt - .16), (L + t / 2, zt), (-t / 2, zt)]], F, -t / 2, t / 2, ("oak",) * 3)
            G.prism([[(0, zb + .55), (L, zb + .55), (L, zt - .16), (0, zt - .16)]], F, -.012, .012, ("glass",) * 3)
            m = round(L / .6)
            for i in range(m + 1):
                s = L * i / m
                deep = .16 if i % 5 else .19
                P.prism([[(s - .022, zb + .55), (s + .022, zb + .55), (s + .022, zt - .16), (s - .022, zt - .16)]], F, -.05, deep, ("bronze",) * 3)
        P.obj("CLERESTORY great room frame", self.C["Walls"], .003)
        G.obj("CLERESTORY great room glass", self.C["Openings"])
        change("great room above 4.8 m", "blank high wall; the drawings leave one face open above the entry side (L65-XR note to L06)", "closed on all four sides by a clerestory: 0.55 m stone sill, 1.09 m of glass, bronze fins on the 0.6 m module")

    # ---- roofs, ceilings, floors
    def roofs(self):
        sky = [o for o in self.d["openings"] if o["type"] == "skylight"]
        for it in self.items:
            x0, y0, x1, y1 = it["rect"]
            z, oh = it["z"], it["overhang"]
            th = .18 if z < 3.5 else .30
            hi = [j for j in self.items if j["z"] > z + .01]
            touch = lambda j, ax, v: (j["rect"][ax] <= v + EPS and j["rect"][ax + 2] >= v - EPS)
            overlap = lambda j, ax, lo, h: min(j["rect"][ax + 2], h) - max(j["rect"][ax], lo) > .05
            blocked = {"w": any(touch(j, 0, x0) and overlap(j, 1, y0, y1) for j in hi), "e": any(touch(j, 0, x1) and overlap(j, 1, y0, y1) for j in hi),
                       "s": any(touch(j, 1, y0) and overlap(j, 0, x0, x1) for j in hi), "n": any(touch(j, 1, y1) and overlap(j, 0, x0, x1) for j in hi)}
            a, b, c, d = x0 - (0 if blocked["w"] else oh), y0 - (0 if blocked["s"] else oh), x1 + (0 if blocked["e"] else oh), y1 + (0 if blocked["n"] else oh)
            holes = [[(s["c_xy"][0] + i * s["size_m"][0] / 2, s["c_xy"][1] + j * s["size_m"][1] / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                     for s in sky if x0 < s["c_xy"][0] < x1 and y0 < s["c_xy"][1] < y1 and abs(s["z_m"] - z) < .01]
            planted = bool(it.get("planted"))
            P = Part()
            P.flat([[(a + .02, b + .02), (c - .02, b + .02), (c - .02, d - .02), (a + .02, d - .02)], *holes], z, z + th - .03, ("ceiling-oak", "seam", "bronze"), "x" if (c - a) > (d - b) else "y")
            P.flat([[(a + .02, b + .02), (c - .02, b + .02), (c - .02, d - .02), (a + .02, d - .02)], *holes], z + th - .03, z + th, ("bronze", "soil" if planted else "seam", "bronze"))
            o = P.obj(f"ROOF {it['id']}", self.C["Roofs"], props={"planted": planted})
            E = Part()                                                   # fascia: a fine bronze edge with a drip shadow line
            up = .10 if planted else .05
            for lo, h, on in (((a, b), (c, b + .02), "s"), ((a, d - .02), (c, d), "n"), ((a, b), (a + .02, d), "w"), ((c - .02, b), (c, d), "e")):
                if not blocked[on]:
                    E.box((*lo, z - .03), (*h, z + th + up), "bronze", "x" if on in "ns" else "y")
            E.obj(f"FASCIA {it['id']}", self.C["Roofs"], .003)
            if not planted and th > .2:                                  # standing seams, 0.5 m, falling along the short way
                S = Part()
                if (c - a) >= (d - b):
                    for i in range(1, int((c - a) / .5)):
                        S.box((a + i * .5 - .012, b + .04, z + th), (a + i * .5 + .012, d - .04, z + th + .035), "seam", "y")
                else:
                    for i in range(1, int((d - b) / .5)):
                        S.box((a + .04, b + i * .5 - .012, z + th), (c - .04, b + i * .5 + .012, z + th + .035), "seam", "x")
                S.obj(f"SEAMS {it['id']}", self.C["Roofs"])
            if planted:
                self.sedum(it["id"], (a + .15, b + .15, c - .15, d - .15), z + th, holes)
        for s in sky:
            (x, y), (w, dd), z = s["c_xy"], s["size_m"], s["z_m"]
            zc = self.meta[s["room"]]["ceiling_z_m"] - (0 if s["room"] != "LS-GREAT" else 0)
            zc = self.ceil(s["room"])
            t = z + .30
            P = Part()
            ring = lambda e: [(x - w / 2 - e, y - dd / 2 - e), (x + w / 2 + e, y - dd / 2 - e), (x + w / 2 + e, y + dd / 2 + e), (x - w / 2 - e, y + dd / 2 + e)]
            P.flat([ring(.05), ring(-.012)], zc - .004, t + .16, ("plaster", "bronze", "plaster"))
            P.flat([ring(.07), ring(.052)], t - .02, t + .20, ("bronze",) * 3)
            P.obj(f"SKYLIGHT {s['id']} shaft", self.C["Openings"])
            Part().flat([ring(.06)], t + .17, t + .19, ("glass",) * 3).obj(f"SKYLIGHT {s['id']} glass", self.C["Openings"])

    def ceil(self, room):
        z = self.meta[room]["ceiling_z_m"]
        return 6.44 if room == "LS-GREAT" else z

    def floors_ceilings(self):
        pools = [f for f in self.d["furniture_items"] if f["kind"] in ("pool", "plunge")]
        pl = next(f for f in pools if f["kind"] == "plunge")
        if pl["bbox_m"][0] < -18.15:
            pl["bbox_m"][0] = -17.8                                       # drawn 0.10 m inside the pool
            change("wellness plunge", "west edge x -18.200, overlapping the pool by 0.10 m", "west edge x -17.800, which leaves a 0.30 m dividing wall")
            REVIEW.append("LS-WEL plunge and pool rectangles overlap by 0.10 m in the drawings (x -18.2 to -18.1); L66 trims the plunge")
        for r in self.d["floors"][0]["rooms"]:
            rid, poly = r["id"], [tuple(p) for p in r["poly_m"]]
            area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
            poly = poly if area > 0 else poly[::-1]
            m, xs, ys = self.meta[rid], [p[0] for p in poly], [p[1] for p in poly]
            f = m["finishes"]["floor"]
            wood = rid in ("LS-GREAT", "LS-KIT", "LS-DIN", "LS-PRI", "LS-DRS", "LS-GS1", "LS-GS2", "LS-GS3", "LS-LIB")
            mat = "travertine" if "stone" in f else "concrete" if "concrete" in f else "oak-boards" if wood else "limecrete"
            holes = []
            for q in pools if rid == "LS-WEL" else []:
                x0, y0, x1, y1 = q["bbox_m"]
                holes.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
            long = "y" if (max(ys) - min(ys)) > (max(xs) - min(xs)) else "x"
            Part().flat([poly, *holes], -.30, 0, ("concrete", mat, "concrete"), long).obj(f"FLOOR {rid}", self.C["Enclosed floors"], props={"room": rid, "area_m2": r["area_m2"]})
            sk = [[(s["c_xy"][0] + i * s["size_m"][0] / 2, s["c_xy"][1] + j * s["size_m"][1] / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                  for s in self.d["openings"] if s["type"] == "skylight" and s["room"] == rid]
            board = m["kind"] != "wet" and m["kind"] != "service"
            zc = self.ceil(rid)
            Part().flat([poly, *sk], zc, zc + .03, ("ceiling-oak" if board else "plaster", "plaster", "plaster"), long).obj(f"CEILING {rid}", self.C["Ceilings"])
        change("great room ceiling", "4.4 m in the room schedule under a 6.6 m roof", "raised to 6.44 m with exposed glulam ribs, so the clerestory lights the room")
        x0, y0, x1, y1 = next(i for i in self.items if i["id"] == "R-GREAT")["rect"]
        B, n = Part(), 5
        for i in range(1, n + 1):
            y = y0 + (y1 - y0) * i / (n + 1)
            B.box((x0 + .15, y - .07, 6.06), (x1 - .15, y + .07, 6.44), "oak", "x")
        B.obj("GLULAM ribs great room", self.C["Ceilings"], .006)
        for q in pools:                                                   # basins
            x0, y0, x1, y1 = q["bbox_m"]
            dp = 1.25 if q["kind"] == "pool" else 1.1
            P = Part()
            for lo, h in (((x0 - .1, y0 - .1), (x0, y1 + .1)), ((x1, y0 - .1), (x1 + .1, y1 + .1)), ((x0, y0 - .1), (x1, y0)), ((x0, y1), (x1, y1 + .1))):
                P.box((*lo, -dp), (*h, -.31), "mosaic")
            P.box((x0 - .1, y0 - .1, -dp - .1), (x1 + .1, y1 + .1, -dp), "mosaic")
            for lo, h in (((x0, y0), (x0 + .004, y1)), ((x1 - .004, y0), (x1, y1)), ((x0, y0), (x1, y0 + .004)), ((x0, y1 - .004), (x1, y1))):
                P.box((*lo, -.32), (*h, -.001), "mosaic")
            P.obj(f"BASIN {q['kind']}", self.C["LS-WEL"])
            Part().box((x0 + .004, y0 + .004, -.10), (x1 - .004, y1 - .004, -.095), "water", skip=("-x", "+x", "-y", "+y", "-z")).obj(f"WATER {q['kind']}", self.C["LS-WEL"])
            for k in range(3 if q["kind"] == "pool" else 1):              # underwater lights in the west wall
                yy = y0 + (y1 - y0) * (k + .5) / (3 if q["kind"] == "pool" else 1)
                K.light(f"BASIN {q['kind']} {k}", (x0 + .12, yy, -.6), 9, self.C["Lights"], .05, colour="#fff1da")

    # ---- windows and doors
    def openings(self):
        swing = {"D42", "D29", "D30", "D31", "D25", "D26", "D27", "D28", "D03", "D04"}
        for o in self.d["openings"]:
            if o["type"] == "skylight":
                continue
            n = Vector((*o["normal"], 0)).normalized()
            u = Vector((-n.y, n.x, 0))
            c = Vector((*o["at_xy"], 0))
            w, z0, z1 = o["width_m"], o["z0_m"], o["z1_m"]
            wall = min((v for v in self.d["walls"]), key=lambda v: self.dist(v, c))
            t = self.thickness(wall)
            M = Matrix((( u.x, -n.x, 0, c.x), (u.y, -n.y, 0, c.y), (0, 0, 1, 0), (0, 0, 0, 1)))   # local: x along the wall, -y = normal (outward)
            fr, dp = .05, .09
            P, G = Part(), Part()
            if o["type"] == "window":
                off = -.04 if t > .2 else 0
                for lo, h in (((-w / 2, off - dp / 2, z0), (-w / 2 + fr, off + dp / 2, z1)), ((w / 2 - fr, off - dp / 2, z0), (w / 2, off + dp / 2, z1)),
                              ((-w / 2 + fr, off - dp / 2, z1 - fr), (w / 2 - fr, off + dp / 2, z1)), ((-w / 2 + fr, off - dp / 2, z0), (w / 2 - fr, off + dp / 2, z0 + fr))):
                    P.box(lo, h, "bronze")
                m = max(1, math.ceil((w - .3) / 1.3))
                for i in range(1, m):
                    x = -w / 2 + w * i / m
                    P.box((x - .022, off - dp / 2, z0 + fr), (x + .022, off + dp / 2, z1 - fr), "bronze")
                G.box((-w / 2 + fr, off - .008, z0 + fr), (w / 2 - fr, off + .008, z1 - fr), "glass")
                if z0 > .3:
                    P.box((-w / 2 - .04, -t / 2 - .04, z0 - .05), (w / 2 + .04, off - dp / 2, z0 + .004), "stone-solid")
                    P.box((-w / 2, off + dp / 2, z0 - .001), (w / 2, t / 2 + .02, z0 + .022), "oak", "x")
                P.obj(f"WINDOW {o['id']} frame {o['room']}", self.C["Openings"], .002, M, 1, {"l61_opening": o["id"]})
                G.obj(f"WINDOW {o['id']} glass", self.C["Openings"], 0, M)
                continue
            ext = any(str(b).startswith("ext") for b in o["between"])
            arc = next((e["transom"]["rise_m"] for e in self.d["entrances"] if e["door"] == o["id"] and w > 1.5), 0)
            q = t / 2 + .012
            cas = "bronze" if ext else "oak"
            for s in (-1, 1):
                P.box((min(s * w / 2, s * (w / 2 - .035)), -q, 0), (max(s * w / 2, s * (w / 2 - .035)), q, z1), cas, "z")
            P.box((-w / 2, -q, z1 - .035), (w / 2, q, z1 + (.02 if arc else 0)), cas, "x")
            if arc:                                                       # vesica transom: the arc drawn with radius = span
                pts = [(w / 2 * math.cos(th), z1 + .02 + (arc - .02) * math.sin(th) ** .9) for th in np.linspace(0, math.pi, 25)]
                G.prism([pts], lambda a, b, d: (a, d, b), -.008, .008, ("glass",) * 3)
                P.tube([(x * .985, 0, z - .015) for x, z in pts], .018, "bronze", 8)
                for k in (-1, 0, 1):
                    P.tube([(0, 0, z1), (k * w * .27, 0, z1 + arc * math.sqrt(1 - (k * .54) ** 2) - .02)], .008, "bronze", 6)
            leaves = 2 if o["leaf"] in ("pair", "sliding") else 1
            lw, h = (w - .07) / leaves, z1 - .045
            openit = o["id"] in swing
            self.door_state[o["id"]] = "open" if openit else "closed"
            for i in range(leaves):
                D = Part()
                glazed = o["id"] in ("D32", "D34", "D31", "D42") or (o["between"][0].startswith("LS-LINK") or o["between"][1].startswith("LS-LINK"))
                a, b, tk = 0, lw - .004, .05
                if glazed:
                    for lo, hh in (((a, -tk / 2, .01), (a + .07, tk / 2, h)), ((b - .07, -tk / 2, .01), (b, tk / 2, h)), ((a + .07, -tk / 2, .01), (b - .07, tk / 2, .20)), ((a + .07, -tk / 2, h - .08), (b - .07, tk / 2, h))):
                        D.box(lo, hh, "bronze" if ext else "oak", "z")
                    D.box((a + .07, -.006, .20), (b - .07, .006, h - .08), "glass")
                else:
                    D.box((a, -tk / 2, .01), (b, tk / 2, h), "oak", "z")
                    if o["id"] in ("D30", "D29"):                       # the vesica of the gate, half on each leaf, as bronze inlay and pull
                        R, zc = .62, 1.25
                        for side in (-1, 1):
                            path = []
                            for th in np.linspace(-math.pi / 3, math.pi / 3, 25):
                                x = b + R / 2 - R * math.cos(th)
                                path.append((min(b - .006, x), side * (tk / 2 + .001), zc + R * math.sin(th)))
                            D.tube(path, .007, "brushed-bronze", 6)
                for side in (-1, 1):                                      # pull
                    y = side * (tk / 2 + .04)
                    x, zz, l = b - .055, 1.05, (.45 if o["id"] in ("D30", "D29", "D31", "D32", "D42") else .10)
                    D.tube([(x, y, zz - l), (x, y, zz + l)], .010, "brushed-bronze", 8)
                    for e in (-l * .8, l * .8):
                        D.tube([(x, 0, zz + e), (x, y, zz + e)], .006, "brushed-bronze", 6)
                ang = math.radians(84) if openit else 0
                # leaf 0 hangs on -x, leaf 1 is its mirror; doors open to the room side (+y)
                if i == 0:
                    L = Matrix.Translation((-w / 2 + .035, 0, 0)) @ Matrix.Rotation(ang, 4, "Z")
                else:
                    L = Matrix.Translation((w / 2 - .035, 0, 0)) @ Matrix.Rotation(-ang, 4, "Z") @ Matrix.Rotation(math.pi, 4, "Z")
                D.obj(f"DOOR {o['id']} leaf {i + 1} {'-'.join(o['between'])}".replace(":", " "), self.C["Joinery"], .002, M @ L, 1, {"l61_opening": o["id"], "state": self.door_state[o["id"]]})
            P.obj(f"DOOR {o['id']} frame", self.C["Joinery"], .002, M, 1)
            if G.f:
                G.obj(f"DOOR {o['id']} transom glass", self.C["Openings"], 0, M)
        add("doors, frames, vesica transoms, handles and sills", "the drawings give size, place, leaf type and the transom arc; the joinery is drawn here")
        for e in self.d["entrances"]:                                     # canopies from the entrance schedule
            o = next(x for x in self.d["openings"] if x["id"] == e["door"])
            if e["door"] not in ("D30", "D33"):
                continue                                                  # the others stand under eaves of at least the drawn depth or in a court
            n, cx = Vector(o["normal"]), Vector(o["at_xy"])
            y0, w, dp, z = cx.y + n.y * .175, e["canopy"]["width_m"], e["canopy"]["depth_m"], e["canopy"]["soffit_z_m"]
            ya, yb = sorted((y0, y0 + n.y * dp))
            P = Part()
            P.box((cx.x - w / 2, ya, z), (cx.x + w / 2, yb, z + .05), "ceiling-oak", "x")
            P.box((cx.x - w / 2 - .02, ya, z + .05), (cx.x + w / 2 + .02, yb + (.02 if n.y > 0 else 0), z + .16), "bronze", "x")
            for s in (-1, 1):
                yy = yb - .16 if n.y > 0 else ya + .16
                P.box((cx.x + s * (w / 2 - .14) - .07, yy - .07, 0), (cx.x + s * (w / 2 - .14) + .07, yy + .07, z), "oak", "z")
                P.box((cx.x + s * (w / 2 - .14) - .08, yy - .08, 0), (cx.x + s * (w / 2 - .14) + .08, yy + .08, .06), "bronze")
            P.obj(f"CANOPY {e['door']}", self.C["Joinery"], .004)
        # bronze seed of life over the gate
        P = Part()
        for cx, cz, r in K.seed_of_life(.62):
            P.tube([(cx + r * math.cos(t), -24.0 - .175 - .012, 3.86 + cz + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False)], .012, "brushed-bronze", 8, True)
        P.obj("GATE seed of life relief", self.C["Joinery"])
        add("bronze seed-of-life relief, 1.24 m, over the gate door", "founder design language (L58 figure); decorative, no meaning claimed beyond proportion")

    @staticmethod
    def dist(w, c):
        a, b, p = Vector(w["a"]), Vector(w["b"]), Vector((c.x, c.y))
        t = max(0, min(1, (p - a).dot(b - a) / (b - a).length_squared))
        return (a + (b - a) * t - p).length

    # ---- furniture
    def facing(self, f, kind):
        x0, y0, x1, y1 = f["bbox_m"]
        P = self.poly[f["room"]]
        X, Y = [p[0] for p in P], [p[1] for p in P]
        g = {"s": y0 - min(Y), "n": max(Y) - y1, "w": x0 - min(X), "e": max(X) - x1}
        w, d = x1 - x0, y1 - y0
        if kind in ("sofa", "bench", "wardrobe", "counter", "desk", "shelving", "lavatory"):
            g = {k: v for k, v in g.items() if (k in "sn") == (w >= d)}
        if kind in ("bed", "rest-lounger", "wc"):
            g = {k: v for k, v in g.items() if (k in "sn") == (d >= w)}
        return min(g, key=g.get), g

    def furniture(self):
        items = [dict(f, bbox_m=list(f["bbox_m"])) for f in self.d["furniture_items"]]
        turn = {"n": 0, "s": math.pi, "w": math.pi / 2, "e": -math.pi / 2}        # back (+y local) to that wall
        for f in items:                                                   # beds touch their wall and nightstands stand beside them
            if f["kind"] != "bed":
                continue
            if f["room"] == "LS-PRI":                                    # room for a nightstand on each side, chair to the west window
                f["bbox_m"][0], f["bbox_m"][2] = -19.8, -18.2
                chair = next(q for q in items if q["room"] == "LS-PRI" and q["kind"] == "armchair")
                chair["bbox_m"] = [-21.6, 16.7, -20.8, 17.5]
                change("LS-PRI bed and armchair", "bed 0.42 m from the wardrobe, armchair at the headboard", "bed moved 0.35 m west, armchair to the west window")
            side, g = self.facing(f, "bed")
            t = .06 if min(abs(w["a"][1] - w["b"][1]) for w in self.d["walls"]) == 0 else .06
            gap = g[side] - .075
            if gap > .02:
                s = 1 if side == "n" else -1
                f["bbox_m"][1] += s * gap
                f["bbox_m"][3] += s * gap
                change(f["id"], "stands %.2f m off its wall" % g[side], "headboard on the wall")
            b, room = f["bbox_m"], self.poly[f["room"]]
            X = [p[0] for p in room]
            ns = [q for q in items if q["kind"] == "nightstand" and q["room"] == f["room"]]
            for q, x in zip(ns, (b[0] - .56, b[2] + .06)):
                if min(X) + .1 < x and x + .5 < max(X) - .1:
                    q["bbox_m"] = [x, b[3] - .45, x + .5, b[3]]
            change(f"nightstands in {f['room']}", "stand apart from the bed", "one on each side of the bed")
        for f in items:
            k, r = f["kind"], f["room"]
            x0, y0, x1, y1 = f["bbox_m"]
            side, _ = self.facing(f, k)
            w, d, h = x1 - x0, y1 - y0, f["z1_m"]
            if side in "we":
                w, d = d, w
            P, bev = Part(), .004
            if k == "sofa": K.sofa(P, w, d, h)
            elif k == "armchair": K.sofa(P, w, d, h, 1, "wool")
            elif k == "bed": K.bed(P, w, d, h)
            elif k == "nightstand": K.nightstand(P, w, d, h)
            elif k == "wardrobe": K.cabinet(P, w, d, h, None, .06, .6)
            elif k == "counter":
                K.cabinet(P, w, d, h, "stone-solid", .08, .55)
                bev = .003
            elif k == "island": K.island(P, w, d, h)
            elif k == "bench": K.bench(P, w, d, h)
            elif k == "rug":
                P.box((-w / 2, -d / 2, 0), (w / 2, d / 2, .014), "rug")
            elif k == "wc": K.wc(P, w, d, h)
            elif k == "lavatory": K.lavatory(P, w, d, h)
            elif k == "shower": K.shower(P, w, d, h)
            elif k == "rest-lounger": K.lounger(P, w, d, h)
            elif k == "desk":
                P.box((-w / 2, -d / 2, h - .04), (w / 2, d / 2, h), "oak", "x")
                for s in (-1, 1):
                    P.box((s * (w / 2 - .05) - .03, -d / 2 + .05, 0), (s * (w / 2 - .05) + .03, d / 2 - .05, h - .04), "oak", "z")
            elif k == "shelving": K.shelves(P, w, d, h, 3, False)
            elif k == "steam":
                for s in (-1, 1):
                    P.box((s * w / 2 - .05, -d / 2, 0), (s * w / 2 + .05, d / 2, h), "travertine")
                P.box((-w / 2, d / 2 - .1, 0), (w / 2, d / 2, h), "travertine"), P.box((-w / 2, -d / 2, h - .1), (w / 2, d / 2, h), "travertine")
                P.box((-w / 2 + .05, d / 2 - .65, 0), (w / 2 - .05, d / 2 - .1, .45), "travertine"), P.box((-w / 2 + .05, -d / 2, .02), (w / 2 - .05, -d / 2 + .012, h - .1), "glass")
                side = "s"                                                # the glass front looks at the pool? keep the drawn box; open to the hall side
            elif k == "planter":
                P.cyl((0, 0), w * .38, 0, h, "terracotta", 40, w * .5), P.cyl((0, 0), w * .46, h - .05, h - .04, "soil", 40)
            elif k in ("pool", "plunge"):
                continue
            rugs = getattr(self, 'rugs', 0) + (k == 'rug')
            self.rugs = rugs
            M = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, .003 * (rugs % 3) if k == 'rug' else 0)) @ Matrix.Rotation(turn[side], 4, "Z")
            P.obj(f"FURN {f['id']}".replace(":", " "), self.C[r], bev, M, 2, {"l61_item": f["id"], "kind": k})
            if k == "planter":
                self.pot_plant(((x0 + x1) / 2, (y0 + y1) / 2, h - .05), self.C[r])
        self.additions()
        for c in RV.LOG:
            change(*c)
        self.items_now = items

    def pot_plant(self, p, c, r=.34, h=.95, seed=3):
        me = bpy.data.meshes.get(f"plant pot{seed}") or PL.mound(f"pot{seed}", r, h, "#4f6236", seed, .11, 420, aspect=.3)
        o = bpy.data.objects.new("PLANT pot", me)
        o.location = p
        c.objects.link(o)

    def additions(self):
        def put(fn, room, x, y, turn=0.0, bev=.004, name=None, z=0.0):
            P = Part()
            fn(P)
            return P.obj(f"L66 {name or fn.__name__} {room}", self.C[room], bev, Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z"), 2, {"l66_addition": True})
        pi = math.pi
        # great room: hearth on the entry wall, a third seating group, light rings
        def hearth(p):
            p.box((-1.6, -.05, 0), (1.6, .55, .38), "stone-solid"), p.box((-1.15, .02, .38), (1.15, .55, 6.44), "limestone")
            p.box((-.95, .0, .52), (.95, .03, 1.18), "steel-dark"), p.box((-.90, -.006, .57), (.90, .0, 1.13), "charcoal")
            for i in range(9):
                x = -.72 + .18 * i
                p.blob((x, -.03, .66 + .05 * math.sin(i * 2.3)), (.07, .03, .22 + .07 * math.sin(i * 1.7)), "glow-fire", 1, 10, 8)
            for i in range(4):
                p.tube([(-.75 + i * .38, -.035, .60), (-.45 + i * .38, -.03, .62)], .028, "charcoal", 8)
        put(hearth, "LS-GREAT", 3.55, 4.73 + .55, pi, .006)
        CH = Part()
        CH.box((2.4, 4.73, 6.9), (4.7, 5.28, 7.45), "limestone"), CH.box((2.35, 4.68, 7.45), (4.75, 5.33, 7.50), "bronze")
        CH.obj("CHIMNEY great room", self.C["Roofs"], .004)
        put(lambda p: K.sofa(p, 2.6, .95, .85), "LS-GREAT", 3.55, 8.15, 0, name="sofa facing the hearth")
        put(lambda p: p.box((-1.7, -1.1, 0), (1.7, 1.1, .014), "rug"), "LS-GREAT", 3.55, 7.0, 0, name="rug")
        put(lambda p: K.coffee(p, .5), "LS-GREAT", 3.55, 6.75, 0, name="stone table")
        put(lambda p: K.coffee(p, .42), "LS-GREAT", -4.05, 6.65, 0, name="stone table west", z=.0)
        put(lambda p: K.coffee(p, .42), "LS-GREAT", -3.28, 11.85, 0, name="stone table north")
        put(lambda p: K.table(p, 1.7, 1.0, .74), "LS-GREAT", 4.4, 11.9, pi / 2, name="reading table")
        for y, t in ((11.45, -pi / 2), (12.35, -pi / 2)):
            put(K.chair, "LS-GREAT", 3.62, y, -t, name="chair")
        def rug(p):
            ring = [(1.9 * math.cos(t), 1.9 * math.sin(t)) for t in np.linspace(0, 2 * pi, 72, endpoint=False)]
            p.flat([ring], 0, .012, ("rug",) * 3)
            K.circle_lines(p, (0, 0), [(x * 1.7, y * 1.7, q * 1.7) for x, y, q in K.seed_of_life(1.0)], .012, .035, "wool-clay", .001)
        put(rug, "LS-GREAT", 0, 9.25, 0, 0, "round rug, seed of life")
        put(lambda p: K.sofa(p, 2.2, .9, .85), "LS-GREAT", -4.05, 7.75, 0, name="sofa west")
        put(lambda p: K.sofa(p, .8, .8, .85, 1, "wool"), "LS-GREAT", 1.75, 6.2, -pi / 2, name="armchair hearth") if False else None
        put(lambda p: K.rings(p, 0, -2.5, (1.5, .9, .6)), "LS-GREAT", 0, 9.25, 0, 0, "light rings 3.0, 1.8 and 1.2 m", 6.40)
        # kitchen
        put(lambda p: K.cabinet(p, 2.65, .62, .92, "stone-solid", .08, .53), "LS-KIT", 1.53, 15.28, -pi / 2, .003, "counter east")
        put(lambda p: K.cabinet(p, 2.6, .62, 2.4, None, .08, .65), "LS-KIT", -3.43, 15.2, pi / 2, .003, "tall units")
        def north(p):
            K.cabinet(p, 3.3, .62, .92, "stone-solid", .08, .55)
            p.box((-.45, -.27, .92), (.45, .23, .928), "charcoal"), K.tap(p, 1.1, .22, .92, .2, .32)
            p.box((-1.65, .29, .92), (1.65, .31, 1.62), "stone-solid"), p.box((-1.65, .05, 1.62), (1.65, .31, 1.66), "oak", "x")
            p.box((-.55, -.12, 1.95), (.55, .31, 2.35), "bronze"), p.box((-.25, .02, 2.35), (.25, .31, 4.4), "bronze")
            for i in range(9):
                K.bowl(p, -1.45 + i * .17 + (0 if i < 5 else 1.35), .17, 1.66, .07, "ceramic" if i % 3 else "terracotta")
        put(north, "LS-KIT", .1, 20.78, 0, .003, "range wall")
        for x in (-1.75, -.95, -.15):
            put(K.stool, "LS-KIT", x, 17.0, pi, .003, "stool")
        for x in (-1.65, -.95, -.25):
            put(lambda p: K.pendant(p, 0, -2.2, .16), "LS-KIT", x, 17.5, 0, 0, "pendant", 4.4)
        # dining
        put(lambda p: K.table(p, 3.4, 1.12), "LS-DIN", 3.95, 17.5, pi / 2, name="table for ten")
        for i in range(4):
            for s in (-1, 1):
                put(K.chair, "LS-DIN", 3.95 + s * .78, 16.22 + .85 * i, -s * pi / 2, .003, "chair")
        put(K.chair, "LS-DIN", 3.95, 15.55, pi, .003, "chair"), put(K.chair, "LS-DIN", 3.95, 19.45, 0, .003, "chair")
        put(lambda p: [K.bowl(p, 0, y, 0, r, m) for y, r, m in ((-.7, .13, "ceramic"), (0, .21, "terracotta"), (.65, .11, "ceramic"))], "LS-DIN", 3.95, 17.5, 0, 0, "bowls", .74)
        for y in (16.5, 17.5, 18.5):
            put(lambda p: K.pendant(p, 0, -2.45, .24), "LS-DIN", 3.95, y, 0, 0, "pendant", 4.4)
        # library, primary bath, wellness, gate
        put(lambda p: K.shelves(p, 2.0, .34, 2.75, 4), "LS-LIB", 15.64, 9.85, pi / 2, .001, "bookcase south")
        put(lambda p: K.shelves(p, 1.05, .34, 2.75, 5), "LS-LIB", 15.64, 12.66, pi / 2, .001, "bookcase north")
        put(lambda p: K.coffee(p, .42), "LS-LIB", 18.65, 11.48, 0, name="stone table")
        put(lambda p: K.tub(p, 1.75, .82), "LS-PRIB", -20.95, 12.63, pi / 2, 0, "bath")
        put(lambda p: K.cabinet(p, 2.1, .52, .80, "stone-solid", .12, .7), "LS-PRIB", -17.8762 - .275, 12.6, -pi / 2, .003, "vanity")
        for dy in (-.5, .5):
            put(lambda p: K.bowl(p, 0, 0, 0, .19, "ceramic"), "LS-PRIB", -18.15, 12.6 + dy, 0, 0, "vanity basin", .84)
            put(lambda p: p.cyl((0, 0), .34, 0, .02, "mirror", 64), "LS-PRIB", -17.985, 12.6 + dy, 0, 0, "mirror", 1.62)
            m = [o for o in self.C["LS-PRIB"].objects if "mirror" in o.name][-1]
            m.rotation_euler = (0, -pi / 2, 0)
        put(lambda p: K.stool(p), "LS-PRIB", -20.1, 13.75, 0, 0, "bath stool")
        put(lambda p: p.box((-.45, -.7, 0), (.45, .7, .012), "rug"), "LS-PRIB", -19.75, 12.55, 0, 0, "bath mat")
        Q = Part()
        Q.cyl((0, 0), .20, 0, .42, "terracotta", 40, .26), Q.cyl((0, 0), .24, .37, .38, "soil", 40)
        Q.obj("L66 planter primary bath", self.C["LS-PRIB"], .004, Matrix.Translation((-21.45, 10.2, 0)))
        self.pot_plant((-21.45, 10.2, .37), self.C["LS-PRIB"], .45, 1.2, 9)
        def relief(p):
            for cx, cz, r in K.seed_of_life(.75):
                p.tube([(cx + r * math.cos(t), 0, cz + r * math.sin(t)) for t in np.linspace(0, 2 * pi, 64, endpoint=False)], .010, "brushed-bronze", 8, True)
        put(relief, "LS-WEL", -19.9, 9.41 - .075, 0, 0, "bronze relief", 1.95)
        put(lambda p: K.coffee(p, .4), "LS-GATE", 0, -22.95 + .0, 0, name="stone table") if False else None
        for x in (-5.45, 5.45):
            P = Part()
            P.cyl((0, 0), .24, 0, .52, "terracotta", 40, .32), P.cyl((0, 0), .29, .47, .48, "soil", 40)
            P.obj("L66 planter great room", self.C["LS-GREAT"], .004, Matrix.Translation((x, 13.2 if x > 0 else 8.35, 0)))
            self.pot_plant((x, 13.2 if x > 0 else 8.35, .46), self.C["LS-GREAT"], .5, 1.5, 7)
        add("hearth and chimney, sofa, rugs, tables, reading table, light rings in the great room", "the drawings furnish only two of its four corners")
        add("counters, tall units, range wall, stools and pendants in the kitchen", "only the island is drawn")
        add("table and ten chairs in the dining room", "the L60 furniture schedule leaves this room empty")
        add("bookcases and table in the library; bath, double vanity, mirrors and mat in the primary bath; bronze relief in the wellness studio", "not in the furniture schedule")

    # ---- landscape
    def landscape(self):
        E, beds, trees = self.land["elements"], [], {}
        order = {"stabilised-dg": -.055, "limestone-paving": -.03, "stone-setts": -.026}
        MATS = {"limestone-paving": "paving", "stabilised-dg": "dg", "stone-setts": "setts", "stone-seat": "stone-solid", "limestone-wall": "limestone", "corten": "corten", "block": "concrete"}
        water = [[tuple(p) for p in e["poly_m"]] for e in E if e["kind"] == "water"]
        ccw = lambda q: q if sum(q[i - 1][0] * q[i][1] - q[i][0] * q[i - 1][1] for i in range(len(q))) > 0 else q[::-1]
        water = [ccw(w) for w in water]
        self.hard = []
        for i, e in enumerate(E):
            k = e["kind"]
            poly = ccw([tuple(p) for p in e["poly_m"]]) if e.get("poly_m") else None
            nm = f"{k.upper()} {e['id']} {e['name']}"[:60]
            if k == "paving":
                top = order[e["material"]] + (i % 7) * .0006 + (.0003 if "landing" in e["name"].lower() else 0)
                holes = [w for w in water if all(inside(poly, *(Vector(p) * .999 + Vector((sum(q[0] for q in w) / len(w), sum(q[1] for q in w) / len(w))) * .001)) for p in w)]
                Part().flat([poly, *holes], top - .10, top, (MATS[e["material"]],) * 3).obj(nm, self.C["L Paving"], .003)
                self.hard.append(poly)
            elif k in ("seat",):
                Part().flat([poly], -.05, e["z1_m"], ("stone-solid",) * 3).obj(nm, self.C["L Walls and seats"], .012)
                self.hard.append(poly)
            elif k == "wall":
                Part().flat([poly], -.2, e["z1_m"] - .06, ("limestone",) * 3).obj(nm, self.C["L Walls and seats"], .006)
                xs, ys = [p[0] for p in poly], [p[1] for p in poly]
                Part().box((min(xs) - .03, min(ys) - .03, e["z1_m"] - .06), (max(xs) + .03, max(ys) + .03, e["z1_m"]), "stone-solid").obj(nm + " coping", self.C["L Walls and seats"], .008)
                self.hard.append(poly)
            elif k == "water":
                xs, ys = [p[0] for p in poly], [p[1] for p in poly]
                cx, cy, rnd = sum(xs) / len(xs), sum(ys) / len(ys), len(poly) > 8
                out = [(cx + (x - cx) * (1.16 if rnd else 1 + .5 / (max(xs) - min(xs))), cy + (y - cy) * (1.16 if rnd else 1 + .5 / (max(ys) - min(ys)))) for x, y in poly]
                P = Part()
                P.flat([out, poly], -.05, .06, ("stone-solid",) * 3)                                   # raised coping
                P.flat([out], -.36, -.32, ("charcoal",) * 3)
                P.flat([out, poly], -.32, -.05, ("stone-solid",) * 3)
                P.obj(nm + " basin", self.C["L Water"], .006)
                W = Part()
                W.face([(x, y, -.03) for x, y in poly], "water")
                W.obj(nm, self.C["L Water"])
                self.hard.append(out)
            elif k == "raised-bed":
                x0, y0, x1, y1 = min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)
                P = Part()
                P.flat([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(x0 + .012, y0 + .012), (x1 - .012, y0 + .012), (x1 - .012, y1 - .012), (x0 + .012, y1 - .012)]], -.05, .60, ("corten",) * 3)
                P.box((x0 + .012, y0 + .012, .3), (x1 - .012, y1 - .012, .54), "soil", skip=("-x", "+x", "-y", "+y", "-z"))
                P.obj(nm, self.C["L Walls and seats"])
                beds.append((e, poly, .54))
            elif k == "compost":
                Part().flat([poly], 0, 1.2, ("concrete",) * 3).obj(nm, self.C["L Walls and seats"], .01)
            elif k == "pergola":
                x0, y0, x1, y1 = min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly)
                P, r = Part(), e["post_m"] / 2
                for px, py in e["posts_m"]:
                    P.box((px - r, py - r, -.05), (px + r, py + r, 2.45), "corten", "z")
                for y in (y0, y1):
                    P.box((x0 - .4, y - .05, 2.45), (x1 + .4, y + .05, 2.62), "corten", "x")
                for j in range(int((x1 - x0 + .6) / .3) + 1):
                    P.box((x0 - .3 + j * .3 - .02, y0 - .45, 2.62), (x0 - .3 + j * .3 + .02, y1 + .45, 2.72), "oak", "y")
                P.obj(nm, self.C["L Walls and seats"], .003)
                rng = np.random.default_rng(4)
                q = np.c_[rng.uniform(x0 - .4, x1 + .4, 5200), rng.uniform(y0 - .5, y1 + .5, 5200), 2.74 + rng.random(5200) ** 2 * .22]
                q = q[(np.sin(q[:, 0] * 1.9) + np.cos(q[:, 1] * 2.3 + q[:, 0])) > -.75]
                V, F = PL.leaves(q, np.tile([0, 0, .2], (len(q), 1)), .13, rng, .5)
                me = PL.quads_mesh("vine canopy", V, F, [PL.leaf_material("leaf vine", "#5f7a35")], np.zeros(len(F)), rng.random(len(F)))
                ob = bpy.data.objects.new("PLANT vine canopy", me)
                self.C["L Planting"].objects.link(ob)
            elif k == "tree":
                trees.setdefault((e["planting"][0]["species"], e["height_m"], e["crown_r_m"]), []).append((e["id"], e["c_m"]))
            elif k in ("bed", "hedge"):
                beds.append((e, poly, -.03))
                S = Part()
                S.flat([poly], -.12, -.03, ("soil",) * 3)
                S.obj(nm + " soil", self.C["L Planting"])
        # mandala inlay of the ceremonial garden: Fibonacci radii and six vesica petals (L60 overlay), as 10 mm bronze joints on the axis
        P, c, zz = Part(), (0, -9.0), -.0225
        P.flat([[(c[0] + 3.0 * math.cos(t), c[1] + 3.0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)]], -.10, zz - .003, ("stone-solid",) * 3)
        K.circle_lines(P, c, [(0, 0, r) for r in (.6, 1.2, 1.8, 2.95)] + [(1.2 * math.cos(math.pi / 3 * k), 1.2 * math.sin(math.pi / 3 * k), 1.2) for k in range(6)], zz, .022, "brushed-bronze", 0)
        P.obj("INLAY ceremonial mandala", self.C["L Paving"])
        add("stone roundel with bronze mandala joints in the ceremonial garden floor", "L60 draws the figure as a gold overlay (Fibonacci radii, six vesica petals); here it is built as flush joints 22 mm wide")
        P = Part()
        for q in self.land["inlays"]:
            for z in q["circles"]:
                K.circle_lines(P, z["c_m"], [(0, 0, z["r_m"])], -.0195, .03, "brushed-bronze", 0)
        P.obj("INLAY forecourt roundel", self.C["L Paving"])
        bark = K.material("bark")
        for s, (key, at) in enumerate(sorted(trees.items(), key=str)):
            sp, h, r = key
            n = min(len(at), 3)
            me = [PL.tree_mesh(sp, h, r, 100 * s + j, bark) for j in range(n)]
            for j, (tid, (x, y)) in enumerate(at):
                o = bpy.data.objects.new(f"TREE {tid} {sp}", me[j % n])
                o.location, o.rotation_euler, sc = (x, y, -.05), (0, 0, j * 2.399), 1 + .06 * math.sin(j * 5)
                o.scale = (sc, sc, sc)
                self.C["L Trees"].objects.link(o)
        self.plant_beds(beds)

    KIND = {"coffeeberry": ("mound", .42, .9, "#475a2c", .05, 1500, None, 0), "ceanothus": ("mound", .45, .45, "#3f5a30", .035, 1200, "#6f7fb5", 60), "toyon": ("mound", .45, 1.2, "#48602c", .06, 1300, None, 0),
            "california-fuchsia": ("mound", .30, .32, "#7d8768", .035, 700, "#b0553c", 18), "white-sage-relative": ("mound", .30, .30, "#6e8450", .07, 420, "#94566c", 8),
            "yarrow": ("mound", .24, .38, "#7c8c58", .04, 500, "#e4dcbd", 16), "buckwheat": ("mound", .38, .50, "#6f7a4c", .03, 900, "#d3bba4", 26), "cleveland-sage": ("mound", .45, .75, "#7e8a70", .045, 900, "#7c7fa6", 22),
            "lavender": ("mound", .28, .42, "#7b8a72", .045, 600, "#7a68a8", 60), "rosemary": ("mound", .30, .35, "#4d6248", .03, 900, None, 0), "culinary-herbs": ("mound", .17, .26, "#54783a", .045, 380, "#cbbfe0", 8),
            "annual-vegetables": ("mound", .20, .28, "#5f8a3a", .13, 120, None, 0), "yerba-mansa": ("mound", .22, .25, "#5f7a40", .12, 110, "#f3efe2", 8), "purple-needlegrass": ("tuft", .55, .22, "#a39a5e", 0, 90, None, 0),
            "carex-lawn": ("tuft", .10, .16, "#5f7f38", 0, 70, None, 0), "native-meadow": ("tuft", .30, .2, "#a59a58", 0, 80, None, 0)}

    def source(self, sp, n=2):
        out = []
        for i in range(n):
            nm = f"SRC {sp} {i}"
            if nm in bpy.data.objects:
                out.append(bpy.data.objects[nm])
                continue
            k, r, h, col, leaf, cnt, fl, spk = self.KIND[sp]
            me = PL.mound(f"{sp} {i}", r, h, col, 11 + i, leaf, cnt, fl, spk) if k == "mound" else PL.tuft(f"{sp} {i}", h, r, col, 11 + i, cnt)
            out.append(bpy.data.objects.new(nm, me))
        return out

    def plant_beds(self, beds):
        rng = np.random.default_rng(66)
        by = {}
        for e, poly, z in beds:
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            for q in e["planting"]:
                sp = q["species"]
                if sp not in self.KIND:
                    continue
                area = abs(sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))) / 2
                r = self.KIND[sp][1]
                n = int(area * q["cover"] / (math.pi * r * r) * 1.5) + 1
                got = 0
                for _ in range(n * 6):
                    x, y = rng.uniform(min(xs) + r * .5, max(xs) - r * .5), rng.uniform(min(ys) + r * .5, max(ys) - r * .5)
                    if inside(poly, x, y):
                        by.setdefault(sp, []).append((x, y, z))
                        got += 1
                        if got >= n:
                            break
        for i, (sp, pts) in enumerate(sorted(by.items())):
            PL.scatter(f"PLANT {sp}", pts, rng.uniform(.75, 1.2, len(pts)), self.source(sp), self.C["L Planting"], i)

    def sedum(self, rid, rect, z, holes):
        rng = np.random.default_rng(len(rid))
        x0, y0, x1, y1 = rect
        n = int((x1 - x0) * (y1 - y0) * 17)
        p = np.c_[rng.uniform(x0, x1, n), rng.uniform(y0, y1, n), np.full(n, z - .01)]
        keep = [not any(min(a for a, _ in h) - .3 < q[0] < max(a for a, _ in h) + .3 and min(b for _, b in h) - .3 < q[1] < max(b for _, b in h) + .3 for h in holes) for q in p]
        if "SRC sedum 0" not in bpy.data.objects:
            for i, (c, f) in enumerate((("#7f8a4a", "#d9c25a"), ("#6d7d45", None), ("#93804e", "#b56a5a"))):
                bpy.data.objects.new(f"SRC sedum {i}", PL.mound(f"sedum {i}", .20, .10, c, 40 + i, .035, 190, f, 14))
        PL.scatter(f"PLANT sedum {rid}", p[keep], rng.uniform(.7, 1.35, sum(keep)), [bpy.data.objects[f"SRC sedum {i}"] for i in range(3)], self.C["Roofs"], 7)

    # ---- the real ground around it
    def terrain(self):
        T = json.loads((ROOT / "twin/data/twin.json").read_text())["terrain"]
        px = np.asarray(Image.open(ROOT / "twin/data" / T["file10"]).convert("RGB")).astype(float)
        H = T["zmin"] + (px[..., 0] * 256 + px[..., 1]) / 65535 * (T["zmax"] - T["zmin"])

        def h(x, y):
            fi, fj = np.clip((T["ytop"] - y) / T["step"], 0, H.shape[0] - 1.001), np.clip((x - T["x0"]) / T["step"], 0, H.shape[1] - 1.001)
            i, j = fi.astype(int), fj.astype(int)
            a, b = fi - i, fj - j
            return H[i, j] * (1 - a) * (1 - b) + H[i, j + 1] * (1 - a) * b + H[i + 1, j] * a * (1 - b) + H[i + 1, j + 1] * a * b
        X, Y = SITE["x"], SITE["y"]
        gx, gy = np.meshgrid(np.linspace(-24, 24, 9), np.linspace(-24, 24, 9))
        datum = float(h(X + gx, Y + gy).mean())
        self.datum = round(datum, 2)

        def z(x, y):                                                      # the L61 garden assumes level ground; beyond it the land is the record
            dx, dy = np.maximum(np.abs(x) - 52, 0), np.maximum(np.maximum(-54 - y, y - 42), 0)
            t = np.clip(np.hypot(dx, dy) / 60, 0, 1)
            t = t * t * (3 - 2 * t)
            return -.06 * (1 - t) + t * (h(X + x, Y + y) - datum) + (.02 * np.sin(x * .7) * np.cos(y * .6)) * (t > 0)
        self.ground_z = z
        # radial grid: fine near the house, coarse at the skyline, kept to the mapped tile
        r = np.r_[np.linspace(0, 130, 66), np.geomspace(133, 3300, 120)[0:]]
        A = 220
        th = np.linspace(0, 2 * np.pi, A, endpoint=False)
        R, TH = np.meshgrid(r[1:], th, indexing="ij")
        gx, gy = np.r_[0, (R * np.cos(TH)).ravel()], np.r_[0, (R * np.sin(TH)).ravel()]
        gx, gy = np.clip(gx + X, 5, 6250) - X, np.clip(gy + Y, 5, 4668) - Y
        V = np.c_[gx, gy, z(gx, gy)]
        F = [(0, 1 + j, 1 + (j + 1) % A) for j in range(A)]
        n = len(r) - 1
        F += [(1 + i * A + j, 1 + (i + 1) * A + j, 1 + (i + 1) * A + (j + 1) % A, 1 + i * A + (j + 1) % A) for i in range(n - 1) for j in range(A)]
        me = bpy.data.meshes.new("ground")
        me.from_pydata(V.tolist(), [], F)
        me.update()
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        uv = me.uv_layers.new(name="UVMap")
        li = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", li)
        uv.data.foreach_set("uv", (V[li][:, :2] / 4.0).astype(np.float32).ravel())
        mu = me.uv_layers.new(name="map")
        mu.data.foreach_set("uv", np.c_[(V[li][:, 0] + X) / T["width"], (V[li][:, 1] + Y) / T["height"]].astype(np.float32).ravel())
        o = bpy.data.objects.new("GROUND Black Mountain (USGS 3DEP 10 m)", me)
        self.C["Site context"].objects.link(o)
        self.ground_mesh = me
        g = K.material("grass-ground").copy()
        g.name = "ground recorded colour"
        nt = g.node_tree
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(ROOT / "twin/data/ground.jpg"))
        um = nt.nodes.new("ShaderNodeUVMap")
        um.uv_map = "map"
        nt.links.new(um.outputs[0], im.inputs[0])
        b = nt.nodes["Principled BSDF"]
        c = b.inputs["Base Color"].links[0].from_socket
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MIX"
        geo, ln, mr = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMapRange")
        ln.operation = "LENGTH"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 70, 190
        nt.links.new(geo.outputs["Position"], ln.inputs[0])
        nt.links.new(ln.outputs["Value"], mr.inputs[0])
        A_, B_ = [s for s in mx.inputs if s.type == "RGBA"][:2]
        nt.links.new(mr.outputs[0], [s for s in mx.inputs if s.name == "Factor" and s.enabled][0])
        nt.links.new(c, A_), nt.links.new(im.outputs[0], B_)
        nt.links.new([s for s in mx.outputs if s.type == "RGBA" and s.enabled][0], b.inputs["Base Color"])
        me.materials.append(g)
        N = json.loads((ROOT / "twin/data/nature.json").read_text())["far"]
        fp = np.asarray(Image.open(ROOT / "twin/data" / N["file"]).convert("RGB")).astype(float)
        fz = (fp[..., 0] * 256 + fp[..., 1]) / 65535 * N["zmax"]
        q = N["n"]
        fx, fy = np.meshgrid(N["x0"] + np.arange(q) * N["step"], N["ytop"] - np.arange(q) * N["step"])
        near = (fx > 150) & (fx < T["width"] - 150) & (fy > 150) & (fy < T["height"] - 150)
        FV = np.c_[(fx - X).ravel(), (fy - Y).ravel(), (fz - datum - 12 * ~near - 60 * near).ravel()]
        FF = [(i * q + j, (i + 1) * q + j, (i + 1) * q + j + 1, i * q + j + 1) for i in range(q - 1) for j in range(q - 1) if not (near[i, j] and near[i + 1, j + 1] and near[i, j + 1] and near[i + 1, j])]
        fm = bpy.data.meshes.new("far ground")
        fm.from_pydata(FV.tolist(), [], FF)
        fm.polygons.foreach_set("use_smooth", [True] * len(FF))
        hz = bpy.data.materials.new("far hills")
        hz.use_nodes = True
        nb = hz.node_tree.nodes["Principled BSDF"]
        nb.inputs["Base Color"].default_value, nb.inputs["Roughness"].default_value = (.115, .125, .085, 1), 1
        em = hz.node_tree                                                 # aerial perspective: distant hills lift toward the sky colour
        cd, mp, bl, ems = (em.nodes.new(t) for t in ("ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeMixShader", "ShaderNodeEmission"))
        mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value, mp.inputs["To Max"].default_value = 1500, 24000, .8
        ems.inputs[0].default_value, ems.inputs[1].default_value = (.42, .50, .62, 1), .55
        em.links.new(cd.outputs["View Distance"], mp.inputs[0]), em.links.new(mp.outputs[0], bl.inputs[0])
        em.links.new(nb.outputs[0], bl.inputs[1]), em.links.new(ems.outputs[0], bl.inputs[2]), em.links.new(bl.outputs[0], em.nodes["Material Output"].inputs["Surface"])
        fm.materials.append(hz)
        self.C["Site context"].objects.link(bpy.data.objects.new("GROUND far skyline (USGS 3DEP 1 arc-second)", fm))
        # mapped trees (lidar crowns) as instances of three grown oaks and shrubs
        raw = np.frombuffer((ROOT / "twin/data/trees.bin").read_bytes(), dtype=np.dtype([("x", "<u2"), ("y", "<u2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")]))
        tx, ty, hh, kk = raw["x"] / 10. - X, raw["y"] / 10. - Y, raw["h"] / 8., raw["k"]
        dist = np.hypot(tx, ty)
        clear = ~((np.abs(tx) < 60) & (ty > -62) & (ty < 50))
        far = np.random.default_rng(1).random(len(tx)) < np.clip(1500 / np.maximum(dist, 1), 0, 1)
        keep = clear & (dist < 2600) & ((kk < 2) & (hh > 2.5) & far | (kk == 2) & (dist < 420))
        bark = K.material("bark")
        src = [PL.tree_mesh("coast-live-oak", 8.0, 4.4, 900 + i, bark, .22, .10) for i in range(3)]
        S = [bpy.data.objects.new(f"SRC context oak {i}", m) for i, m in enumerate(src)]
        big, small = keep & (kk < 2), keep & (kk == 2)
        pts = lambda m: np.c_[tx[m], ty[m], z(tx[m], ty[m]) - .15]
        PL.scatter("CONTEXT mapped trees", pts(big), hh[big] / 8, S, self.C["Site context"], 3)
        PL.scatter("CONTEXT mapped shrubs", pts(small), np.clip(hh[small], .5, 3), [bpy.data.objects.new("SRC chaparral", PL.mound("chaparral", .75, 1.0, "#5a6338", 5, .11, 520))], self.C["Site context"], 5)
        self.context = {"mapped_trees": int(big.sum()), "mapped_shrubs": int(small.sum()), "datum_m": self.datum}

    def meadow(self):
        rng = np.random.default_rng(12)
        n = 420000
        rad = 105 * np.sqrt(rng.random(n)) ** 1.0
        a = rng.uniform(0, 2 * math.pi, n)
        x, y = rad * np.cos(a), rad * np.sin(a) - 8
        ok = np.ones(n, bool)
        rects = [(min(p[0] for p in q) - .15, min(p[1] for p in q) - .15, max(p[0] for p in q) + .15, max(p[1] for p in q) + .15, q) for q in self.hard]
        house = [(i["rect"][0] - 1.5, i["rect"][1] - 1.5, i["rect"][2] + 1.5, i["rect"][3] + 1.5) for i in self.items]
        for x0, y0, x1, y1 in house:
            ok &= ~((x > x0) & (x < x1) & (y > y0) & (y < y1))
        for x0, y0, x1, y1, q in rects:
            m = (x > x0) & (x < x1) & (y > y0) & (y < y1) & ok
            if len(q) == 4:
                ok &= ~m
            else:
                for i in np.where(m)[0]:
                    ok[i] = not inside(q, x[i], y[i])
        for e in self.land["elements"]:
            if e["kind"] in ("bed", "hedge", "raised-bed"):
                q = e["poly_m"]
                m = (x > min(p[0] for p in q)) & (x < max(p[0] for p in q)) & (y > min(p[1] for p in q)) & (y < max(p[1] for p in q))
                ok &= ~m
        patch = np.sin(x * .13 + 1) * np.cos(y * .11) + .5 * np.sin(x * .31 + y * .27)
        ok &= rng.random(n) < .72 + .28 * patch
        p = np.c_[x, y, self.ground_z(x, y) - .01][ok]
        src = [bpy.data.objects.new(f"SRC meadow {i}", PL.tuft(f"meadow {i}", h, .42, c, 60 + i, b, .0055, .55)) for i, (h, c, b) in enumerate(((.30, "#a89a5c", 110), (.24, "#8f8f4e", 120), (.38, "#b5a56a", 80), (.20, "#76843f", 120)))]
        src += [bpy.data.objects.new(f"SRC meadow fill {i}", PL.tuft(f"meadow fill {i}", .2 + .05 * i, .5, c, 80 + i, 130, .006, .6)) for i, c in enumerate(("#a6985a", "#98924f", "#b3a468", "#8b8c4a"))]
        src += [bpy.data.objects.new("SRC meadow yarrow", PL.mound("meadow yarrow", .12, .27, "#7c8c58", 71, .03, 110, "#efe9d6", 6)), bpy.data.objects.new("SRC meadow poppy", PL.mound("meadow poppy", .10, .20, "#7f9060", 72, .028, 100, "#dd9130", 4))]
        PL.scatter("PLANT native meadow", p, rng.uniform(.65, 1.25, len(p)), src, self.C["L Planting"], 21)
        A = Part()                                                       # Zone 0: 1.5 m of stabilised granite round every building (L61 rule)
        for k, (x0, y0, x1, y1) in enumerate(house):
            wet = [q["bbox_m"] for q in self.d["furniture_items"] if q["kind"] in ("pool", "plunge")]      # keep the basins open
            wet = [(a, b, c, d) for a, b, c, d in wet if a < x1 and c > x0 and b < y1 and d > y0]
            A.flat([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], *[[(max(a, x0) , max(b, y0)), (min(c, x1), max(b, y0)), (min(c, x1), min(d, y1)), (max(a, x0), min(d, y1))] for a, b, c, d in wet]], -.12, -.050 - .0008 * k, ("dg",) * 3)          # overlapping aprons never share a plane
        A.obj("APRON zone 0, 1.5 m stabilised granite", self.C["L Paving"])

    def open_ground_at_water(self):
        """Cut the ground sheet away inside every basin, indoors and out: water shows its basin, not a lawn just under or over the surface."""
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(self.ground_mesh)
        for o in [o for o in bpy.data.objects if o.name.startswith("WATER") and not o.name.endswith("basin")]:
            v = [(o.matrix_world @ q.co) for q in o.data.vertices]
            x0, x1, y0, y1 = min(q.x for q in v) - .03, max(q.x for q in v) + .03, min(q.y for q in v) - .03, max(q.y for q in v) + .03
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if len(v) > 12:                                               # a bowl
                P = [(cx + (x1 - x0) / 2 * math.cos(t), cy + (y1 - y0) / 2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
            else:
                P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

            def near():
                return [f for f in bm.faces if min(q.co.x for q in f.verts) < x1 and max(q.co.x for q in f.verts) > x0 and min(q.co.y for q in f.verts) < y1 and max(q.co.y for q in f.verts) > y0]
            for a, b in zip(P, P[1:] + P[:1]):
                fs = near()
                bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({q for f in fs for q in f.verts}), dist=1e-5, plane_co=(*a, 0), plane_no=(b[1] - a[1], a[0] - b[0], 0))
            gone = [f for f in near() if inside(P, *f.calc_center_median()[:2])]
            assert gone, o.name
            bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(self.ground_mesh)
        bm.free()

    # ---- light and cameras
    def lights(self):
        L = self.C["Lights"]
        for r in self.d["rooms"]:
            if r["kind"] == "service":
                continue
            P = self.poly[r["id"]]
            x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
            lx, ly = max(.3, (x1 - x0) * .55), max(.3, (y1 - y0) * .62)
            z = 4.35 if r["id"] == "LS-GREAT" else self.ceil(r["id"]) - .05
            K.light(f"ROOM {r['id']}", ((x0 + x1) / 2, (y0 + y1) / 2, z), 5.0 * (x1 - x0) * (y1 - y0) ** 1.0, L, kind="AREA", dims=(lx, ly), colour="#ffe7cd")
        K.light("RINGS great room", (0, 9.25, 3.8), 120, L, .5)
        K.light("HEARTH glow", (3.55, 5.75, .9), 45, L, .3, colour="#ff9a4d")
        for x in (3.95,):
            for y in (16.5, 17.5, 18.5):
                K.light(f"PENDANT dining {y}", (x, y, 1.9), 22, L, .12)
        for x in (-1.65, -.95, -.25):
            K.light(f"PENDANT kitchen {x}", (x, 17.5, 2.12), 14, L, .1)
        F = Part()
        spots = [(s * 4.05, y) for s in (-1, 1) for y in (-20.0, -13.1, -7.1, -1.0)] + [(s * 2.9, y) for s in (-1, 1) for y in (-52, -47.5, -43, -38.5)] + [(-34, 5.6), (-30, 5.6), (-10.96, 20.5), (-10.96, 12.5), (-11.1, 25)]
        for x, y in spots:                                                # low bronze path lights
            F.cyl((x, y), .035, -.05, .55, "bronze", 16), F.cyl((x, y), .075, .55, .57, "bronze", 24), F.cyl((x, y), .032, .50, .548, "glow", 16)
            K.light(f"PATH {x:.1f} {y:.1f}", (x, y, .46), 5, L, .04)
        F.obj("PATH LIGHTS bronze", self.C["L Walls and seats"])
        for s in (-1, 1):                                                 # wall washers either side of the gate and under the canopy
            G = Part()
            G.box((s * 4.2 - .06, -24.175 - .09, 1.7), (s * 4.2 + .06, -24.175, 2.25), "bronze"), G.box((s * 4.2 - .045, -24.175 - .075, 1.69), (s * 4.2 + .045, -24.175 - .015, 1.70), "glow")
            G.obj(f"GATE wall light {s}", self.C["Joinery"], .003)
            K.light(f"GATE wash {s}", (s * 4.2, -24.42, 1.95), 16, L, .08)
        K.light("GATE canopy", (0, -25.1, 2.68), 22, L, kind="AREA", dims=(2.8, 1.2))
        add("path lights, gate wall lights, canopy light and room lighting", "no lighting plan is drawn")

    def cameras(self):
        import importlib
        sys.path.insert(0, str(ROOT / "production"))
        cams = importlib.import_module("bmtk.cameras")
        V = [("EXT 01 gate and forecourt", (-1.1, -49.5, 1.65), (.1, -20, 2.7), 30), ("EXT 02 ceremonial garden", (0, -20.0, 1.6), (0, 4, 2.55), 19), ("EXT 03 aerial south-west", (-52, -66, 34), (0, -4, 0), 34),
             ("EXT 04 wellness court", (-36.6, -3.0, 1.65), (-22, 7.2, 1.9), 22), ("EXT 05 emerald garden and great room", (-9.2, 25.4, 1.6), (-8.4, 8, 2.9), 22), ("EXT 06 kitchen garden", (-14, 42.5, 2.1), (0, 18, 3.1), 26),
             ("EXT 07 aerial north-east", (46, 62, 30), (0, 2, 0), 34), ("INT 01 great room", (-5.3, 10.75, 1.5), (3.9, 5.6, 1.95), 17), ("INT 02 dining", (2.5, 14.35, 1.55), (4.9, 20.4, 1.35), 19),
             ("INT 03 kitchen", (-3.0, 14.2, 1.55), (.5, 20.3, 1.45), 18), ("INT 04 wellness pool", (-15.8, 6.0, 1.55), (-20.6, -1.8, .75), 18), ("INT 05 primary suite", (-15.9, 16.4, 1.5), (-20.4, 21.2, 1.15), 18),
             ("INT 06 library", (21.3, 9.1, 1.5), (15.6, 12.9, 1.35), 19), ("INT 07 axial gallery", (-5.25, -20.2, 1.55), (-5.25, 0, 1.6), 26), ("INT 08 primary bath", (-20.1, 15.45, 1.5), (-19.75, 10.0, 1.0), 17),
             ("INT 09 gate pavilion", (0, -23.75, 1.55), (0, 0, 1.75), 19)]
        for n, a, b, l in V:
            cams.make_camera("CAM " + n, a, b, l, self.C["Cameras"], two_point="aerial" not in n, clip_end=9000)
        bpy.context.scene.camera = bpy.data.objects["CAM EXT 01 gate and forecourt"]


def main(out, tex):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    K.TEX = Path(tex).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system, s.unit_settings.scale_length = "METRIC", 1
    e = Estate()
    for step in (e.floors_ceilings, e.walls, e.roofs, e.openings, e.furniture, e.landscape, e.terrain, e.meadow, e.open_ground_at_water, e.lights, e.cameras):
        step()
        print("built", step.__name__, len(bpy.data.objects), flush=True)
    sys.path.insert(0, str(ROOT / "production"))
    from bmtk import lighting
    lighting.apply("golden-hour", s)
    s["l66_status"] = "Concept design. Reconstruction from the L60/L61 drawings with L66 design development. Not surveyed, engineered, approved, placed or permitted."
    s["l66_source"] = "SacredRebel/black-mountain-spatial@4363cb4 docs/master-plan/l61/production/" + KEY
    path = out / "lemuria-signature-estate-l66.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    (HERE / "design-development-l66.json").write_text(json.dumps({"estate": KEY, "status": s["l66_status"], "source": s["l66_source"], "added": ADDED, "changed_from_drawings": CHANGED, "review_for_L06": REVIEW,
        "doors_shown_open": sorted(k for k, v in e.door_state.items() if v == "open"), "view_context": {**SITE, **e.context, "note": "twin frame, metres; a script candidate used only to give the renders real ground, skyline and mapped trees. D3 and D4 are open: not a placement."}}, indent=1) + "\n")
    (out / "colliders.json").write_text(json.dumps(e.colliders))
    print("saved", path, path.stat().st_size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
