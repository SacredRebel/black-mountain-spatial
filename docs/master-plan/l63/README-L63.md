# L63-06: Lemuria sacred architecture and complete sanctuary

Architecture lane (L06). Sixty new concept designs, a whole-ranch landscape concept, and handoffs to L08, L02 and L10.
**Concept design only:** nothing is placed, permit-ready, engineered or structurally certified. The owner keeps integration authority.
L58, L59, L60 and L61 files are not changed. Founder-selected architecture and the Oak lineages are listed, never redrawn.

## What is here

| Task | Result | Files |
|---|---|---|
| 1 Reconcile | 34 concepts, 47 types, 67 instances, 10 founding estates, 17 originals and 26 open decisions listed unchanged; overlaps named, never merged; missing masters listed | `collection-register-l63.json`, `register_l63.py` |
| 2-9 New concepts | 60: 12 sacred geometry residences, 8 estates, 8 village homes, 6 sanctuaries, 6 wellness, 6 community and education, 6 agriculture, 8 pavilions | `concepts/<category>/<id>/`, `collection-l63.json` |
| 10 Landscape | Ranch-wide concept from the pack layers: zones, stream and ridge corridors, food forests, keyline swales, trails, accessible routes, water, cultural care | `landscape-l63.geojson`, `landscape-l63-summary.json`, `MP-L63-LANDSCAPE.svg/.png` |
| 11 Drawings | Per concept: A-100 (dimensioned plans, section cut from the 3D model, south elevation, setting-out), A-500 (palette, structure, environment, accessibility, reviews), plan DXF, glTF model, spec | `A-100.svg`, `A-500.svg`, `plan-l63.dxf`, `model-l63.glb`, `spec-l63.json` |
| 12 Handoffs | L08 Blender, L02 geography, L10 cinematic | `handoff-l08-l63.json`, `handoff-l02-l63.json`, `handoff-l10-l63.json` |
| Visuals | Exterior, interior and elevation renders from the L06 CPU path tracer (`render/pt.c`, V34 Oak pilot); not Blender | `render-*.jpg`, `elevation-south.jpg` |
| Review | Founder review page | `review/` |

Every spec carries: asset ID, name, function, metric dimensions, geometry construction and parameters, room schedule with polygons, doors, windows and walls, exterior and interior design, materials with specifications, landscape relationship, placement status (UNPLACED, candidate territory), accessibility, Blender modelling instructions, regulatory and engineering reviews, structural assumptions, environmental strategy, and the comparison with the existing collection.

## Rebuild and test

```
python3 build_l63.py --renders && sh render_l63.sh     # ~1.5 min per concept on 2 cores
python3 register_l63.py && python3 landscape_l63.py && python3 handoff_l63.py && python3 review_l63.py
python3 -m pytest -q test_l63.py
```

## Method notes

- One parametric kit (`kit_l63.py`, `plan_l63.py`): every room is a polygon from a geometric rule (radial n-gon rings, flower-of-life hexagons, φ spirals, vesica piscis, ad quadratum, phyllotaxis, Fibonacci bays). Walls, openings, roofs and the glTF come from the same data, so drawings and model agree.
- Every link between rooms must become a real door (≥ 915 mm) and no two spaces may overlap; the tests check all 60.
- Landscape areas come from a 15 m grid inside the 63 parcel rings (3,365.0 ac against 3,365.6 ac county GIS).

## Open and not solved

- Site area: the brief says about 3,600 acres; the 63 parcels total 3,365.6 (L63-D30).
- 1,156 ac of the ranch are on mapped landslide deposits and 1,593 ac are archaeologically sensitive: siting must start there.
- Levels on slopes (LE-04, AG-03) are modelled flat; their level drops are stated in the specs.
- Renders are review stills, not Blender finals. Furniture is minimal. Domes are 40-segment caps.
- The Sanctuary of Stillness is not the White Buffalo Temple and needs review by the consulting partners (L63-D28).
- New decisions L63-D27 to D30 are in the register; D1-D20 and L61-D21 to D26 stay open.
