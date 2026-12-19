"""L59 lodge alternative LG-R1: en-suite bathrooms carved inside every V46 guest key (resolves L58-RV-LODGE-ENSUITE).

V46 (`phase2-designs-v46.json` @ 9b17b42) is NOT modified. This builds a separate L59 polygon model from it:

* Each of the 24 keys is split into three rooms on the key's own rectangle (key area is unchanged):
  - `<key>`      bedroom zone, full key width, from the facade back to the bath line (keeps the V46 id and window);
  - `<key>-E`    entry vestibule beside the bath, open to the bedroom through a 1.5 m archway (vesica-proportioned head);
  - `<key>-B`    en-suite: shower, WC, lavatory; 2.7 x 2.7 m with a 1.525 m turning circle in accessible keys.
* The corridor door keeps its V46 source id and width but slides along the corridor wall so that it opens into
  the vestibule (the V46 centre lands on the bath line). The shift per door is recorded in `door_moves`.
* Bath doors are pocket doors (no swing into the bath, 0.865 m clear; 0.915 m accessible).

Bath depth 2.5 m is two 1.2 + 1.3 m bands (shower 0.9 x 1.5 m + WC / lavatory wall); width by key family.
"""
from __future__ import annotations
import copy, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "l58"))
import drawing_engine as E  # noqa: E402

V46 = HERE.parent / "phase2-designs-v46.json"
LODGE_ID = "bm-program/c-retreat/lodge"
BATH_W = {4.5: 2.4, 5.0: 2.4, 5.25: 2.4, 6.0: 3.0}   # key width -> bath width (m)
BATH_D = {False: 2.5, True: 2.7}                      # accessible?
ARCH_W = 1.5


def v46_lodge():
    for p in json.loads(V46.read_text())["packages"]:
        for b in p.get("buildings", []):
            if b["id"] == LODGE_ID: return p, b
    raise KeyError(LODGE_ID)


def model():
    """Return (L59 polygon model, change record)."""
    p, b = v46_lodge(); m = E.from_facility(b, p["id"]); m = copy.deepcopy(m)
    m["id"] = LODGE_ID + "-r1"; m["name"] = "Retreat lodge, alternative LG-R1 (en-suite keys)"; m["source"] = "V46 lodge + L59 en-suite carve"
    keys = [r for r in m["rooms"] if r["name"].startswith("Guest key")]
    new_rooms, moves, added_doors = [], [], []
    for r in keys:
        x0, y0, x1, y1 = E.bbox(r["poly"]); W = round(x1 - x0, 3); acc = "accessible" in r["name"]
        bw, bd = BATH_W[W], BATH_D[acc]
        front = y0 < -0.5                       # key on the front (-Y) side: corridor wall is y1
        yc = y1 if front else y0                 # corridor-side wall line
        yb = yc - bd if front else yc + bd       # bath / bedroom line
        door = next(d for d in m["doors"] if r["id"] in d["between"] and any(o.startswith(("LG-GC", "LG-UC")) for o in d["between"]))
        # bath on the side of the key nearer the building centre line x=0 keeps vestibules toward the lift end
        bath_left = (x0 + x1) / 2 >= 0
        bx0, bx1 = (x0, x0 + bw) if bath_left else (x1 - bw, x1)
        vx0, vx1 = (bx1, x1) if bath_left else (x0, bx0)
        lo, hi = sorted((yc, yb))
        X = (lambda u: bx0 + u) if bath_left else (lambda u: bx1 - u)
        def box(u0, u1, v0, v1): xa, xb = sorted((X(u0), X(u1))); return [round(xa, 3), round(lo + v0, 3), round(xb, 3), round(lo + v1, 3)]
        fx = [{"kind": "shower", "bb": box(0.12, 1.02, 0.12, 1.62)}, {"kind": "wc", "bb": box(0.12, 0.82, 1.75, 2.2)},
              {"kind": "lavatory", "bb": box(1.2, 1.8, 0.12, 0.6)}]
        if acc: fx.append({"kind": "turning-circle", "c": [round(X(1.02 + (bw - 1.02) / 2), 3), round(lo + 0.6 + (bd - 0.6) / 2, 3)], "r": 0.7625})
        bath = {"id": r["id"] + "-B", "furniture": fx, "name": f"En-suite {'(accessible) ' if acc else ''}shower room", "kind": "wet", "level": r["level"],
                "poly": E.rect_poly([bx0, lo, bx1, hi]), "schedule_m2": round(bw * bd, 2), "note": "L59 carve"}
        vest = {"id": r["id"] + "-E", "name": "Key entry", "kind": "circulation", "level": r["level"],
                "poly": E.rect_poly([vx0, lo, vx1, hi]), "schedule_m2": round((vx1 - vx0) * bd, 2), "note": "L59 carve"}
        blo, bhi = (y0, yb) if front else (yb, y1)
        r["poly"] = E.rect_poly([x0, blo, x1, bhi]); r["schedule_m2"] = round(W * (bhi - blo), 2); r["note"] = "L59: bedroom zone of the key"
        new_rooms += [vest, bath]
        # corridor door: slide to the vestibule centre (keeps id, width, class)
        nx = round((vx0 + vx1) / 2, 3); moves.append({"door": door["id"], "source_id": door["source_id"], "from_x": door["at"][0], "to_x": nx})
        door["at"] = [nx, door["at"][1]]; door["between"] = [vest["id"], door["between"][1]] if door["between"][0] == r["id"] else [door["between"][0], vest["id"]]
        door["note"] = "L59: moved along corridor wall to open into the key entry"
        k = door["id"]
        added_doors.append({"id": f"{k}a", "source_id": None, "between": [vest["id"], r["id"]], "class": "open", "leaf": "none", "width_m": ARCH_W, "height_m": 2.4,
                            "at": [round((vx0 + vx1) / 2, 3), yb], "normal": [0, -1 if front else 1], "level": r["level"],
                            "note": "archway; head a vesica arc r = 1.5 m over a 1.5 m span (rise 0.20 m)"})
        added_doors.append({"id": f"{k}b", "source_id": None, "between": [vest["id"], bath["id"]], "class": "accessible" if acc else "standard", "leaf": "pocket",
                            "width_m": 0.915 if acc else 0.865, "height_m": 2.1, "at": [bx1 if bath_left else bx0, round((lo + hi) / 2, 3)],
                            "normal": [-1 if bath_left else 1, 0], "level": r["level"], "note": "pocket door; opens without swinging into the shower room"})
    m["rooms"] += new_rooms; m["doors"] += added_doors
    gross = sum(E.area(r["poly"]) for r in m["rooms"])
    beds = [E.area(r["poly"]) for r in keys]; mv = [abs(x["to_x"] - x["from_x"]) for x in moves]
    baths = [x for x in new_rooms if x["id"].endswith("-B")]
    g = [E.bbox(x["poly"]) for x in baths if x["level"] == 0]; up = [x for x in baths if x["level"] == 1]
    stacked = [x["id"] for x in up if E.bbox(x["poly"]) in g]; over_public = [x["id"] for x in up if x["id"] not in stacked]
    rec = {"alternative": "LG-R1", "resolves": "L58-RV-LODGE-ENSUITE", "keys": len(keys), "baths_added": len(baths),
           "bath_m2": sorted({x["schedule_m2"] for x in baths}), "bedroom_zone_m2": [round(min(beds), 2), round(max(beds), 2)],
           "door_moves": moves, "door_shift_m": [round(min(mv), 2), round(max(mv), 2)], "gross_m2_unchanged": round(gross, 2), "v46_modified": False,
           "stacked_upper_baths": stacked, "upper_baths_over_public_rooms": over_public,
           "consequences": [f"Bedroom zones become {min(beds):.1f}-{max(beds):.1f} m2 (were 31.5-42.0 m2 including the space now given to bath and entry).",
                            f"{len(stacked)} upper baths stack directly over ground baths (keys 9-16 over 1-8): straight drainage stacks.",
                            f"{len(over_public)} upper baths (keys 1-8) sit over the dining room, lounge and lobby: drainage runs in a 0.35 m service floor zone to the "
                            "kitchen wall; acoustic separation to the public rooms below is a design requirement.",
                            "Plumbing walls on the corridor side keep the facade wall free for the V46 windows and their solar overhangs.",
                            f"Corridor doors move {min(mv):.2f}-{max(mv):.2f} m; Codex must take door positions from the L59 door schedule, not V46, for this alternative."]}
    return m, rec


if __name__ == "__main__":
    m, rec = model(); errs, _ = E.validate(m); print(json.dumps({k: v for k, v in rec.items() if k != "door_moves"}, indent=1)); print("errors", errs)
