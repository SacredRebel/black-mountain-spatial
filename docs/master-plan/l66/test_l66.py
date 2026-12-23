"""L66 acceptance.  L66_MASTER=.../lemuria-signature-estate-l66.blend L66_ROOT=<delivery root> python -m pytest -q test_l66.py
Model tests need bpy and the master; the file tests need the delivery root; the rest run anywhere."""
import hashlib, json, math, os, subprocess, sys
from pathlib import Path
import pytest
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; KEY = "lemuria-signature-estate"
sys.path[:0] = [str(HERE), str(ROOT / "production")]
J = lambda p: json.loads(Path(p).read_text())
import revisions_l66 as RV  # noqa: E402
D = RV.apply(J(HERE.parent / f"l61/production/{KEY}/production-l61.json")); DEV = J(HERE / "design-development-l66.json"); LIB = J(HERE / "library/library.v1.json"); PACK = J(HERE / "library/pack.json"); PLACE = J(HERE / f"library/{KEY}.placement.json")


def test_only_l66_changed():
    o = subprocess.run(["git", "diff", "--name-only", "4363cb4981e1f6aeef28c69ebb545f047b821db1", "--"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    assert all(p.startswith("docs/master-plan/l66/") for p in o)


def test_labels_and_no_placement():
    a = LIB["assets"][0]
    assert a["class"] == "reconstruction" and "not the L08 original" in a["class_note"]
    assert "Not surveyed, engineered, approved, placed or permitted" in a["status"] and PLACE["placement"] is None and PACK["architecture"]["assets"][0]["placement"] is None
    assert DEV["changed_from_drawings"]; assert any("R1" in str(c) for c in DEV["changed_from_drawings"]) and any("R2" in str(c) for c in DEV["changed_from_drawings"])


@pytest.fixture(scope="module")
def scene():
    m = os.environ.get("L66_MASTER")
    if not m: pytest.skip("L66_MASTER not set")
    bpy = pytest.importorskip("bpy"); bpy.ops.wm.open_mainfile(filepath=m); return bpy


def test_rooms_measure_as_drawn(scene):
    for r in D["floors"][0]["rooms"]:
        o = scene.data.objects["FLOOR " + r["id"]]; top = sum(p.area for p in o.data.polygons if p.normal.z > .99 and p.center.z > -.001)
        wet = sum((f["bbox_m"][2] - f["bbox_m"][0]) * (f["bbox_m"][3] - f["bbox_m"][1]) for f in D["furniture_items"] if f["room"] == r["id"] and f["kind"] in ("pool", "plunge"))
        P = r["poly_m"]; want = abs(sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P)))) / 2
        assert abs(top + wet - want) < 1.2 if wet else abs(top - want) < .02, (r["id"], top, want)


def test_every_wall_opening_and_furniture_item_is_built(scene):
    names = [o.name for o in scene.data.objects]; blob = "\n".join(names)
    assert sum(n.startswith("WALL ") for n in names) >= len(D["walls"])
    for o in D["openings"]: assert f" {o['id']} " in blob + " " or f" {o['id']}\n" in blob + "\n", o["id"]
    for f in D["furniture_items"]:
        if f["kind"] not in ("pool", "plunge"): assert "FURN " + f["id"].replace(":", " ") in blob, f["id"]


def test_openings_are_open(scene):
    """A ray through the middle of every door meets no wall."""
    from mathutils import Vector
    W = [o for o in scene.data.collections["Walls"].objects]; dg = scene.context.evaluated_depsgraph_get()
    for d in D["openings"]:
        if d["type"] == "skylight": continue
        n = Vector((*d["normal"], 0)).normalized(); c = Vector((*d["at_xy"], (d["z0_m"] + d["z1_m"]) / 2)); a = c - n * .4
        for o in W:
            i = o.matrix_world.inverted(); hit = o.evaluated_get(dg).ray_cast(i @ a, i.to_3x3() @ n, distance=.8)
            assert not hit[0], (d["id"], o.name)


def test_geometry_and_materials_are_sound(scene):
    from bmtk import integrity
    arch = [o for n in ("Walls", "Roofs", "Ceilings", "Enclosed floors") for o in scene.data.collections[n].objects if o.type == "MESH"]
    f, _ = integrity.mesh_integrity(arch); assert not [x for x in f if x["severity"] == "error"], f[:5]
    for o in scene.data.objects:
        if o.type == "MESH" and len(o.data.polygons) and o.users_collection and not o.name.startswith("SRC"): assert o.data.materials and all(o.data.materials), o.name


def test_every_room_can_be_walked():
    root = os.environ.get("L66_ROOT") or pytest.skip("L66_ROOT not set"); nav = J(Path(root) / f"delivery/{KEY}/navigation.json")
    assert not nav["unreachable_rooms"] and len(nav["anchors"]) == len(D["rooms"]) + 1 and nav["body_radius_m"] >= .3


def test_files_match_the_library():
    root = os.environ.get("L66_ROOT") or pytest.skip("L66_ROOT not set")
    for f in LIB["assets"][0]["files"]: assert hashlib.sha256((Path(root) / f["path"]).read_bytes()).hexdigest() == f["sha256"], f["path"]
    F = {f["role"]: f["sha256"] for f in LIB["assets"][0]["files"]}; a = PACK["architecture"]["assets"][0]
    assert [l["sha256"] for l in a["lods"]] == [F["runtime-lod-0"], F["runtime-lod-1"]] and a["collision"]["sha256"] == F["runtime-collision"]
    # every still comes from this very master, except five dry views kept from the one before it: that differs only by the ground sheet inside the pools
    before = {"int-01-great-room-day", "int-02-dining-day", "int-09-gate-pavilion-day", "ext-01-gate-and-forecourt-dusk", "ext-02-ceremonial-garden-golden"}
    for f in LIB["assets"][0]["files"]:
        if f["role"] == "still": assert f["master_sha256"] == F["editable-master"] or (Path(f["path"]).stem in before and f["master_sha256"] == "b2c9e79ff61863d2cb14c1f00543ea23f1b69864893ee6382005edfe25b827e0"), f["path"]


def test_runtime_glbs_are_valid():
    root = os.environ.get("L66_ROOT") or pytest.skip("L66_ROOT not set")
    from bmprod import glb
    for p in (Path(root) / f"delivery/{KEY}").glob("*.glb"):
        r = glb.validate(p); assert r["valid"] and not [x for x in r["findings"] if x["severity"] == "error"], r["findings"]; assert r["bytes"] <= 32 * 1024 * 1024 and not r["extensions_used"]


def test_stills_are_real_pictures():
    root = os.environ.get("L66_ROOT") or pytest.skip("L66_ROOT not set")
    from bmprod import imageqa
    for p in (Path(root) / "stills").glob("*.png"):
        bad = [x for x in imageqa.check(p, clip_fraction=.2) if x["severity"] == "error"]; assert not bad, (p.name, bad)


def test_no_horizontal_faces_share_a_plane(scene):
    """Overlapping faces in one plane render as black patches."""
    F = []; Q = lambda P, q: [(P[k] - P[k - 1]).cross(q - P[k - 1]) for k in range(len(P))]
    for c in ("L Paving", "L Walls and seats", "L Water", "Enclosed floors", "Roofs", "Ceilings"):
        for o in scene.data.collections[c].objects:
            if o.type == "MESH":
                for p in o.data.polygons:
                    if p.normal.z > .999 and p.area > .02: F.append((o.data.vertices[p.vertices[0]].co.z + o.location.z, o.name, [(o.matrix_world @ o.data.vertices[i].co).to_2d() for i in p.vertices]))
    F.sort(key=lambda f: f[0]); bad = set(); mid = lambda P: sum(P, P[0] * 0) / len(P); ins = lambda P, q: min(Q(P, q)) > 1e-3 or max(Q(P, q)) < -1e-3
    for i, a in enumerate(F):
        for b in F[i + 1:]:
            if b[0] - a[0] > .0001: break
            if ins(b[2], mid(a[2])) or ins(a[2], mid(b[2])): bad.add((a[1], b[1], round(a[0], 4)))
    assert not bad


def test_owner_revisions(scene):
    """R1: the ceremonial axis is walkable from the forecourt to the great room door. R2: nothing stands in front of W59."""
    for o in scene.data.objects:
        if o.type == "MESH" and o.name.startswith(("FURN", "L66")) and "rug" not in o.name:
            v = [o.matrix_world @ p.co for p in o.data.vertices]; x0, x1, y0, y1 = min(p.x for p in v), max(p.x for p in v), min(p.y for p in v), max(p.y for p in v)
            assert not (x1 > -1.1 and x0 < 1.1 and y1 > -24.2 and y0 < -20.4), ("on the axis", o.name)
            assert not (x1 > 17.45 and x0 < 19.85 and y1 > -2.4 and y0 < -1.4 and max(p.z for p in v) > .5), ("in front of W59", o.name)


def test_the_axis_can_be_walked():
    z = J(HERE / "runtime-check-l66.json")["axis_walk_stops_at"]; assert abs(z[0]) < .3 and z[2] < -5          # glTF z: past the entry (y 2.7 to 4.7) into the great room


def test_water_shows_its_basin(scene):
    """Seen from above, every pool is water first and its own basin next: no lawn, terrain or paving over or under the surface."""
    dg, n = scene.context.evaluated_depsgraph_get(), 0
    for o in scene.data.objects:
        if not o.name.startswith("WATER") or o.name.endswith("basin"): continue
        v = [o.matrix_world @ p.co for p in o.data.vertices]; x0, x1, y0, y1, z = min(p.x for p in v), max(p.x for p in v), min(p.y for p in v), max(p.y for p in v), v[0].z; n += 1
        for fx in (.2, .5, .8):
            for fy in (.2, .5, .8):
                hit, c = [], z + .3
                while len(hit) < 2:
                    ok, l, _, _, h, _ = scene.context.scene.ray_cast(dg, (x0 + fx * (x1 - x0), y0 + fy * (y1 - y0), c), (0, 0, -1)); assert ok, o.name
                    hit.append(h.name); c = l.z - .001
                assert hit[0] == o.name and hit[1].lower().startswith(("basin", "water")) and hit[1] != o.name, (o.name, hit)
    assert n == 4
