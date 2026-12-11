"""GLB export validation without Blender: container structure, accessor integrity,
measured bounds, triangle counts and comparison against a reference record to catch
unexpected rescaling or geometry loss between Blender versions."""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

from .util import sha256_file

GLB_MAGIC = 0x46546C67
COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def parse(path: Path) -> dict:
    data = Path(path).read_bytes()
    if len(data) < 20:
        raise ValueError("file shorter than a GLB header")
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC:
        raise ValueError("not a GLB (bad magic)")
    if version != 2:
        raise ValueError(f"GLB version {version}, expected 2")
    if length != len(data):
        raise ValueError(f"header length {length} != file size {len(data)} (truncated or padded)")
    json_len, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        raise ValueError("first chunk is not JSON")
    doc = json.loads(data[20:20 + json_len])
    bin_chunk = b""
    offset = 20 + json_len
    if offset < len(data):
        bin_len, bin_type = struct.unpack_from("<II", data, offset)
        if bin_type != 0x004E4942:
            raise ValueError("second chunk is not BIN")
        bin_chunk = data[offset + 8: offset + 8 + bin_len]
    return {"doc": doc, "bin": bin_chunk, "bytes": len(data)}


def _node_matrices(doc):
    """World matrices of mesh nodes (column-major 4x4 as nested lists)."""
    def local(node):
        if "matrix" in node:
            m = node["matrix"]
            return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
        t = node.get("translation", [0, 0, 0])
        q = node.get("rotation", [0, 0, 0, 1])
        s = node.get("scale", [1, 1, 1])
        x, y, z, w = q
        r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
             [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
             [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        return [[r[i][0] * s[0], r[i][1] * s[1], r[i][2] * s[2], t[i]] for i in range(3)] + [[0, 0, 0, 1]]

    def mul(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

    out = []
    nodes = doc.get("nodes", [])
    scene = doc.get("scenes", [{}])[doc.get("scene", 0)] if doc.get("scenes") else {"nodes": list(range(len(nodes)))}
    ident = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    stack = [(n, ident) for n in scene.get("nodes", [])]
    while stack:
        index, parent = stack.pop()
        node = nodes[index]
        world = mul(parent, local(node))
        if "mesh" in node:
            out.append((node["mesh"], world))
        stack.extend((c, world) for c in node.get("children", []))
    return out


def validate(path: Path, reference: dict | None = None, tolerance_m: float = 0.02) -> dict:
    findings = []
    try:
        glb = parse(path)
    except (ValueError, json.JSONDecodeError, struct.error) as exc:
        return {"file": Path(path).name, "valid": False,
                "findings": [{"check": "invalid-glb", "severity": "error", "object": Path(path).name, "detail": str(exc)}]}
    doc, binary = glb["doc"], glb["bin"]
    if doc.get("asset", {}).get("version") != "2.0":
        findings.append({"check": "invalid-glb", "severity": "error", "object": Path(path).name, "detail": "asset.version != 2.0"})
    for i, view in enumerate(doc.get("bufferViews", [])):
        if view.get("byteOffset", 0) + view["byteLength"] > len(binary):
            findings.append({"check": "invalid-glb", "severity": "error", "object": Path(path).name,
                             "detail": f"bufferView {i} exceeds BIN chunk"})
    accessors = doc.get("accessors", [])
    for i, acc in enumerate(accessors):
        if "bufferView" not in acc:
            continue
        view = doc["bufferViews"][acc["bufferView"]]
        stride = view.get("byteStride") or COMPONENT_BYTES[acc["componentType"]] * TYPE_COUNT[acc["type"]]
        need = acc.get("byteOffset", 0) + stride * (acc["count"] - 1) + COMPONENT_BYTES[acc["componentType"]] * TYPE_COUNT[acc["type"]]
        if need > view["byteLength"]:
            findings.append({"check": "invalid-glb", "severity": "error", "object": Path(path).name,
                             "detail": f"accessor {i} reads past its bufferView"})
    lo = [math.inf] * 3
    hi = [-math.inf] * 3
    triangles = 0
    primitives = 0
    missing_normals = 0
    for mesh_index, world in _node_matrices(doc):
        for prim in doc["meshes"][mesh_index]["primitives"]:
            primitives += 1
            acc = accessors[prim["attributes"]["POSITION"]]
            if "NORMAL" not in prim["attributes"]:
                missing_normals += 1
            if "min" not in acc or "max" not in acc:
                findings.append({"check": "invalid-glb", "severity": "error", "object": Path(path).name,
                                 "detail": "POSITION accessor without min/max"})
                continue
            for corner in ((x, y, z) for x in (acc["min"][0], acc["max"][0]) for y in (acc["min"][1], acc["max"][1])
                           for z in (acc["min"][2], acc["max"][2])):
                p = [sum(world[r][c] * corner[c] for c in range(3)) + world[r][3] for r in range(3)]
                lo = [min(a, b) for a, b in zip(lo, p)]
                hi = [max(a, b) for a, b in zip(hi, p)]
            if prim.get("mode", 4) == 4:
                count = accessors[prim["indices"]]["count"] if "indices" in prim else acc["count"]
                if count % 3:
                    findings.append({"check": "invalid-glb", "severity": "error", "object": Path(path).name,
                                     "detail": "triangle index count not divisible by 3"})
                triangles += count // 3
    if missing_normals:
        findings.append({"check": "missing-normals", "severity": "warning", "object": Path(path).name,
                         "detail": f"{missing_normals} primitives without NORMAL"})
    size = [round(b - a, 4) for a, b in zip(lo, hi)] if primitives else None
    result = {"file": Path(path).name, "valid": True, "bytes": glb["bytes"], "sha256": sha256_file(path),
              "primitives": primitives, "triangles": triangles, "materials": len(doc.get("materials", [])),
              "images": len(doc.get("images", [])), "extensions_used": doc.get("extensionsUsed", []),
              "bounds_min_m": [round(v, 4) for v in lo] if primitives else None,
              "bounds_max_m": [round(v, 4) for v in hi] if primitives else None, "size_m": size}
    if reference:
        ref_size = reference.get("size_xyz_m") or reference.get("size_m")
        if ref_size and size:
            delta = [abs(a - b) for a, b in zip(size, ref_size)]
            ratio = [a / b if b else 1 for a, b in zip(size, ref_size)]
            if max(delta) > tolerance_m:
                findings.append({"check": "unexpected-rescale", "severity": "error", "object": Path(path).name,
                                 "detail": f"size {size} vs reference {ref_size} (ratio {[round(r, 4) for r in ratio]})"})
        ref_tri = reference.get("triangles")
        if ref_tri and triangles and abs(triangles - ref_tri) / ref_tri > reference.get("triangle_tolerance", 0.1):
            findings.append({"check": "geometry-count-changed", "severity": "warning", "object": Path(path).name,
                             "detail": f"{triangles} triangles vs reference {ref_tri}"})
        result["reference"] = {k: reference.get(k) for k in ("size_xyz_m", "size_m", "triangles", "sha256", "bytes", "reference_file")
                               if k in reference}
        result["byte_identical_to_reference"] = reference.get("sha256") == result["sha256"] if reference.get("sha256") else None
    if any(f["check"] == "invalid-glb" for f in findings):
        result["valid"] = False
    result["findings"] = findings
    return result


def stage_validate(params: dict) -> dict:
    """Host stage: validate every GLB in params['files'] against optional references."""
    # references: {directory: reference-json}. Files are matched by their own directory, so
    # two exports with the same file name (e.g. V18 and V21-C) never share a reference.
    refs = {}
    for directory, ref_path in params.get("references", {}).items():
        data = json.loads(Path(ref_path).read_text())
        rows = data if isinstance(data, list) else [{"file": k, **v} for k, v in data.get("files", {}).items()]
        for row in rows:
            refs[str(Path(directory).resolve() / row["file"])] = {**row, "reference_file": str(ref_path)}
    results, findings = [], []
    for path in params["files"]:
        path = Path(path)
        if not path.is_file():
            findings.append({"check": "missing-export", "severity": "error", "object": path.name, "detail": str(path)})
            continue
        res = validate(path, refs.get(str(path.resolve())), params.get("tolerance_m", 0.02))
        results.append(res)
        findings += res["findings"]
    errors = [f for f in findings if f["severity"] == "error"]
    return {"exports": results, "findings": findings, "passed": not errors,
            "summary": f"{len(results)} GLBs, {len(errors)} errors"}
