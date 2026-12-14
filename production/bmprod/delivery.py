"""Hand registered outputs to the EXISTING consumers, without a new loader or schema.

Runtime derivatives: `bmprod delivery <production> --out DIR` lays out DIR/<site-id>/<file>
exactly as `scripts/build-study-packs.mjs DIR <version>` expects, after re-verifying every
SHA-256 against the inventory. The study-pack builder then runs `preflightGLB` and
`validateCatalog` from twin/asset-preflight.mjs as it always has.

Media (renders, films, drawings) are copied only when their inventory review status is
`accepted` and their rights status is not `owner-review-required`, unless --review-copy is
given, in which case the delivery is marked as a private review copy, not publication.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import jobs, registry, storage
from .util import sha256_file, utc_now, write_json

RUNTIME = {"geometry-export", "collision-export", "navigation-metadata"}
MEDIA = {"render", "clay-render", "wireframe-evidence", "architectural-cutaway", "walkthrough-film", "walkthrough-still",
         "documentation", "schedule", "contact-sheet"}


def _source(rec):
    origin = Path(rec.get("origin_path", ""))
    if origin.is_file() and sha256_file(origin) == rec["file"]["sha256"]:
        return origin
    cas = storage.cas_path(rec["file"]["sha256"])
    if cas.is_file() and sha256_file(cas) == rec["file"]["sha256"]:
        return cas
    return None


def _generator_sources(cfg: dict, target: Path, problems: list) -> list:
    """The study-pack builder hashes the generator that produced the runtime files: the
    navigation file's `build_source`, else the production's `delivery_source`. Copied from
    the committed model directory of the engine's own checkout, with its git revision."""
    from .util import REPO_ROOT, git_info
    names = set()
    for nav in list(target.glob("*navigation.json")):
        name = json.loads(nav.read_text()).get("build_source")
        if name:
            names.add(name)
    if not names and cfg.get("delivery_source"):
        names.add(cfg["delivery_source"])
    out = []
    for name in sorted(names):
        src = REPO_ROOT / cfg["model_dir"] / name
        if Path(name).name != name or not src.is_file():
            problems.append({"asset_id": name, "detail": f"generator source not found in {cfg['model_dir']}"})
            continue
        shutil.copyfile(src, target / name)
        out.append({"file": name, "sha256": sha256_file(src), "repository_path": f"{cfg['model_dir']}/{name}",
                    "commit": git_info().get("commit")})
    return out


def build(production: str, out: Path, site_id: str | None = None, review_copy=False) -> dict:
    cfg = jobs.load_production(production)
    identity, version = cfg["id"], cfg["version"]
    site = site_id or identity.split("/", 1)[1]
    inv = registry.load()
    out = Path(out)
    target = out / site
    target.mkdir(parents=True, exist_ok=True)
    copied, skipped, problems = [], [], []
    for rec in inv["assets"].values():
        if rec["identity"] != identity or rec["version"] != version:
            continue
        media = rec["category"] in MEDIA
        if not (rec["category"] in RUNTIME or media):
            continue
        if media:
            approved = rec["review"]["status"] == "accepted" and rec["rights"].get("status") != "owner-review-required"
            if not approved and not review_copy:
                skipped.append({"asset_id": rec["asset_id"], "reason": "not accepted for publication"})
                continue
        src = _source(rec)
        if src is None:
            problems.append({"asset_id": rec["asset_id"], "detail": "no verified copy available"})
            continue
        dest = target / ("media" if media else "") / rec["file"]["name"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        copied.append({"asset_id": rec["asset_id"], "file": str(dest.relative_to(out)), "sha256": rec["file"]["sha256"],
                       "category": rec["category"]})
    sources = _generator_sources(cfg, target, problems)
    manifest = {"delivery": f"{identity}@{version}", "created_at": utc_now(), "site_id": site,
                "generator_sources": sources,
                "purpose": "private review copy — not approved for publication" if review_copy else "runtime derivatives for study packs",
                "consumer": "node scripts/build-study-packs.mjs <this directory> <asset version>",
                "files": copied, "skipped": skipped, "problems": problems}
    write_json(out / f"{site}.delivery.json", manifest)
    return manifest
