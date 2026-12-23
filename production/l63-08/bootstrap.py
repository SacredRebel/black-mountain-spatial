"""Stage the selected L06 sources from the same checkout and check their digests."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile

root = Path(__file__).resolve().parent
source = root.parents[1] / "docs" / "master-plan" / "l63"
for folder in ("models", "spec", "logs", "L10"):
    (root / folder).mkdir(exist_ok=True)

def stage(src, dest, expected=None):
    if expected and sha256(src.read_bytes()).hexdigest() != expected:
        raise ValueError(f"L06 input changed: {src}")
    if dest.exists() and src.read_bytes() != dest.read_bytes():
        raise FileExistsError(f"Refusing to overwrite a different local copy: {dest}")
    if not dest.exists():
        copyfile(src, dest)

registry = json.loads((root / "evidence/registry.json").read_text())
stage(source / "collection-register-l63.json", root / "collection-register-l63.json",
      registry["register_source"]["sha256"])
for name in ("kit_l63.py", "concepts_l63.py", "plan_l63.py", "handoff-l02-l63.json",
             "handoff-l10-l63.json"):
    stage(source / name, root / name)
inputs = {a["asset_id"]: a for a in json.loads((root / "l08.json").read_text())["assets"]}
for asset in registry["assets"]:
    if "spec" in asset:
        entry = inputs[asset["asset_id"]]
        stage(source / entry["spec"], root / asset["spec"]["path"], entry["spec_sha256"])
