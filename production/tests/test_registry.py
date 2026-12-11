import json

import pytest

from bmprod import registry


def setup_inv(tmp_path):
    inv = registry.load()
    registry.define_identity(inv, "bm-estate/test-estate", "Test Estate")
    f = tmp_path / "a.blend"
    f.write_bytes(b"master-v1")
    return inv, f


def test_register_idempotent_and_local_only(home, tmp_path):
    inv, f = setup_inv(tmp_path)
    a = registry.register(inv, identity="bm-estate/test-estate", role="master", version="v1", category="blender-master",
                          path=f, responsible_agent="test")
    b = registry.register(inv, identity="bm-estate/test-estate", role="master", version="v1", category="blender-master",
                          path=f, responsible_agent="test")
    assert a is b
    states = registry.verify(inv)
    assert states[0]["state"] == "local-only"  # never treated as durable shared storage


def test_accepted_is_immutable(home, tmp_path):
    inv, f = setup_inv(tmp_path)
    rec = registry.register(inv, identity="bm-estate/test-estate", role="master", version="v1", category="blender-master",
                            path=f, responsible_agent="test")
    registry.set_review(inv, rec["asset_id"], "accepted", "owner")
    f.write_bytes(b"master-v1-modified")
    with pytest.raises(registry.RegistryError, match="immutable"):
        registry.register(inv, identity="bm-estate/test-estate", role="master", version="v1", category="blender-master",
                          path=f, responsible_agent="test")
    registry.register(inv, identity="bm-estate/test-estate", role="master", version="v2", category="blender-master",
                      path=f, responsible_agent="test")


def test_namespaces_and_crosswalk(home):
    inv = registry.load()
    with pytest.raises(registry.RegistryError):
        registry.define_identity(inv, "residence-01-oak-court", "Oak Court")
    registry.define_identity(inv, "worlds-residence/residence-01-oak-court", "Oak Court")
    with pytest.raises(registry.RegistryError):
        registry.add_crosswalk(inv, "bm-estate/oak-sanctuary", "worlds-residence/residence-01-oak-court", "x", "not-a-url")
    with pytest.raises(registry.RegistryError):
        registry.add_crosswalk(inv, "worlds-residence/residence-01-oak-court", "bm-estate/oak-sanctuary", "x", "https://github.com/x")


def test_stale_duplicates_compare_missing(home, tmp_path):
    inv, f = setup_inv(tmp_path)
    m1 = registry.register(inv, identity="bm-estate/test-estate", role="master", version="v1", category="blender-master",
                           path=f, responsible_agent="t")
    img = tmp_path / "r.png"
    img.write_bytes(b"image")
    registry.register(inv, identity="bm-estate/test-estate", role="render/a", version="v1", category="render", path=img,
                      responsible_agent="t", master=m1["asset_id"], provenance={"master_sha256": m1["file"]["sha256"]})
    registry.register(inv, identity="bm-estate/test-estate", role="render/a-copy", version="v1", category="render", path=img,
                      responsible_agent="t", master=m1["asset_id"])
    assert registry.stale(inv) == []
    assert len(registry.duplicates(inv)) == 1
    f2 = tmp_path / "b.blend"
    f2.write_bytes(b"master-v2")
    registry.register(inv, identity="bm-estate/test-estate", role="master", version="v2", category="blender-master",
                      path=f2, responsible_agent="t")
    inv["assets"][m1["asset_id"]]["registered_at"] = "2000-01-01T00:00:00Z"
    assert len(registry.stale(inv)) == 1
    diff = registry.compare(inv, "bm-estate/test-estate", "master", "v1", "v2")
    assert not diff["identical_bytes"] and "file" in diff["changes"]
    assert registry.dependency_check(inv) == []
    inv["assets"][m1["asset_id"]]["dependencies"] = ["bm-estate/test-estate#nothing@v0"]
    assert registry.dependency_check(inv)
    # remove every copy of one asset: it must be reported missing
    import shutil
    from bmprod import storage
    f.unlink()
    storage.cas_path(m1["file"]["sha256"]).unlink()
    assert [m["asset_id"] for m in registry.missing(inv)] == [m1["asset_id"]]


def test_report(home, tmp_path):
    inv, f = setup_inv(tmp_path)
    registry.register(inv, identity="bm-estate/test-estate", role="master", version="v1", category="blender-master",
                      path=f, responsible_agent="t")
    summary, md = registry.report(inv)
    assert summary["assets"] == 1 and "bm-estate/test-estate" in md
