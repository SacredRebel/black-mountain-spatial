"""Dependency-free GLB inspection shared by the handoff validator and the capability checks.

What it measures (all from the actual bytes, never from names):
- container validity (glTF 2.0 binary, header length, JSON then optional BIN chunk);
- triangles, meshes, materials, textures, skins, animations;
- bounds three ways:
    accessor_bounds  union of POSITION accessor min/max, untransformed (what the file claims);
    indexed_bounds   only vertices a primitive actually references, untransformed;
    world_bounds     referenced vertices after the default scene's node transforms (TRS or matrix).
  Accessor min/max include unused vertices (V42-B found stray vertices at -60 m in Oak), so anchors
  are checked against world_bounds, which is what an application places in its scene;
- embedded image dimensions (PNG, JPEG, KTX2, WebP headers) and their mime types;
- extensionsUsed / extensionsRequired, external URIs.

Positions that are not plain float32 (KHR_mesh_quantization, sparse, Draco/meshopt-compressed)
cannot be decoded here without a codec. Then world_bounds is None and `bounds_note` says why; the
validator treats that as "not measured", never as "inside".
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

COMPONENT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def _mat_mul(a, b):
    return [sum(a[r + 4 * k] * b[k + 4 * c] for k in range(4)) for c in range(4) for r in range(4)]


def _trs(node) -> list[float]:
    """Column-major 4x4 matrix of a glTF node."""
    if "matrix" in node:
        return [float(x) for x in node["matrix"]]
    tx, ty, tz = node.get("translation", [0, 0, 0])
    qx, qy, qz, qw = node.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = node.get("scale", [1, 1, 1])
    r = [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy + qz * qw), 2 * (qx * qz - qy * qw),
         2 * (qx * qy - qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz + qx * qw),
         2 * (qx * qz + qy * qw), 2 * (qy * qz - qx * qw), 1 - 2 * (qx * qx + qy * qy)]
    return [r[0] * sx, r[1] * sx, r[2] * sx, 0, r[3] * sy, r[4] * sy, r[5] * sy, 0,
            r[6] * sz, r[7] * sz, r[8] * sz, 0, tx, ty, tz, 1]


def _apply(m, p):
    x, y, z = p
    return (m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14])


def _image_size(b: bytes):
    """(width, height, format) from an image header, or None."""
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) >= 24:
        w, h = struct.unpack(">II", b[16:24])
        return w, h, "png"
    if b[:12] == b"\xabKTX 20\xbb\r\n\x1a\n" and len(b) >= 28:
        w, h = struct.unpack_from("<II", b, 20)
        return w, h, "ktx2"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP" and len(b) >= 30:
        if b[12:16] == b"VP8X":
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little"), "webp"
        if b[12:16] == b"VP8 ":
            w, h = struct.unpack_from("<HH", b, 26)
            return w & 0x3FFF, h & 0x3FFF, "webp"
        if b[12:16] == b"VP8L":
            v = int.from_bytes(b[21:25], "little")
            return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1, "webp"
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            marker = b[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h, "jpeg"
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def inspect_glb(path: Path) -> dict:
    """Parse a binary glTF 2.0 file. Raises ValueError on any structural problem."""
    data = Path(path).read_bytes()
    if len(data) < 20:
        raise ValueError("shorter than a GLB header")
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError("not a GLB (magic)")
    if version != 2:
        raise ValueError(f"GLB container version {version}, need 2")
    if length != len(data):
        raise ValueError(f"header length {length} != file size {len(data)} (truncated or padded)")
    clen, ctype = struct.unpack_from("<I4s", data, 12)
    if ctype != b"JSON" or 20 + clen > len(data):
        raise ValueError("first chunk is not a complete JSON chunk")
    gltf = json.loads(data[20:20 + clen].decode("utf-8"))
    if str(gltf.get("asset", {}).get("version")) != "2.0":
        raise ValueError("asset.version is not 2.0")
    bin_chunk = b""
    off = 20 + clen
    if off + 8 <= len(data):
        blen, btype = struct.unpack_from("<I4s", data, off)
        if btype != b"BIN\0" or off + 8 + blen > len(data):
            raise ValueError("second chunk is not a complete BIN chunk")
        bin_chunk = data[off + 8:off + 8 + blen]

    acc = gltf.get("accessors", [])
    views = gltf.get("bufferViews", [])
    buffers = gltf.get("buffers", [])
    ext_used = gltf.get("extensionsUsed", [])
    notes: list[str] = []

    def view_bytes(vi):
        v = views[vi]
        if v.get("buffer", 0) != 0 or "uri" in buffers[v.get("buffer", 0)]:
            raise ValueError("buffer view outside the embedded BIN chunk")
        o = v.get("byteOffset", 0)
        if o + v["byteLength"] > len(bin_chunk):
            raise ValueError(f"bufferView {vi} exceeds the BIN chunk")
        return bin_chunk[o:o + v["byteLength"]], v.get("byteStride")

    def read_accessor(ai):
        a = acc[ai]
        if "sparse" in a or "bufferView" not in a:
            raise LookupError("sparse or view-less accessor")
        fmt, size = COMPONENT[a["componentType"]]
        n = NCOMP[a["type"]]
        raw, stride = view_bytes(a["bufferView"])
        stride = stride or size * n
        base = a.get("byteOffset", 0)
        if base + stride * (a["count"] - 1) + size * n > len(raw):
            raise ValueError(f"accessor {ai} exceeds its buffer view")
        st = struct.Struct("<" + fmt * n)
        return [st.unpack_from(raw, base + i * stride) for i in range(a["count"])], a

    lo_a, hi_a = [math.inf] * 3, [-math.inf] * 3
    tris = 0
    prim_points: dict[int, list] = {}  # mesh index -> list of referenced float positions (None if undecodable)
    decodable = True
    compressed = {"KHR_draco_mesh_compression", "EXT_meshopt_compression"} & set(ext_used)
    for mi, mesh in enumerate(gltf.get("meshes", [])):
        pts: list | None = []
        for prim in mesh.get("primitives", []):
            pos = prim.get("attributes", {}).get("POSITION")
            if pos is None:
                continue
            a = acc[pos]
            if "min" in a and "max" in a:
                lo_a = [min(x, y) for x, y in zip(lo_a, a["min"])]
                hi_a = [max(x, y) for x, y in zip(hi_a, a["max"])]
            mode = prim.get("mode", 4)
            n_idx = acc[prim["indices"]]["count"] if "indices" in prim else a["count"]
            if mode == 4:
                tris += n_idx // 3
            elif mode in (5, 6):
                tris += max(0, n_idx - 2)
            if pts is None:
                continue
            if a.get("componentType") != 5126 or a.get("normalized") or "extensions" in prim:
                pts = None
                continue
            try:
                verts, _ = read_accessor(pos)
                if "indices" in prim:
                    idx, _ = read_accessor(prim["indices"])
                    used = {i[0] for i in idx}
                    if used and max(used) >= len(verts):
                        raise ValueError(f"mesh {mi}: index {max(used)} >= vertex count {len(verts)}")
                    pts.extend(verts[i] for i in used)
                else:
                    pts.extend(verts)
            except LookupError:
                pts = None
        if pts is None:
            decodable = False
        prim_points[mi] = pts

    accessor_bounds = None if lo_a[0] == math.inf else {"min": lo_a, "max": hi_a}
    indexed_bounds = world_bounds = None
    if decodable and prim_points:
        allp = [p for v in prim_points.values() for p in v]
        if allp:
            indexed_bounds = {"min": [min(p[k] for p in allp) for k in range(3)], "max": [max(p[k] for p in allp) for k in range(3)]}
        nodes = gltf.get("nodes", [])
        scenes = gltf.get("scenes", [])
        roots = scenes[gltf.get("scene", 0)]["nodes"] if scenes else [i for i in range(len(nodes))
                                                                       if not any(i in n.get("children", []) for n in nodes)]
        wlo, whi = [math.inf] * 3, [-math.inf] * 3
        stack = [(r, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], 0) for r in roots]
        while stack:
            ni, parent, depth = stack.pop()
            if depth > 256:
                raise ValueError("node hierarchy deeper than 256 (cycle?)")
            node = nodes[ni]
            m = _mat_mul(parent, _trs(node))
            if "mesh" in node:
                for p in prim_points.get(node["mesh"], []):
                    q = _apply(m, p)
                    wlo = [min(x, y) for x, y in zip(wlo, q)]
                    whi = [max(x, y) for x, y in zip(whi, q)]
            stack.extend((c, m, depth + 1) for c in node.get("children", []))
        if wlo[0] != math.inf:
            world_bounds = {"min": wlo, "max": whi}
    elif not decodable:
        notes.append("positions are quantized, sparse or compressed" + (f" ({sorted(compressed)})" if compressed else "")
                     + "; world bounds not measured")

    images = []
    for i, img in enumerate(gltf.get("images", [])):
        entry = {"index": i, "mime": img.get("mimeType"), "uri": img.get("uri")}
        if "bufferView" in img:
            try:
                raw, _ = view_bytes(img["bufferView"])
                size = _image_size(raw[:4096] if len(raw) > 4096 else raw)
                if size:
                    entry.update(width=size[0], height=size[1], format=size[2])
                entry["bytes"] = len(raw)
            except ValueError as e:
                entry["error"] = str(e)
        images.append(entry)

    scenes = gltf.get("scenes", [])
    si = gltf.get("scene", 0 if scenes else None)
    default_scene_nodes = len(scenes[si].get("nodes", [])) if si is not None and 0 <= si < len(scenes) else 0
    uris = [b["uri"] for b in buffers if "uri" in b] + [i["uri"] for i in gltf.get("images", []) if "uri" in i]
    transformed = any(any(k in n for k in ("matrix", "rotation", "scale", "translation")) for n in gltf.get("nodes", []))
    return {
        "meshes": len(gltf.get("meshes", [])), "materials": len(gltf.get("materials", [])),
        "textures": len(gltf.get("textures", [])), "images": images, "skins": len(gltf.get("skins", [])),
        "animations": len(gltf.get("animations", [])), "nodes": len(gltf.get("nodes", [])),
        "triangles": tris, "has_node_transforms": transformed,
        "accessor_bounds": accessor_bounds, "indexed_bounds": indexed_bounds, "world_bounds": world_bounds,
        # legacy key kept for receipts and callers of read_glb: untransformed accessor bounds or None if transformed
        "bounds": None if transformed else accessor_bounds,
        "external_uris": uris, "extensions_required": gltf.get("extensionsRequired", []), "extensions_used": ext_used,
        "bin_bytes": len(bin_chunk), "default_scene_nodes": default_scene_nodes, "notes": notes,
    }


def union_bounds(bs):
    bs = [b for b in bs if b]
    if not bs:
        return None
    return {"min": [min(b["min"][k] for b in bs) for k in range(3)], "max": [max(b["max"][k] for b in bs) for k in range(3)]}
