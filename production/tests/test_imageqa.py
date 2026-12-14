import json

import numpy as np
from PIL import Image

from bmprod import imageqa


def test_blank_frame(tmp_path):
    p = tmp_path / "blank.png"
    Image.new("RGB", (64, 36), (60, 60, 60)).save(p)
    assert [f["check"] for f in imageqa.check(p)] == ["blank-frame"]


def test_good_frame_and_dimensions(tmp_path):
    p = tmp_path / "ok.png"
    rng = np.random.default_rng(1)
    Image.fromarray((rng.random((36, 64, 3)) * 200 + 20).astype("uint8")).save(p)
    assert imageqa.check(p, (64, 36)) == []
    assert imageqa.check(p, (128, 72))[0]["check"] == "wrong-dimensions"


def test_corrupt_and_missing(tmp_path):
    p = tmp_path / "bad.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\nnot really")
    assert imageqa.check(p)[0]["check"] == "corrupt-image"
    assert imageqa.check(tmp_path / "nope.png")[0]["check"] == "missing-render"


def test_clipping_and_stale(tmp_path):
    p = tmp_path / "white.png"
    arr = np.full((36, 64, 3), 255, "uint8")
    arr[:, :8] = 10
    Image.fromarray(arr).save(p)
    p.with_suffix(".json").write_text(json.dumps({"master_sha256": "a" * 64}))
    checks = {f["check"] for f in imageqa.check(p, master_sha="b" * 64)}
    assert {"highlight-clipping", "stale-render"} <= checks
