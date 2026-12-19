# L59: architectural production, lodge en-suites, decision register and Codex geometry handoff

Architecture lane (L06, Claude). Branch `l59/arch-production` on main `91132f1` (the merge of L58 `2f3c912`).
Internal review material: nothing here is approved, placed, permitted or certified. No Blender run; Codex's masters and `production/**` are untouched. V46 sources and the L58 engine are unchanged; L59 wraps them.

Regenerate everything: `python3 docs/master-plan/l59/build_all_l59.py --pdf && python3 docs/master-plan/l59/decisions_l59.py && python3 docs/master-plan/l59/language_l59.py && python3 docs/master-plan/l59/masterplan_l59.py --pdf`

| Path | What it is |
|---|---|
| `engine_l59.py` | Extends the L58 engine per type: skylight schedule + A-201, entrance schedule + A-602 entrance detail, A-601 wall section with solar overhang check, geometry-to-component record, enriched DXF (skylights, canopies), and `production-l59.json` (floors, wall solids, openings with z, roof faces, materials). Carries the Title 24 Part 7 (WUI Code) correction into the material specs. |
| `lodge_l59.py` | Lodge alternative LG-R1: an en-suite shower room carved inside each of the 24 keys (resolves L58-RV-LODGE-ENSUITE). V46 lodge kept; LG-R1 is drawn beside it. |
| `furniture_l59.py`, `furniture-audit-l59.*` | Furniture audit (clear paths, bed access, turning circles, windows, circulation) and the improved placement used by the L59 build. |
| `decisions_l59.py`, `decisions-l59.json`, `DECISIONS-L59.md`, `drawings/heights/` | D1-D9 with alternatives and consequences, new L59-D10 (ag classification), D11 (fire access), D12 (trees); A-410 height-strategy sheets for the 13 flagged types. Founder vision and permissible tracks kept separate. |
| `language_l59.py`, `language-components-l59.json`, `drawings/landscape/L-501.svg` | Each geometry principle tied to the components it sets and the buildings where it is applied; arrival-court mandala detail. |
| `founder_reconciliation_l59.py`, `concept-reconciliation-l59.json` | Founder framework elements vs the 34 registered concepts vs drawn types; D7 grouping proposals. |
| `masterplan_l59.py`, `masterplan-coherence-l59.json`, `MASTERPLAN-L59.md`, `MP-001` | Cross-element connections computed from the repo's site anchors and walkable network, services, phase language. |
| `codex-handoff-l59.json` | `bm-arch-handoff/2`: geometry contract, Partner Hall stacked-door contract, Living Water floor definitions, Oak R4/R10 preserved, acceptance. |
| `drawings/packages/` | 24 packages, 38 types (37 + LG-R1), 58 buildings; SVG sheets, DXF, schedules, PDFs. |
| `test_l59.py`, `test_masterplan_l59.py`, `test_furniture_l59.py` | Checks, including negative cases and determinism. |

Professional review required throughout: structure, MEP, CASp, fire authority, county planning.
