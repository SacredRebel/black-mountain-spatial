import json
import struct

from bmprod import glb


def make_glb(path, scale=1.0, truncate=False):
    pos = [0, 0, 0, scale, 0, 0, 0, scale, 0]
    binary = struct.pack("<9f", *pos) + struct.pack("<3H", 0, 1, 2) + b"\x00\x00"
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
           "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
           "buffers": [{"byteLength": len(binary)}],
           "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 36}, {"buffer": 0, "byteOffset": 36, "byteLength": 6}],
           "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3", "min": [0, 0, 0], "max": [scale, scale, 0]},
                         {"bufferView": 1, "componentType": 5123, "count": 3, "type": "SCALAR"}]}
    js = json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(binary), 0x004E4942) + binary
    data = struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body
    path.write_bytes(data[:-5] if truncate else data)
    return path


def test_valid_glb(tmp_path):
    res = glb.validate(make_glb(tmp_path / "a.glb"))
    assert res["valid"] and res["triangles"] == 1 and res["size_m"] == [1.0, 1.0, 0.0]
    assert {f["check"] for f in res["findings"]} == {"missing-normals"}


def test_truncated_glb_invalid(tmp_path):
    res = glb.validate(make_glb(tmp_path / "b.glb", truncate=True))
    assert not res["valid"] and res["findings"][0]["check"] == "invalid-glb"


def test_rescale_detected(tmp_path):
    res = glb.validate(make_glb(tmp_path / "c.glb", scale=2.54), {"size_xyz_m": [1.0, 1.0, 0.0], "triangles": 1})
    assert any(f["check"] == "unexpected-rescale" for f in res["findings"])


def test_stage_scopes_references_by_directory(tmp_path):
    a, b = tmp_path / "v1", tmp_path / "v2"
    a.mkdir(); b.mkdir()
    make_glb(a / "m.glb"); make_glb(b / "m.glb", scale=3)
    (a / "ref.json").write_text(json.dumps([{"file": "m.glb", "size_xyz_m": [1, 1, 0]}]))
    (b / "ref.json").write_text(json.dumps([{"file": "m.glb", "size_xyz_m": [3, 3, 0]}]))
    out = glb.stage_validate({"files": [str(a / "m.glb"), str(b / "m.glb")],
                              "references": {str(a): str(a / "ref.json"), str(b): str(b / "ref.json")}})
    assert out["passed"], out["findings"]
