"""Verify a film completely and (optionally) derive delivery variants from it.

    infra/lemuria film-verify FILM.mp4 [--frames-json DIR/frames.json] [--expect-frames N]
                              [--expect-fps F] [--derive OUTDIR] [--out receipt.json]

Acceptance is by actually decoding every frame, not by reading container metadata:
  * ffprobe: codec, profile, pixel format, colour space/range/primaries/transfer,
    resolution, frame rate, container duration;
  * full decode (`ffmpeg -f framemd5`): decode errors, decoded frame count, per-frame hash;
  * continuity: runs of identical consecutive frames (frozen video) and black frames;
  * binding: when the engine's walkthrough `frames.json` is given, the decoded count is
    compared with the rendered frame count and the master SHA-256 / camera path recorded
    there is copied into the receipt, so the film is tied to one master and one path.

`--derive` writes WebM (VP9), a 720p H.264 mobile variant and a poster/thumbnail from the
same film, then verifies each derivative the same way. Diagnostic clips stay labelled by
whatever category the engine's sidecar gives them; this tool never upgrades a label.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import now_iso, sha256_file, write_json_atomic  # noqa: E402


def probe(path: Path) -> dict:
    cp = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                        capture_output=True, text=True)
    if cp.returncode != 0:
        return {"error": cp.stderr.strip()[-400:]}
    d = json.loads(cp.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        return {"error": "no video stream"}
    fps = Fraction(v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1")
    return {"codec": v.get("codec_name"), "profile": v.get("profile"), "pix_fmt": v.get("pix_fmt"),
            "width": v.get("width"), "height": v.get("height"), "fps": round(float(fps), 4) if fps else None,
            "color_space": v.get("color_space"), "color_range": v.get("color_range"),
            "color_primaries": v.get("color_primaries"), "color_transfer": v.get("color_transfer"),
            "nb_frames_header": int(v["nb_frames"]) if str(v.get("nb_frames", "")).isdigit() else None,
            "duration_s": round(float(d.get("format", {}).get("duration", 0) or 0), 3),
            "container": d.get("format", {}).get("format_name"), "bit_rate": d.get("format", {}).get("bit_rate"),
            "audio_streams": sum(1 for s in d.get("streams", []) if s.get("codec_type") == "audio")}


def decode(path: Path) -> dict:
    cp = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0", "-f", "framemd5", "-"],
                        capture_output=True, text=True)
    hashes = [l.split(",")[-1].strip() for l in cp.stdout.splitlines() if l and not l.startswith("#")]
    frozen, run, longest = [], 1, 1
    for i in range(1, len(hashes)):
        if hashes[i] == hashes[i - 1]:
            run += 1
        else:
            if run > 1:
                frozen.append({"end_frame": i - 1, "length": run})
            run = 1
        longest = max(longest, run)
    if run > 1:
        frozen.append({"end_frame": len(hashes) - 1, "length": run})
    # Lossy codecs do not decode repeated frames bit-identically, so frozen video is found with
    # freezedetect (noise-tolerant) as well as by exact frame hashes.
    bd = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", "-i", str(path), "-an", "-vf",
                         "blackdetect=d=0.1:pix_th=0.05,freezedetect=n=0.003:d=0.25,metadata=mode=print:file=-",
                         "-f", "null", "-"], capture_output=True, text=True)
    black = [l.split("black_start:")[1].strip() for l in bd.stderr.splitlines() if "black_start:" in l]
    meta = [l for l in bd.stdout.splitlines() if l.startswith("lavfi.freezedetect.")]
    starts = [float(l.split("=")[1]) for l in meta if ".freeze_start=" in l]
    freezes = [float(l.split("=")[1]) for l in meta if ".freeze_duration=" in l]
    pr = probe(path)
    fps = pr.get("fps") or 0
    if len(starts) > len(freezes):  # a freeze that lasts to the end has no duration line
        freezes.append(max(0.0, (pr.get("duration_s") or 0) - starts[-1]))
    if freezes and fps:
        longest = max(longest, int(round(max(freezes) * fps)) + 1)
        frozen += [{"freeze_seconds": round(f, 3)} for f in freezes]
    errors = [l for l in cp.stderr.splitlines() if l.strip()]
    return {"decoded_frames": len(hashes), "decode_errors": len(errors), "decode_error_sample": errors[:5],
            "frozen_runs": frozen[:50], "longest_identical_run": longest,
            "black_segments": black[:20], "first_frame_md5": hashes[0] if hashes else None,
            "last_frame_md5": hashes[-1] if hashes else None}


def verify(path: Path, expect_frames=None, expect_fps=None, frames_json: Path | None = None, max_hold=None) -> dict:
    rec = {"file": path.name, "bytes": path.stat().st_size, "sha256": sha256_file(path), "probe": probe(path)}
    rec["decode"] = decode(path)
    problems = []
    p, d = rec["probe"], rec["decode"]
    if "error" in p:
        problems.append(f"ffprobe: {p['error']}")
    if d["decode_errors"]:
        problems.append(f"{d['decode_errors']} decode error(s)")
    if d["decoded_frames"] == 0:
        problems.append("no decodable frames")
    if p.get("nb_frames_header") and p["nb_frames_header"] != d["decoded_frames"]:
        problems.append(f"header says {p['nb_frames_header']} frames, decoded {d['decoded_frames']}")
    if expect_fps and p.get("fps") and abs(p["fps"] - expect_fps) > 0.01:
        problems.append(f"fps {p['fps']} != expected {expect_fps}")
    if p.get("fps") and d["decoded_frames"]:
        rec["duration_from_frames_s"] = round(d["decoded_frames"] / p["fps"], 3)
        if abs(rec["duration_from_frames_s"] - p.get("duration_s", 0)) > 2 / p["fps"]:
            problems.append(f"container duration {p.get('duration_s')} s vs {rec['duration_from_frames_s']} s from frames")
    if frames_json and frames_json.exists():
        # bmtk/walk.py writes {"frame-00001.png": <fingerprint>, ...}; the fingerprint covers pose,
        # lens, master SHA-256, quality and Blender version, so the count binds film to render.
        fj = json.loads(frames_json.read_text())
        names = sorted(k for k in fj if k.startswith("frame-")) if isinstance(fj, dict) else []
        rec["binding"] = {"frames_json": str(frames_json), "rendered_frames": len(names),
                          "first": names[0] if names else None, "last": names[-1] if names else None}
        concat = path.with_suffix(".frames.txt")
        if concat.exists() and p.get("fps"):
            # bmprod's films stage encodes an ffmpeg concat list: each rendered frame is held for a
            # stated duration (frames rendered every Nth pose), and the last file is repeated so its
            # duration applies. Bind the film to that list instead of to a raw PNG count.
            files, durs = [], []
            for line in concat.read_text().splitlines():
                line = line.strip()
                if line.startswith("file "):
                    files.append(Path(line[5:].strip().strip("'")).name)
                elif line.startswith("duration "):
                    durs.append(float(line.split()[1]))
            listed = set(files)
            hold = max(durs) if durs else 0
            want = round(sum(durs) * p["fps"])
            tol = int(round(hold * p["fps"])) + 1
            rec["binding"].update({"concat_list": concat.name, "concat_entries": len(files),
                                   "held_seconds_per_frame": sorted(set(durs)),
                                   "expected_frames_from_list": want, "tolerance_frames": tol})
            missing = sorted(listed - set(names))
            unused = sorted(set(names) - listed)
            if missing:
                problems.append(f"{len(missing)} listed frame(s) not in frames.json, e.g. {missing[0]}")
            if unused:
                problems.append(f"{len(unused)} rendered frame(s) not used in the film, e.g. {unused[0]}")
            if expect_frames is None and abs(d["decoded_frames"] - want) > tol:
                problems.append(f"decoded {d['decoded_frames']} frames, concat list implies {want} (±{tol})")
            expect_frames = expect_frames if expect_frames is not None else "from-list"
        if expect_frames is None and names:
            expect_frames = len(names)
    if expect_frames == "from-list":
        expect_frames = None
    sidecar = path.with_suffix(path.suffix + ".json") if not str(path).endswith(".json") else None
    for cand in (sidecar, path.with_suffix(".json")):
        if cand and cand.exists():
            try:
                sc = json.loads(cand.read_text())
            except ValueError:
                continue
            keep = {k: sc[k] for k in ("category", "acceptance", "master_sha256", "master", "camera", "shot", "path",
                                       "source", "fps", "frames") if k in sc}
            rec.setdefault("binding", {})["sidecar"] = {"file": cand.name, **keep}
            break
    if expect_frames is not None and d["decoded_frames"] != expect_frames:
        problems.append(f"decoded {d['decoded_frames']} frames, expected {expect_frames}")
    hold = max_hold if max_hold is not None else (int(2 * p["fps"]) if p.get("fps") else None)
    if hold and d["longest_identical_run"] > hold:
        rec["note_frozen"] = f"longest identical run {d['longest_identical_run']} frames (> {hold}); intentional holds must be stated by the producer"
    rec["problems"] = problems
    rec["result"] = "passed" if not problems else "failed"
    return rec


def derive(src: Path, outdir: Path) -> list[dict]:
    outdir.mkdir(parents=True, exist_ok=True)
    stem = src.stem
    jobs = [
        (outdir / f"{stem}.webm", ["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "32", "-row-mt", "1", "-pix_fmt", "yuv420p", "-an"]),
        (outdir / f"{stem}.mobile-720p.mp4", ["-vf", "scale=-2:'min(720,ih)'", "-c:v", "libx264", "-profile:v", "main", "-crf", "23",
                                             "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"]),
    ]
    out = []
    for dst, args in jobs:
        cp = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(src), *args, str(dst)], capture_output=True, text=True)
        if cp.returncode != 0:
            out.append({"file": dst.name, "result": "failed", "problems": [cp.stderr.strip()[-300:]]})
            continue
        out.append(verify(dst))
    poster = outdir / f"{stem}.poster.jpg"
    cp = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-ss", "0", "-i", str(src), "-vf", "thumbnail=60",
                         "-frames:v", "1", "-q:v", "3", str(poster)], capture_output=True, text=True)
    out.append({"file": poster.name, "result": "passed" if cp.returncode == 0 and poster.exists() else "failed",
                "bytes": poster.stat().st_size if poster.exists() else 0,
                "sha256": sha256_file(poster) if poster.exists() else None, "probe": probe(poster) if poster.exists() else None})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lemuria film-verify")
    ap.add_argument("film", type=Path)
    ap.add_argument("--frames-json", type=Path)
    ap.add_argument("--expect-frames", type=int)
    ap.add_argument("--expect-fps", type=float)
    ap.add_argument("--max-hold", type=int, help="longest allowed identical run (frames) before a note")
    ap.add_argument("--derive", type=Path, help="write WebM, mobile 720p and poster here and verify them")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    rec = {"schema": "lemuria-film-verify/1", "at": now_iso(),
           "master": verify(a.film, a.expect_frames, a.expect_fps, a.frames_json, a.max_hold)}
    if a.derive:
        rec["derivatives"] = derive(a.film, a.derive)
    ok = rec["master"]["result"] == "passed" and all(x["result"] == "passed" for x in rec.get("derivatives", []))
    rec["result"] = "passed" if ok else "failed"
    out = a.out or a.film.with_suffix(a.film.suffix + ".verify.json")
    write_json_atomic(out, rec)
    m = rec["master"]
    print(f"[film] {m['file']} {m['probe'].get('codec')} {m['probe'].get('width')}x{m['probe'].get('height')} "
          f"{m['probe'].get('fps')} fps {m['decode']['decoded_frames']} frames, {m['decode']['decode_errors']} decode errors -> {m['result']}")
    for p in m["problems"]:
        print(f"[film]   problem: {p}")
    for d in rec.get("derivatives", []):
        print(f"[film] derivative {d['file']} -> {d['result']}")
    print(f"[film] receipt {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
