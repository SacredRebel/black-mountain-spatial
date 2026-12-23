# L66-02: the ten original founding estates, and the ten proposed directions

Concept design for founder review. Nothing here is placed, surveyed, engineered, permitted or approved. L58 to L65 files are unchanged. The Lemuria Signature Blender master is a separate lane (`docs/master-plan/l66/`, L66-ARCH).

## The originals

| Estate | Sq ft | Levels | Drawings | Walkable in Lemuria Worlds | Blender master |
|---|---|---|---|---|---|
| Oak Sanctuary | about 12,000 | 2 | yes (R10 look chosen) | yes, on `main` | R10 file not found |
| Lemuria Signature | 8,431 | 1 | L60, L61 | yes, on `main` | being rebuilt (L66-ARCH) |
| Sacred Geometry | 7,512 | 1 | L60, L61 | yes, on `main` | not found |
| Mountain Panorama | 7,268 | 2 | L60, L61 | **new, review branch** | not found |
| Aqua Sanctuary | 6,953 | 1 | L60, L61 | yes, on `main` | not found |
| Forest Sanctuary | 6,910 | 2 | L60, L61 | **new, review branch**, two lofts closed | not found |
| Crystal Light | 6,448 | 2 | L60, L61 | **new, review branch** | not found |
| Golden Solar | 6,082 | 1 | L60, L61 | yes, on `main` | not found |
| Regenerative Garden | 5,782 | 1 | L60, L61 | yes, on `main` | not found |
| Earth Sanctuary | 5,264 | 1, curved | L60, L61 | **new, review branch** | not found |

No original design of exactly 9,000 sq ft, and no original walkthrough film of the nine, has been found in the repositories or in the Drive searches recorded so far.
Review branch: `worlds/L66-original-estates` in `SacredRebel/lemuria-worlds`.

## The ten proposed directions against what exists

| Proposed | Nearest existing design | Reading |
|---|---|---|
| 01 Mountain Sanctuary | Mountain Panorama; Terraced Hillside Estate (L63-LE-04) | overlaps; a second mountain house needs a different idea, such as an organic form in the hill |
| 02 Emerald Residence | none close (Golden Cloister Estate, L63-LE-01, shares the courtyard) | new |
| 03 Golden Horizon | Golden Solar | overlaps |
| 04 Sacred Geometry Residence | Sacred Geometry Estate; twelve L63 residences | duplicate name and idea |
| 05 Earth Sanctuary | Earth Sanctuary | same name, same idea: already drawn |
| 06 Water Temple | Aqua Sanctuary | overlaps |
| 07 Forest Pavilion | Forest Sanctuary; Canopy Estate (L63-LE-07) | overlaps |
| 08 Celestial Residence | Spiral Ramp Observatory House (L63-SG-12), 2,407 sq ft | new at estate size |
| 09 Regenerative Estate | Regenerative Garden | overlaps |
| 10 Lemuria Signature | Lemuria Signature | same name: already drawn |

## Finding for decision L61-D21 (Forest Sanctuary)

The straight flight in FS-STAIR2 also bars the ground-floor way to guest suite 1. The L61 walk test passed there only because a flight had no solid sides, so the walker crossed the steps. The recommended option (a compact spiral under the ridge) would clear it. Until it is chosen, the Worlds model leaves both flights out and keeps five loft rooms closed.

## Renders

`render_estates_l66.py` draws the shipped Worlds models with the L06 CPU path tracer (`../l63/render/pt.c`) and the L61 garden drawings; `views-l66.json` holds the cameras. Not Blender. Trees, hills, lamps and material finishes are render dressing.

    python3 render_estates_l66.py <lemuria-worlds>/assets/export/worlds/estates <out>

## Not done

Blender masters, films, high-resolution finals, placement on the Black Mountain map (siting is open: D3, D4), Signature, and any new residence.
