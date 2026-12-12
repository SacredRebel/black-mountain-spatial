# Oak Sanctuary organic master · V35-A

Source-only conversion for the existing bm-estate/oak-sanctuary identity. Based on
production engine ac9722fd9e02782d0c24167f7ad67ae1b22605ae. Separate version and
workspace from the V21-C production. Use a fresh absolute private home per build.
No site, runtime, navigation, release or visual approval is implied.

From the Spatial root with Blender 4.3.2 available on PATH, Python 3.12,
NumPy 2.5.5 and scikit-image 0.26.0 installed, run the following in bash.
The git object must be available locally from origin/v34/arch-oak-organic-pilot.

```bash
umask 077
export BMPROD_HOME="$(mktemp -d /tmp/oak-private.XXXXXXXX)"
git worktree add --detach "$BMPROD_HOME/arch" 301b7e2134a6265dbfbe39b55b34765b1ce24ce8
python models/v35-oak/extract.py "$BMPROD_HOME/arch/models/oak-sanctuary/v34/build_oak_v34.py" "$BMPROD_HOME/input"
(cd production && python -m bmprod run ../scripts/v35-oak-organic.json --until organic-materials)
run="$BMPROD_HOME/runs/bm-estate__oak-sanctuary"
blender -b "$run/ws/organic/oak-organic.blend" --python-exit-code 1 -P scripts/verify_v35_oak.py
(cd production && python -m bmprod run ../scripts/v35-oak-organic.json --stage organic-geometry)
```

The final gate currently fails. Inspect stages/organic-geometry/result.json under
the run directory. No waivers. V34 source contains sub-threshold faces on both
facades, wing roofs and great room furniture. Floating/intersection checks are
disabled for these aggregate meshes. Named room geometry and organic routes
are absent. Keep the original V21 collision and route packs separate.

The adapter reads the full precision generated arrays, with group offsets taken
from the same generator execution. It retains all 25 groups, source indices,
point normals and UVs, and keeps unreferenced vertices in a hidden archive.
Use Edit Mode or separate by loose parts on a working copy. The generator remains
the parametric source. Principled materials approximate the source constants.
Renderer-specific texture functions, absorption and leaf shading are not ported.
Original parameters are stored on each material. The program is embedded as text.

pins.json records this build's inputs. Program SHA matches the upstream report.
The generated scene SHA differs from the reported 1880f021a250e2a680fcb7a273f48420ec6ce03fb2187b0a967c29bfde3f81b9.
Do not relabel either as byte-equivalent. Compare with the original when available.
