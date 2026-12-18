"""Conversion of the V34-ARCH procedural material table (mats.txt, read by pt.c) into
Blender Principled-BSDF node specifications.

Pure Python, no Blender: the Blender stage (bmtk/stages/import_organic.py) only executes the
node specification produced here, so the conversion itself is unit-tested and recorded in the
build plan. Every converted material keeps its source row, the pt.c shading model it came from
and a list of approximations, so nothing about the conversion is implicit.

mats.txt row: type tex r g b rough metal er eg eb scale bump aux  # name
  type 0 principled, 1 thin glass, 2 water, 3 emissive, 4 foliage/alpha-tested, 5 bark-like
  tex  procedural pattern id (pt.c texture(): 1 stone ... 15 rug), metric UVs scaled by `scale`
"""
from __future__ import annotations

import re

# pt.c texture() ids -> Blender procedural approximation (node recipe name, notes)
PATTERNS = {
    0: ("flat", "uniform colour"),
    1: ("brick", "coursed stone: Brick texture rows 0.34 m x scale, mortar 0.36/0.32/0.27, Noise tint"),
    2: ("noise", "lime plaster: low-frequency Noise tint, fine bump"),
    3: ("wave-boards", "oak boards 0.19 m x scale along U: Wave bands + Noise grain"),
    4: ("noise-meadow", "meadow/sedum: Noise mix golden-dry to green"),
    5: ("brick-tiles", "travertine tiles: Brick texture, thin joints"),
    6: ("noise-rock", "boulder: multi-octave Noise"),
    7: ("voronoi", "gravel: Voronoi cells"),
    8: ("wave-weave", "woven textile: fine Wave"),
    9: ("wave-slats", "cedar soffit slats along U: Wave bands"),
    10: ("wave-bark", "bark: vertical Wave + Noise"),
    11: ("voronoi", "pond bed: Voronoi stones"),
    12: ("brick-stacked", "stacked thin stone: Brick texture, low rows"),
    13: ("flat", "rattan colour; lattice cut-out handled by alpha"),
    14: ("noise", "distant chaparral hills: Noise tint"),
    15: ("noise", "wool rug: fine Noise speckle"),
}
TYPES = {0: "principled", 1: "thin-glass", 2: "water", 3: "emissive", 4: "foliage", 5: "principled"}
# pt.c water: Beer-Lambert sigma_a = (1.7, 0.55, 0.55) per metre (pt.c lines ~504 and ~591).
WATER_SIGMA_A = (1.7, 0.55, 0.55)


def parse_mats(text: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        body, _, name = line.partition("#")
        vals = body.split()
        if len(vals) != 13:
            raise ValueError(f"mats.txt row has {len(vals)} values, expected 13: {line!r}")
        t, tex = int(vals[0]), int(vals[1])
        f = [float(v) for v in vals[2:]]
        rows.append({"index": len(rows), "name": name.strip(), "type": t, "tex": tex, "base": f[0:3], "rough": f[3],
                     "metal": f[4], "emit": f[5:8], "scale": f[8], "bump": f[9], "aux": f[10], "source_row": line.strip()})
    return rows


def blender_name(row: dict) -> str:
    """Stable, readable Blender material name that keeps the architectural identity."""
    return f"V34 | {row['name']}"


def obj_material_name(row: dict) -> str:
    """Name build_oak_v34.py --obj writes for this row (usemtl), for crosswalking the OBJ."""
    return "m%02d_%s" % (row["index"], row["name"].replace(" ", "_").replace("|", ""))


def convert(row: dict) -> dict:
    """Node specification for one material. Keys are consumed by bmtk/pbr_build.py."""
    kind = TYPES.get(row["type"])
    if kind is None:
        raise ValueError(f"unknown pt.c material type {row['type']} for {row['name']}")
    pattern, pattern_note = PATTERNS.get(row["tex"], ("flat", "unknown pattern id; flat colour"))
    approximations = []
    spec = {"name": blender_name(row), "model": kind, "base_color": list(row["base"]), "roughness": row["rough"],
            "metallic": row["metal"], "pattern": pattern, "pattern_scale_m": row["scale"] or 1.0,
            "bump_strength": min(1.0, 0.25 * row["bump"]) if row["bump"] > 0 else 0.0,
            "source": {"mats_index": row["index"], "pt_type": row["type"], "pt_tex": row["tex"], "row": row["source_row"],
                       "obj_material": obj_material_name(row)}}
    if pattern != "flat":
        approximations.append(f"pattern: {pattern_note} (pt.c procedural re-expressed with Blender texture nodes; not pixel-identical)")
    if kind == "thin-glass":
        spec.update(ior=1.52, roughness=0.0, metallic=0.0, transparent_tint=list(row["base"]))
        approximations.append("thin glass: Fresnel(1.52) mix of Glossy and tinted Transparent BSDF on single-sheet panes, as pt.c thin glass")
    elif kind == "water":
        sigma = WATER_SIGMA_A
        density = max(sigma)
        spec.update(ior=1.333, roughness=0.02, transmission=1.0, base_color=[1.0, 1.0, 1.0],
                    volume_absorption={"density": density, "color": [round(1 - s / density, 4) for s in sigma]},
                    ripple_bump=0.15)
        approximations.append("water: Principled transmission IOR 1.333 + Volume Absorption equal to pt.c sigma_a (1.7, 0.55, 0.55)/m; ripples are a Noise bump")
    elif kind == "emissive":
        peak = max(row["emit"]) or 1.0
        spec.update(emission_color=[round(c / peak, 4) for c in row["emit"]], emission_strength=peak, base_color=[0, 0, 0])
        approximations.append("emission strength copied from pt.c relative units; needs exposure review against the Cycles sun")
    elif kind == "foliage":
        lattice = row["aux"] > 1.5
        spec.update(translucency=0.0 if lattice else 0.3,
                    alpha={"mode": "lattice" if lattice else ("leaf-voronoi" if row["aux"] > 0 else "none"),
                           "u_freq": 34.0, "v_freq": 22.0, "u_threshold": 0.5, "v_threshold": 0.38})
        if lattice:
            approximations.append("woven lattice alpha reproduced exactly with Math nodes from pt.c alpha_pass()")
        elif row["aux"] > 0:
            approximations.append("leaf alpha: pt.c hashes 5 lobed leaves per card by triangle index; Blender uses a Voronoi leaf mask on the same UVs")
        else:
            approximations.append("grass blades: opaque cards with 30% translucency (pt.c foliage path)")
    if row["metal"] > 0.5:
        spec["metallic"] = 1.0 if row["metal"] >= 0.8 else row["metal"]
    spec["approximations"] = approximations
    return spec


def convert_all(text: str) -> list[dict]:
    return [convert(r) for r in parse_mats(text)]


# -- collections / component organisation ----------------------------------------------------
COLLECTION_RULES = [
    (r"(?i)enclosed floor", ["Enclosed floors", "Architecture"]),
    (r"(?i)^landscape \| pond water", ["Landscape", "Water"]),
    (r"(?i)^landscape", ["Landscape"]),
    (r"(?i)furniture|furnishing|potted|^interior \|", ["Interiors"]),
    (r"(?i).", ["Architecture"]),
]


def display_name(obj_name: str) -> str:
    """build_oak_v34.py writes groups with spaces replaced by underscores; restore them."""
    return obj_name.replace("_", " ")


def collections_for(group: str) -> list[str]:
    for pattern, colls in COLLECTION_RULES:
        if re.search(pattern, group):
            return colls
    return ["Architecture"]


def component(group: str) -> str:
    """Component sub-collection: the text before ' | ' (e.g. 'Great room'), else the group."""
    return group.split(" | ")[0].strip()
