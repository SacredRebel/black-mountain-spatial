"""V42-A: next-stage architectural task plan (bm-task-plan/1) -> docs/master-plan/next-stage-v42.json.
Each task names its owner lane, its exact inputs, what it produces, how it is accepted and what
blocks it. 'ready' means it can start with what exists today."""
import json
from pathlib import Path
OAK = "black-mountain-spatial v42/arch-oak 110622d5a1a676a4ed3112254cf9d4239731e698"
PROG = "black-mountain-spatial v42/arch-program (this commit's parent chain from d7f9257695c4fa0121f166342af04e1cc77d8471)"
T = []
def t(id, lane, title, inputs, output, accept, blocked_by=(), status="ready"):
    T.append(dict(id=id, lane=lane, title=title, inputs=inputs, output=output, acceptance=accept, blocked_by=list(blocked_by), status=status if not blocked_by else "blocked"))
# decisions
t("D1", "owner", "Choose the canonical Oak lineage", ["V42 Oak " + OAK, "86b8951 organic sibling", "Codex R10 (private)"], "decision recorded on #33", ["one lineage named; others archived as alternatives"], status="needs-decision")
t("D2", "founder", "Visual review of the Oak acceptance package", ["models/oak-sanctuary/v34/acceptance/*", "Cycles Q3 renders from P1"], "approve / changes list on #33", ["founder's words on #33; nothing implied by checks"], ["P1"])
t("D3", "owner", "Founders count and lot strategy (RV-FOUNDERS-COUNT)", ["docs/master-plan/master-program-v41.json review_items"], "9 or 10 estates; tentative-map path or alternatives", ["decision recorded"], status="needs-decision")
t("D4", "founder", "Order of the nine estate families", ["models/estate-grammar/estate_designs_v41.json", "estate_massing_v42.py sheet"], "ranked list; first two to design", ["ranking on #33"], status="needs-decision")
t("D5", "owner", "Identity / placement for Living Water (O?) and Majestic (F parcel 055?)", ["master-program review items RV-LIVING-WATER-ID, RV-STUDIOS-SCALE"], "approved mapping URL or 'remain synthetic'", ["owner approval URL"], status="needs-decision")
t("D6", "owner", "Headquarters allocation", ["master-program unallocated_elements"], "territory and use framing", ["decision recorded"], status="needs-decision")
# production (Codex / Blender)
t("P1", "codex-blender", "Rebuild Oak V42 and render Cycles Q3", [OAK, "views/*.txt"], "OBJ/GLB + 13 Cycles views + inspect_master report", ["0 geometry errors", "26/26 door crossings clear in Spatial probes (Claude check: 0/26 blocked at 0.37 m)", "zero-area faces 0"])
t("P2", "codex-blender", "Rebuild Majestic and Living Water at v42/arch-program", [PROG], "blend + GLBs + reports", ["Majestic floating <= 3 and pairs ~175, each matching models/majestic-studios/qa/v42_findings.json classes", "Living Water strict preflight passes with the realtime glass (no transmission/IOR)", "missing-floor-definitions waiver removed"])
t("P3", "codex", "Expose the R10 diff or decision list vs e91e021", ["R10 73f23d7 private"], "patch or decision list on #33", ["stair, colonnade/ring beam, light slot, olives, plunge, west bench, sliders each marked kept/changed"])
t("P4", "codex-blender", "Send the Living Water and Majestic warning rows (all checks, not only floating)", ["P2 reports"], "CSV / JSON rows", ["every row classifiable by the models/_qa classifiers"], ["P2"])
# architecture (Claude)
t("A1", "claude-architecture", "Oak quality pass from the render review", [OAK, "acceptance_v41.json render_review"], "generator changes: random-range coursing, dome crown ring, natural pond edge, visible gutter, upholstered seating, rear practicals", ["each item visible in a pt.c study and in P1 Cycles", "door crossing, enclosure, area, component checks unchanged or better"], ["D1"])
t("A2", "claude-architecture", "Classify the remaining Blender rows for Living Water and Majestic", ["P4 rows", "models/_qa"], "updated qa/v4x_findings.json", ["0 unclassified rows"], ["P4"])
t("A3", "claude-architecture", "First two estates through the generator architecture", ["D4 ranking", "estate_designs_v41.json", "Oak generator pattern"], "build_<slug>.py, program/components/materials json, OBJ", ["same contract and checks as Oak (areas within 3 % of schedule, enclosure, door crossing, no zero-area faces)"], ["D2", "D4"])
t("A4", "claude-architecture", "Phase 2 design packages (resort, healing campus, retreat, temple process, equestrian centre, pond)", ["master-program-v41.json", FW_ := "docs/land-and-program-framework.md"], "phase2_designs.py + JSON, same validation style as phase 1", ["every CUP use named; temple remains process-only pending tribal consultation"])
t("A5", "claude-architecture", "Phase 1 packages through massing", ["docs/master-plan/phase1-designs-v42.json"], "massing OBJs for farm stand, barn, packing, greenhouses, farmworker homes, stable", ["areas match package; thresholds re-checked"])
t("A6", "claude-architecture", "Estate test-fits on candidate benches (alternatives, not placements)", ["terrain/*", "sites/program geojson", "massing_v42"], "fit studies labelled 'alternative, unapproved'", ["no parcel or identity mapping written; slope / oak / fire-access checks per alternative"], ["D3"])
t("A7", "claude-architecture", "Update twin estate massing (720 m2 placeholders) from approved sizes", ["structures.geojson", "D3", "D4"], "PR to structures.geojson massing only", ["counts follow D3; sizes follow approved packages"], ["D3", "D4"])
# consumer
t("C1", "claude-infra", "Consume Oak / Majestic / Living Water handoffs after authorized access", ["infra 9cfca85", "P1", "P2"], "consumer receipts: load, render, collision, navigation, doors, mobile/XR", ["receipts on #33"], ["P1", "P2"])
doc = {"schema": "bm-task-plan/1", "revision": "V42-A", "rules": ["no founder or owner approval is implied by any check", "no parcel or identity mapping without an approval URL", "binaries stay out of the public repo"], "tasks": T,
       "ready_now": [x["id"] for x in T if x["status"] == "ready"]}
(Path(__file__).parent / "next-stage-v42.json").write_text(json.dumps(doc, indent=1) + "\n")
print("ready:", doc["ready_now"]); print("decisions:", [x["id"] for x in T if x["status"] == "needs-decision"]); print("blocked:", [x["id"] for x in T if x["status"] == "blocked"])
