"""Build Blender node materials from the specifications in bmprod/pbr.py (runs inside Blender).

The conversion decisions live in bmprod/pbr.py (pure Python, unit-tested); this module only
executes them with nodes that exist in Blender 4.x and 5.x. Socket names differ across
versions, so inputs are set through `_set`, which tries the 4.x name and older aliases.
"""
from __future__ import annotations

import math

import bpy


def _set(node, names, value):
    for name in ([names] if isinstance(names, str) else names):
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return True
    return False


def _new(nodes, *idnames):
    last = None
    for idname in idnames:
        try:
            return nodes.new(idname)
        except RuntimeError as exc:
            last = exc
    raise last


def _ramp(nodes, dark, light, mid=None):
    ramp = nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (*dark, 1)
    els[1].position, els[1].color = 1.0, (*light, 1)
    if mid:
        e = els.new(mid[0])
        e.color = (*mid[1], 1)
    return ramp


def _coords(nodes, links, kind, scale_m):
    tc = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    s = 1.0 / max(scale_m, 1e-3)
    mapping.inputs["Scale"].default_value = (s, s, s)
    links.new(tc.outputs["UV" if kind == "uv" else "Object"], mapping.inputs["Vector"])
    return mapping.outputs["Vector"], tc


def _pattern(nodes, links, spec):
    """Return (colour socket or None, height socket or None)."""
    pattern = spec["pattern"]
    base = spec["base_color"]
    if pattern == "flat":
        return None, None
    S = spec["pattern_scale_m"]
    shade = lambda k: tuple(min(1.0, c * k) for c in base)
    if pattern.startswith("brick"):
        vec, _ = _coords(nodes, links, "uv", S)
        tex = nodes.new("ShaderNodeTexBrick")
        links.new(vec, tex.inputs["Vector"])
        row = {"brick": 0.34, "brick-tiles": 0.6, "brick-stacked": 0.09}[pattern]
        width = {"brick": 0.8, "brick-tiles": 0.6, "brick-stacked": 0.7}[pattern]
        _set(tex, "Scale", 1.0)
        _set(tex, "Row Height", row)
        _set(tex, "Brick Width", width)
        _set(tex, "Mortar Size", 0.012 if pattern == "brick" else 0.004)
        _set(tex, "Color1", (1, 1, 1, 1))
        _set(tex, "Color2", (0.7, 0.7, 0.7, 1))
        _set(tex, "Mortar", (0, 0, 0, 1))
        ramp = _ramp(nodes, (0.36, 0.32, 0.27), shade(1.12), (0.55, shade(0.8)))
        links.new(tex.outputs["Color"], ramp.inputs["Fac"])
        return ramp.outputs["Color"], tex.outputs["Fac"]
    if pattern.startswith("wave"):
        vec, _ = _coords(nodes, links, "uv", S)
        tex = nodes.new("ShaderNodeTexWave")
        links.new(vec, tex.inputs["Vector"])
        tex.wave_type = "BANDS"
        try:
            tex.bands_direction = "Y" if pattern in ("wave-boards", "wave-slats") else "X"
        except (AttributeError, TypeError):
            pass
        freq = {"wave-boards": 1 / 0.19, "wave-slats": 1 / 0.12, "wave-weave": 40.0, "wave-bark": 6.0}[pattern]
        # Blender bands: period 2*pi/20 at Scale 1 (svm_wave), so Scale = period_target^-1 * pi/10
        _set(tex, "Scale", freq * math.pi / 10)
        _set(tex, "Distortion", 4.0 if pattern == "wave-bark" else 1.2)
        _set(tex, "Detail", 3.0)
        ramp = _ramp(nodes, shade(0.72), shade(1.1))
        links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        return ramp.outputs["Color"], tex.outputs["Fac"]
    if pattern == "voronoi":
        vec, _ = _coords(nodes, links, "uv", S * 0.15)
        tex = nodes.new("ShaderNodeTexVoronoi")
        links.new(vec, tex.inputs["Vector"])
        ramp = _ramp(nodes, shade(0.7), shade(1.15))
        links.new(tex.outputs["Distance"], ramp.inputs["Fac"])
        return ramp.outputs["Color"], tex.outputs["Distance"]
    # noise family
    vec, _ = _coords(nodes, links, "object", S)
    tex = nodes.new("ShaderNodeTexNoise")
    links.new(vec, tex.inputs["Vector"])
    _set(tex, "Scale", {"noise-rock": 3.0, "noise-meadow": 0.35}.get(pattern, 0.9))
    _set(tex, "Detail", 6.0)
    if pattern == "noise-meadow":
        ramp = _ramp(nodes, (0.25, 0.30, 0.12), shade(1.25))
    else:
        ramp = _ramp(nodes, shade(0.82), shade(1.14))
    links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    return ramp.outputs["Color"], tex.outputs["Fac"]


def _math(nodes, links, op, a, b=None, value=None):
    node = nodes.new("ShaderNodeMath")
    node.operation = op
    if isinstance(a, (int, float)):
        node.inputs[0].default_value = a
    else:
        links.new(a, node.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            node.inputs[1].default_value = b
        else:
            links.new(b, node.inputs[1])
    return node.outputs[0]


def _alpha(nodes, links, spec):
    a = spec.get("alpha") or {}
    mode = a.get("mode", "none")
    if mode == "none":
        return None
    tc = nodes.new("ShaderNodeTexCoord")
    if mode == "lattice":  # exact pt.c alpha_pass(): |sin(u*pi*34)| < .5 or |sin((v+u*.5)*pi*22)| < .38
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(tc.outputs["UV"], sep.inputs[0])
        u, v = sep.outputs[0], sep.outputs[1]
        gu = _math(nodes, links, "ABSOLUTE", _math(nodes, links, "SINE", _math(nodes, links, "MULTIPLY", u, math.pi * a["u_freq"])))
        vv = _math(nodes, links, "ADD", v, _math(nodes, links, "MULTIPLY", u, 0.5))
        gv = _math(nodes, links, "ABSOLUTE", _math(nodes, links, "SINE", _math(nodes, links, "MULTIPLY", vv, math.pi * a["v_freq"])))
        return _math(nodes, links, "MAXIMUM", _math(nodes, links, "LESS_THAN", gu, a["u_threshold"]),
                     _math(nodes, links, "LESS_THAN", gv, a["v_threshold"]))
    vor = nodes.new("ShaderNodeTexVoronoi")
    links.new(tc.outputs["UV"], vor.inputs["Vector"])
    _set(vor, "Scale", 4.0)
    return _math(nodes, links, "LESS_THAN", vor.outputs["Distance"], 0.32)


def build(spec: dict, provenance: dict | None = None):
    """Create (or rebuild) the material named spec['name'] and return it."""
    mat = bpy.data.materials.get(spec["name"]) or bpy.data.materials.new(spec["name"])
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    model = spec["model"]
    mat.diffuse_color = (*[min(1, c) for c in spec["base_color"]], 1)
    if model == "emissive":
        em = nodes.new("ShaderNodeEmission")
        _set(em, "Color", (*spec["emission_color"], 1))
        _set(em, "Strength", spec["emission_strength"])
        links.new(em.outputs[0], out.inputs["Surface"])
    elif model == "thin-glass":
        fres = nodes.new("ShaderNodeFresnel")
        _set(fres, "IOR", spec["ior"])
        gloss = _new(nodes, "ShaderNodeBsdfGlossy", "ShaderNodeBsdfAnisotropic")
        _set(gloss, "Roughness", 0.0)
        clear = nodes.new("ShaderNodeBsdfTransparent")
        _set(clear, "Color", (*spec["transparent_tint"], 1))
        mix = nodes.new("ShaderNodeMixShader")
        links.new(fres.outputs[0], mix.inputs[0])
        links.new(clear.outputs[0], mix.inputs[1])
        links.new(gloss.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        _set(bsdf, "Base Color", (*spec["base_color"], 1))
        _set(bsdf, "Roughness", spec["roughness"])
        _set(bsdf, "Metallic", spec["metallic"])
        color, height = _pattern(nodes, links, spec)
        if color is not None:
            links.new(color, bsdf.inputs["Base Color"])
        if height is not None and spec.get("bump_strength"):
            bump = nodes.new("ShaderNodeBump")
            _set(bump, "Strength", spec["bump_strength"])
            _set(bump, "Distance", 0.01)
            links.new(height, bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        surface = bsdf.outputs[0]
        if model == "water":
            _set(bsdf, ["Transmission Weight", "Transmission"], spec["transmission"])
            _set(bsdf, "IOR", spec["ior"])
            ripple = nodes.new("ShaderNodeTexNoise")
            _set(ripple, "Scale", 2.5)
            bump = nodes.new("ShaderNodeBump")
            _set(bump, "Strength", spec["ripple_bump"])
            links.new(ripple.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            vol = nodes.new("ShaderNodeVolumeAbsorption")
            _set(vol, "Color", (*spec["volume_absorption"]["color"], 1))
            _set(vol, "Density", spec["volume_absorption"]["density"])
            links.new(vol.outputs[0], out.inputs["Volume"])
        if model == "foliage":
            alpha = _alpha(nodes, links, spec)
            if alpha is not None:
                links.new(alpha, bsdf.inputs["Alpha"])
                for attr, value in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
                    try:
                        setattr(mat, attr, value)
                        break
                    except (AttributeError, TypeError):
                        continue
            if spec.get("translucency"):
                tr = nodes.new("ShaderNodeBsdfTranslucent")
                _set(tr, "Color", (*[c * 0.9 for c in spec["base_color"]], 1))
                mix = nodes.new("ShaderNodeMixShader")
                mix.inputs[0].default_value = spec["translucency"]
                links.new(surface, mix.inputs[1])
                links.new(tr.outputs[0], mix.inputs[2])
                surface = mix.outputs[0]
        links.new(surface, out.inputs["Surface"])
    mat["bm_source_material"] = spec["source"]
    mat["bm_conversion"] = {"model": model, "pattern": spec["pattern"], "approximations": spec["approximations"]}
    if provenance:
        mat["bm_provenance"] = provenance
    return mat
