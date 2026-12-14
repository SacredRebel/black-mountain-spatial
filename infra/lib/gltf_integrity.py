"""Deep GLB integrity and geometry extraction for asset consumption (V44-C).

handoff.read_glb() checks the container and counts triangles. This module goes further,
because an application loader fails on things the container check cannot see:

  * every bufferView lies inside its buffer and the BIN chunk holds the declared buffer;
  * every accessor fits its bufferView (offset + stride * (count-1) + element size);
  * index accessors only reference existing vertices;
  * every texture names an existing image and sampler; every material texture slot
    names an existing texture; every image decodes its header (PNG, JPEG, KTX2, WebP),
    its declared mimeType matches its bytes and its size is within the compatibility
    limit (max_texture_px);
  * node hierarchy is acyclic and world transforms are applied, so bounds and
    collision tests use the geometry the application will actually place.

Nothing is fetched, uploaded or repaired. Every finding is an error string.
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np

COMP = {5120: (1, np.int8), 5121: (1, np.uint8), 5122: (2, np.int16), 5123: (2, np.uint16),
        5125: (4, np.uint32), 5126: (4, np.float32)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}
MAGIC = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff", "image/ktx2": b"\xabKTX 20\xbb\r\n\x1a\n",
         "image/webp": b"RIFF"}
TEX_SLOTS = [("pbrMetallicRoughness", "baseColorTexture"), ("pbrMetallicRoughness", "metallicRoughnessTexture"),
             (None, "normalTexture"), (None, "occlusionTexture"), (None, "emissiveTexture")]


class GLB:
    def __init__(self, path: Path):
        data = Path(path).read_bytes()
        if len(data) < 20:
            raise ValueError("shorter than a GLB header")
        magic, version, length = struct.unpack_from("<4sII", data, 0)
        if magic != b"glTF" or version != 2:
            raise ValueError("not a glTF 2.0 binary container")
        if length != len(data):
            raise ValueError(f"header length {length} != file size {len(data)} (truncated or padded)")
        clen, ctype = struct.unpack_from("<I4s", data, 12)
        if ctype != b"JSON" or 20 + clen > len(data):
            raise ValueError("JSON chunk missing or overruns the file")
        self.json = json.loads(data[20:20 + clen].decode("utf-8"))
        self.bin = b""
        off = 20 + clen
        if off + 8 <= len(data):
            blen, btype = struct.unpack_from("<I4s", data, off)
            if btype != b"BIN\0":
                raise ValueError("second chunk is not BIN")
            if off + 8 + blen > len(data):
                raise ValueError("BIN chunk overruns the file")
            self.bin = data[off + 8: off + 8 + blen]
        self.path = Path(path)

    # ------------------------------------------------------------ raw access
    def view_bytes(self, vi: int) -> bytes:
        bv = self.json["bufferViews"][vi]
        o = bv.get("byteOffset", 0)
        return self.bin[o:o + bv["byteLength"]]

    def accessor(self, ai: int) -> np.ndarray:
        a = self.json["accessors"][ai]
        size, dt = COMP[a["componentType"]]
        n = NCOMP[a["type"]]
        if "bufferView" not in a:
            return np.zeros((a["count"], n), dtype=dt)
        bv = self.json["bufferViews"][a["bufferView"]]
        stride = bv.get("byteStride") or size * n
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        raw = np.frombuffer(self.bin, dtype=np.uint8, count=stride * (a["count"] - 1) + size * n if a["count"] else 0, offset=start)
        if stride == size * n:
            arr = raw.view(dt).reshape(a["count"], n) if a["count"] else np.zeros((0, n), dt)
        else:
            arr = np.lib.stride_tricks.as_strided(raw.view(dt), shape=(a["count"], n), strides=(stride, size)).copy()
        if a.get("normalized") and dt != np.float32:
            arr = arr.astype(np.float32) / float(np.iinfo(dt).max)
        return arr

    # ------------------------------------------------------------ structural integrity
    def integrity(self, max_texture_px: int | None = None) -> list[str]:
        g, errs = self.json, []
        bufs = g.get("buffers", [])
        for i, b in enumerate(bufs):
            if "uri" in b:
                continue  # external buffers are checked as declared dependencies by handoff.py
            if i != 0:
                errs.append(f"buffers[{i}]: only buffer 0 may be the GLB BIN chunk")
            elif b.get("byteLength", 0) > len(self.bin):
                errs.append(f"buffers[0]: byteLength {b.get('byteLength')} > BIN chunk {len(self.bin)} (truncated)")
        for i, bv in enumerate(g.get("bufferViews", [])):
            bi = bv.get("buffer")
            if not isinstance(bi, int) or bi >= len(bufs):
                errs.append(f"bufferViews[{i}]: buffer {bi} does not exist")
                continue
            end = bv.get("byteOffset", 0) + bv.get("byteLength", 0)
            if end > bufs[bi].get("byteLength", 0):
                errs.append(f"bufferViews[{i}]: ends at {end} beyond buffer {bi} length {bufs[bi].get('byteLength')}")
        views = g.get("bufferViews", [])
        accs = g.get("accessors", [])
        for i, a in enumerate(accs):
            if a.get("componentType") not in COMP or a.get("type") not in NCOMP:
                errs.append(f"accessors[{i}]: invalid componentType/type")
                continue
            if "bufferView" not in a:
                continue
            if a["bufferView"] >= len(views):
                errs.append(f"accessors[{i}]: bufferView {a['bufferView']} does not exist")
                continue
            bv = views[a["bufferView"]]
            size = COMP[a["componentType"]][0] * NCOMP[a["type"]]
            stride = bv.get("byteStride") or size
            need = a.get("byteOffset", 0) + (stride * (a["count"] - 1) + size if a["count"] else 0)
            if need > bv["byteLength"]:
                errs.append(f"accessors[{i}]: needs {need} bytes, bufferView holds {bv['byteLength']}")
        if errs:
            return errs  # geometry below would read out of range
        for mi, mesh in enumerate(g.get("meshes", [])):
            for pi, prim in enumerate(mesh.get("primitives", [])):
                attrs = prim.get("attributes", {})
                if "POSITION" not in attrs:
                    errs.append(f"meshes[{mi}].primitives[{pi}]: no POSITION")
                    continue
                for k, ai in attrs.items():
                    if not isinstance(ai, int) or ai >= len(accs):
                        errs.append(f"meshes[{mi}].primitives[{pi}]: attribute {k} accessor {ai} does not exist")
                nverts = accs[attrs["POSITION"]]["count"]
                pos = self.accessor(attrs["POSITION"])
                if pos.size and not np.isfinite(pos).all():
                    errs.append(f"meshes[{mi}].primitives[{pi}]: non-finite POSITION values")
                if "indices" in prim:
                    idx = self.accessor(prim["indices"])
                    if idx.size and int(idx.max()) >= nverts:
                        errs.append(f"meshes[{mi}].primitives[{pi}]: index {int(idx.max())} >= vertex count {nverts}")
                mat = prim.get("material")
                if mat is not None and mat >= len(g.get("materials", [])):
                    errs.append(f"meshes[{mi}].primitives[{pi}]: material {mat} does not exist")
        imgs, texs, samplers = g.get("images", []), g.get("textures", []), g.get("samplers", [])
        for ti, t in enumerate(texs):
            src = t.get("source")
            for ext in (t.get("extensions") or {}).values():
                src = ext.get("source", src) if isinstance(ext, dict) else src
            if src is None or src >= len(imgs):
                errs.append(f"textures[{ti}]: image {src} does not exist")
            if "sampler" in t and t["sampler"] >= len(samplers):
                errs.append(f"textures[{ti}]: sampler {t['sampler']} does not exist")
        for mi, m in enumerate(g.get("materials", [])):
            for parent, slot in TEX_SLOTS:
                holder = m.get(parent, {}) if parent else m
                ref = holder.get(slot)
                if ref is not None and ref.get("index", -1) >= len(texs):
                    errs.append(f"materials[{mi}].{slot}: texture {ref.get('index')} does not exist")
        for ii, im in enumerate(imgs):
            if "uri" in im:
                continue  # external image: declared dependency, checked by handoff.py
            if "bufferView" not in im or im["bufferView"] >= len(views):
                errs.append(f"images[{ii}]: no embedded bufferView")
                continue
            data = self.view_bytes(im["bufferView"])
            mime = im.get("mimeType")
            if mime not in MAGIC:
                errs.append(f"images[{ii}]: unsupported mimeType {mime!r}")
                continue
            if not data.startswith(MAGIC[mime]) or (mime == "image/webp" and data[8:12] != b"WEBP"):
                errs.append(f"images[{ii}]: bytes are not {mime} (corrupt or mislabelled)")
                continue
            wh = image_size(data, mime)
            dec = decode_error(data, mime)
            if dec:
                errs.append(f"images[{ii}]: {mime} does not decode ({dec})")
                continue
            if wh is None:
                errs.append(f"images[{ii}]: {mime} header does not decode")
            elif max_texture_px and max(wh) > max_texture_px:
                errs.append(f"images[{ii}]: {wh[0]}x{wh[1]} exceeds max_texture_px {max_texture_px}")
        try:
            self.world_matrices()
        except ValueError as e:
            errs.append(str(e))
        return errs

    # ------------------------------------------------------------ transforms and triangles
    def world_matrices(self) -> dict[int, np.ndarray]:
        nodes = self.json.get("nodes", [])
        parent = {}
        for i, n in enumerate(nodes):
            for c in n.get("children", []):
                if c in parent or c == i or c >= len(nodes):
                    raise ValueError(f"nodes[{i}]: invalid or shared child {c}")
                parent[c] = i
        out: dict[int, np.ndarray] = {}

        def local(n):
            if "matrix" in n:
                return np.array(n["matrix"], dtype=np.float64).reshape(4, 4).T
            t = np.eye(4)
            t[:3, 3] = n.get("translation", [0, 0, 0])
            x, y, z, w = n.get("rotation", [0, 0, 0, 1])
            r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            s = np.diag(n.get("scale", [1, 1, 1]))
            m = np.eye(4)
            m[:3, :3] = r @ s
            return t @ m

        def world(i, seen=()):
            if i in out:
                return out[i]
            if i in seen:
                raise ValueError(f"nodes[{i}]: cycle in node hierarchy")
            m = local(nodes[i])
            if i in parent:
                m = world(parent[i], seen + (i,)) @ m
            out[i] = m
            return m

        for i in range(len(nodes)):
            world(i)
        return out

    def triangles(self, exclude=None) -> tuple[np.ndarray, list[str]]:
        """World-space triangles (N, 3, 3) of every mesh node, plus the node name per triangle.
        exclude(name) -> True drops a node (e.g. door leaves when testing the open state)."""
        g = self.json
        mats = self.world_matrices()
        tris, names = [], []
        for ni, n in enumerate(g.get("nodes", [])):
            if "mesh" not in n:
                continue
            name = n.get("name", f"node{ni}")
            if exclude and exclude(name):
                continue
            m = mats[ni]
            for prim in g["meshes"][n["mesh"]].get("primitives", []):
                if prim.get("mode", 4) != 4 or "POSITION" not in prim.get("attributes", {}):
                    continue
                p = self.accessor(prim["attributes"]["POSITION"]).astype(np.float64)
                p = (np.c_[p, np.ones(len(p))] @ m.T)[:, :3]
                idx = self.accessor(prim["indices"]).ravel().astype(np.int64) if "indices" in prim else np.arange(len(p))
                idx = idx[: len(idx) // 3 * 3].reshape(-1, 3)
                tris.append(p[idx])
                names.extend([name] * len(idx))
        if not tris:
            return np.zeros((0, 3, 3)), []
        return np.concatenate(tris), names

    def world_bounds(self):
        t, _ = self.triangles()
        if not len(t):
            return None
        flat = t.reshape(-1, 3)
        return {"min": flat.min(0).tolist(), "max": flat.max(0).tolist()}

    def max_image_px(self) -> int:
        best = 0
        for im in self.json.get("images", []):
            if "bufferView" in im and im.get("mimeType") in MAGIC:
                wh = image_size(self.view_bytes(im["bufferView"]), im["mimeType"])
                if wh:
                    best = max(best, *wh)
        return best


def image_size(data: bytes, mime: str):
    try:
        if mime == "image/png":
            if data[12:16] != b"IHDR":
                return None
            return struct.unpack(">II", data[16:24])
        if mime == "image/ktx2":
            return struct.unpack_from("<II", data, 20)
        if mime == "image/webp":
            if data[12:16] == b"VP8X":
                return (1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little"))
            if data[12:16] == b"VP8L":
                b = int.from_bytes(data[21:25], "little")
                return (1 + (b & 0x3FFF), 1 + ((b >> 14) & 0x3FFF))
            if data[12:16] == b"VP8 ":
                w, h = struct.unpack_from("<HH", data, 26)
                return (w & 0x3FFF, h & 0x3FFF)
            return None
        if mime == "image/jpeg":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    return None
                marker = data[i + 1]
                seglen = struct.unpack(">H", data[i + 2:i + 4])[0]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return (w, h)
                i += 2 + seglen
            return None
    except struct.error:
        return None
    return None


def decode_error(data: bytes, mime: str) -> str | None:
    """Full decode with Pillow for PNG/JPEG/WebP (a header alone does not prove the pixels load).
    KTX2 is header-checked only; Basis transcoding is the application's job."""
    if mime == "image/ktx2":
        return None
    try:
        from PIL import Image
    except ImportError:
        return "Pillow not installed: cannot prove the image decodes"
    import io
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.load()
    except Exception as e:  # noqa: BLE001 - any decoder failure is a rejection
        return f"{type(e).__name__}: {e}"
    return None


def finite(v) -> bool:
    return all(isinstance(x, (int, float)) and math.isfinite(x) for x in v)
