"""PBR material creation, assignment and real-world texture scale (runs inside Blender)."""
from __future__ import annotations

import re

import bpy

# Physically plausible starting values; projects override per residence identity.
LIBRARY = {
    "limestone": {"base": (0.72, 0.66, 0.56), "roughness": 0.78, "scale_m": 0.6},
    "travertine": {"base": (0.78, 0.71, 0.6), "roughness": 0.55, "scale_m": 0.8},
    "white-oak": {"base": (0.46, 0.31, 0.18), "roughness": 0.5, "scale_m": 1.2},
    "smoked-oak": {"base": (0.22, 0.14, 0.08), "roughness": 0.45, "scale_m": 1.2},
    "lime-plaster": {"base": (0.86, 0.82, 0.74), "roughness": 0.85, "scale_m": 2.0},
    "dark-bronze": {"base": (0.17, 0.12, 0.08), "roughness": 0.35, "metallic": 1.0},
    "copper": {"base": (0.72, 0.43, 0.29), "roughness": 0.3, "metallic": 1.0},
    "low-iron-glass": {"base": (0.97, 0.98, 0.98), "roughness": 0.0, "transmission": 1.0, "ior": 1.52},
    "pond-water": {"base": (0.05, 0.22, 0.2), "roughness": 0.03, "transmission": 0.9, "ior": 1.333},
    "linen": {"base": (0.78, 0.74, 0.66), "roughness": 0.9, "sheen": 0.4},
}


def pbr(name, base=(0.8, 0.8, 0.8), roughness=0.5, metallic=0.0, transmission=0.0, ior=1.45,
        sheen=0.0, emission=None, emission_strength=0.0, scale_m=None, replace=False):
    """Create (or return) a Principled BSDF material; never overwrites an existing one unless asked."""
    mat = bpy.data.materials.get(name)
    if mat and not replace:
        return mat
    mat = mat or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Sheen Weight"].default_value = sheen
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = (*base, 1)
    if scale_m:
        mat["bm_texture_scale_m"] = scale_m
    return mat


def from_library(key, name=None, **overrides):
    spec = dict(LIBRARY[key])
    spec.update(overrides)
    return pbr(name or key, **spec)


def assign(rules: dict[str, "bpy.types.Material"], objects=None, only_empty=True) -> dict:
    """Assign materials by object-name regex. By default fills empty/missing slots only."""
    objects = objects or [o for o in bpy.context.scene.objects if o.type == "MESH"]
    done = {}
    compiled = [(re.compile(p), m) for p, m in rules.items()]
    for obj in objects:
        for pattern, mat in compiled:
            if not pattern.search(obj.name):
                continue
            slots = obj.data.materials
            if not slots:
                slots.append(mat)
            elif not only_empty:
                for i in range(len(slots)):
                    slots[i] = mat
            else:
                for i in range(len(slots)):
                    if slots[i] is None:
                        slots[i] = mat
            done.setdefault(mat.name, []).append(obj.name)
            break
    return done


def world_scale_mapping(mat, scale_m=None):
    """Drive every image/procedural texture in `mat` from object-space coordinates divided
    by a real-world tile size, so a 0.6 m stone course stays 0.6 m regardless of UVs."""
    scale_m = scale_m or mat.get("bm_texture_scale_m")
    if not scale_m or not mat.node_tree:
        return False
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    coords = nodes.get("BM texture coordinates") or nodes.new("ShaderNodeTexCoord")
    coords.name = "BM texture coordinates"
    mapping = nodes.get("BM real-world scale") or nodes.new("ShaderNodeMapping")
    mapping.name = "BM real-world scale"
    mapping.inputs["Scale"].default_value = (1 / scale_m,) * 3
    if not mapping.inputs["Vector"].is_linked:
        links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    changed = False
    for node in nodes:
        if node.bl_idname.startswith("ShaderNodeTex") and node.bl_idname != "ShaderNodeTexCoord" and "Vector" in node.inputs:
            if not node.inputs["Vector"].is_linked:
                links.new(mapping.outputs["Vector"], node.inputs["Vector"])
                changed = True
            if node.bl_idname == "ShaderNodeTexImage":
                node.projection = "BOX"
                node.projection_blend = 0.2
    mat["bm_texture_scale_m"] = scale_m
    return changed


def clay_override(name="BM clay", albedo=0.6):
    return pbr(name, base=(albedo,) * 3, roughness=0.7, replace=True)
