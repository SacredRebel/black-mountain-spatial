"""Owner's revisions to the drawn Lemuria Signature Estate, in one place. The L61 contract file stays as it is; build, export and tests
read it through apply(). R1 and R2 were asked for by the owner on 2026-12-23."""
import copy

DOOR = {"id": "D42", "type": "door", "level": 0, "at_xy": [0.0, -20.6666], "normal": [0.0, 1.0], "width_m": 2.4, "z0_m": 0.0, "z1_m": 2.7, "leaf": "pair", "between": ["LS-GATE", "ext:garden"], "source_id": "W42"}
SIDE = {"type": "window", "level": 0, "normal": [0.0, 1.0], "width_m": .6, "z0_m": 0.0, "z1_m": 2.7, "room": "LS-GATE"}
MOVED = {"LS-GATE:sofa:2": [2.3, -23.9, 4.5, -23.0], "LS-GATE:bench:8": [-4.3, -23.8, -2.8, -23.35], "LS-GS1:wardrobe:4": [15.6, -2.17, 17.4, -1.57]}
LOG = [("R1 window W42, gate pavilion to ceremonial garden", "fixed window 3.6 x 2.7 m; the axis was a view only", "same opening: a 2.4 x 2.7 m pair of glazed garden doors (D42) in line with the front gate, with a 0.6 m sidelight on each side; the axis can be walked"),
       ("R1 sofa 2 and bench 8 in the gate pavilion", "stood in the way of the new doors", "sofa faces sofa 5 across the rug, bench stands on the south wall; 2.4 m clear on the axis"),
       ("R2 wardrobe in guest suite 1", "0.72 m in front of window W59", "on the south wall beside the window, which is now clear")]


def apply(d):
    d = copy.deepcopy(d)
    w42 = next(o for o in d["openings"] if o["id"] == "W42")
    d["openings"] = [o for o in d["openings"] if o is not w42] + [dict(DOOR)] + [{**SIDE, "id": "W42" + k, "at_xy": [x, -20.6666]} for k, x in (("a", -1.5), ("b", 1.5))]
    d["wall_holes"] = [o for o in d["openings"] if o["type"] != "skylight" and not o["id"].startswith(("D42", "W42"))] + [{**w42, "door_m": 2.4}]      # one hole in the wall for the whole set
    for f in d["furniture_items"]:
        if f["id"] in MOVED:
            f["bbox_m"] = list(MOVED[f["id"]])
    return d
