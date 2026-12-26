# Receipt — L74-03

Mission: Lemuria Complete 3D Architectural Asset Factory. Session date 2026-12-26.
Status: integration candidate. Not merged, not deployed, no pull request.

## Sources recovered

| Source | Revision |
|---|---|
| black-mountain-spatial `main` at the start | `06f2186323575b8b17e24964d5ebd7dca6ba2033` (now `80889a7`) |
| lemuria-worlds `main` | `06482d19b5768c2dee9a627d06b7d206175ab44a` |
| lemuria-life | `4761fe1ed5e6d37c7ce2ce35cf99f5bee6d2fd2d` |
| Tools-skills | `b9ae96dbd7586e9b08faddf5cbf338664e0410ec` |
| Signature 1.2.0 private delivery | archive SHA-256 `dd710062688d8157da90e347f68be8113d4d755c4e4faa9e34c8dcc3b00a07ee`, matches its record. Stays private: it is not in this branch or the packages |

## By kind

| Kind | What | Count |
|---|---|---|
| Existing | Model files imported into Blender without changing their design | 142 (130 with equal triangle counts; 12 lose a few hundred at most, which Blender drops on import) |
| Recovered and rebuilt | L59, L60 and L63 drawings turned into complete assets | 107 |
| New designs | Three cluster homes, one accessory dwelling, one hotel wing | 5 |
| Held | White Buffalo temple, Indigenous Wisdom Center | 2, not modelled |

254 model files stand for 177 unique designs: many designs have both an existing and a new version.

## The 163 buildings

The number is a count of **records**, not of models. "163 passed" meant 66 buildings walked with their own rooms and 97 plain blocks.

| State | Records |
|---|---|
| A model shows on the map today | 76 |
| No model until now, candidate ready | 85 |
| Held | 2 |

The candidates propose 143 instances of 28 unique models: the 85 above, and new versions for others that already show a model. Ten records have an open site problem, recorded where it applies in `reconciliation-163.csv`.

## Tests

| Test | Result |
|---|---|
| `validate.py`, 112 assets | 112 sound, 0 failed; 8 with an open plan question; 4 over the runtime budget |
| `reimport.py`, every master and GLB opened in Blender | 112 assets, 0 bad |
| `test_validate.py`, damaged files must be caught | 12 passed |
| `navcheck.py`, every plan walked | 104 reach every room; 8 do not, listed in `INTEGRATION.md` |
| Pictures | Day and interior pictures of all 112 looked at once; those rebuilt later were checked in samples |
| Cinematic stills | 24 at 1600 x 900: day, dusk and interior of eight priority buildings, `previews/cinematic-stills.webp` |
| Fresh clone of `l74-03/asset-files` | 112 masters open with no missing texture; 112 pass `validate.py --no-hero` |

Not run: the walk checks of Lemuria Worlds and the M5 foot checks of the map on these models; any test in a browser or on a phone.

## Known weaknesses

- Over budget: Phyllotaxis Hamlet, Retreat Lodge R1 and the hotel wing (triangles; the hamlet also by size), Sun Wheel House (far model 2 KB too large).
- Large plain halls (Majestic Stage B, hay barn, equestrian arena) are dark and sparsely fitted inside. The bath house pools look black.
- 8K exists for three materials only: limestone, rammed earth, oak floor. GLB textures are at most 1K; 4K is in the masters.
- No KTX2: GLB textures are compressed as ordinary image files.
- Not rebuilt, existing versions only (imported into Blender unchanged): the ten founding residences, three village buildings, nine resort buildings, Oak Sanctuary, Majestic Studios, the L72 temple group, the older sanctuary pavilions, pools and gateways, and the garden pieces. They have no drawing the factory reads. What each lacks is in the `missing` column of the registry.

## Not found

| File | Expected source |
|---|---|
| `L71-02_Masterwork_v0.2.0.zip`, 26,003,451 B, SHA-256 `e30457ae57ac21a569074b97578a273aff130a0b25d5cb474353321be7718e3d` | the chat that made it |
| `L71-03-Lemuria-Sacred-Craft-Candidate.zip`, 43,517,290 B, `4c85cb8b545095e8680f34e1068bdf66649cda557dc95eba7b071ecd2c048f9d` | the chat that made it |
| `L71-05-Resonance-Engine.zip`, `1d231e1cb2715e3ec278790ea7072196e37098a3d17c3de5a3582780b4ab5262` | the chat that made it |
| `L71-06-Immersive-Game-Pack.zip`, no hash recorded | the chat that made it |

On the project Drive but not opened here: `L71-01-Temple-of-Resonance.zip`, the L71-07 archives, `L68-B-handoff.zip` and the Worlds archives.

## Next mission

L74-03b: Mark decides the eight plans; the priority village set goes through the Lemuria Worlds swap with its walk checks; the four over-budget models are reduced; the large halls get proper fittings.
