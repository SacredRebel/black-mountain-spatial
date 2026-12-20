import pytest

from bmprod import atlas, blender
from bmprod.cli import main
from bmprod.util import read_json, write_json


def cam(x=0):
    return dict(extrinsics=dict(position=[x, 0, 0], quaternion=[0, 0, 0, 1], coordinateSystem="rub"),
                intrinsics=dict(width=960, height=720, fx=500, fy=500, cx=480, cy=360))


def frame():
    return dict(camera=cam(), imageAsset=dict(assetId="image", path="private.jpg"),
                depth=dict(depthAsset=dict(assetId="depth", path="private.exr")))


def test_shared_context():
    views = atlas.request("views", [frame()], [cam(1), cam(2)])
    path = atlas.request("film", [frame()], [cam(1), cam(2)])
    splats = atlas.request("splats", [frame()])
    assert views["returnDepth"] and not path["returnDepth"]
    assert path["contextFrames"] == splats["posedFrames"] == views["contextFrames"]
    assert "private" not in str(splats)


def test_camera_checks():
    for bad in [cam(float("nan")), cam()]:
        if bad["extrinsics"]["position"][0] == 0:
            bad["intrinsics"]["width"] = 1280
        with pytest.raises(ValueError):
            atlas.request("film", [frame()], [bad])
    with pytest.raises(ValueError):
        atlas.request("views", [frame()], [cam(), cam()])
    with pytest.raises(ValueError):
        atlas.request("splats", [frame(), frame()])


def test_operation_gate(home):
    p = home / "op.json"
    for fields in (dict(done=False), dict(done=True, error={"code": 1})):
        write_json(p, dict(**fields, response=dict(frames=[frame()])))
        with pytest.raises(ValueError):
            main(["atlas", "splats", str(p)])
    write_json(p, dict(done=True, response=dict(frames=[frame()])))
    main(["atlas", "splats", str(p)])
    assert len(list(home.glob("atlas/*/request.json"))) == 1


@pytest.mark.parametrize("interrupt", [True, False])
def test_no_double_submit(home, monkeypatch, interrupt):
    body = atlas.request("film", [frame()], [cam(1)])
    job = atlas.prepare("film", body, ["source"])
    assert job == atlas.prepare("film", body, ["source"])
    calls = []

    def fake(*args):
        calls.append(args)
        if interrupt:
            raise TimeoutError
        return {"id": "demo"}

    monkeypatch.setattr(atlas, "doctor", lambda: None)
    monkeypatch.setattr(atlas, "cli", fake)
    if interrupt:
        with pytest.raises(TimeoutError):
            atlas.submit(job)
        with pytest.raises(FileExistsError):
            atlas.submit(job)
    else:
        atlas.submit(job)
        atlas.submit(job)
        assert read_json(job / "operation.json")["id"] == "demo"
    assert len(calls) == 1 and job.name in calls[0]
    write_json(job / "request.json", {})
    with pytest.raises(ValueError):
        atlas.submit(job)


def test_staging_eevee(tmp_path):
    original = tmp_path / "source.py"
    original.write_text("engine = 'BLENDER_EEVEE_NEXT'")
    for version, expected in [((4, 3), "BLENDER_EEVEE_NEXT"), ((5, 3), "BLENDER_EEVEE")]:
        blender.stage_sources(tmp_path, tmp_path / "job", version)
        assert (tmp_path / "job" / original.name).read_text() == f"engine = '{expected}'"
    assert original.read_text() == "engine = 'BLENDER_EEVEE_NEXT'"


def test_download_qa(home):
    from PIL import Image
    p = home / "operation.json"
    item = frame()
    write_json(p, dict(done=True, response=dict(frames=[item])))
    Image.effect_noise((960, 720), 32).save(home / "private.jpg")
    atlas.inspect_download(p)
    Image.new("RGB", (960, 720)).save(home / "private.jpg")
    with pytest.raises(ValueError, match="image QA"):
        atlas.inspect_download(p)
    item["imageAsset"]["path"] = "../private.jpg"
    write_json(p, dict(done=True, response=dict(frames=[item])))
    with pytest.raises(ValueError, match="outside"):
        atlas.inspect_download(p)
