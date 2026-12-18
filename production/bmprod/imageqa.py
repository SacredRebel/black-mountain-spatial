"""Automated image checks and contact sheets (requires Pillow + numpy).

Checks are technical: missing files, unreadable/corrupt files, wrong dimensions, blank or
near-uniform frames, excessive highlight/shadow clipping, and render/master revision
mismatch (stale renders). They never establish photorealism, composition or beauty:
every image stays `pending-human-visual-review` until a person accepts it.
"""
from __future__ import annotations

import json
from pathlib import Path


def _np_image(path):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        im.verify()
    with Image.open(path) as im:
        im.load()
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0, im.size


def check(path: Path, expected_size=None, blank_std=0.012, clip_fraction=0.08, master_sha=None) -> list:
    path = Path(path)
    name = path.name
    if not path.is_file():
        return [{"check": "missing-render", "severity": "error", "object": name, "detail": "file not found"}]
    if path.stat().st_size == 0:
        return [{"check": "corrupt-image", "severity": "error", "object": name, "detail": "empty file"}]
    try:
        arr, size = _np_image(path)
    except Exception as exc:  # PIL raises many types for damaged files
        return [{"check": "corrupt-image", "severity": "error", "object": name, "detail": f"{type(exc).__name__}: {exc}"}]
    out = []
    if expected_size and tuple(size) != tuple(expected_size):
        out.append({"check": "wrong-dimensions", "severity": "error", "object": name,
                    "detail": f"{size[0]}x{size[1]}, expected {expected_size[0]}x{expected_size[1]}"})
    luma = arr @ [0.2126, 0.7152, 0.0722]
    if float(luma.std()) < blank_std:
        out.append({"check": "blank-frame", "severity": "error", "object": name,
                    "detail": f"luminance std {luma.std():.4f} (mean {luma.mean():.3f})"})
    hi = float((arr.max(axis=2) >= 0.998).mean())
    lo = float((arr.max(axis=2) <= 0.002).mean())
    if hi > clip_fraction:
        out.append({"check": "highlight-clipping", "severity": "warning", "object": name, "detail": f"{hi:.1%} of pixels clipped white"})
    if lo > clip_fraction:
        out.append({"check": "shadow-clipping", "severity": "warning", "object": name, "detail": f"{lo:.1%} of pixels crushed black"})
    sidecar = path.with_suffix(".json")
    if master_sha and sidecar.is_file():
        meta = json.loads(sidecar.read_text())
        if meta.get("master_sha256") and meta["master_sha256"] != master_sha:
            out.append({"check": "stale-render", "severity": "error", "object": name,
                        "detail": f"rendered from master {meta['master_sha256'][:12]}, current {master_sha[:12]}"})
    return out


def contact_sheet(images, out_path: Path, columns=4, thumb_width=480, title=None, labels=None):
    from PIL import Image, ImageDraw
    images = [Path(p) for p in images if Path(p).is_file()]
    if not images:
        return None
    thumbs = []
    for p in images:
        with Image.open(p) as im:
            im = im.convert("RGB")
            h = int(im.height * thumb_width / im.width)
            thumbs.append(im.resize((thumb_width, h)))
    label_h = 22
    cell_h = max(t.height for t in thumbs) + label_h
    rows = (len(thumbs) + columns - 1) // columns
    head = 34 if title else 0
    sheet = Image.new("RGB", (columns * thumb_width + (columns + 1) * 8, head + rows * (cell_h + 8) + 8), (246, 244, 239))
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.text((10, 10), title, fill=(30, 30, 30))
    for i, (t, p) in enumerate(zip(thumbs, images)):
        x = 8 + (i % columns) * (thumb_width + 8)
        y = head + 8 + (i // columns) * (cell_h + 8)
        sheet.paste(t, (x, y))
        draw.text((x + 2, y + t.height + 4), (labels[i] if labels else p.name)[:70], fill=(40, 40, 40))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=88)
    return out_path


def stage_check(params: dict) -> dict:
    """Host stage: check every PNG in the given directories against its sidecar."""
    findings, checked = [], []
    master_sha = params.get("master_sha256")
    if not master_sha and params.get("master"):
        from .util import sha256_file
        master_sha = sha256_file(params["master"]) if Path(params["master"]).is_file() else None
    for directory in params["dirs"]:
        for png in sorted(Path(directory).glob(params.get("pattern", "*.png"))):
            meta = json.loads(png.with_suffix(".json").read_text()) if png.with_suffix(".json").is_file() else {}
            expected = meta.get("resolution")
            f = check(png, expected, master_sha=master_sha)
            findings += f
            checked.append({"file": str(png), "findings": len(f)})
    for expected in params.get("expect", []):
        if not Path(expected).is_file():
            findings.append({"check": "missing-render", "severity": "error", "object": Path(expected).name, "detail": expected})
    sheets = []
    for sheet in params.get("contact_sheets", []):
        files = sorted(p for d in sheet["dirs"] for p in Path(d).glob(sheet.get("pattern", "*.png")))
        if sheet.get("max"):
            step = max(1, len(files) // sheet["max"])
            files = files[::step][: sheet["max"]]
        out = contact_sheet(files, Path(params["out"]) / sheet["name"], sheet.get("columns", 4),
                            sheet.get("thumb_width", 480), sheet.get("title"))
        if out:
            sheets.append(out.name)
    errors = [f for f in findings if f["severity"] == "error"]
    return {"checked": checked, "contact_sheets": sheets, "findings": findings, "passed": not errors,
            "human_acceptance": "required: automated checks do not establish photorealism or composition",
            "summary": f"{len(checked)} images, {len(errors)} errors, {len(findings) - len(errors)} warnings"}
