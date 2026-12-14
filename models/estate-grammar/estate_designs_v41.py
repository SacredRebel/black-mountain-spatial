"""V41-A: design packages for the nine Founders Estate families (architecture lane).

Source seeds: models/estate-grammar/estate_families.json (V20-A1, 8b6dc4b) — name, layout grammar,
levels, palette, roof, landscape and core program per family. This file turns each seed into a
complete, machine-readable concept package in the same contract the Oak Sanctuary uses
(bm-organic-components/1 collections and tags, bm-material-spec/1 targets), plus a design
language that is deliberately different for every family.

    python3 models/estate-grammar/estate_designs_v41.py OUTDIR
writes OUTDIR/estate_designs_v41.json and OUTDIR/estate_grammar_sheet.png, and fails if a rule
below is broken (areas, stairs, step-free route, distinctness, seed program coverage).

Status for every package: concept proposal for internal review; no parcel, no game identity,
no founder approval; not designed, engineered, surveyed or entitled. Areas are proposed targets.
"""
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEEDS = json.loads((HERE / "estate_families.json").read_text())
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out"); OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- shared standards (all estates)
STANDARDS = {
 "units": "m", "axes": "Z up; +Y north in each estate's local frame until a parcel placement is approved",
 "component_contract": "bm-organic-components/1 (collections: Enclosed floors, Architecture, Interiors, Landscape, Blocking geometry; tags door, window, stair, guard, pool, fireplace, room, joinery)",
 "material_contract": "bm-material-spec/1 (PBR base colour, roughness, metallic, IOR/transmission where relevant)",
 "stairs": {"riser_m": [0.150, 0.175], "going_m": [0.280, 0.300], "blondel_2R_plus_G_m": [0.62, 0.65], "clear_width_min_m": 1.10, "headroom_min_m": 2.05, "landing_every_max_risers": 16},
 "doors": {"clear_width_min_m": 0.90, "primary_route_clear_width_m": 1.00, "clear_height_m": 2.40, "threshold_max_m": 0.013},
 "corridors_min_clear_m": 1.20,
 "step_free": "arrival -> entry -> great room, kitchen, dining, powder room and one bedroom suite with a 1.50 m turning circle in its bath, on one level, no steps; two-level homes reserve a lift shaft 1.6 x 1.6 m",
 "navigation_agent": {"radius_m": 0.27, "height_m": 1.80, "max_step_m": 0.18, "max_slope": "1:12 ramps, 1:20 walks"},
 "collision": "COL_WALK_* floors/terraces/stairs, COL_BLOCK_* walls/furniture/guards/water edges, hidden collection 'Blocking geometry'; every door opening clear in the blocking set; water bodies blocking unless a swim zone is declared",
 "guards": "1.07 m above finished surface where the drop exceeds 0.76 m; openings < 0.10 m sphere (concept target; code review required)",
 "fire_resilience_objectives": ["Class A roof assembly; non-combustible or ignition-resistant cladding (Chapter 7A objective)",
   "ember-resistant vents (1/8 in mesh), boxed eaves, metal gutters with guards", "dual-pane tempered exterior glazing",
   "Zone 0 (0-1.5 m) non-combustible ground surface and no plants against walls; Zone 1 (1.5-9 m) lean, clean, green; Zone 2 (9-30 m) reduced fuel; 100 ft defensible space total",
   "fire-flow water storage, hose connection and turnaround at every pad (VCFD standard to be confirmed)"],
 "seismic_objectives": ["regular lateral system per wing; seismic joints between wings with different heights",
   "rammed earth and stone walls only with engineered reinforcement and bond beams", "cantilevers > 3 m and long-span roofs require engineered design and peer review",
   "geotechnical report required (state earthquake-induced landslide zone covers 2,368 ac of the ranch)"],
 "landscape_principles": ["keep every native oak and its protected zone (county Tree Protection Ordinance, 9.5 in circumference)",
   "California-native and Mediterranean, summer-dry planting; no irrigated lawn beyond small, defined play/event areas",
   "water features recirculate and are fed by harvested rainwater where possible; natural ponds use a regeneration zone, no chlorine",
   "Dark Sky lighting: shielded, 2700 K or warmer, nothing above the horizontal"],
 "validation": "Everything above is a design objective for concept review. A licensed architect, structural and geotechnical engineers, the county and VCFD must validate before any of it is relied upon.",
}
NATIVE = {"oaks": ["Quercus agrifolia (coast live oak)", "Quercus engelmannii (Engelmann oak)", "Quercus lobata (valley oak)"],
          "riparian": ["Platanus racemosa (western sycamore)", "Juncus patens", "Carex praegracilis", "Salix lasiolepis (arroyo willow)"],
          "chaparral_sage": ["Heteromeles arbutifolia (toyon)", "Arctostaphylos spp. (manzanita)", "Ceanothus spp.", "Salvia leucophylla", "Salvia apiana", "Eriogonum fasciculatum", "Artemisia californica (outside Zone 1)"],
          "grasses": ["Muhlenbergia rigens (deer grass)", "Festuca californica", "Stipa pulchra (purple needlegrass)", "Leymus condensatus 'Canyon Prince'"],
          "mediterranean": ["Olea europaea (fruitless cultivar near the house)", "Ficus carica", "Punica granatum", "Rosmarinus officinalis", "Lavandula spp.", "Cistus spp.", "Citrus spp. (irrigated orchard only)"]}

MAT = {  # bm-material-spec/1 targets (base colour sRGB 0-1, roughness, metallic, notes)
 "limestone":      ([.78, .70, .58], .62, 0, "honed warm limestone, 30 mm cladding / 50 mm paving"),
 "sandstone":      ([.80, .63, .43], .70, 0, "split-face golden sandstone, rubble and ashlar"),
 "rammed-earth":   ([.62, .45, .33], .88, 0, "stabilised rammed earth 450-600 mm, visible lifts, local soil"),
 "clay-plaster":   ([.86, .78, .66], .85, 0, "lime-clay plaster, hand-trowelled"),
 "slate":          ([.24, .25, .26], .55, 0, "riven slate roof and paving"),
 "oak":            ([.55, .38, .22], .55, 0, "white oak, oiled; glulam where structural"),
 "bronze":         ([.36, .24, .13], .35, .9, "patinated bronze windows, fascias, hardware"),
 "glass":          ([.90, .94, .94], .02, 0, "low-iron insulated glass; IOR 1.52; tempered exterior"),
 "corten":         ([.45, .22, .11], .70, .3, "weathering steel, fascias and screens"),
 "sedum":          ([.33, .42, .20], .90, 0, "extensive green roof, 100-150 mm substrate"),
 "terracotta":     ([.70, .40, .27], .75, 0, "handmade terracotta tile"),
 "travertine":     ([.84, .78, .67], .55, 0, "filled travertine, honed"),
 "zinc":           ([.52, .55, .57], .45, .8, "pre-weathered standing-seam zinc"),
 "cedar":          ([.62, .42, .27], .70, 0, "western red cedar soffits (ignition-resistant treatment, outside Zone 0)"),
}

OAK_FACTOR = round(1115.03 / 947.63, 3)

def R(i, name, lvl, area, zone, note=""):
    return dict(id=i, name=name, level=lvl, area_m2=area, zone=zone, note=note)

# Shared kernels (every family adapts these, then adds its signature spaces)
def kernel(prefix, two_level, primary_level, guests):
    G, U = "ground", "upper"
    p = primary_level
    rooms = [R(f"{prefix}-ENTRY", "Entry and coat", G, 24, "public"), R(f"{prefix}-PWD", "Powder room", G, 6, "public"),
             R(f"{prefix}-KIT", "Kitchen", G, 42, "public"), R(f"{prefix}-DIN", "Dining", G, 30, "public"),
             R(f"{prefix}-SCUL", "Scullery and pantry", G, 16, "service"), R(f"{prefix}-LDY", "Laundry and mudroom", G, 14, "service"),
             R(f"{prefix}-MECH", "Mechanical, water and battery room", G, 14, "service", "heat pumps, storage battery, water treatment; 1-hour separation"),
             R(f"{prefix}-PRI", "Primary bedroom", p, 40, "private"), R(f"{prefix}-PRIB", "Primary bath", p, 26, "private"),
             R(f"{prefix}-DRS", "Primary dressing", p, 16, "private")]
    for k in range(1, guests + 1):
        lvl = G if (k == 1 or not two_level) else U
        rooms += [R(f"{prefix}-GS{k}", f"Guest suite {k}", lvl, 26, "private", "step-free suite" if k == 1 else ""),
                  R(f"{prefix}-GS{k}B", f"Guest suite {k} bath", lvl, 9 if k > 1 else 11, "private", "1.50 m turning circle" if k == 1 else "")]
    return rooms

E = {}
# 1 ─────────────────────────────────────────────────────────────── Aqua Sanctuary
E["aqua-sanctuary"] = dict(
 typology="water-linked pavilions", tagline="Three limestone pavilions on either side of a stone rill; you cross water to move between living, sleeping and bathing.",
 target_m2=980, levels=1, ftf_m=None, ceiling_m=[3.2, 4.6],
 massing={"envelope_m": [58, 38], "parti": "three single-storey pavilions (living / sleeping / wellness) set on a 1.2 m plinth around a 4 x 26 m pool court; a 0.8 m stone rill runs the length of the plinth and through the entry; glazed bridges link the pavilions over the rill",
          "section": "butterfly roofs fold inward over each pavilion and drop rain into the rill via bronze scuppers; ceiling rises from 3.2 m at the eaves to 4.6 m at the valley glazing",
          "structure": "load-bearing limestone-faced masonry end walls, steel and oak roof beams, glazed long sides"},
 roof="butterfly, standing-seam zinc on oak deck, valley gutter discharging to the rill", palette=["limestone", "oak", "glass", "zinc", "bronze", "travertine"],
 signature=["entry across the rill on a single limestone slab", "pool court framed by the three pavilions", "hydrotherapy studio: warm pool, cold plunge, steam, rinse", "library pavilion cantilevered 1.5 m over the rill"],
 rooms=kernel("AQ", False, "ground", 2) + [
   R("AQ-GREAT", "Great room", "ground", 92, "public", "4.6 m valley ceiling; full-height sliding glass to the pool court"),
   R("AQ-WEL", "Wellness studio and hydrotherapy", "ground", 72, "wellness", "warm pool 3 x 6 m, cold plunge 2 x 2.4 m, steam, rinse, rest room"),
   R("AQ-LIB", "Library over the rill", "ground", 34, "public", "reading room with floor glass over running water"),
   R("AQ-GBRG", "Glazed bridges (2)", "ground", 36, "circulation", "enclosed, conditioned links over the rill"),
   R("AQ-MEDI", "Morning room", "ground", 18, "private", "east-facing, off the primary suite")],
 openings={"strategy": "solid limestone end walls; long sides fully glazed under deep 2.4 m eaves; clerestory strip along each butterfly valley", "operable": "multi-panel lift-and-slide to the pool court (fire-rated tempered)", "doors_min": 14},
 interiors={"great room": "low linen sofas around a sunken limestone hearth, oak ceiling boards following the fold", "kitchen": "travertine monolith island 4.2 m, oak tall run concealing appliances", "primary suite": "bed faces the pool court; bath with a sunken stone tub opening to a walled rain garden", "wellness": "wet floor of flamed limestone, cedar-free (non-combustible) palette, skylight over the warm pool"},
 landscape={"concept": "reflecting rill and pool court", "zones": ["rill and pool court (recirculating, rain-fed)", "walled rain gardens off each bathroom", "native meadow beyond Zone 1", "oak grove kept as the backdrop"],
            "planting": NATIVE["riparian"][1:3] + ["Festuca californica", "Leymus condensatus 'Canyon Prince'", "Olea europaea (fruitless)"], "water": "rill 0.8 x 40 m and pool 4 x 26 m (pool depth 1.4 m; rill 0.15 m, child-safe)"},
 cameras=["arrival across the rill", "pool court at dusk", "great room to pool court", "library over water", "hydrotherapy studio", "primary bath to rain garden", "aerial of the three pavilions"],
 walk=["AQ-ENTRY", "AQ-GBRG", "AQ-GREAT", "AQ-KIT", "AQ-LIB", "AQ-WEL", "AQ-PRI"],
 site={"bench_min_ac": 2.0, "slope_max_pct": 8, "orientation": "pool court opening south-east", "water": "rain harvesting cistern 60-100 m3 feeds the rill"},
 acceptance=["water reads as the organising element from arrival onward", "rill and pool are visibly the same water system", "butterfly roofs read as three distinct folds, not one slab"])
# 2 ─────────────────────────────────────────────────────────────── Golden Solar Estate
E["golden-solar-estate"] = dict(
 typology="sawtooth sun bar", tagline="A long sandstone bar along the contour, roofed by north-light sawtooth bays whose south faces carry the solar array.",
 target_m2=860, levels=1, ftf_m=None, ceiling_m=[3.0, 5.2],
 massing={"envelope_m": [58, 17], "parti": "single linear bar 58 x 11 m on an east-west axis plus a 6 m deep south loggia; six sawtooth bays roof the public half and the studio",
          "section": "each 7 m bay rises to 5.2 m; north faces glazed (glare-free light), south faces integrated PV; sleeping wing under a flat planted roof at 3.0 m",
          "structure": "sandstone rubble walls with concrete bond beam; steel sawtooth trusses; bronze brise-soleil on the loggia"},
 roof="sawtooth: north glazing, south PV (about 60 kWp concept), standing-seam bronze-tone metal; flat sedum over the sleeping wing", palette=["sandstone", "bronze", "glass", "oak", "terracotta", "sedum"],
 signature=["sun court with a floor sundial and solstice line", "artist studio under three north-light bays", "120 m2 loggia with adjustable bronze brise-soleil", "dry orchard on the slope below"],
 rooms=kernel("GS", False, "ground", 2) + [
   R("GS-GREAT", "Great room", "ground", 84, "public", "under two sawtooth bays; terracotta floor; sliding to the loggia"),
   R("GS-STU", "Studio (north light)", "ground", 64, "public", "double sawtooth; wash-up sink, storage wall, own terrace"),
   R("GS-GAL", "Gallery spine", "ground", 46, "circulation", "3 m wide spine on the north side, art wall"),
   R("GS-MEDIA", "Media room", "ground", 26, "public"),
   R("GS-OFF", "Office", "ground", 16, "public")],
 openings={"strategy": "solid north wall with punched deep-reveal windows; open south face behind the loggia; north sawtooth glazing for even daylight", "operable": "pivoting oak shutters in the loggia, operable clerestory vents for stack cooling", "doors_min": 14},
 interiors={"great room": "terracotta floor, sandstone hearth wall, oak furniture in low warm tones", "studio": "concrete floor, north-light bays, large worktables, wash-up", "primary suite": "opens to a private walled sun court with outdoor shower"},
 landscape={"concept": "sun court and dry orchard", "zones": ["gravel sun court with sundial and solstice line", "dry orchard of olive, fig, pomegranate on contour terraces (Zone 2 spacing)", "loggia planters of rosemary and lavender (outside Zone 0)"],
            "planting": NATIVE["mediterranean"][:5] + ["Salvia leucophylla", "Eriogonum fasciculatum"], "water": "no water feature; drip-irrigated orchard on harvested rainwater"},
 cameras=["arrival along the north wall", "loggia at golden hour", "studio under north light", "sun court sundial (aerial)", "great room through the loggia", "orchard terraces"],
 walk=["GS-ENTRY", "GS-GAL", "GS-GREAT", "GS-KIT", "GS-STU", "GS-PRI"],
 site={"bench_min_ac": 2.5, "slope_max_pct": 12, "orientation": "long axis east-west within 15 deg; unobstructed south sky", "water": "orchard drip irrigation"},
 acceptance=["sawtooth rhythm legible in silhouette", "south faces read as integrated solar, not panels on a roof", "interior daylight even and glare-free in the studio"])
# 3 ─────────────────────────────────────────────────────────────── Earth Sanctuary
E["earth-sanctuary"] = dict(
 typology="earth-sheltered crescent", tagline="A rammed-earth crescent dug into the hill: planted roof continuous with the slope, the whole south face open to a sunken garden.",
 target_m2=720, levels=1, ftf_m=None, ceiling_m=[2.9, 3.6],
 massing={"envelope_m": [52, 26], "parti": "crescent of rooms following one contour, backed into the slope on the north; planted roof returns to grade so the house disappears from uphill; spiral rammed-earth ramp descends from the arrival to the entry",
          "section": "earth on the north, glass and deep overhang on the south; clerestory light scoops cut into the planted roof for rear rooms",
          "structure": "reinforced rammed-earth walls 600 mm, concrete roof slab with waterproofing and drainage under the planted roof"},
 roof="intensive planted roof (300-450 mm) of native bunchgrasses, continuous with grade", palette=["rammed-earth", "limestone", "oak", "sedum", "glass", "clay-plaster"],
 signature=["spiral rammed-earth arrival ramp (1:20)", "sunken fire circle in the garden", "root cellar and fermentation room in the earth", "light scoops bringing sun to the rear rooms"],
 rooms=kernel("ES", False, "ground", 1) + [
   R("ES-GREAT", "Great room", "ground", 76, "public", "curved rammed-earth back wall, glazed front"),
   R("ES-CELL", "Root cellar and fermentation", "ground", 18, "service", "earth-cooled, 12-15 C passive"),
   R("ES-MEDI", "Contemplation room", "ground", 16, "private", "under a light scoop"),
   R("ES-STU", "Craft studio", "ground", 28, "public")],
 openings={"strategy": "all main glazing on the south arc under a 2.0 m overhang; north rooms lit by roof scoops; no openings toward the uphill slope", "operable": "pivot doors to the sunken garden; night-purge vents in each scoop", "doors_min": 11},
 interiors={"great room": "exposed rammed-earth lifts, limestone floor, built-in curved oak banquette along the earth wall", "primary suite": "bed under a light scoop; bath with a stone-lined plunge"},
 landscape={"concept": "contour gardens and shaded berm", "zones": ["sunken garden with fire circle (non-combustible Zone 0 apron)", "contour swales and berms planted with bunchgrasses", "planted roof meeting grade (Zone 1 managed)"],
            "planting": NATIVE["grasses"] + ["Salvia apiana", "Eriogonum fasciculatum"], "water": "swales only; no open water"},
 cameras=["approach from uphill: roof as meadow", "spiral ramp descent", "great room along the earth wall", "sunken garden fire circle at dusk", "light scoop interior", "aerial of the crescent"],
 walk=["ES-ENTRY", "ES-GREAT", "ES-KIT", "ES-CELL", "ES-PRI"],
 site={"bench_min_ac": 1.5, "slope_max_pct": 20, "orientation": "south-facing slope 8-20 %", "water": "drainage behind retaining earth walls is critical"},
 acceptance=["from uphill the house is mostly invisible", "rammed-earth lifts visible inside and out", "the crescent follows the contour, not a straight line"])
# 4 ─────────────────────────────────────────────────────────────── Mountain Panorama
E["mountain-panorama"] = dict(
 typology="cantilevered view bar", tagline="A slate plinth set into the slope carries an oak-and-glass bar that cantilevers toward the mountain view under a single rising shed roof.",
 target_m2=940, levels=2, ftf_m=3.4, ceiling_m=[2.8, 4.2],
 massing={"envelope_m": [48, 22], "parti": "lower level: slate-clad plinth dug into the slope (guest, wellness, service); upper level: 40 m view bar perpendicular to the contour, cantilevering 6 m beyond the plinth",
          "section": "one shed roof rising from 2.8 m at the uphill entry to 4.2 m at the view end; arrival at upper level from uphill (step-free), stair and lift down to the plinth",
          "structure": "concrete plinth retaining the slope; steel truss walls in the bar carrying the cantilever (engineered, peer reviewed)"},
 roof="single shed, standing-seam zinc, rising to the view; deep 2.5 m oversail at the view end", palette=["slate", "oak", "glass", "zinc", "limestone"],
 signature=["18 m view gallery ending in a full-glass room", "sky deck on the plinth roof", "arrival at the top: the view opens only after the threshold", "view studio at the tip of the cantilever"],
 rooms=kernel("MP", True, "upper", 3) + [
   R("MP-GREAT", "Great room (view end)", "upper", 88, "public", "4.2 m ceiling, three glass sides"),
   R("MP-GAL", "View gallery", "upper", 54, "circulation", "18 m long, 3 m wide"),
   R("MP-VSTU", "View studio", "upper", 30, "public", "tip of the cantilever"),
   R("MP-WEL", "Wellness (sauna, steam, plunge)", "ground", 46, "wellness", "in the plinth, opening to a terrace"),
   R("MP-FAM", "Family room", "ground", 36, "public"),
   R("MP-STAIR", "Stair and lift hall (both levels)", "ground", 22, "circulation", "lift 1.6 x 1.6 m")],
 openings={"strategy": "closed uphill (slate), progressively open toward the view; frameless corner glazing at the cantilever", "operable": "pocket sliders to the sky deck", "doors_min": 18},
 interiors={"great room": "oak floor running out to the glass; low furniture so the horizon stays clear", "view studio": "single desk facing the view, bench seat in the glass corner", "primary suite": "upper level, bed facing the valley"},
 landscape={"concept": "view terrace and contour trails", "zones": ["sky deck with gravel and low grasses on the plinth roof", "contour trails linking to the ranch trail network", "chaparral restoration below (Zone 2)"],
            "planting": NATIVE["chaparral_sage"][:5] + NATIVE["grasses"][:2], "water": "none"},
 cameras=["uphill arrival: no view yet", "threshold reveal of the view", "view gallery perspective", "cantilever from below (aerial)", "sky deck at sunset", "plinth wellness"],
 walk=["MP-ENTRY", "MP-GAL", "MP-GREAT", "MP-VSTU", "MP-STAIR", "MP-WEL"],
 site={"bench_min_ac": 1.0, "slope_max_pct": 25, "orientation": "long axis toward the principal view; must stay below the ridgeline", "water": "none"},
 acceptance=["the cantilever reads as deliberate and engineered, not precarious", "the view is withheld until the threshold", "two levels without a skyline break"])
# 5 ─────────────────────────────────────────────────────────────── Sacred Geometry Estate
E["sacred-geometry-estate"] = dict(
 typology="nine-square mandala", tagline="A square plan of nine bays around a stepped central meditation hall; proportions from the square and its diagonal, four gardens on the cardinal axes.",
 target_m2=1050, levels=1, ftf_m=None, ceiling_m=[3.2, 7.4],
 massing={"envelope_m": [30, 30], "parti": "3 x 3 grid of 9.1 m bays (with 0.6 m walls between); centre bay is the meditation hall rising in three stepped tiers to an oculus; corner bays are private, mid-side bays public; four walled gardens outside the square on the axes",
          "section": "tiered roofs step up 3.2 / 5.0 / 7.4 m toward the hall; bays proportioned 1 : sqrt2 in section",
          "structure": "limestone-faced reinforced masonry piers on the grid; concrete ring beams; oak coffered ceilings"},
 roof="stepped: three tiers of flat limestone-gravel roofs with bronze fascias; oculus 3.0 m over the hall", palette=["limestone", "bronze", "clay-plaster", "oak", "travertine"],
 signature=["central meditation hall under a 3 m oculus", "solstice sunrise axis through the entry and hall (alignment subject to survey)", "four cloister gardens: water, stone, scent, shade", "geometric inlaid limestone floor"],
 rooms=kernel("SG", False, "ground", 2) + [
   R("SG-HALL", "Meditation hall", "ground", 92, "wellness", "centre bay, 7.4 m, oculus"),
   R("SG-GREAT", "Great room", "ground", 92, "public"),
   R("SG-LIB", "Library", "ground", 46, "public"),
   R("SG-CLO", "Cloister walks (4)", "ground", 64, "circulation", "glazed cloister bays between the hall and the side rooms"),
   R("SG-YOGA", "Movement studio", "ground", 40, "wellness")],
 openings={"strategy": "openings on the bay grid only; each bay opens to one garden; the hall receives light only from the oculus and the four axial portals", "operable": "bronze pivot doors on the axes", "doors_min": 16},
 interiors={"meditation hall": "clay plaster, limestone floor with inlaid geometry, no furniture but cushions and a low bench ring", "great room": "coffered oak ceiling on the grid, symmetric hearth", "primary suite": "corner bay with its own scent garden"},
 landscape={"concept": "orthogonal geometry court and meditation axis", "zones": ["four cloister gardens: water (still basin), stone (raked gravel), scent (lavender, sage, rosemary), shade (oak and fern)", "axial approach walk", "native grassland beyond Zone 1"],
            "planting": ["Lavandula spp.", "Salvia apiana", "Rosmarinus officinalis", "Quercus agrifolia (existing)", "Polystichum munitum (western sword fern)"], "water": "one still basin 6 x 6 m, 0.3 m deep"},
 cameras=["axial approach to the portal", "meditation hall under the oculus", "plan-view aerial of the nine squares", "cloister walk", "water garden at dawn", "great room symmetry"],
 walk=["SG-ENTRY", "SG-CLO", "SG-HALL", "SG-GREAT", "SG-KIT", "SG-LIB", "SG-PRI"],
 site={"bench_min_ac": 2.5, "slope_max_pct": 6, "orientation": "entry axis aligned to solstice sunrise azimuth after survey; flat pad needed for the square", "water": "basin recirculation"},
 acceptance=["the nine-square order is legible in plan and from the air", "the hall is the brightest, tallest and quietest space", "symmetry is calm, not monumental"])
# 6 ─────────────────────────────────────────────────────────────── Forest Sanctuary
E["forest-sanctuary"] = dict(
 typology="gabled pavilions among oaks", tagline="Five slender gabled pavilions threaded between existing oaks and joined by a glazed timber walkway raised above the root zones.",
 target_m2=900, levels=2, ftf_m=3.3, ceiling_m=[2.7, 6.0],
 massing={"envelope_m": [64, 44], "parti": "five narrow (7.5 m) gabled pavilions placed in clearings, each rotated to its own view between trunks; a raised glazed walkway on screw piles links them without trenching in tree protection zones",
          "section": "steep 50 deg gables; living pavilion open to the ridge (6.0 m); two pavilions with a sleeping loft level",
          "structure": "glulam frames on screw-pile or micro-pile foundations to protect roots; slate roofs; dark-stained ignition-resistant cladding"},
 roof="steep gables, riven slate, no overhang on the gable ends; concealed metal gutters", palette=["oak", "slate", "clay-plaster", "glass", "bronze", "corten"],
 signature=["raised timber walkway through the trees", "woodland studio on piles at canopy height", "living pavilion open to the ridge with a full-height gable window", "no oak removed: every pavilion sits in an existing clearing"],
 rooms=kernel("FS", True, "upper", 2) + [
   R("FS-GREAT", "Great room pavilion", "ground", 82, "public", "open to the 6.0 m ridge"),
   R("FS-WALK", "Glazed walkway", "ground", 64, "circulation", "raised 0.6-1.2 m, step-free ramps at 1:20"),
   R("FS-WSTU", "Woodland studio", "upper", 32, "public", "on piles, reached by bridge from the walkway's high end"),
   R("FS-SAU", "Sauna and cold plunge pavilion", "ground", 30, "wellness", "non-combustible interior lining; Zone 0 apron"),
   R("FS-STAIR", "Stair and lift hall", "ground", 18, "circulation", "lift 1.6 x 1.6 m")],
 openings={"strategy": "gable-end windows frame specific trees; long sides mostly solid for fire; walkway fully glazed with tempered units", "operable": "casements in the sleeping pavilions", "doors_min": 16},
 interiors={"great room": "oak frames exposed, clay plaster between, slate hearth", "woodland studio": "desk at canopy height facing one oak", "primary suite": "upper sleeping loft under the gable"},
 landscape={"concept": "woodland glades and tree protection zones", "zones": ["tree protection zones fenced during construction, no grading under drip lines", "woodland glade floors of leaf litter beyond Zone 1, mulch-free Zone 0", "fern and sedge understorey near the pavilions"],
            "planting": NATIVE["oaks"] + ["Polystichum munitum", "Carex praegracilis", "Heteromeles arbutifolia"], "water": "none"},
 cameras=["arrival under the canopy", "walkway between trunks", "great room gable window", "woodland studio at canopy height", "sauna pavilion at dusk", "aerial: roofs among crowns"],
 walk=["FS-ENTRY", "FS-WALK", "FS-GREAT", "FS-KIT", "FS-SAU", "FS-STAIR", "FS-WSTU"],
 site={"bench_min_ac": 2.0, "slope_max_pct": 18, "orientation": "pavilions oriented by clearing, not by grid", "water": "none; strict defensible space under existing canopy (limb-up, ladder fuel removal)"},
 acceptance=["no tree appears cut or overlapped by a roof", "pavilions read as separate volumes", "walkway feels light and above the ground"])
# 7 ─────────────────────────────────────────────────────────────── Crystal Light Residence
E["crystal-light-residence"] = dict(
 typology="light-court house", tagline="Two levels of limestone rooms wrapped around a glazed light court with a water mirror; clerestory roofs pull light deep into every room.",
 target_m2=880, levels=2, ftf_m=3.5, ceiling_m=[3.0, 7.0],
 massing={"envelope_m": [22, 22], "parti": "compact square block (about 21 m) around a 9 x 9 m light court open to the sky above a shallow water mirror; upper level on the north and east wings with a gallery overlooking the court",
          "section": "clerestory monitors on each wing; prism-glass stair in the court; double-height court 7.0 m",
          "structure": "reinforced concrete frame clad in limestone; bronze window walls to the court"},
 roof="flat with four clerestory monitors (north-facing glass), limestone-gravel ballast", palette=["limestone", "glass", "bronze", "oak", "travertine"],
 signature=["light court with a 0.05 m water mirror", "prismatic glass stair", "upper art gallery ring", "clerestory light in every room"],
 rooms=kernel("CL", True, "upper", 2) + [
   R("CL-GREAT", "Great room", "ground", 80, "public"),
   R("CL-ART", "Gallery ring (upper)", "upper", 58, "circulation", "art walls, 2.2 m wide, guard 1.07 m"),
   R("CL-MUS", "Music room", "ground", 28, "public"),
   R("CL-STAIR", "Prism stair and lift", "ground", 24, "circulation", "lift 1.6 x 1.6 m"),
   R("CL-SPA", "Spa bath", "upper", 22, "wellness")],
 openings={"strategy": "outer walls with deep vertical slots; inner walls fully glazed to the court; clerestories", "operable": "court-side sliders on the ground level", "doors_min": 16},
 interiors={"great room": "white oak, travertine, minimal furniture with reflective bronze accents", "gallery": "museum lighting rail, linen wall", "primary suite": "upper level, bath opening to a private roof terrace"},
 landscape={"concept": "light court and reflective garden", "zones": ["water mirror court (child-safe depth 0.05 m)", "white-stone and silver-foliage garden around the block", "native meadow beyond"],
            "planting": ["Leymus condensatus 'Canyon Prince'", "Salvia leucophylla", "Artemisia (outside Zone 1)", "Dudleya pulverulenta"], "water": "water mirror 9 x 9 m, 50 mm"},
 cameras=["arrival slot in the limestone wall", "light court from above (aerial)", "prism stair", "gallery ring", "great room toward the court", "court at night"],
 walk=["CL-ENTRY", "CL-GREAT", "CL-KIT", "CL-STAIR", "CL-ART", "CL-PRI"],
 site={"bench_min_ac": 1.2, "slope_max_pct": 10, "orientation": "court open to the sky; clerestories facing north", "water": "mirror recirculation"},
 acceptance=["light is the subject: interiors bright without glare", "the court reads as the centre from every room", "limestone volumes are precise and calm"])
# 8 ─────────────────────────────────────────────────────────────── Regenerative Garden Estate
E["regenerative-garden-estate"] = dict(
 typology="farmstead courtyard compound", tagline="Gabled clay-plaster wings around a productive courtyard, with the kitchen at the heart and the garden as the main room.",
 target_m2=820, levels=1, ftf_m=None, ceiling_m=[2.8, 5.2],
 massing={"envelope_m": [34, 30], "parti": "U of gabled wings (kitchen-living, sleeping, garden-work) around a 16 x 14 m kitchen-garden courtyard; open side faces the orchard; greenhouse closes one corner",
          "section": "simple gables at 35 deg; kitchen wing open to the ridge at 5.2 m; deep porches on the court side",
          "structure": "timber frame with clay-plaster infill (ignition-resistant exterior plaster), stone plinths"},
 roof="gable, standing-seam metal (bronze tone), rainwater to two cisterns", palette=["clay-plaster", "oak", "limestone", "terracotta", "bronze", "glass"],
 signature=["chef's kitchen opening directly onto the kitchen garden", "harvest table under a vine pergola", "greenhouse and potting studio", "cold store and preserving room"],
 rooms=kernel("RG", False, "ground", 2) + [
   R("RG-GREAT", "Great room and harvest kitchen hall", "ground", 86, "public", "kitchen and living share the 5.2 m volume"),
   R("RG-GSTU", "Garden studio and potting room", "ground", 30, "service"),
   R("RG-GH", "Greenhouse", "ground", 40, "service", "tempered glass, ventilated"),
   R("RG-COLD", "Cold store and preserving", "ground", 16, "service"),
   R("RG-PORCH", "Courtyard porch (enclosed winter room)", "ground", 32, "public")],
 openings={"strategy": "every room opens to the courtyard; outer walls with smaller deep windows", "operable": "Dutch doors to the garden; sliding barn doors to the porch", "doors_min": 15},
 interiors={"kitchen": "big hearth range, scrubbed oak table for 12, open shelving, terracotta floor", "primary suite": "opens to a private herb garden"},
 landscape={"concept": "productive courtyard and kitchen garden", "zones": ["raised kitchen-garden beds in the courtyard", "orchard beyond the open side", "hedgerow of natives for pollinators", "chicken run and compost yard"],
            "planting": ["vegetable and herb beds", "Citrus spp. (court)", "Ficus carica", "Punica granatum", "Ceanothus spp. (hedgerow)", "Eriogonum fasciculatum"], "water": "two rain cisterns 40 m3; drip only"},
 cameras=["arrival through the orchard", "courtyard from the kitchen", "harvest table under the pergola", "greenhouse", "great room hearth", "aerial of the U and garden"],
 walk=["RG-ENTRY", "RG-GREAT", "RG-KIT", "RG-PORCH", "RG-GSTU", "RG-GH", "RG-PRI"],
 site={"bench_min_ac": 3.0, "slope_max_pct": 8, "orientation": "courtyard open to the south or south-west; soil suitable for gardens", "water": "well or ranch supply for gardens; cisterns"},
 acceptance=["the garden is clearly the centre of life", "farmstead simplicity without rustic pastiche", "working spaces are real, not decorative"])
# 9 ─────────────────────────────────────────────────────────────── Lemuria Signature Estate
E["lemuria-signature-estate"] = dict(
 typology="ceremonial processional axis", tagline="A single-level estate organised as a procession: forecourt, gate pavilion, ceremonial garden, great room and emerald garden on one long axis.",
 target_m2=1110, levels=1, ftf_m=None, ceiling_m=[3.2, 6.2],
 massing={"envelope_m": [84, 46], "parti": "north-south axis 84 m long; gate pavilion and great room on the axis, private and guest wings symmetric left and right, each with its own court; central ceremonial garden between gate and great room",
          "section": "stepped limestone roofs rising toward the great room (6.2 m); wings at 3.2 m",
          "structure": "limestone-clad masonry with concrete frame; oak ceilings; bronze screens"},
 roof="stepped flat roofs with bronze fascias; planted wing roofs", palette=["limestone", "oak", "bronze", "sedum", "travertine", "glass"],
 signature=["gate pavilion opening onto the ceremonial garden", "ceremonial garden for gatherings of 60", "great room on the axis looking through to the emerald garden", "wellness studio wing with its own court"],
 rooms=kernel("LS", False, "ground", 3) + [
   R("LS-GATE", "Gate pavilion", "ground", 40, "public", "open loggia with doors to the ceremonial garden"),
   R("LS-GREAT", "Great room", "ground", 110, "public", "6.2 m"),
   R("LS-WEL", "Wellness studio (pool, sauna, treatment)", "ground", 84, "wellness", "indoor-outdoor pool 3 x 14 m"),
   R("LS-LIB", "Library", "ground", 36, "public"),
   R("LS-GAL", "Axial galleries", "ground", 70, "circulation")],
 openings={"strategy": "axial portals; symmetric glazing to the courts; solid outer walls", "operable": "large bronze pivot doors on the axis", "doors_min": 18},
 interiors={"great room": "symmetric hearth, oak coffers, travertine floor, large gathering table", "gate pavilion": "stone benches, bronze lanterns", "primary suite": "own court with still water"},
 landscape={"concept": "central ceremonial garden and emerald planting", "zones": ["ceremonial garden: decomposed granite floor, oak grove ring, seating for 60", "emerald garden: deep green native and Mediterranean planting beyond the great room", "wing courts", "native meadow beyond Zone 1"],
            "planting": ["Quercus agrifolia", "Heteromeles arbutifolia", "Rhamnus californica (coffeeberry)", "Festuca californica", "Myrtus communis"], "water": "still water in the primary court 8 x 3 m"},
 cameras=["forecourt to gate pavilion", "ceremonial garden gathering", "axial view through the great room", "emerald garden", "wellness court", "aerial of the axis"],
 walk=["LS-ENTRY", "LS-GATE", "LS-GAL", "LS-GREAT", "LS-KIT", "LS-WEL", "LS-PRI"],
 site={"bench_min_ac": 3.5, "slope_max_pct": 6, "orientation": "axis on a long flat bench; ceremonial garden visible from arrival", "water": "court basin"},
 acceptance=["procession reads clearly from arrival", "ceremonial garden works for gatherings", "symmetry stays warm and human-scaled"])

# ---------------------------------------------------------------- build, validate, emit
def stair_ok(ftf):
    n = math.ceil(ftf / .175); r = ftf / n; g = .29
    return dict(risers=n, riser_m=round(r, 4), going_m=g, blondel_m=round(2 * r + g, 3),
                ok=STANDARDS["stairs"]["riser_m"][0] <= r <= STANDARDS["stairs"]["riser_m"][1] and .62 <= 2 * r + g <= .65)

errors, packages = [], []
seen_parti = {}
for slug, d in E.items():
    seed = SEEDS[slug]
    if d["levels"] != seed["levels"]:
        errors.append(f"{slug}: levels {d['levels']} != seed {seed['levels']}")
    for p in seed["program"]:
        key = p.split()[0].lower()
        if not any(key in r["name"].lower() for r in d["rooms"]):
            errors.append(f"{slug}: seed program '{p}' missing from the room schedule")
    for m in seed["palette"]:
        if m not in d["palette"]:
            errors.append(f"{slug}: seed palette '{m}' dropped")
    net = sum(r["area_m2"] for r in d["rooms"])
    # Enclosed target follows from the schedule with Oak Sanctuary's measured ratio of enclosed area
    # to named-room area (1,115.03 / 947.63 = 1.177, V35-C program.json): walls, unassigned
    # circulation, shafts. The first-pass hand targets were 1.5-1.8x the schedule and were dropped.
    gross_factor = OAK_FACTOR
    d["target_m2"] = int(round(net * gross_factor / 10) * 10)
    key = (d["typology"], d["roof"].split(",")[0].split(":")[0], tuple(sorted(d["palette"][:3])))
    if key in seen_parti:
        errors.append(f"{slug}: same typology/roof/palette as {seen_parti[key]}")
    seen_parti[key] = slug
    ground_suite = any(r["zone"] == "private" and r["level"] == "ground" and "bath" not in r["name"].lower() for r in d["rooms"])
    if not ground_suite:
        errors.append(f"{slug}: no ground-level bedroom suite on the step-free route")
    for rid in d["walk"]:
        if rid not in {r["id"] for r in d["rooms"]}:
            errors.append(f"{slug}: walkthrough room {rid} not scheduled")
    W, D = d["massing"]["envelope_m"]
    ground_gross = sum(r["area_m2"] for r in d["rooms"] if r["level"] == "ground") * OAK_FACTOR
    if not .15 <= ground_gross / (W * D) <= .85:
        errors.append(f"{slug}: ground gross {ground_gross:.0f} m2 vs envelope {W}x{D} m -> coverage {ground_gross / (W * D):.2f} outside 0.15-0.85")
    stair = stair_ok(d["ftf_m"]) if d["levels"] == 2 else None
    if stair and not stair["ok"]:
        errors.append(f"{slug}: stair rule fails {stair}")
    by_level = {}
    for r in d["rooms"]:
        by_level[r["level"]] = by_level.get(r["level"], 0) + r["area_m2"]
    packages.append({
        "id": f"bm-estate/{slug}", "name": seed["name"], "source_seed": "models/estate-grammar/estate_families.json @ 8b6dc4b",
        "status": "concept proposal for internal review; unassigned (no parcel, no Worlds/game identity); founder approval NOT obtained",
        "design_language": {"typology": d["typology"], "tagline": d["tagline"], "signature_moments": d["signature"], "roof": d["roof"],
                            "palette": d["palette"], "seed_layout_rows": seed["layout_rows"]},
        "conceptual_dimensions": {"target_enclosed_m2": d["target_m2"], "target_enclosed_ft2": round(d["target_m2"] / .09290304),
                                  "levels": d["levels"], "floor_to_floor_m": d["ftf_m"], "ceiling_range_m": d["ceiling_m"], **d["massing"],
                                  "net_room_area_m2": net, "walls_and_circulation_factor": round(gross_factor, 3),
                                  "net_by_level_m2": by_level, "basis": "net room schedule x Oak measured enclosed/named-room ratio; proposed, unapproved"},
        "room_schedule": d["rooms"],
        "openings_and_circulation": {**d["openings"], "stair": stair, "step_free_route": STANDARDS["step_free"],
                                     "lift": "1.6 x 1.6 m shaft reserved" if d["levels"] == 2 else None},
        "interiors_and_furnishing": d["interiors"],
        "materials": {m: {"base_color": MAT[m][0], "roughness": MAT[m][1], "metallic": MAT[m][2], "spec": MAT[m][3]} for m in d["palette"]},
        "landscape": d["landscape"],
        "resilience": {"fire": STANDARDS["fire_resilience_objectives"], "seismic": STANDARDS["seismic_objectives"], "validation": STANDARDS["validation"]},
        "pipeline": {"collections": ["Enclosed floors", "Architecture", "Interiors", "Landscape", "Blocking geometry"],
                     "component_tags_required": ["room", "door", "window", "stair" if d["levels"] == 2 else None, "guard", "fireplace", "joinery", "pool" if "water" in json.dumps(d["landscape"]).lower() or "pool" in json.dumps(d["rooms"]).lower() else None],
                     "cameras": [{"id": f"{slug}--cam-{i + 1:02d}", "intent": c} for i, c in enumerate(d["cameras"])],
                     "walkthrough": {"rooms": d["walk"], "speed_m_s": 1.1, "eye_height_m": 1.65},
                     "collision_and_accessibility": STANDARDS["collision"], "navigation_agent": STANDARDS["navigation_agent"]},
        "placement": {**d["site"], "assumptions": "synthetic local frame; any parcel placement requires owner approval, survey, geotechnical and VCFD review",
                      "constraints": ["below ridgeline / skyline", "outside 30 m stream and wetland buffers and the 100-yr floodplain", "oak protected zones avoided", "two-way fire access and turnaround"]},
        "visual_acceptance_criteria": ["reads as its own family, never as a variation of Oak Sanctuary or another estate", "human scale at entry and in every room (furniture at true size)",
                                       "material palette as specified; no default grey or untextured surfaces", "indoor-outdoor transitions visible in at least two camera stations",
                                       "landscape planted per palette, oaks intact", "no floating, intersecting or clipped geometry in camera views"] + d["acceptance"],
    })

doc = {"schema": "bm-estate-design/1", "revision": "V41-A", "standards": STANDARDS, "estates": packages,
       "distinctness_matrix": [{"id": p["id"], "typology": p["design_language"]["typology"], "levels": p["conceptual_dimensions"]["levels"],
                                "roof": p["design_language"]["roof"].split(",")[0], "primary_material": p["design_language"]["palette"][0],
                                "water": p["landscape"]["water"].split(";")[0], "target_m2": p["conceptual_dimensions"]["target_enclosed_m2"]} for p in packages],
       "oak_reference": {"id": "bm-estate/oak-sanctuary", "typology": "crescent around a natural swimming pond with a vaulted elliptical great room", "levels": 2, "target_m2": 1114.84}}
if errors:
    print("\n".join(errors)); sys.exit(1)
(OUT / "estate_designs_v41.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")

# grammar sheet: the nine seed layout grids, coloured by the room each letter maps to in order
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 3, figsize=(12, 12))
    cols = ["#d9c7a7", "#b8a07a", "#8fa58b", "#c9b37e", "#a88e6e", "#9fb3b5", "#d0a98a", "#b7b7a0", "#c2b9a8"]
    for ax, p in zip(axs.flat, packages):
        rows = p["design_language"]["seed_layout_rows"]
        letters = sorted({c for row in rows for c in row if c != "."})
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == ".": continue
                ax.add_patch(plt.Rectangle((x, -y), 1, 1, fc=cols[letters.index(c) % len(cols)], ec="white", lw=1.5))
                ax.text(x + .5, -y + .5, c, ha="center", va="center", fontsize=9, color="#333")
        ax.set_xlim(0, max(map(len, rows))); ax.set_ylim(-len(rows) + 1, 1); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(f"{p['name']}\n{p['design_language']['typology']} · {p['conceptual_dimensions']['target_enclosed_m2']} m²", fontsize=9)
    fig.suptitle("V41-A Founders Estate families — seed layout grammar (8b6dc4b) and assigned typology", fontsize=11)
    fig.tight_layout(); fig.savefig(OUT / "estate_grammar_sheet.png", dpi=110)
except ImportError:
    pass
print(f"ok: {len(packages)} estate packages; total proposed {sum(p['conceptual_dimensions']['target_enclosed_m2'] for p in packages)} m2")
