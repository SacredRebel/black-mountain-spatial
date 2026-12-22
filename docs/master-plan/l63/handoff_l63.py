"""Task 12: handoff packages for L08 (Blender modelling), L02 (geographic integration) and L10 (cinematic production)."""
import hashlib, json, math
from pathlib import Path
import numpy as np
import build_l63 as B
from plan_l63 import Design, plan_data, LEVEL_Z
from kit_l63 import area, centroid
HERE = Path(__file__).resolve().parent
J = lambda p: json.loads(Path(p).read_text()); H = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
COMMON_DO_NOT = ["place, rotate or scale any asset onto the terrain (L02 sites, the owner integrates)", "present any render or film as an approved, permitted or engineered design",
                 "make healing, energetic or medical claims for any building or garden", "use Indigenous or religious symbols, or model the White Buffalo Temple (consultation only)",
                 "overwrite or restyle founder-selected architecture or the Oak lineages (D1 open)", "change setting-out ratios, radii or angles"]
SLOPE = {"sacred_residence": 15, "luxury_estate": 20, "eco_village": 10, "sanctuary": 10, "wellness": 12, "community": 8, "agriculture": 8, "landscape_pavilion": 30}


def fl(fov): return round(12 / math.tan(math.radians(fov) / 2), 1)  # full-frame equivalent focal length (24 mm sensor height)


def main():
    col = J(HERE / "collection-l63.json"); land = J(HERE / "landscape-l63-summary.json")
    l08, l02, l10 = [], [], []
    for c in B.CO.REG:
        D = Design(c["aid"], c["name"], c["category"]); D.main = None; c["build"](D)
        f = B.folder(c); spec = J(f / "spec-l63.json"); s = spec["summary"]
        vs = B.views(D, None); rel = lambda n: str((f / n).relative_to(HERE))
        l08.append(dict(asset_id=c["aid"], name=c["name"], glb=rel("model-l63.glb"), glb_sha256=H(f / "model-l63.glb"), spec=rel("spec-l63.json"), spec_sha256=H(f / "spec-l63.json"),
                        plan_dxf=rel("plan-l63.dxf"), sheets=[rel("A-100.svg"), rel("A-500.svg")], materials=[m["key"] for m in spec["materials"]], gfa_m2=s["gfa_m2"], height_m=s["height_m"],
                        levels=s["levels"], modeling_instructions=spec["modeling_instructions_L08"]))
        pts = [p for r in D.rooms for p in r["poly"]]
        hull = B.convex_hull(np.array(pts))
        l02.append(dict(asset_id=c["aid"], name=c["name"], category=c["category"], candidate_territory=c["territory"], footprint_hull_local_m=[[round(x, 2), round(y, 2)] for x, y in hull],
                        footprint_area_m2=round(area(hull), 1), extent_m=s["extent_m"], top_of_structure_m=s["height_m"], levels=s["levels"],
                        max_natural_slope_pct=SLOPE[c["category"]], front_orientation="south ±30° preferred (drawn facing south)",
                        must_avoid=["mapped landslide deposits unless geotechnical clearance", "California red-legged frog critical habitat", "stream corridors (15/30/50 m each side by class)",
                                    "ridgeline skyline (county ridgeline layer)", "oak root zones (dripline + 1.5 m)", "archaeologically sensitive land before survey and tribal consultation"],
                        needs=["fire apparatus access and turnaround (VCFD)", "water storage for firefighting", "accessible route ≤ 5 % from parking or arrival"],
                        placement_status="UNPLACED"))
        sh = []
        for k, v, desc in (("hero", vs["hero"], "Establishing three-quarter view from the south-west, late afternoon, slow lateral drift"),
                           ("interior", vs["interior"], "Interior: slow push from the main room toward its glazing; daylight only"),
                           ("elev", vs["elev"], "Orthographic south elevation; use as the end frame of a reveal")):
            sh.append(dict(shot=k, description=desc, camera_pos_local_m=[round(t, 2) for t in v["pos"]], target_local_m=[round(t, 2) for t in v["target"]],
                           vertical_fov_deg=round(v["fov"], 3), focal_mm_full_frame=fl(v["fov"]), sun_azimuth_deg=v["sun"][0], sun_elevation_deg=v["sun"][1],
                           still=rel({"hero": "render-hero.jpg", "interior": "render-interior.jpg", "elev": "elevation-south.jpg"}[k])))
        l10.append(dict(asset_id=c["aid"], name=c["name"], logline=c["function"], shots=sh, mood=c["exterior"], on_screen_label="Concept design · not placed · L63-06",
                        narration_limits=["describe geometry, materials, light and landscape", "no healing or medical claims", "say 'concept' and 'proposed', never 'approved' or 'built'"]))
    base = dict(revision="L63", source="L63-06 architecture lane (L06)", status=B.STATUS, integration_authority="the owner (per lemuria-life#33)", do_not=COMMON_DO_NOT,
                frame="metres; plan X east, Y north, Z up; glTF Y-up = (x, z, -y); every asset at its own local origin")
    (HERE / "handoff-l08-l63.json").write_text(json.dumps(dict(schema="bm-arch-handoff/2", extension="l63", consumer="L08 Codex (Blender modelling and rendering)", **base,
        first=["L63-SG-01 Octave Hearth House", "L63-SG-09 Ring House"], first_rule="One genuine house before expansion (L61-00); founder chooses (L63-D27).",
        deliver_back=["source commit and sha256 of the spec used", ".blend, GLB, LOD and collision hashes; triangle counts; bounds in metres", "Cycles renders as PNG with the .blend hash", "any deviation from the spec listed with reason"],
        assets=l08), indent=1, ensure_ascii=False))
    (HERE / "handoff-l02-l63.json").write_text(json.dumps(dict(schema="bm-geo-handoff/1", consumer="L02 geographic integration", **base,
        landscape=dict(geojson="landscape-l63.geojson", geojson_sha256=H(HERE / "landscape-l63.geojson"), summary="landscape-l63-summary.json", map="MP-L63-LANDSCAPE.svg", acres=land["acres"], lengths_m=land["lengths_m"]),
        area_question="The brief says ~3,600 ac; the 63 county parcels in the pack total 3,365.6 ac (GIS). L63-D30.",
        territory_demand={t: [a["asset_id"] for a in l02 if a["candidate_territory"] == t] for t in sorted({a["candidate_territory"] for a in l02})},
        assets=l02), indent=1, ensure_ascii=False))
    (HERE / "handoff-l10-l63.json").write_text(json.dumps(dict(schema="bm-cine-handoff/1", consumer="L10 cinematic production", **base,
        stills_note="Stills are review renders from the L06 CPU path tracer (render/pt.c), not Blender finals; use for boards and timing, replace with L08 Cycles renders.",
        sequence=["Landscape opening on MP-L63-LANDSCAPE corridors and conservation core (map animation, no aerial of real neighbours)", "Sacred geometry residences", "Estates", "Village and community",
                  "Sanctuaries (quiet, no ritual staging)", "Wellness", "Learning and headquarters", "Food and seed", "Pavilions at dusk, dark-sky"],
        assets=l10), indent=1, ensure_ascii=False))
    return len(l08), len(l02), len(l10)


if __name__ == "__main__": print(main())
