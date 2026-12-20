"""Private Atlas job preparation. No implicit uploads or changes to the asset registry."""
import json
import math
import subprocess
from pathlib import Path

from . import imageqa
from .util import fingerprint, production_home, read_json, sha256_file, write_json

SIZES = [(1280, 720), (960, 720), (528, 704), (720, 1280)]
TASKS = {"pose": "images2PosedRGBD", "views": "atlasGenerate",
         "film": "atlasGenerate", "splats": "posedImages2Splats"}
LABEL = "AI-generated visualization / unsurveyed / pending review"


def cli(*args):
    result = subprocess.run(["worldlabs", *args], capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"worldlabs {args[0]} {args[1]} failed (exit {result.returncode})")
    return json.loads(result.stdout)


def doctor():
    tasks = cli("tasks", "list")
    print("Available tasks:", ", ".join(sorted(set(tasks) & set(TASKS.values()))))
    if not cli("auth", "status").get("authenticated"):
        raise RuntimeError("Atlas asset access unavailable")
    if not set(TASKS.values()).issubset(tasks):
        raise RuntimeError("Required Atlas tasks missing")
    print("Atlas asset access confirmed")


def camera_size(camera):
    e, k = camera["extrinsics"], camera["intrinsics"]
    q, p = e["quaternion"], e["position"]
    size = k["width"], k["height"]
    if (size not in SIZES or e["coordinateSystem"] != "rub" or len(p) != 3 or len(q) != 4
            or not all(math.isfinite(v) for v in [*p, *q, k["fx"], k["fy"], k["cx"], k["cy"]])
            or min(k["fx"], k["fy"]) <= 0 or abs(math.hypot(*q) - 1) > .001):
        raise ValueError("Invalid RUB camera")
    return size


def asset(value):
    key = value["assetId"]
    if not isinstance(key, str) or not key.strip() or "://" in key or key.startswith("<"):
        raise ValueError("Expected a project asset ID")
    return {"assetId": key}


def request(kind, frames, targets=()):
    if not frames:
        raise ValueError("No reviewed frames")
    sizes = {camera_size(f["camera"]) for f in frames}
    sizes.update(camera_size(c) for c in targets)
    if len(sizes) != 1:
        raise ValueError("Mixed camera resolutions")
    context = [{"imageAsset": asset(f["imageAsset"]), "camera": f["camera"],
                "depth": {"depthAsset": asset(f["depth"]["depthAsset"])}} for f in frames]
    ids = [f["imageAsset"]["assetId"] for f in context]
    if len(set(ids)) != len(ids):
        raise ValueError("Repeated frame")
    if kind == "splats":
        if targets:
            raise ValueError("Splats use posed frames only")
        return {"posedFrames": context}
    if not targets:
        raise ValueError("Missing target camera path")
    if kind == "views":
        positions = {tuple(c["extrinsics"]["position"]) for c in targets}
        if len(positions) != len(targets) or len(context) > 11 or len(targets) > 32:
            raise ValueError("Use distinct positions and a small depth round")
    return {"contextFrames": context, "targetCameras": targets, "returnDepth": kind == "views"}


def prepare(kind, body, sources):
    task = TASKS[kind]
    key = fingerprint([task, body])
    folder = production_home() / "atlas" / key
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    record = dict(task=task, key=key, sources=sources, classification=LABEL)
    if (folder / "job.json").exists():
        if read_json(folder / "job.json") != record or read_json(folder / "request.json") != body:
            raise ValueError("Existing job differs. Review provenance before continuing")
    else:
        write_json(folder / "request.json", body)
        write_json(folder / "job.json", record)
    return folder


def submit(folder):
    job = read_json(folder / "job.json")
    task, key = job["task"], job["key"]
    body = read_json(folder / "request.json")
    if task not in TASKS.values() or fingerprint([task, body]) != key or folder.name != key:
        raise ValueError("Request changed")
    if (folder / "operation.json").exists():
        print("Already submitted. Resume the recorded operation.")
        return
    doctor()
    # Exclusive claim also covers interruption between remote acceptance and local receipt.
    (folder / "submitted").touch(exist_ok=False)
    op = cli("tasks", "run", task, "--request", str(folder / "request.json"),
             "--idempotency-key", key, "--json")
    write_json(folder / "operation.json", op)
    if op.get("error") or not op.get("id"):
        raise RuntimeError("Review failed operation privately")


def inspect_download(file):
    """Check every downloaded frame. SPZ and depth need separate visual/3D review."""
    op = read_json(file)
    if not op.get("done") or op.get("error"):
        raise ValueError("Incomplete or failed operation")
    frames = op["response"].get("frames")
    if not frames:
        raise ValueError("No image frames. Inspect splats in a compatible 3D viewer")
    for frame in frames:
        path = (file.parent / frame["imageAsset"]["path"]).resolve()
        if not path.is_relative_to(file.parent.resolve()):
            raise ValueError("Image outside the download")
        findings = imageqa.check(path, expected_size=camera_size(frame["camera"]))
        if any(f["severity"] == "error" for f in findings):
            raise ValueError("Failed image QA")
        for finding in findings:
            print(path.name, finding["check"])
    print(len(frames), "decoded images.", LABEL)


def command(args):
    if args.kind == "doctor":
        return doctor()
    if args.kind == "inspect":
        if len(args.inputs) != 1:
            raise ValueError("Specify one downloaded operation.json")
        return inspect_download(Path(args.inputs[0]))
    if args.kind == "submit":
        if len(args.inputs) != 1 or not args.reviewed:
            raise ValueError("Specify one reviewed job key and --reviewed")
        key = args.inputs[0]
        if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
            raise ValueError("Invalid job key")
        return submit(production_home() / "atlas" / key)
    if not args.inputs:
        raise ValueError("Provide source files")
    files = list(map(Path, args.inputs))
    hashes = [sha256_file(p) for p in files]
    if len(set(hashes)) != len(files):
        raise ValueError("Duplicate input")
    if args.kind == "pose":
        for p in files:
            if any(f["severity"] == "error" for f in imageqa.check(p)):
                raise ValueError("Failed source image QA")
        if not args.ids:
            print(json.dumps({"source_sha256": hashes, "state": "offline / no upload"}))
            return
        ids = read_json(args.ids)
        frames = [{"imageAsset": asset({"assetId": ids[h]})} for h in hashes]
        if len(set(ids[h] for h in hashes)) != len(hashes):
            raise ValueError("Repeated uploaded asset")
        body = {"frames": frames, "targetResolution": list(SIZES[args.size])}
    else:
        frames = []
        for file in files:
            op = read_json(file)
            if op.get("error") or not op.get("done"):
                raise ValueError("Incomplete or failed operation")
            frames.extend(op["response"]["frames"])
        body = request(args.kind, frames, read_json(args.cameras) if args.cameras else [])
    print(prepare(args.kind, body, hashes))


def install(sub):
    p = sub.add_parser("atlas", help="Isolated World Labs review jobs")
    p.add_argument("kind", choices=["doctor", "inspect", "submit", *TASKS])
    p.add_argument("inputs", nargs="*")
    p.add_argument("--ids", type=Path)
    p.add_argument("--size", type=int, choices=range(len(SIZES)), default=0, help=str(SIZES))
    p.add_argument("--cameras", type=Path)
    p.add_argument("--reviewed", action="store_true")
    p.set_defaults(func=command)
