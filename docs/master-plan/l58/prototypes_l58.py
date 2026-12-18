"""L58 geometric prototypes: three unplaced architectural studies organised by the Lemuria language.

These fill program types in the founder vision that the V46 packages leave as rectangles or omit:
meditation environments, a healing treatment cluster and a community council house. They are
UNPLACED STUDIES: no parcel, no permit path chosen, no capacity commitment. Use type is recorded so the
regulatory matrix can classify them. They are not the Temple / Indigenous Wisdom Center, which stays with
tribal consultation.

Every dimension below derives from named parameters on the 0.6 m Fibonacci module.
"""
from __future__ import annotations
import math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "models" / "lemuria-language"))
import lemuria_geometry as G  # noqa: E402

F = G.MODULE


def _edge(pts, k):
    a, b = pts[k], pts[(k + 1) % len(pts)]; L = math.dist(a, b); n = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L)
    return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], [round(n[0], 6), round(n[1], 6)], L


def _r(pts): return [[round(x, 4), round(y, 4)] for x, y in pts]


def _seat(c, s=0.6, kind="seat"): return {"kind": kind, "bb": [c[0] - s / 2, c[1] - s / 2, c[0] + s / 2, c[1] + s / 2]}


def _ring_seats(c, radii, step, skip_dirs=(), skip_half_deg=12, s=0.55, kind="seat"):
    out = []
    for rr in radii:
        n = max(6, int(2 * math.pi * rr / step))
        for k in range(n):
            a = 360 * k / n
            if any(min(abs(a - d), 360 - abs(a - d)) < skip_half_deg for d in skip_dirs): continue
            out.append(_seat((c[0] + rr * math.cos(math.radians(a)), c[1] + rr * math.sin(math.radians(a))), s, kind))
    return out


def _window(i, room, k, pts, w, sill, head, lv=0):
    at, n, L = _edge(pts, k); return {"id": f"W{i:02d}", "room": room, "level": lv, "facade": f"edge-{k}", "at": [round(at[0], 4), round(at[1], 4)], "normal": n, "width_m": w, "sill_m": sill, "head_m": head}


def _door(i, a, b, cls, leaf, w, at, n, lv=0, note=""):
    return {"id": f"D{i:02d}", "source_id": None, "between": [a, b], "class": cls, "leaf": leaf, "width_m": w, "height_m": 2.1, "at": [round(at[0], 4), round(at[1], 4)], "normal": [round(n[0], 6), round(n[1], 6)], "level": lv, "note": note}


# ------------------------------------------------------------------ 1. hexagonal meditation pavilion
def meditation_pavilion():
    s = 8 * F                     # side = circumradius = 4.8 m (Fibonacci 8 x module)
    hexp = G.regular_polygon(6, s, (0, 0), 0)        # flat top/bottom; edge 4 is the front (-Y)
    eave, apex, oc = 5 * F, 13 * F, 1 * F            # 3.0, 7.8, 0.6 m
    rooms = [{"id": "MP-HALL", "name": "Meditation hall", "kind": "room", "level": 0, "poly": _r(hexp), "schedule_m2": round(G.polygon_area(hexp), 2), "note": "single room under a pyramidal roof with an oculus",
              "furniture": _ring_seats((0, 0), [2 * F * 2, 2 * F * 2 + 1.2], 1.0, skip_dirs=(270,), skip_half_deg=22, s=0.7, kind="cushion")}]
    at, n, _ = _edge(hexp, 4)
    doors = [_door(1, "MP-HALL", "ext:front", "accessible", "pair", 1.22, at, n, note="vesica gateway: opening 1.22 m inside a 2.4 x 4.16 m lens frame")]
    wins = [_window(i + 1, "MP-HALL", k, hexp, 2.4, 0.45, 2.4) for i, k in enumerate((0, 1, 2, 3, 5))]
    ves = G.vesica((at[0], at[1]), 2.4, 0)
    sol = G.seed_of_life((0, 0), s / 2)
    fol = G.flower_of_life((0, 0), s / 2, rings=1)
    veranda = G.poly(G.regular_polygon(6, s + 2 * F * 2 / math.cos(math.pi / 6), (0, 0), 0))
    overlay = sol["primitives"] + [fol["primitives"][-1], veranda] + ves["primitives"]
    m = {"id": "bm-l58/meditation/pavilion", "package": "bm-l58/meditation", "name": "Hexagonal meditation pavilion", "use": "meditation / quiet room (accessory to retreat or open space use)",
         "source": "L58 prototype", "floor_to_floor": eave, "levels": 1, "eave": eave, "ridge": apex, "W": 2 * s, "D": s * 3 ** 0.5,
         "roof": {"type": "composite", "items": [{"type": "pyramid", "sides": 6, "eave_circumradius": s, "overhang": 0.3, "apex": apex, "oculus_r": oc, "rot_deg": 0},
                                                 {"type": "band", "sides": 6, "r_in": s + 0.3, "r_out": s + 2.4 / math.cos(math.pi / 6), "z_in": eave - 0.35, "z_out": 2.7, "rot_deg": 0}]},
         "glazing": "punched", "materials": ["rammed earth", "oak glulam", "zinc standing seam", "limestone floor", "low-iron glass oculus"],
         "rooms": rooms, "doors": doors, "windows": wins, "covered": [], "walls": True, "geometry_overlay": overlay,
         "geometry": {"construction": "regular hexagon, side 4.8 m (8F); seed of life r = 2.4 m sets the cushion rings (r 4.8? no: rings at 4.8/2 x 2 = 4.8 is the wall) ",
                      "side_m": s, "floor_m2": round(G.polygon_area(hexp), 2), "eave_m": eave, "apex_m": apex, "oculus_r_m": oc,
                      "veranda_depth_m": 2.4, "roof_pitch_deg": round(math.degrees(math.atan((apex - eave) / (s * math.cos(math.pi / 6) - oc))), 1),
                      "vesica_gate": {"r_m": 2.4, "lens_w_m": ves["lens_width_m"], "lens_h_m": ves["lens_height_m"]}},
         "geometry_notes": ["Hexagon side 4.8 m (8 × 0.6 m module); floor 59.9 m²; eave 3.0 m (5F), apex 7.8 m (13F), oculus r 0.6 m (1F); veranda roof eave 2.7 m on 6 posts.",
                            "Gold: seed of life r 2.4 m (half the side) and the flower-of-life bound; the 2.4 m veranda ring is the outer hexagon.",
                            "The entry is a vesica gateway (r 2.4 m: lens 2.4 × 4.16 m) on the front axis; set the axis east-west or to the view at placement.",
                            "Seating rings at 2.4 / 3.6 m leave the entry sector and a 1.5 m turning zone clear."]}
    m["geometry"]["construction"] = "regular hexagon of side 4.8 m (8F); seed-of-life circles r = 2.4 m; seating rings r = 2.4 and 3.6 m; veranda hexagon offset 2.4 m"
    fp = _r(G.regular_polygon(6, s + 2.4 / math.cos(math.pi / 6), (0, 0), 0))
    return m, fp


# ------------------------------------------------------------------ 2. seed-of-life healing cluster
def healing_cluster():
    side = 5 * F                  # 3.0 m cells: area 23.38 m2 each
    cells = G.hex_cells((0, 0), side, rings=1, rot_deg=0)
    def cell_at(deg):
        d = side * 3 ** 0.5; c = (round(d * math.cos(math.radians(deg)), 4), round(d * math.sin(math.radians(deg)), 4))
        return next(x for x in cells if abs(x["centre"][0] - c[0]) < 1e-3 and abs(x["centre"][1] - c[1]) < 1e-3)
    centre = next(x for x in cells if x["ij"] == [0, 0])
    plan = [("HC-ENT", "Entry and reception", "room", 270), ("HC-T1", "Treatment room 1", "room", 330), ("HC-T2", "Treatment room 2", "room", 30),
            ("HC-CON", "Consultation and quiet room", "room", 90), ("HC-T3", "Treatment room 3", "room", 150), ("HC-WC", "Restroom and shower (accessible)", "wet", 210)]
    rooms = [{"id": "HC-COURT", "name": "Skylit centre (waiting and tea)", "kind": "circulation", "level": 0, "poly": centre["pts"], "schedule_m2": round(G.polygon_area([tuple(p) for p in centre["pts"]]), 2), "note": "lantern roof with oculus",
              "furniture": _ring_seats((0, 0), [1.55], 0.9, skip_dirs=(30, 90, 150, 210, 270, 330), skip_half_deg=16, s=0.5)}]
    doors, wins = [], []; di = 1; wi = 1
    for rid, name, kind, deg in plan:
        c = cell_at(deg); cx, cy = c["centre"]; u = (math.cos(math.radians(deg)), math.sin(math.radians(deg)))
        fur = []
        if rid.startswith("HC-T"): fur = [{"kind": "treatment-table", "bb": [cx + u[0] * 0.5 - 0.35, cy + u[1] * 0.5 - 0.95, cx + u[0] * 0.5 + 0.35, cy + u[1] * 0.5 + 0.95]}]
        elif rid == "HC-CON": fur = [_seat((cx + .9, cy + .6), 0.6, "armchair"), _seat((cx - .9, cy + .6), 0.6, "armchair")]
        elif rid == "HC-ENT": fur = [{"kind": "desk", "bb": [cx + 0.6, cy - 0.3, cx + 2.0, cy + 0.4]}]
        elif rid == "HC-WC": fur = [{"kind": "turning-circle", "c": [cx, cy], "r": 0.7625}]
        rooms.append({"id": rid, "name": name, "kind": kind, "level": 0, "poly": c["pts"], "schedule_m2": round(G.polygon_area([tuple(p) for p in c["pts"]]), 2), "note": "", "furniture": fur})
        d = side * 3 ** 0.5 / 2; doors.append(_door(di, "HC-COURT", rid, "accessible", "pocket" if kind == "wet" else "hinged", 0.915, (u[0] * d, u[1] * d), u)); di += 1
        # outer edge (facing away from the centre): index k whose outward normal ~ u
        pts = [tuple(p) for p in c["pts"]]
        k = max(range(6), key=lambda k: _edge(pts, k)[1][0] * u[0] + _edge(pts, k)[1][1] * u[1])
        at, n, _ = _edge(pts, k)
        if rid == "HC-ENT": doors.append(_door(di, rid, "ext:front", "double", "pair", 1.83, at, n, note="main entrance, covered by the cell overhang")); di += 1
        elif rid.startswith("HC-T"): doors.append(_door(di, rid, "ext:garden", "accessible", "sliding", 0.915, at, n, note="private healing garden")); di += 1
        for kk in (k, (k + 1) % 6, (k - 1) % 6):
            if rid == "HC-ENT" and kk == k: continue
            if rid.startswith("HC-T") and kk == k: continue
            a2, n2, _ = _edge(pts, kk)
            if rid == "HC-WC": wins.append({**_window(wi, rid, kk, pts, 0.9, 1.5, 2.1), "id": f"W{wi:02d}"}); wi += 1; break
            wins.append({**_window(wi, rid, kk, pts, 1.2, 0.75, 2.2), "id": f"W{wi:02d}"}); wi += 1
    sol = G.seed_of_life((0, 0), side * 3 ** 0.5)
    m = {"id": "bm-l58/healing/cluster", "package": "bm-l58/healing", "name": "Seed-of-life healing cluster", "use": "treatment and consultation rooms (accessory to a retreat / healing-centre CUP use)",
         "source": "L58 prototype", "floor_to_floor": 3.4, "levels": 1, "eave": 3.0, "ridge": 7.8, "W": 4 * side + side, "D": 3 * side * 3 ** 0.5,
         "roof": {"type": "composite", "items": [{"type": "pyramid", "sides": 6, "c": tuple(x["centre"]), "eave_circumradius": side, "overhang": 0.6, "eave": 3.0, "apex": 5.4, "rot_deg": 0} for x in cells if x["ij"] != [0, 0]] +
                                                [{"type": "pyramid", "sides": 6, "c": (0, 0), "eave_circumradius": side, "overhang": 0.0, "eave": 4.8, "apex": 7.8, "oculus_r": 0.9, "rot_deg": 0}]},
         "glazing": "punched", "materials": ["clay plaster", "straw-bale infill", "oak glulam", "zinc standing seam", "limecrete floor"],
         "rooms": rooms, "doors": doors, "windows": wins, "covered": [], "walls": True,
         "geometry_overlay": sol["primitives"] + [G.circle((0, 0), 2 * side * 3 ** 0.5)],
         "geometry": {"construction": "seven hexagonal cells of side 3.0 m (5F) on the seed-of-life lattice: cell centres are the seven seed-of-life circle centres (spacing 5.196 m = 3.0 x sqrt3)",
                      "cell_m2": round(G.polygon_area([tuple(p) for p in centre["pts"]]), 2), "total_m2": round(7 * G.polygon_area([tuple(p) for p in centre["pts"]]), 2),
                      "lantern": {"eave_m": 4.8, "apex_m": 7.8, "oculus_r_m": 0.9}, "petal_roofs_apex_m": 5.4},
         "geometry_notes": ["Seven 3.0 m hexagonal cells (23.4 m² each, 163.7 m² total) on the seed-of-life lattice; every cell opens from the skylit centre.",
                            "Gold: the seven seed-of-life circles (r 5.196 m) whose centres are the cell centres; outer bound r 10.39 m.",
                            "Each treatment room has its own garden door on the outward face; privacy by plan, not by corridors.",
                            "Centre lantern: eave 4.8 m, apex 7.8 m, oculus r 0.9 m; petal roofs apex 5.4 m. Daylight objective only."]}
    hull = [p for x in cells for p in x["pts"]]
    a = [min(p[0] for p in hull), min(p[1] for p in hull), max(p[0] for p in hull), max(p[1] for p in hull)]
    return m, [[a[0], a[1]], [a[2], a[1]], [a[2], a[3]], [a[0], a[3]]]


# ------------------------------------------------------------------ 3. octagonal council house
def council_house():
    side = 10 * F                 # 6.0 m faces
    R = G.polygon_circumradius(8, side); oct_ = G.regular_polygon(8, R, (0, 0), 22.5)   # faces square to the axes
    inr = R * math.cos(math.pi / 8)
    wd = 8 * F                    # service wing depth 4.8 m behind the back face
    wa = [[-side / 2, inr], [0, inr], [0, inr + wd], [-side / 2, inr + wd]]; wb = [[0, inr], [side / 2, inr], [side / 2, inr + wd], [0, inr + wd]]
    seats = _ring_seats((0, 0), [3.0, 4.2, 5.4], 0.75, skip_dirs=(0, 90, 180, 270), skip_half_deg=9, s=0.5)
    hall_a = G.polygon_area(oct_)
    rooms = [{"id": "CH-HALL", "name": "Council and gathering hall", "kind": "room", "level": 0, "poly": _r(oct_), "schedule_m2": round(hall_a, 2), "note": "", "furniture": seats + [{"kind": "turning-circle", "c": [0, 0], "r": 1.2}]},
             {"id": "CH-WC", "name": "Restrooms (accessible, all-gender)", "kind": "wet", "level": 0, "poly": _r(wa), "schedule_m2": round(side / 2 * wd, 2), "note": "", "wall_top": 3.4,
              "furniture": [{"kind": "turning-circle", "c": [-side / 4, inr + wd / 2], "r": 0.7625}, {"kind": "wc", "bb": [-side / 2 + 0.2, inr + wd - 0.9, -side / 2 + 0.65, inr + wd - 0.2]}, {"kind": "lavatory", "bb": [-0.7, inr + wd - 0.55, -0.1, inr + wd - 0.07]}]},
             {"id": "CH-TEA", "name": "Tea kitchen and chair store", "kind": "service", "level": 0, "poly": _r(wb), "schedule_m2": round(side / 2 * wd, 2), "note": "", "wall_top": 3.4,
              "furniture": [{"kind": "counter", "bb": [0.2, inr + wd - 0.7, side / 2 - 0.2, inr + wd - 0.05]}, {"kind": "shelving", "bb": [side / 2 - 0.65, inr + 1.8, side / 2 - 0.05, inr + 3.8]}]}]
    doors = [_door(1, "CH-HALL", "ext:front", "public", "pair", 1.83, (0, -inr), (0, -1), note="exit 1, assembly doors swing out"),
             _door(2, "CH-HALL", "ext:left", "public", "pair", 1.83, (-inr, 0), (-1, 0), note="exit 2, separated by 10.2 m (>= half diagonal 7.84 m)"),
             _door(3, "CH-HALL", "ext:right", "double", "sliding", 1.83, (inr, 0), (1, 0), note="terrace door"),
             _door(4, "CH-HALL", "CH-WC", "accessible", "hinged", 0.915, (-1.5, inr), (0, 1)),
             _door(5, "CH-HALL", "CH-TEA", "accessible", "hinged", 0.915, (1.5, inr), (0, 1))]
    wins = []
    for i, k in enumerate(range(8)):
        at, n, _ = _edge(oct_, k)
        if abs(n[1] - 1) < 1e-6: continue
        if abs(n[0]) > 0.99 or abs(n[1] + 1) < 1e-6:   # door faces: clerestory only
            wins.append(_window(len(wins) + 1, "CH-HALL", k, oct_, 4.8, 2.7, 4.2)); continue
        wins.append(_window(len(wins) + 1, "CH-HALL", k, oct_, 3.6, 0.6, 2.7))
    occ_unconc = round(hall_a / 1.39); seated = sum(1 for s in seats)
    oc = G.octagon_from_square((0, 0), 2 * inr)
    sq = G.poly([(-inr, -inr), (inr, -inr), (inr, inr), (-inr, inr)])
    rings = [G.circle((0, 0), r) for r in (3.0, 4.2, 5.4)]
    m = {"id": "bm-l58/council/house", "package": "bm-l58/council", "name": "Octagonal council house", "use": "community gathering / assembly (permit path per regulatory matrix)",
         "source": "L58 prototype", "floor_to_floor": 4.8, "levels": 1, "eave": 4.8, "ridge": 9.6, "W": 2 * inr, "D": 2 * inr + wd,
         "roof": {"type": "composite", "items": [{"type": "pyramid", "sides": 8, "eave_circumradius": R, "overhang": 1.2, "eave": 4.8, "apex": 9.6, "oculus_r": 1.2, "rot_deg": 22.5},
                                                 {"type": "flat", "poly": [[-side / 2 - .3, inr], [side / 2 + .3, inr], [side / 2 + .3, inr + wd + .3], [-side / 2 - .3, inr + wd + .3]], "z": 3.6}]},
         "glazing": "punched", "materials": ["rammed earth", "oak glulam", "zinc standing seam", "limestone", "insulated glazing"],
         "rooms": rooms, "doors": doors, "windows": wins, "covered": [], "walls": True,
         "geometry_overlay": [sq] + rings + [G.poly(oc["pts"])] + G.vesica((0, -inr), side / 2, 0)["primitives"],
         "geometry": {"construction": "octagon cut from a 14.49 m square (side = s/(1+sqrt2) = 6.0 m, 10F); seating rings r 3.0 / 4.2 / 5.4 m with four 1.2 m cross aisles",
                      "hall_m2": round(hall_a, 2), "max_diagonal_m": round(2 * R, 2), "exit_separation_m": round(math.hypot(inr, inr), 2),
                      "occupant_load_unconcentrated": occ_unconc, "seats_drawn": seated, "eave_m": 4.8, "apex_m": 9.6, "oculus_r_m": 1.2,
                      "note": "occupant load at 1.39 m2/person (CBC Table 1004.5, unconcentrated assembly); two exits, separation >= 1/2 diagonal (unsprinklered). Fire sprinklers expected; confirm with VCFD."},
         "geometry_notes": [f"Octagon of 6.0 m faces (10F) cut from a {2 * inr:.2f} m square; hall {hall_a:.1f} m²; service wing 6.0 × 4.8 m.",
                            f"Seating in three rings (r 3.0 / 4.2 / 5.4 m) on the cross axes: {seated} seats drawn; unconcentrated load {occ_unconc} persons.",
                            "Gold: generating square, the cut octagon and seating rings; entry vesica on the front axis.",
                            "Two assembly exits 10.2 m apart (>= half the 15.7 m diagonal); roof eave 4.8 m, apex 9.6 m (1:2), oculus r 1.2 m."]}
    return m, [[-inr - 1.2, -inr - 1.2], [inr + 1.2, -inr - 1.2], [inr + 1.2, inr + wd + .3], [-inr - 1.2, inr + wd + .3]]


def packages():
    out = []
    for fn, pid, name in ((meditation_pavilion, "bm-l58/meditation", "Meditation environments (L58 study)"),
                          (healing_cluster, "bm-l58/healing", "Healing treatment cluster (L58 study)"),
                          (council_house, "bm-l58/council", "Community council house (L58 study)")):
        m, fp = fn()
        ent = [{"building": m["id"], "door": d["id"], "at": d["at"], "outward_normal": d["normal"], "accessible": True} for d in m["doors"] if d["between"][1] in ("ext:front",)]
        arr = [0, round(min(p[1] for p in fp) - 18, 2)]
        out.append({"id": pid, "element_name": name, "phase": "unplaced study", "status": "L58 unplaced architectural study; no parcel, permit path or capacity commitment",
                    "buildings": [{"id": m["id"], "name": m["name"], "l58_model": m, "footprint_package_xy": fp}],
                    "experience": {"arrival_point": arr, "entrances": ent, "routes": [{"id": "route:main", "points": [arr, [ent[0]["at"][0], ent[0]["at"][1] - 6], ent[0]["at"]]}]}})
    return out
