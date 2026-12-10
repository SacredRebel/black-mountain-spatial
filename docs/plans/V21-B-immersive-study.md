# V21-B architectural study review

Open `/twin/`, expand **Architecture studies** and choose **Visit**. Use WASD, the touch stick, drag to look, or the verified navigation points. A scenario change returns the visitor to the existing terrain at its arrival point. **Return to landscape** is available from every study. The text explorer describes the same installed study destinations and still exports local design proposals. The second community fixture uses `/twin/?community=synthetic`.

## Recovery and design authority

- Review base `f88a2f6033dd03b3eac0e328826970c94475bbcb` is the existing V20 combined acceptance branch. It contains #2, #3, #5, #6, #7 and #8. V19 `aa7ae56d458b17eebc5d6f9da499171c1c61cf58` supplied the terrain index tiling technique. The terrain raster, height grid, coordinate frame, scenario data, original proposal IDs and geographic collision remain the existing data.
- The three destinations are synthetic proposal studies in metres. Buildings approach from +Z in glTF. The loaded assets use right-handed glTF 2.0 with +Y up. Oak's 40-acre study ground loads as a separately hashed mesh and collider. All study physics use local coordinates, isolated from geographic terrain.
- Worlds #31 supplied compatible axis, origin, camera scale, material and lower-detail conventions. Visual meshes and collision meshes are separate. The compact variants retain playable interiors and exceed the Worlds building massing budget. No Worlds territory or parcel is assigned by this branch.
- The V18 Oak source is preserved. V21 extends that building with a separate editable Blender generator. The nine A1 grids also compile to metric concept briefs. Their gross allocated grid area is program data pending architectural layout work.

## Load the reviewed study package locally

The generated GLBs, Blender scenes and stills are delivered in the accompanying review package. Keep them outside the checkout until the asset owner accepts publication. The runtime discovers the generated pack at `models/study-packs/pack.json`, and the second fixture at `models/study-packs/synthetic-pack.json`. A checkout without the local package opens the existing Twin and text explorer.

1. Install the pinned runtime dependency with `npm install --no-save --package-lock=false three@0.170.0`.
2. Run `node scripts/build-study-packs.mjs /path/to/v21b-delivery` from the repository root. This verifies the GLBs, loads their decoded geometry, measures bounds and renderer primitive budgets, checks floor support at anchors, and writes the local manifests.
3. Serve the repository root over HTTPS or localhost. Open `/twin/` or `/twin/?community=synthetic`. On a page that uses the local artifacts, `#perf` records frame times and renderer counts for the active destination and LOD. Byte digests use SubtleCrypto.
4. From a running local server, run `STUDY_URL=http://127.0.0.1:3000/twin/ STUDY_EVIDENCE=/path/to/evidence node tests/verify-study-browser.cjs` with Playwright and Chromium installed. The test records viewport emulation and software-renderer counts.

Regenerate the nine metric grid briefs with `python3 scripts/build-estate-briefs.py /path/to/estate-briefs.json`. The Blender build scripts in `models/` and the editable sources in the delivery package are the inputs for asset revisions. Recheck signed-off arrival and doorway routes whenever collision changes.

## Acceptance dependencies

Hardware headsets, controller teleport, physical mobile and AR need device acceptance. The local UI offers verified waypoint jumps, seated camera height, 30° turning and a keyboard-readable explorer. Spatial reference linking still depends on accepted Playground identity and private-project contracts. Proposed study placement on real ground requires approved siting data, clearance and professional review. Issue #4 remains the coordination thread.
