"""The validator must catch damage. Each test breaks one thing in a copy of a finished asset.  L74_SAMPLE=<asset folder> pytest"""
import hashlib, json, os, shutil, struct
from pathlib import Path
import pytest, validate
SRC = Path(os.environ["L74_SAMPLE"])
@pytest.fixture
def a(tmp_path): d = tmp_path / SRC.name; shutil.copytree(SRC, d); return d
def rec(d): return json.loads((d / (d.name + ".json")).read_text())
def put(d, r): (d / (d.name + ".json")).write_text(json.dumps(r))
def edit(d, k, fn):
    r = rec(d); p = d / r["files"][k]["file"]; j, B = validate.glb(p); B = bytearray(B); fn(j, B); s = json.dumps(j).encode(); s += b" " * (-len(s) % 4); p.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(B)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(B), b"BIN\0") + bytes(B)); r["files"][k]["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest(); put(d, r)
def fails(d): return " ".join(validate.check(d)["fail"])
def inter(j): return next(n for n in j["nodes"] if n.get("name") == "interaction")["extras"]
def test_sound(a): assert fails(a) == ""
def test_hash(a): p = a / rec(a)["files"]["lod1"]["file"]; b = bytearray(p.read_bytes()); b[-9] ^= 1; p.write_bytes(b); assert "hash" in fails(a)
def test_missing(a): (a / rec(a)["files"]["nav"]["file"]).unlink(); assert "not on disk" in fails(a)
def test_index(a):
    def f(j, B): v = j["bufferViews"][j["accessors"][j["meshes"][0]["primitives"][0]["indices"]]["bufferView"]]; B[v["byteOffset"]:v["byteOffset"] + 2] = b"\xff\xff"
    edit(a, "runtime", f); assert "index past" in fails(a)
def test_nan(a):
    def f(j, B): v = j["bufferViews"][j["accessors"][j["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]["bufferView"]]; o = v.get("byteOffset", 0); B[o:o + 4] = struct.pack("<f", float("nan"))
    edit(a, "runtime", f); assert "not finite" in fails(a)
def test_outside_file(a): edit(a, "hero", lambda j, B: j["images"][0].update(uri="x.png")); assert "outside file" in fails(a)
def test_extension(a): edit(a, "runtime", lambda j, B: j.update(extensionsUsed=["KHR_draco_mesh_compression"])); assert "extensions" in fails(a)
def test_door_lost(a): edit(a, "runtime", lambda j, B: inter(j)["doors"].pop()); assert "door anchors" in fails(a)
def test_door_blocked(a):
    def f(j, B): x, y, z = inter(j)["doors"][0]["position"]; inter(j)["colliders"].append(dict(min=[x - 1, 0, z - 1], max=[x + 1, 3, z + 1], kind="wall"))
    edit(a, "runtime", f); assert "blocked" in fails(a)
def test_canon(a): edit(a, "runtime", lambda j, B: j["materials"][0].update(name="shiny")); assert "canon" in fails(a)
def test_window_lost(a): r = rec(a); r["windows"]["built"] -= 1; put(a, r); assert "windows built" in fails(a)
def test_blank_image(a):
    from PIL import Image
    r = rec(a); p = a / r["files"]["thumb_day"]["file"]; Image.new("RGB", (64, 36)).save(p); r["files"]["thumb_day"]["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest(); put(a, r); assert "blank" in fails(a)
