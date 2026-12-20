# World Labs Atlas for architectural review

Run from `production/` with a private `BMPROD_HOME` outside every checkout.
The adapter uses the [official CLI](https://docs.atlas.worldlabs.ai/cli) (tested
offline with 0.7.0, Node 22+) and the [four official skills](https://github.com/worldlabsai/skills/tree/6cdb6b9/skills).
Keep credentials in the CLI's private login or a secret manager. Never log keys,
signed URLs, uploaded asset IDs or operation files to GitHub.

## Prepare a single scene

1. Run `python -m bmprod atlas doctor`. Task discovery alone is local. Auth status
   checks project asset access. Task permissions, budget and rights to upload the
   selected private material still need confirmation before paid work.
2. Separate property exhibits, each proposal revision and synthetic worlds.
   Use only overlapping views from one approved scene. Never mix concept renders
   with actual conditions. Keep the original files immutable. Use cleared copies
   with sensitive metadata removed. For a production model, run through
   `validate-exports`, review warnings and record the source revision and master hash.
3. Run `python -m bmprod atlas pose a.jpg b.jpg --size 1` for offline decoding
   and hashes. Sizes 0–3 are 1280×720, 960×720, 528×704 and 720×1280.
   Reuse existing project assets. For each missing approved image only, run
   `worldlabs assets upload a.jpg --json` privately. Map each SHA-256 to its
   returned id in a private JSON object. Repeat the pose command with
   `--ids /private/path/ids.json` to prepare one request.
4. Preparation prints a private directory. Inspect request.json and job.json.
   Only `python -m bmprod atlas submit JOB_KEY --reviewed` spends credits.
   JOB_KEY is the directory basename. Use one production home per API project.
   Save the operation id from operation.json. A submission claim blocks repeats
   even after a timeout. Resume with `worldlabs operations wait ID --timeout 3600 --json`.
   If the receipt is missing, reconcile with the provider first. For an interrupted
   submission use the identical task and request with `--idempotency-key JOB_KEY`.
   Never start a fresh splat job to check progress.
5. Use `worldlabs operations download ID --out scene`, then
   `python -m bmprod atlas inspect scene/operation.json` for image checks.
   Verify frame count, image agreement, depth coverage and camera scale independently.
   Use Blender 5.3+ for the Atlas add-on. Reject inconsistent views.
   Keep only reviewed frames in a separate local copy of each operation manifest.

## Reuse accepted views

Each command prepares a job. Use the same submission and review steps above.

```sh
python -m bmprod atlas views scene/operation.json --cameras next.json
python -m bmprod atlas splats scene/operation.json round/operation.json
python -m bmprod atlas film scene/operation.json round/operation.json --cameras path.json
```

Use the closest context views for each depth round (up to 11 context and 32
targets). Inspect opposing angles, thresholds, corners, floors and glazing.
A room commonly needs 12–16 consistent views before a single SPZ reconstruction.
Inspect SPZ in a compatible viewer at the start, around objects and from the far
side. Image QA cannot certify depth, SPZ integrity or visual accuracy.

For a local Blender path run
`blender -b /private/path/shot.blend --python-exit-code 1 -P bmtk/atlas_cameras.py`.
This exports one RUB camera per frame in the scene's own Y-up frame. The camera
JSON is usable only with context in that same space. A photo pose has estimated
scale. Align a working copy to it and verify correspondences first. Never apply
the photo transform to a master, geographic layer or navigation file.
Check the entire move for collisions and doorway clearance. Send one continuous
path per film. Compare decoded frames with the route and source, checking at
least a dozen distributed frames for invented details, drift and discontinuities.

## Handoff

Keep all generated media labeled **AI-generated visualization · unsurveyed**.
Record the input and output hashes, operation IDs, model revision, known inventions,
rights and review result privately. Use the existing coordination issue from
`coordination.json` for review status. Public changes contain source only.
Use a separate Worlds asset review with licensing, mobile performance and fallback
checks before any runtime change. No automatic promotion, geometry replacement,
collision, parcel placement, survey inference or access claims.
