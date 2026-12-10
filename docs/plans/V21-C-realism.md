# V21-C architectural realism review

V21-C continues the V21-B draft in the existing Twin. It uses the same geographic terrain and study navigation. Signatures and decoded bounds are verified at load. Collision GLBs carry forward byte for byte.

## View the studies

Install the unpacked V21-C directory using the existing pack builder.

```sh
node scripts/build-study-packs.mjs /path/to/v21c-delivery 1.1.0
```

Serve the checkout over localhost or HTTPS, then open `/twin/`. Choose a destination under **Architecture studies**, then **Visit**. Auto uses the detailed variant on hardware-backed desktop graphics and the compact variant on mobile or detected software graphics. Select **Detailed** or **Compact** before visiting to override Auto.

Detailed lighting uses a small generated sky environment with filtered reflections, cached local sun shadows, and tiled material relief for the architectural surfaces. The compact variant keeps daylight, reflections and water ripples. Water animation honors reduced-motion preference. Geographic view settings are restored when the study is cleared.

## Asset revisions

- Oak Sanctuary keeps the approved study slab and estate bounds. Its Blender pass adds material graph detail, glazing, pool coping, garden furniture and layered planting. Use the original editable Oak scene as the refinement input. With `OAK_BASE` set to the V21-B Oak directory, use `refine_oak.py` in Blender and run `export_oak.py` against the refined scene. Preserve the original collider and navigation data in the V21-B input.
- Majestic Studios adds rain-screen geometry, glazing and canopy detailing, acoustic wall cassettes, production equipment and modeled planting. `build_majestic.py` writes both visual variants. The reviewed collider is retained.
- Living Water adds rippled water, vertex colors for the lagoon depth gradient, detailed planting and shoreline edges. `build_living_water.py` writes both variants and the same walkable mesh. The detailed procedural bump materials remain in the Blender scene.

The visual variants preserve the existing texture-free GLB contract. The Twin generates its sampled detail maps locally. No external material image requests are made by the studies. Runtime and offline lighting use different renderers and should be evaluated using their respective captures.

## Acceptance

Use `tests/verify-study-browser.cjs` against the local preview. `STUDY_CAPTURE_ONLY=1` pauses rendering while desktop keyboard input drives the run, then renders the actual scene for each capture. This is useful to separate simulation from software rendering under resource contention. Use continuous rendering for hardware performance acceptance. The pack validation, existing Node suites, Blender and asset measurements are recorded in the review package.
