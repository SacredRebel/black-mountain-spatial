"""Asset consumption regression suite (V44-C): retrieval, cache, resume, rollback, device
selection, GLB integrity, navigation/collision/dynamic doors, isolation, promotion and the
corrected receipt rules.

Fixtures are synthetic rooms built in-test (a floor, a wall with a 1.0 m doorway and a door
leaf), served by a loopback storage double that enforces bearer tokens per receiver. They
exercise the consumer, not any production asset; nothing here claims an application run.
Genuine packages run through test_genuine_handoffs (LEMURIA_GENUINE_HANDOFFS).
"""
import copy
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

LIB = Path(__file__).resolve().parents[1] / "lib"
sys.path.insert(0, str(LIB))
import assets as A  # noqa: E402
import handoff as H  # noqa: E402
import walk_accept as W  # noqa: E402
from gltf_integrity import GLB  # noqa: E402

COMMIT = "c" * 40
AUTH_ID = 7700000001
AUTH_URL = f"https://github.com/SacredRebel/lemuria-life/issues/33#issuecomment-{AUTH_ID}"
def _png(w=4, h=4):
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (w, h), (180, 140, 90)).save(b, "PNG")
    return b.getvalue()


PNG_1x1 = _png()


# ------------------------------------------------------------------ fixture builders
def box(x0, x1, y0, y1, z0, z1):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, [t for a, b, c, d in q for t in ((a, b, c), (a, c, d))]


def quad_floor(x0, x1, z0, z1, y=0.0):
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 2, 1), (0, 3, 2)]


def write_glb(path: Path, nodes, image=None, image_mime="image/png", extra=None):
    """nodes: [(name, (verts, tris), {translation...})]. Optional embedded image on material 0."""
    gl = {"asset": {"version": "2.0"}, "buffers": [], "bufferViews": [], "accessors": [], "meshes": [], "nodes": [], "scenes": [{"nodes": []}]}
    blob = bytearray()

    def view(b):
        while len(blob) % 4:
            blob.append(0)
        gl["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(b)})
        blob.extend(b)
        return len(gl["bufferViews"]) - 1

    for name, (verts, tris), xf in nodes:
        pv = view(struct.pack(f"<{len(verts) * 3}f", *[c for v in verts for c in v]))
        lo = [min(v[k] for v in verts) for k in range(3)]
        hi = [max(v[k] for v in verts) for k in range(3)]
        gl["accessors"].append({"bufferView": pv, "componentType": 5126, "count": len(verts), "type": "VEC3", "min": lo, "max": hi})
        iv = view(struct.pack(f"<{len(tris) * 3}I", *[i for t in tris for i in t]))
        gl["accessors"].append({"bufferView": iv, "componentType": 5125, "count": len(tris) * 3, "type": "SCALAR"})
        prim = {"attributes": {"POSITION": len(gl["accessors"]) - 2}, "indices": len(gl["accessors"]) - 1}
        if image is not None:
            prim["material"] = 0
        gl["meshes"].append({"primitives": [prim]})
        gl["nodes"].append({"name": name, "mesh": len(gl["meshes"]) - 1, **xf})
        gl["scenes"][0]["nodes"].append(len(gl["nodes"]) - 1)
    if image is not None:
        bv = view(image)
        gl["images"] = [{"bufferView": bv, "mimeType": image_mime}]
        gl["samplers"] = [{}]
        gl["textures"] = [{"source": 0, "sampler": 0}]
        gl["materials"] = [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}]
    while len(blob) % 4:
        blob.append(0)
    gl["buffers"] = [{"byteLength": len(blob)}]
    if extra:
        extra(gl)
    js = json.dumps(gl).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    return path


def room(leaf=(4.97, 5.03, 0, 2.1, 4.5, 5.5), step=False):
    n = [("Floor", quad_floor(0, 10, 0, 10), {}),
         ("Wall south", box(4.9, 5.1, 0, 3, 0, 4.5), {}),
         ("Wall north", box(4.9, 5.1, 0, 3, 5.5, 10), {}),
         ("Lintel", box(4.9, 5.1, 2.1, 3, 4.5, 5.5), {})]
    if leaf:
        n.append(("Door leaf A", box(*leaf), {}))
    if step:
        n.append(("Plinth", box(6.5, 7.0, 0, 0.5, 4.0, 6.0), {}))
    return n


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def package(tmp, *, leaf=True, kind="local-only", image=None, nav=None, anchors=None):
    art = tmp / "delivery"
    art.mkdir(exist_ok=True)
    write_glb(art / "fx.glb", room(), image=image)
    write_glb(art / "fx-mobile.glb", room(), extra=lambda g: g["asset"].update(generator="fixture-lod1"))
    write_glb(art / "fx-collision.glb", room() if leaf else room(leaf=None), extra=lambda g: g["asset"].update(generator="fixture-collision"))
    (art / "navigation.json").write_text(json.dumps(nav or {"routes": {"through-door": [[2, 0, 5], [8, 0, 5]]}}))
    manifest, files = {}, []
    for role, name, cat in (("lod-0", "fx.glb", "geometry-export"), ("lod-1", "fx-mobile.glb", "geometry-export"),
                            ("collision", "fx-collision.glb", "collision-export"), ("navigation", "navigation.json", "navigation-metadata")):
        p = art / name
        mid = f"bm-estate/fixture#export/{name}@v1"
        manifest[mid] = {"asset_id": mid, "identity": "bm-estate/fixture", "version": "v1", "sha256": sha(p), "bytes": p.stat().st_size,
                         "source_commit": COMMIT, "review": "pending", "category": cat, "file": name}
        f = {"role": role, "path": name, "sha256": sha(p), "bytes": p.stat().st_size, "manifest_asset_id": mid}
        if kind == "private-release":
            f["remote"] = {"asset_id": 900 + len(files)}
        files.append(f)
    loc = {"kind": kind, "authorized_by": AUTH_URL}
    if kind == "private-release":
        loc.update(repo="SacredRebel/lemuria-life", receivers=["app-consumer"])
    h = {"schema": H.HANDOFF_SCHEMA, "identity": "bm-estate/fixture", "version": "v1",
         "source": {"repo": "SacredRebel/black-mountain-spatial", "commit": COMMIT},
         "units": {"length": "m", "up": "+Y", "forward": "+Z", "handedness": "right"}, "files": files,
         "anchors": anchors or [{"id": "arrive", "kind": "spawn", "position": [2, 0, 5]},
                                {"id": "door-a", "kind": "door", "position": [5, 0, 5], "normal": [1, 0, 0]}],
         "review": {"status": "pending"},
         "compatibility": {"apps": ["lemuria-worlds"] + ([] if image else ["black-mountain-spatial"]), "gltf": {"extensions_allowed": []}, "max_texture_px": 2048,
                           "devices": ["desktop", "mobile", "xr"]},
         "artifact_location": loc, "producer": {"lane": "codex-production"}}
    return art, h, manifest


def comment_for(h, body_extra=""):
    return {"id": AUTH_ID, "body": f"Release approved. content digest {A.content_digest(h)} {body_extra}"}


@pytest.fixture(autouse=True)
def private_home(tmp_path, monkeypatch):
    monkeypatch.setenv("LEMURIA_INFRA_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("LEMURIA_ASSET_API", raising=False)
    monkeypatch.setenv("LEMURIA_ASSET_TOKEN_ENV", "LEMURIA_TEST_TOKEN")
    monkeypatch.delenv("LEMURIA_TEST_TOKEN", raising=False)


# ------------------------------------------------------------------ storage double
class Storage:
    """Loopback private-release double: bearer token -> login; an asset is served only to its
    receivers (others get 404, as GitHub does for private repositories)."""

    def __init__(self, assets: dict, receivers: dict, tokens: dict, comment=None):
        self.assets, self.receivers, self.tokens, self.comment = assets, receivers, tokens, comment
        self.requests, self.modes = [], {}
        st = self

        class Hd(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                tok = (self.headers.get("Authorization") or "").removeprefix("Bearer ")
                who = st.tokens.get(tok)
                st.requests.append((self.path, who, self.headers.get("Range")))
                if self.path == "/user":
                    return self._send(200, json.dumps({"login": who}).encode()) if who else self._send(401, b"")
                if "/issues/comments/" in self.path:
                    return self._send(200, json.dumps(st.comment).encode()) if st.comment and who else self._send(404, b"")
                aid = int(self.path.rsplit("/", 1)[-1])
                if who is None or who not in st.receivers.get(aid, ()):
                    return self._send(404, b"")
                data = st.assets[aid]
                mode = st.modes.get(aid, [])
                m = mode.pop(0) if mode else None
                if m == "503":
                    return self._send(503, b"")
                if m == "corrupt":
                    data = data[:-1] + bytes([data[-1] ^ 1])
                rng = self.headers.get("Range")
                start = int(rng[6:].split("-")[0]) if rng and m != "ignore-range" else 0
                body = data[start:]
                self.send_response(206 if start else 200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if m == "cut":
                    self.wfile.write(body[: len(body) // 3])
                    self.wfile.flush()
                    self.connection.shutdown(2)
                    return
                self.wfile.write(body)

            def _send(self, code, body):
                self.send_response(code)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Hd)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def close(self):
        self.srv.shutdown()


@pytest.fixture
def remote(tmp_path, monkeypatch):
    art, h, man = package(tmp_path, kind="private-release")
    blobs = {f["remote"]["asset_id"]: (art / f["path"]).read_bytes() for f in h["files"]}
    st = Storage(blobs, {k: {"app-consumer"} for k in blobs}, {"tok-consumer": "app-consumer", "tok-other": "other-user"}, comment_for(h))
    monkeypatch.setenv("LEMURIA_ASSET_API", st.url)
    monkeypatch.setenv("LEMURIA_TEST_TOKEN", "tok-consumer")
    monkeypatch.setattr(A.time, "sleep", lambda s: None)
    yield st, h, man
    st.close()


# ------------------------------------------------------------------ gate end to end
def test_local_gate_promote_rollback(tmp_path):
    art, h, man = package(tmp_path)
    cache = A.Cache()
    r = A.gate(h, "lemuria-worlds", cache, art, tmp_path / "g1", comment=comment_for(h), manifest=man)
    failed = [c for c in r["checks"] if c["status"] not in ("passed", "not-run")]
    assert not failed, failed
    assert r["status"] == "rejected"  # browser not-run: a gate with a not-run check never passes
    r["checks"] = [c for c in r["checks"] if c["name"] != "browser"]
    r["status"] = "passed"
    with pytest.raises(A.Refused):  # a hand-edited gate for other bytes is refused
        A.promote({**h, "version": "v2"}, "lemuria-worlds", r, cache)
    st = A.promote(h, "lemuria-worlds", r, cache)
    assert st["current"] == A.content_digest(h) and st["history"] == []
    cur = A.current_release("lemuria-worlds", h["identity"])
    rel = json.loads((Path(cur["files"]).parent / "release.json").read_text())
    assert rel["selections"]["mobile"]["path"] == "fx-mobile.glb" and rel["selections"]["desktop"]["path"] == "fx.glb"
    # second version promoted, then rolled back
    h2 = copy.deepcopy(h)
    write_glb(art / "fx.glb", room(), extra=lambda g: g["asset"].update(generator="v2"))
    man2 = copy.deepcopy(man)
    for f in h2["files"]:
        f["sha256"], f["bytes"] = sha(art / f["path"]), (art / f["path"]).stat().st_size
        man2[f["manifest_asset_id"]].update(sha256=f["sha256"], bytes=f["bytes"], version="v2")
        f["manifest_asset_id"] = f["manifest_asset_id"].replace("@v1", "@v2")
    man2 = {k.replace("@v1", "@v2"): {**v, "asset_id": k.replace("@v1", "@v2")} for k, v in man2.items()}
    h2["version"] = "v2"
    r2 = A.gate(h2, "lemuria-worlds", cache, art, tmp_path / "g2", comment=comment_for(h2), manifest=man2)
    r2["checks"] = [c for c in r2["checks"] if c["name"] != "browser"]
    assert all(c["status"] == "passed" for c in r2["checks"]), r2["checks"]
    r2["status"] = "passed"
    st = A.promote(h2, "lemuria-worlds", r2, cache)
    assert st["version"] == "v2" and st["history"] == [A.content_digest(h)]
    st = A.rollback("lemuria-worlds", h["identity"])
    assert st["version"] == "v1" and st["current"] == A.content_digest(h)
    with pytest.raises(A.Refused):
        A.rollback("lemuria-worlds", h["identity"])


def test_failed_gate_never_moves_channel(tmp_path):
    art, h, man = package(tmp_path)
    cache = A.Cache()
    (art / "fx-collision.glb").write_bytes((art / "fx-collision.glb").read_bytes()[:-8])
    r = A.gate(h, "lemuria-worlds", cache, art, tmp_path / "g", comment=comment_for(h), manifest=man)
    assert r["status"] == "rejected"
    assert any("sha256" in e or "size" in e for e in next(c for c in r["checks"] if c["name"] == "retrieval")["errors"])
    with pytest.raises(A.Refused, match="did not pass"):
        A.promote(h, "lemuria-worlds", r, cache)
    assert A.current_release("lemuria-worlds", h["identity"]) is None


def test_app_must_be_declared(tmp_path):
    art, h, man = package(tmp_path)
    r = A.gate(h, "playground-app", A.Cache(), art, tmp_path / "g", comment=comment_for(h), manifest=man)
    assert r["status"] == "rejected" and r["checks"][0]["name"] == "compatibility.app"


# ------------------------------------------------------------------ retrieval, isolation, resume
def test_private_release_fetch_and_cache(remote, tmp_path):
    st, h, man = remote
    errs, files = A.fetch(h, A.Cache(), consumer="app-consumer")
    assert not errs and len(files) == 4
    n = len(st.requests)
    errs, _ = A.fetch(h, A.Cache(), consumer="app-consumer")
    assert not errs and len(st.requests) == n + 1  # only the authorization comment; bytes come from the verified cache


def test_interrupted_transfer_resumes(remote):
    st, h, _ = remote
    aid = h["files"][0]["remote"]["asset_id"]
    st.modes[aid] = ["cut"]
    log = []
    errs, files = A.fetch(h, A.Cache(), consumer="app-consumer", log=log.append)
    assert not errs, errs
    assert any(r[2] for r in st.requests if r[0].endswith(str(aid))), "second attempt must send Range"
    assert any("resuming at byte" in m for m in log)
    assert sha(files[h["files"][0]["path"]]) == h["files"][0]["sha256"]


def test_server_ignoring_range_restarts(remote):
    st, h, _ = remote
    aid = h["files"][0]["remote"]["asset_id"]
    st.modes[aid] = ["cut", "ignore-range"]
    log = []
    errs, _ = A.fetch(h, A.Cache(), consumer="app-consumer", log=log.append)
    assert not errs and any("ignored Range" in m for m in log)


def test_transient_5xx_retried(remote):
    st, h, _ = remote
    st.modes[h["files"][1]["remote"]["asset_id"]] = ["503", "503"]
    errs, _ = A.fetch(h, A.Cache(), consumer="app-consumer")
    assert not errs


def test_corrupt_download_rejected_not_cached(remote):
    st, h, _ = remote
    aid = h["files"][2]["remote"]["asset_id"]
    st.modes[aid] = ["corrupt"]
    cache = A.Cache()
    errs, _ = A.fetch(h, cache, consumer="app-consumer")
    assert any("do not match" in e for e in errs)
    assert not cache.path(h["files"][2]["sha256"]).exists()
    assert not list((cache.root / "partial").iterdir())


def test_other_user_token_is_refused_without_retry(remote, monkeypatch):
    st, h, _ = remote
    monkeypatch.setenv("LEMURIA_TEST_TOKEN", "tok-other")
    h2 = copy.deepcopy(h)
    h2["artifact_location"]["receivers"] = ["other-user"]  # even if listed locally, storage still decides
    errs, _ = A.fetch(h2, A.Cache(), consumer="other-user", comment=comment_for(h2))
    assert errs and all("refused (404)" in e for e in errs)
    hits = [r for r in st.requests if "/releases/assets/" in r[0]]
    assert len(hits) == len(h["files"]), "401/403/404 must not be retried"


def test_no_token_is_refused(remote, monkeypatch):
    st, h, _ = remote
    monkeypatch.delenv("LEMURIA_TEST_TOKEN")
    errs, _ = A.fetch(h, A.Cache(), consumer="app-consumer", comment=comment_for(h))
    assert errs and all("refused" in e for e in errs)


def test_non_receiver_refused_before_any_request(remote):
    st, h, _ = remote
    errs, _ = A.fetch(h, A.Cache(), consumer="someone-else")
    assert any("not a named receiver" in e for e in errs) and st.requests == []


@pytest.mark.parametrize("mut,needle", [
    (lambda h: h["artifact_location"].update(authorized_by="https://github.com/SacredRebel/lemuria-life/issues/33"), "#33 comment URL"),
    (lambda h: h["artifact_location"].update(receivers=[]), "receivers"),
    (lambda h: h["files"][0].pop("remote"), "immutable numeric id"),
    (lambda h: h["files"][0].update(remote={"asset_id": "v36/fx.glb"}), "immutable numeric id"),
    (lambda h: h["artifact_location"].update(repo="evil/repo"), "SacredRebel repository"),
    (lambda h: h["artifact_location"].update(kind="private-drive"), "no authorized retrieval path"),
])
def test_retrieval_policy_fails_closed(remote, mut, needle):
    st, h, _ = remote
    h2 = copy.deepcopy(h)
    mut(h2)
    errs, _ = A.fetch(h2, A.Cache(), consumer="app-consumer", comment=comment_for(h2))
    assert any(needle in e for e in errs), errs


def test_approval_must_quote_digest(remote):
    st, h, _ = remote
    errs, _ = A.fetch(h, A.Cache(), consumer="app-consumer", comment={"id": AUTH_ID, "body": "approved"})
    assert any("content digest" in e for e in errs)
    h2 = copy.deepcopy(h)
    h2["files"][0]["sha256"] = "0" * 64  # same approval, other bytes
    errs, _ = A.fetch(h2, A.Cache(), consumer="app-consumer", comment=comment_for(h))
    assert any("content digest" in e for e in errs)


def test_plain_http_refused_off_loopback(monkeypatch):
    monkeypatch.setenv("LEMURIA_ASSET_API", "http://storage.example.com")
    with pytest.raises(A.Refused, match="https"):
        A.api_base()


def test_corrupt_cache_entry_is_dropped(tmp_path):
    art, h, _ = package(tmp_path)
    cache = A.Cache()
    f = h["files"][0]
    p = cache.put_file(art / f["path"], f["sha256"], f["bytes"])
    os.chmod(p, 0o644)
    p.write_bytes(b"x" * f["bytes"])
    assert not cache.has(f["sha256"], f["bytes"]) and not p.exists()


# ------------------------------------------------------------------ GLB integrity
def test_glb_integrity_clean_with_texture(tmp_path):
    p = write_glb(tmp_path / "t.glb", room(), image=PNG_1x1)
    g = GLB(p)
    assert g.integrity(2048) == [] and g.max_image_px() == 4


@pytest.mark.parametrize("extra,needle", [
    (lambda g: g["buffers"][0].update(byteLength=g["buffers"][0]["byteLength"] + 64), "truncated"),
    (lambda g: g["accessors"][0].update(count=g["accessors"][0]["count"] + 50), "needs"),
    (lambda g: g["textures"][0].update(source=5), "image 5 does not exist"),
    (lambda g: g["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"].update(index=9), "texture 9 does not exist"),
    (lambda g: g["images"][0].update(mimeType="image/jpeg"), "not image/jpeg"),
    (lambda g: g["meshes"][0]["primitives"][0].update(material=4), "material 4"),
    (lambda g: g["nodes"][0].update(children=[0]), "invalid or shared child"),
])
def test_glb_integrity_failures(tmp_path, extra, needle):
    p = write_glb(tmp_path / "t.glb", room(), image=PNG_1x1, extra=extra)
    errs = GLB(p).integrity(2048)
    assert any(needle in e for e in errs), errs


def test_oversize_texture_and_bad_index(tmp_path):
    assert any("exceeds max_texture_px" in e for e in GLB(write_glb(tmp_path / "a.glb", room(), image=_png(4096, 8))).integrity(2048))
    torn = PNG_1x1[:-20] + bytes(20)  # header intact, pixel data corrupt
    assert any("does not decode" in e for e in GLB(write_glb(tmp_path / "c.glb", room(), image=torn)).integrity(2048))
    bad = write_glb(tmp_path / "b.glb", [("x", ([(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 7)]), {})])
    assert any("index 7" in e for e in GLB(bad).integrity())


def test_node_transforms_applied(tmp_path):
    p = write_glb(tmp_path / "t.glb", [("moved", ([(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 2)]), {"translation": [10, 0, 0]})])
    assert GLB(p).world_bounds()["min"][0] == pytest.approx(10)
    assert H.read_glb(p)["bounds"] is None  # the container check cannot place it; the gate can


def test_gate_rejects_missing_texture_dependency(tmp_path):
    art, h, man = package(tmp_path, image=PNG_1x1)
    write_glb(art / "fx.glb", room(), image=PNG_1x1, extra=lambda g: g["textures"][0].update(source=3))
    f = h["files"][0]
    f["sha256"], f["bytes"] = sha(art / "fx.glb"), (art / "fx.glb").stat().st_size
    man[f["manifest_asset_id"]].update(sha256=f["sha256"], bytes=f["bytes"])
    r = A.gate(h, "lemuria-worlds", A.Cache(), art, tmp_path / "g", comment=comment_for(h), manifest=man)
    integ = next(c for c in r["checks"] if c["name"] == "glb-integrity")
    assert r["status"] == "rejected" and integ["status"] == "failed"


# ------------------------------------------------------------------ device selection
def test_device_selection_and_budgets(tmp_path):
    art, h, _ = package(tmp_path)
    prof = A.load_profiles()
    m = {"fx.glb": {"triangles": 50, "max_image_px": 0}, "fx-mobile.glb": {"triangles": 50, "max_image_px": 0}}
    assert A.select(h, "desktop", m, prof)["path"] == "fx.glb"
    assert A.select(h, "mobile", m, prof)["path"] == "fx-mobile.glb"
    assert A.select(h, "xr", m, prof)["path"] == "fx-mobile.glb"
    heavy = {**m, "fx-mobile.glb": {"triangles": 900_000, "max_image_px": 0}, "fx.glb": {"triangles": 900_000, "max_image_px": 0}}
    s = A.select(h, "mobile", heavy, prof)
    assert s["status"] == "failed" and any("over budget" in t for t in s["tried"])
    no_lod1 = copy.deepcopy(h)
    no_lod1["files"] = [f for f in h["files"] if f["role"] != "lod-1"]
    assert A.select(no_lod1, "xr", m, prof)["status"] == "failed"
    assert A.select(h, "watch", m, prof)["status"] == "failed"
    forced = {**h, "variants": {"xr": "lod-0"}}
    assert A.select(forced, "xr", m, prof)["path"] == "fx.glb"


# ------------------------------------------------------------------ navigation, collision, doors
def accept(tmp_path, nodes, anchors, routes):
    p = write_glb(tmp_path / "c.glb", nodes)
    return W.accept(p, anchors, routes)


SPAWN = {"id": "s", "kind": "spawn", "position": [2, 0, 5]}
DOOR = {"id": "d", "kind": "door", "position": [5, 0, 5], "normal": [1, 0, 0]}


def test_walk_through_dynamic_door(tmp_path):
    r = accept(tmp_path, room(), [SPAWN, DOOR], {"r": [[2, 0, 5], [8, 0, 5]], "back": [[8, 1.6, 5], [2, 1.6, 5]]})
    assert r["status"] == "passed", json.dumps(r, indent=1)[:2000]
    d = r["doors"][0]
    assert d["leaf_present"] and d["closed_blocks"] and d["clear_width_m"] == pytest.approx(1.0, abs=0.01)


def test_door_axis_inferred(tmp_path):
    r = accept(tmp_path, room(), [SPAWN, {**DOOR, "normal": None}], {"r": [[2, 0, 5], [8, 0, 5]]})
    assert r["doors"][0]["status"] == "passed" and r["doors"][0]["axis"] == [1.0, 0.0, 0.0]


def test_route_through_wall_blocked(tmp_path):
    r = accept(tmp_path, room(), [SPAWN, DOOR], {"wall": [[2, 0, 2], [8, 0, 2]]})
    assert r["navigation"] == "failed" and r["routes"]["wall"]["problems"][0]["kind"] == "blocked"


def test_route_off_floor_and_step(tmp_path):
    r = accept(tmp_path, room(), [SPAWN, DOOR], {"off": [[8, 0, 5], [12, 0, 5]]})
    assert any(p["kind"] == "no-floor" for p in r["routes"]["off"]["problems"])
    r = accept(tmp_path, room(step=True), [SPAWN, DOOR], {"r": [[2, 0, 5], [8, 0, 5]]})
    assert any(p["kind"] == "blocked" and p["by"] == "Plinth" for p in r["routes"]["r"]["problems"])
    r = accept(tmp_path, room(step=True), [SPAWN, DOOR], {"onto": [[6.0, 0.5, 5], [6.75, 0.5, 5]]})
    assert any(p["kind"] == "step" for p in r["routes"]["onto"]["problems"])


def test_spawn_without_floor_fails(tmp_path):
    r = accept(tmp_path, room(), [{**SPAWN, "position": [20, 0, 20]}, DOOR], {"r": [[2, 0, 5], [8, 0, 5]]})
    assert r["collision"] == "failed"


def test_misaligned_leaf_fails(tmp_path):
    r = accept(tmp_path, room(leaf=(4.97, 5.03, 0, 2.1, 5.6, 6.4)), [SPAWN, DOOR], {"r": [[2, 0, 5], [8, 0, 5]]})
    assert r["doors"][0]["status"] == "failed" and "misaligned" in r["doors"][0]["reason"]


def test_open_threshold_must_be_declared(tmp_path):
    r = accept(tmp_path, room(leaf=None), [SPAWN, DOOR], {"r": [[2, 0, 5], [8, 0, 5]]})
    assert r["doors"][0]["status"] == "failed" and "open threshold" in r["doors"][0]["reason"]
    r = accept(tmp_path, room(leaf=None), [SPAWN, {**DOOR, "dynamic": False}], {"r": [[2, 0, 5], [8, 0, 5]]})
    assert r["doors"][0]["status"] == "passed" and r["status"] == "passed"


def test_narrow_door_fails(tmp_path):
    nodes = room(leaf=None)
    nodes[1] = ("Wall south", box(4.9, 5.1, 0, 3, 0, 4.7), {})
    nodes[2] = ("Wall north", box(4.9, 5.1, 0, 3, 5.3, 10), {})
    r = accept(tmp_path, nodes, [SPAWN, {**DOOR, "dynamic": False}], {"r": [[2, 0, 5], [8, 0, 5]]})
    assert r["doors"][0]["status"] == "failed"


# ------------------------------------------------------------------ receipt rules (V43-G corrections)
def receipt(h, **over):
    r = {"schema": H.RECEIPT_SCHEMA,
         "consumed": {"identity": h["identity"], "version": h["version"], "content_digest": A.content_digest(h),
                      "files": [{"path": f["path"], "sha256": f["sha256"]} for f in h["files"] if f["role"] != "master"]},
         "app": {"repo": "SacredRebel/lemuria-worlds", "commit": COMMIT}, "acceptance_level": "mocked",
         "import": {"status": "succeeded"},
         "tests": [{"name": n, "status": "not-run", "reason": "fixture"} for n in H.required_tests(h)],
         "performance": [], "screenshots": [], "defects": [], "consumer": {"lane": "claude-application"}, "overall": "incomplete"}
    r.update(over)
    return r


def errs_of(r, h, **kw):
    return H.validate_receipt(r, h, kw.get("artifacts"), kw.get("evidence"), kw.get("app_repo")).errors


def test_receipt_baseline_ok(tmp_path):
    _, h, _ = package(tmp_path)
    assert errs_of(receipt(h), h) == []


@pytest.mark.parametrize("mut,needle", [
    (lambda r: r["consumed"]["files"].pop(), "not consumed"),
    (lambda r: r["consumed"]["files"].append({"path": "extra.glb", "sha256": "1" * 64}), "not a runtime file"),
    (lambda r: r["consumed"]["files"].append(dict(r["consumed"]["files"][0])), "duplicate paths"),
    (lambda r: r["consumed"].update(content_digest="0" * 64), "content_digest"),
    (lambda r: r["tests"].append({"name": "load", "status": "not-run", "reason": "x"}), "duplicate names"),
    (lambda r: r["tests"].pop(), "missing dynamic-doors"),
    (lambda r: r["app"].update(repo="SacredRebel/playground-app"), "not a consuming app"),
    (lambda r: r.update(acceptance_level="local-authenticated"), "--app-repo"),
])
def test_receipt_corrections(tmp_path, mut, needle):
    _, h, _ = package(tmp_path)
    r = receipt(h)
    mut(r)
    assert any(needle in e for e in errs_of(r, h)), errs_of(r, h)


def test_receipt_rehashes_artifacts(tmp_path):
    art, h, _ = package(tmp_path)
    assert errs_of(receipt(h), h, artifacts=art) == []
    (art / "navigation.json").write_text("{}")
    assert any("actual bytes" in e for e in errs_of(receipt(h), h, artifacts=art))


def _accepted(h, ev):
    (ev / "walk.json").write_text("{}")
    (ev / "shot.png").write_bytes(PNG_1x1)
    e = [{"path": "walk.json", "sha256": sha(ev / "walk.json")}]
    return receipt(h, tests=[{"name": n, "status": "passed", "evidence": e} for n in H.required_tests(h)],
                   screenshots=[{"path": "shot.png", "sha256": sha(ev / "shot.png")}], overall="accepted")


def test_mocked_cannot_be_accepted(tmp_path):
    _, h, _ = package(tmp_path)
    ev = tmp_path / "ev"
    ev.mkdir()
    r = _accepted(h, ev)
    errs = errs_of(r, h, evidence=ev)
    assert any("cannot be integrated acceptance" in e for e in errs) and any("--app-repo" in e for e in errs)


def test_accepted_needs_real_checkout_of_named_repo(tmp_path):
    _, h, _ = package(tmp_path)
    ev = tmp_path / "ev"
    ev.mkdir()
    repo = tmp_path / "app"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x"], check=True)
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", "https://github.com/SacredRebel/playground-app.git"], check=True)
    r = _accepted(h, ev)
    r.update(acceptance_level="local-authenticated", app={"repo": "SacredRebel/lemuria-worlds", "commit": head})
    assert any("is not SacredRebel/lemuria-worlds" in e for e in errs_of(r, h, evidence=ev, app_repo=repo))
    subprocess.run(["git", "-C", str(repo), "remote", "set-url", "origin", "https://github.com/SacredRebel/lemuria-worlds.git"], check=True)
    assert errs_of(r, h, evidence=ev, app_repo=repo) == []


def test_private_release_receipt_needs_receiver(tmp_path):
    _, h, _ = package(tmp_path, kind="private-release")
    r = receipt(h, acceptance_level="real-device", consumer={"lane": "x", "login": "intruder"})
    assert any("named receiver" in e for e in errs_of(r, h))


def test_consume_draft_binds_digest_and_excludes_master(tmp_path):
    art, h, man = package(tmp_path)
    h["files"].append({"role": "master", "path": "m.blend", "sha256": "e" * 64, "bytes": 5})
    r = receipt(h)
    assert "m.blend" not in {f["path"] for f in r["consumed"]["files"]}
    assert errs_of(r, h) == []


# ------------------------------------------------------------------ schemas
def test_schemas_accept_fixtures(tmp_path):
    js = pytest.importorskip("jsonschema")
    root = Path(__file__).resolve().parents[1] / "contracts"
    _, h, _ = package(tmp_path, kind="private-release")
    js.validate(h, json.loads((root / "handoff.schema.json").read_text()))
    js.validate(receipt(h), json.loads((root / "receipt.schema.json").read_text()))


# ------------------------------------------------------------------ browser consumer (real Chromium + three)
def _browser_ready():
    import browser_probe
    return shutil.which("node") and browser_probe.three_dir() is not None


@pytest.mark.skipif(not _browser_ready(), reason="three@0.170.0 not installed under $LEMURIA_TOOLS/npm (see browser_probe.py)")
def test_browser_gate_all_devices(tmp_path):
    art, h, man = package(tmp_path, image=PNG_1x1)
    r = A.gate(h, "lemuria-worlds", A.Cache(), art, tmp_path / "g", comment=comment_for(h), manifest=man, browser=True)
    assert r["status"] == "passed", [c for c in r["checks"] if c["status"] != "passed"]
    for dev in ("desktop", "mobile", "xr"):
        b = next(c for c in r["checks"] if c["name"] == f"browser.{dev}")
        assert b["triangles_drawn"] > 0 and (tmp_path / "g" / "evidence" / f"{dev}.png").read_bytes()[:4] == b"\x89PNG"


def test_js_consumer_module():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    t = Path(__file__).with_name("consumer.test.mjs")
    cp = subprocess.run(["node", "--test", str(t)], capture_output=True, text=True, timeout=120)
    assert cp.returncode == 0, cp.stdout[-3000:] + cp.stderr[-2000:]


# ------------------------------------------------------------------ genuine production packages
def test_genuine_handoffs():
    """LEMURIA_GENUINE_HANDOFFS=<dir> holding <name>/handoff.json (+ <name>/bytes/ for local-only):
    every genuine package must pass the full gate. Without it, each real manifest asset drafted
    from bmprod must be refused: nothing is simulated in place of the producer's bytes."""
    root = os.environ.get("LEMURIA_GENUINE_HANDOFFS")
    man = H.load_manifest(H.MANIFEST)
    if root:
        dirs = sorted(p for p in Path(root).iterdir() if (p / "handoff.json").is_file())
        assert dirs, f"no handoff.json under {root}"
        bad = {}
        for d in dirs:
            h = json.loads((d / "handoff.json").read_text())
            r = A.gate(h, os.environ.get("LEMURIA_GENUINE_APP", "black-mountain-spatial"), A.Cache(),
                       d / "bytes" if (d / "bytes").is_dir() else None, d / "gate", manifest=man,
                       consumer=os.environ.get("LEMURIA_ASSET_CONSUMER"), browser=_browser_ready())
            if r["status"] != "passed":
                bad[d.name] = [c["name"] for c in r["checks"] if c["status"] != "passed"]
        assert not bad, bad
        return
    for ident, ver in {(r["identity"], r["version"]) for r in man.values() if r.get("review") != "superseded"
                       and r["category"] == "geometry-export"}:
        d = H.draft(ident, ver, man)
        errs, _ = A.fetch(d, A.Cache(), None, consumer=None, comment={"id": 0, "body": ""})
        assert errs, f"{ident}@{ver}: a draft without location/authorization must be refused"
