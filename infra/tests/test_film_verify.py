import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import film_verify as F  # noqa: E402

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def _film(tmp: Path, frames=48, fps=24, freeze=0) -> Path:
    """Synthetic test pattern (software test only); `freeze` repeats the last frame."""
    src = tmp / "src"
    src.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate={fps}",
                    "-frames:v", str(frames), str(src / "frame-%05d.png")], check=True)
    last = sorted(src.glob("*.png"))[-1]
    for i in range(freeze):
        shutil.copy(last, src / f"frame-{frames + i + 1:05d}.png")
    out = tmp / "film.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-framerate", str(fps), "-i", str(src / "frame-%05d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
    (tmp / "frames.json").write_text(json.dumps({p.name: "fp" for p in sorted(src.glob("*.png"))}))
    return out


def test_full_decode_binding_and_derivatives(tmp_path):
    film = _film(tmp_path)
    rec = F.verify(film, frames_json=tmp_path / "frames.json", expect_fps=24)
    assert rec["result"] == "passed", rec["problems"]
    assert rec["decode"]["decoded_frames"] == 48 and rec["binding"]["rendered_frames"] == 48
    assert rec["probe"]["codec"] == "h264" and rec["probe"]["width"] == 320
    ders = F.derive(film, tmp_path / "out")
    assert [d["result"] for d in ders] == ["passed", "passed", "passed"]
    assert ders[0]["probe"]["codec"] == "vp9" and ders[0]["decode"]["decoded_frames"] == 48


def test_frame_mismatch_and_frozen_run(tmp_path):
    film = _film(tmp_path, freeze=72)
    rec = F.verify(film, expect_frames=48)
    assert rec["result"] == "failed"
    assert any("expected 48" in p for p in rec["problems"])
    assert rec["decode"]["longest_identical_run"] >= 72 and "note_frozen" in rec
