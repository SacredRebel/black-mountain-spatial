"""Assemble rendered walkthrough frames into a playable film with ffmpeg, and pick
representative stills and a contact sheet."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .imageqa import contact_sheet
from .util import sha256_file


def assemble(frame_dir: Path, out_path: Path, fps: int, every: int = 1, crf: int = 18) -> dict:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not installed")
    frames = sorted(Path(frame_dir).glob("frame-*.png"))
    if not frames:
        raise RuntimeError(f"no frames in {frame_dir}")
    listing = Path(out_path).with_suffix(".frames.txt")
    # concat demuxer keeps exact timing even when frames were rendered every Nth frame
    listing.write_text("".join(f"file '{f.resolve()}'\nduration {every / fps:.6f}\n" for f in frames)
                       + f"file '{frames[-1].resolve()}'\n")
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
           "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf),
           "-r", str(fps), "-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,codec_name,nb_frames",
                            "-of", "json", str(out_path)], capture_output=True, text=True)
    info = json.loads(probe.stdout or "{}")
    return {"file": Path(out_path).name, "frames_in": len(frames), "fps": fps, "every": every,
            "sha256": sha256_file(out_path), "bytes": Path(out_path).stat().st_size, "ffprobe": info}


def stage_films(params: dict) -> dict:
    """Host stage: one film per walkthrough shot, plus stills and a contact sheet each."""
    out = Path(params["out"])
    films, findings = [], []
    walkthrough = json.loads(Path(params["walkthrough_result"]).read_text())
    for shot, meta in walkthrough.get("frames", {}).items():
        frame_dir = Path(meta["dir"])
        try:
            film = assemble(frame_dir, out / f"{params.get('prefix', 'walkthrough')}--{shot}.mp4",
                            walkthrough.get("fps", 24), meta.get("every", 1))
        except Exception as exc:
            findings.append({"check": "film-assembly-failed", "severity": "error", "object": shot, "detail": str(exc)})
            continue
        frames = sorted(frame_dir.glob("frame-*.png"))
        picks = [frames[int(i * (len(frames) - 1) / 3)] for i in range(4)] if len(frames) >= 4 else frames
        stills = []
        for k, f in enumerate(picks):
            dest = out / f"{shot}--still-{k + 1}.png"
            shutil.copyfile(f, dest)
            stills.append(dest.name)
        sheet = contact_sheet(frames[:: max(1, len(frames) // 12)][:12], out / f"{shot}--contact.jpg", 4, 400,
                              f"{shot} - {len(frames)} frames @ {walkthrough.get('fps', 24)}/{meta.get('every', 1)} fps")
        films.append({**film, "shot": shot, "stills": stills, "contact_sheet": sheet.name if sheet else None,
                      "category": "walkthrough-film", "engine": meta.get("engine"), "resolution": meta.get("resolution"),
                      "samples": meta.get("samples"), "acceptance": "pending-human-visual-review"})
    if not walkthrough.get("frames"):
        findings.append({"check": "no-walkthrough-frames", "severity": "warning", "object": "walkthrough",
                         "detail": "walkthrough stage rendered no frames (paths blocked or render_level unset)"})
    errors = [f for f in findings if f["severity"] == "error"]
    return {"films": films, "findings": findings, "passed": not errors, "summary": f"{len(films)} films"}
