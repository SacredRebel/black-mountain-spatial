"""Build the synthetic Majestic Studios architectural study in Blender 4.3."""
import itertools
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
SCENE = bpy.context.scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
SCENE.unit_settings.system = "METRIC"
SCENE.unit_settings.length_unit = "METERS"
SCENE["study"] = "Synthetic local study. No geographic placement or production approval."
SCENE["coordinate_contract"] = "Blender (east, north, up) to glTF (east, up, south). Ground datum is 0 m."
random.seed(21)

def collection(name):
    group = bpy.data.collections.new(name)
    SCENE.collection.children.link(group)
    return group

shell = collection("01 | Architectural shell")
front = collection("02 | Forecourt and landscape")
production = collection("03 | Production wing")
stage = collection("04 | Soundstage and LED volume")
lights = collection("05 | Lighting and cameras")
fine = collection("06 | Fine detailing")
collisions = collection("07 | Collision proxies")
visual_groups = [shell, front, production, stage, fine]
blockers = []

def relocate(obj, group):
    for current in list(obj.users_collection):
        current.objects.unlink(obj)
    group.objects.link(obj)
    return obj

def material(name, color, roughness=.5, metal=0, emission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Roughness"].default_value = roughness
    node.inputs["Metallic"].default_value = metal
    if emission:
        node.inputs["Emission Color"].default_value = (*color, 1)
        node.inputs["Emission Strength"].default_value = emission
    mat.diffuse_color = (*color, 1)
    return mat

def grain(mat, scale, strength, stretch=(1, 1, 1)):
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    vector = nodes.new("ShaderNodeVectorMath")
    vector.operation = "MULTIPLY"
    vector.inputs[1].default_value = stretch
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = .045
    links.new(coordinates.outputs["Object"], vector.inputs[0])
    links.new(vector.outputs[0], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], nodes.get("Principled BSDF").inputs["Normal"])

def surface_variation(mat, color, noise_scale, contrast, stretch=(1, 1, 1)):
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    vector = nodes.new("ShaderNodeVectorMath")
    vector.operation = "MULTIPLY"
    vector.inputs[1].default_value = stretch
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 3.5
    ramp = nodes.new("ShaderNodeValToRGB")
    for element, location, factor in zip(ramp.color_ramp.elements, (.18, .82), (1 - contrast, 1 + contrast)):
        element.position = location
        element.color = (*[channel * factor for channel in color], 1)
    links.new(coordinates.outputs["Object"], vector.inputs[0])
    links.new(vector.outputs[0], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])

limestone = material("Warm limestone", (.59, .50, .36), .69)
stone_shades = [material(f"Limestone | Quarry tone {i+1}", color, .64 + i*.045) for i,color in enumerate(
    ((.50,.414,.302),(.565,.474,.347),(.62,.529,.399)))]
mortar = material("Limestone recessed joints", (.149, .111, .074), .91)
travertine = material("Honed travertine", (.34, .28, .185), .46)
oak = material("Smoked natural oak", (.285, .143, .065), .43)
dark = material("Graphite acoustic felt", (.023, .030, .035), .92)
metal = material("Bronze anodized aluminum", (.31, .15, .068), .37, .68)
black = material("Powder-coated steel", (.035, .045, .053), .34, .5)
concrete = material("Soundstage polished concrete", (.129, .147, .145), .38)
grass = material("Low meadow planting", (.085, .149, .061), .84)
soil = material("Earth and mulch", (.076, .047, .023), .94)
green = [material("Laurel canopy " + str(i), color, .87) for i, color in enumerate(
    ((.028, .068, .024), (.043, .112, .033), (.072, .159, .046)))]
white = material("Warm linen and gypsum", (.73, .65, .50), .78)
cloth = material("Olive upholstery", (.085, .153, .116), .92)
red = material("Oxide upholstery", (.28, .076, .045), .79)
amber = material("Warm architectural luminaires", (1, .54, .20), .34, emission=3)
soft = material("Neutral production luminaires", (.68, .87, 1), .36, emission=2)
display = material("Video control screens", (.031, .305, .39), .4, emission=1.05)
glass = material("Neutral smoke glass", (.30, .44, .49), .11)
glass_node = glass.node_tree.nodes.get("Principled BSDF")
glass_node.inputs["Alpha"].default_value = .27
glass_node.inputs["Transmission Weight"].default_value = .45
glass.surface_render_method = "DITHERED"
glass.diffuse_color = (.37, .49, .52, .27)
glass.use_transparency_overlap = False
for mat, scale, strength in [(limestone, 18, .3), (travertine, 27, .18), (concrete, 55, .15),
                             (grass, 22, .37), (dark, 125, .2)]:
    grain(mat, scale, strength)
grain(oak, 6, .26, (3.2, .08, 5))
surface_variation(oak, (.285,.143,.065), 13, .32, (2.3,.11,5))
surface_variation(limestone, (.59,.5,.36), 6, .19)
surface_variation(concrete, (.129,.147,.145), 2.8, .29)
surface_variation(travertine, (.34,.28,.185), 10, .28, (1.1,.5,3.5))
for mat in stone_shades:
    grain(mat, 42, .25)
    surface_variation(mat, tuple(mat.diffuse_color[:3]), 7, .17, (1, 1, 2))

def cube(name, xyz, size, mat, group, bevel=0):
    x, y, z = (s / 2 for s in size)
    vertices = list(itertools.product((-x, x), (-y, y), (-z, z)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
                                   (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    obj.location = xyz
    if mat:
        mesh.materials.append(mat)
    # V40: never bevel more than 45% of the thinnest dimension; wider bevels collapse thin
    # displays and markers into degenerate faces (same clamp as V35-C build_oak.py).
    bevel = min(bevel, .45 * min(size)) if bevel else 0
    if bevel:
        mod = obj.modifiers.new("Edge radius", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return obj

def solid(name, xyz, size, mat, group=shell, bevel=.025):
    obj = cube(name, xyz, size, mat, group, bevel)
    blockers.append((name, xyz, size))
    return obj

def wall_x(name, x1, x2, y, height, mat, width=.36, group=shell):
    return solid(name, ((x1 + x2) / 2, y, height / 2), (x2 - x1, width, height), mat, group)

def wall_y(name, x, y1, y2, height, mat, width=.36, group=shell):
    return solid(name, (x, (y1 + y2) / 2, height / 2), (width, y2 - y1, height), mat, group)

def cylinder(name, xyz, radius, depth, mat, group, vertices=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=xyz)
    obj = relocate(bpy.context.object, group)
    obj.name = name
    obj.data.materials.append(mat)
    return obj

def sphere(name, xyz, scale, mat, group, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=xyz)
    obj = relocate(bpy.context.object, group)
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def bar(name, start, end, thickness, mat, group):
    midpoint = (Vector(start) + Vector(end)) / 2
    direction = Vector(end) - Vector(start)
    obj = cube(name, midpoint, (thickness, thickness, direction.length), mat, group)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    return obj

def label(body, xyz, size, mat, group, align="LEFT"):
    font = bpy.data.curves.new(body, "FONT")
    font.body = body
    font.size = size
    font.align_x = align
    font.space_character = 1.18
    font.extrude = .013
    obj = bpy.data.objects.new(body, font)
    group.objects.link(obj)
    obj.location = xyz
    obj.rotation_euler = (math.pi / 2, 0, 0)
    font.materials.append(mat)
    return obj

def area(name, xyz, aim, watts, color, size, shape="DISK", size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = watts
    data.color = color
    data.shape = shape
    data.size = size
    if size_y:
        data.size_y = size_y
    obj = bpy.data.objects.new(name, data)
    lights.objects.link(obj)
    obj.location = xyz
    obj.rotation_euler = (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj

# Ground and structure are separate from any recorded terrain.
cube("Synthetic study ground", (0, 0, -.32), (52, 42, .44), grass, front)
cube("Visual slab and navigable site datum", (0, 0, -.13), (48, 36, .24), travertine, front, .045)
cube("Level stage slab", (-7.5, 0, -.075), (29, 30, .15), concrete, shell, .02)
cube("Level production floor", (14.5, 0, -.06), (15, 30, .12), limestone, shell, .02)
wall_x("Soundstage street wall", -22, 7, -15, 10, limestone)
wall_x("Soundstage rear wall", -22, 7, 15, 10, dark)
wall_y("Soundstage west wall", -22, -15, 15, 10, limestone)
wall_y("Stage wing partition south", 7, -15, -9.5, 10, dark)
wall_y("Stage wing partition north", 7, -6.5, 15, 10, dark)
cube("Stage door lintel", (7, -8, 6.4), (.52, 3, 7.2), dark, shell, .03)
wall_x("Production wing rear wall", 7, 22, 15, 4.7, limestone)
wall_y("Production wing east wall", 22, -15, 15, 4.7, limestone)
wall_x("Lobby street wall west", 7, 10.8, -15, 4.7, limestone)
wall_x("Lobby street wall east", 18.2, 22, -15, 4.7, limestone)
for a, b in [(10.8, 13.05), (15.95, 18.2)]:
    solid("Lobby glazing", ((a + b) / 2, -15, 1.65), (b - a, .14, 3.3), glass, shell)
    for edge in (a, b):
        cube("Glazing frame", (edge, -15, 1.65), (.09, .26, 3.3), black, shell)
cube("Framed entry head", (14.5, -15, 4.0), (7.6, .48, 1.40), oak, shell, .04)
cube("Soundstage roof", (-7.45, 0, 10.12), (29.8, 30.6, .34), black, shell, .055)
cube("Production roof", (14.5, 0, 4.81), (15.9, 30.8, .28), black, shell, .035)
cube("Production entry canopy", (14.5, -16.4, 3.68), (8.2, 3.0, .26), metal, shell, .04)
cube("Canopy light", (14.5, -16.65, 3.53), (7.6, .08, .025), amber, shell)
for x in (10.66, 18.34):
    solid("Canopy pier", (x, -17.45, 1.78), (.15, .15, 3.56), metal)

# V42: the 48 sun fins ran through the stone rainscreen panels and the signage frieze ran
# through the fins (239 of 322 intersecting pairs), and the fins hung 2 m above grade on
# nothing. The fins now stand 5 mm proud of the panel face on a cantilevered stone bearing
# lintel, rise to the cap recess, and the frieze and its lettering sit in front of them.
FIN_BACK, FIN_D = -15.237, .36
cube("Fin bearing lintel", (-7.65, FIN_BACK - FIN_D / 2, 1.925), (29.0, FIN_D, .15), limestone, shell, .02)
for i in range(48):
    x = -21.75 + i * .60
    cube("Deep limestone façade fin", (x, FIN_BACK - FIN_D / 2, (2.0 + 9.7135) / 2), (.19, FIN_D, 9.7135 - 2.0), limestone, shell, .045)
FRIEZE_Y = FIN_BACK - FIN_D - .005 - .115
cube("Bronze signage frieze", (-7.9, FRIEZE_Y, 5.34), (22.7, .23, 2.05), black, shell, .055)
label("MAJESTIC  STUDIOS", (-17.9, FRIEZE_Y - .15, 5.17), .91, white, shell)
label("S O U N D S T A G E   /   V I R T U A L   P R O D U C T I O N",
      (-17.8, FRIEZE_Y - .16, 4.77), .23, metal, shell)
label("PRODUCTION", (14.5, -15.27, 3.97), .35, white, shell, "CENTER")
for i in range(18):
    y = -14.6 + i * 1.68
    cube("West wall standing seam", (-22.205, y, 4.85), (.1, .085, 9.6), metal, fine, .02)

# The façade is assembled from staggered limestone rainscreen panels and vertical sun fins.
slab_board = .785
for row in range(5):
    z = .44 + row * .79
    start = -21.79 - (row % 2) * .96
    while start < 6.83:
        left, right = max(start, -21.82), min(6.83, start + 1.91)
        if right - left > .04:
            cube("Honed limestone face panel", ((left+right)/2,-15.207,z),
                 (right-left-.02,.05,slab_board-.013), random.choice(stone_shades), shell, .016)
        start += 1.93
cube("Recess under façade cap", (-7.44,-15.334,9.76), (29.23,.13,.093), mortar, shell)
cube("Bronze façade cap", (-7.44,-15.352,9.8065 + .0365), (29.35,.46,.073), metal, shell, .014)   # V42: on the recess, not sunk 13 mm into it
cube("Deep roof edge on studio front", (-7.44,-15.31,10.101), (29.8,.12,.36), black, shell, .021)
cube("Production wing shadow reveal", (14.5,-15.21,4.56), (15.3,.081,.096), mortar, shell)
for x in (11.48, 17.54):
    cube("Structural glazing mullion", (x,-15.103,1.65), (.065,.28,3.3), black, shell, .009)
for i in range(9):
    x = 10.95 + i*.89
    cube("Patinated canopy rib", (x,-16.54,3.553), (.07,2.56,.08), oak, fine, .011)
for x in (10.66, 18.34):
    cube("Bronze column shoe", (x,-17.45,.084), (.255,.255,.168), metal, front, .025)
for x in range(-21,24,3):
    cube("Saw cut in forecourt paving", (x,-16.49,-.006), (.016,2.77,.009), mortar, fine)
for y in (-14.57, -12.21, -9.85, -7.49, -5.13, -2.77, -.41, 1.95, 4.31, 6.67, 9.03, 11.39, 13.75):
    cube("Stage isolation joint", (-7.5,y,.001), (28.4,.014,.002), dark, fine)

# Walkable lobby, corridor, production and control rooms.
wall_y("Production corridor wall A", 12, -5.7, 3.8, 3.2, oak, .18, production)
# V41: the north suite (x 7.2-12, y 9-15) had no opening at all; a 1.0 m doorway from the corridor.
wall_y("Production corridor wall B", 12, 5.8, 10.6, 3.2, oak, .18, production)
wall_y("Production corridor wall B north", 12, 11.6, 15, 3.2, oak, .18, production)
cube("Edit suite door header", (12, 11.1, 2.85), (.18, 1.0, .70), oak, production, .02)
wall_y("Control room corridor wall A", 17, -5.7, -1.1, 3.2, oak, .18, production)
wall_y("Control room corridor wall B", 17, 1.1, 8, 3.2, oak, .18, production)
wall_x("Production suite separation", 7.2, 12, -5.7, 3.2, oak, .18, production)
wall_x("Control suite separation", 17, 21.8, -5.7, 3.2, oak, .18, production)
wall_x("Control suite north cap", 17, 21.8, 8, 3.2, oak, .18, production)
wall_x("Production studio north suite", 7.2, 12, 9, 3.2, oak, .18, production)
label("01  SOUNDSTAGE", (7.6, -5.83, 2.56), .25, white, production)
label("02  CONTROL", (17.25, -5.84, 2.56), .25, white, production)
for y in range(-13, 15, 2):
    cube("Corridor ceiling baffle", (14.5, y, 3.66), (4.55, .22, .29), oak, production, .022)
    cube("Baffle light", (14.5, y - .10, 3.50), (3.9, .045, .025), amber, production)
for y in (-10.3, -3, 3.5, 10):
    area("Production ceiling bounce", (14.3, y, 3.45), (14.3, y, 0), 195, (1, .75, .52), 2.4)
solid("Reception desk", (19.5, -11.8, .54), (3.0, 1.0, 1.08), oak, production, .08)
cube("Reception stone top", (19.5, -11.8, 1.08 + .0525), (3.12, 1.12, .105), travertine, production, .045)   # V42: on the desk
label("MAJESTIC", (19.48, -12.33, .61), .19, amber, production, "CENTER")
solid("Lobby sofa", (10.5, -11.4, .26), (2.0, .85, .52), cloth, production, .12)
cube("Lobby sofa upholstered back", (10.5, -11.08, .685), (2.03, .24, .33), cloth, production, .09)   # V42: on the seat (was sunk 0.215 m)
solid("Lobby stone coffee table", (10.5, -12.6, .21), (1.08, .49, .42), travertine, production, .055)
solid("Production conference table", (9.6, 1.2, .37), (1.25, 2.35, .74), oak, production, .06)
for y in (.52, 1.16, 1.82):
    for x in (8.62, 10.58):
        solid("Meeting chair seat", (x, y, .43), (.49, .49, .12), red, production, .055)
        cube("Meeting chair base", (x, y, .22), (.34, .34, .37), black, production, .03)
        cube("Meeting chair back", (x + (-.2 if x < 9 else .2), y, .73), (.10, .47, .48), red, production, .04)   # V42: on the seat top
for y in (2, 5):
    solid("Control desk", (19.5, y, .38), (3.5, 1.03, .76), oak, production, .055)
    for x in (18.35, 19.5, 20.65):
        cube("Control monitor backing", (x, y + .27, 1.18), (.80, .12, .43), black, production, .035)
        cube("Calibrated display geometry", (x, y + .204, 1.18), (.73, .016, .36), display, production, .014)
        cube("Monitor pedestal", (x, y + .27, .86), (.09, .09, .18), black, production)
        solid("Control operator seat", (x, y - 1.05, .45), (.51, .50, .52), cloth, production, .08)
for y in (.5, 4, 7):
    area("Control room neutral work light", (19.5, y, 3), (19.5, y, .1), 100, (.64, .82, 1), 1.5)

# Soundstage roof trusses and riser framing.
for y in (-12.5, -7.2, -1.9, 3.4, 8.7, 13.4):
    for z in (8.45, 9.16):
        bar("Overhead truss chord", (-21.8, y, z), (6.8, y, z), .16, black, stage)
    for i in range(14):
        x = -21.7 + i * 2.02
        z, z2 = (8.45, 9.16) if i % 2 == 0 else (9.16, 8.45)
        bar("Overhead truss diagonal", (x, y, z), (x + 2.02, y, z2), .095, metal, stage)
    for x in (-16.5, -8.2, 0):
        cube("Stage work light body", (x, y, 8.26), (1.45, .24, .16), black, stage, .025)
        cube("Stage work light emitter", (x, y, 8.17), (1.39, .18, .035), soft, stage)
    area("Stage overhead bounce", (-7.8, y, 8.12), (-7.8, y, 0), 380, (.73, .83, 1), 9, "RECTANGLE", .8)

# Acoustic absorption panels and services follow the main stage structure.
for x in (-20.6,-17.4,-14.2,-11.0,-7.8,-4.6,-1.4,1.8,5.0):
    cube("Wall absorption cassette", (x,14.72,5.80), (2.94,.14,4.70), black, stage, .055)
    for z in (3.66, 6.4, 8.03):
        cube("Absorber module rail", (x,14.624,z), (2.88,.046,.031), metal, fine, .005)
for y in (-11.7,-8.3,-4.9,-1.5,1.9,5.3,8.7,12.1):
    cube("Wing-wall acoustic banner", (-21.73,y,6.06), (.16,2.73,4.20), dark, stage, .07)
for x in (-18.6,-4.8):
    cube("Overhead cable tray", (x,0,7.72), (.28,28,.065), black, fine)
    for y in (-11.5,-6.5,-1.5,3.5,8.5,13.5):
        bar("Cable tray suspension", (x,y,7.7), (x,y,8.45), .032, metal, fine)
for y in (-9.51,-6.49):
    cube("Acoustic portal jamb", (6.98,y,1.41), (.63,.115,2.82), black, stage, .022)
    cube("Portal safety marker", (6.636,y,1.36), (.019,.065,2.35), amber, stage, .012)
cube("Acoustic portal frame head", (6.98,-8,2.825), (.63,3.09,.095), black, stage)

# The textured appearance of the LED concept is modeled on the panel surface.
palette = [
    material("LED | Deep reef", (.018, .091, .115), .42, emission=.85),
    material("LED | Ocean teal", (.024, .238, .268), .42, emission=.93),
    material("LED | Pale surf", (.12, .49, .44), .42, emission=1.04),
    material("LED | Horizon fog", (.30, .52, .44), .42, emission=1.08),
    material("LED | Amber skyline", (.77, .44, .22), .42, emission=1.07),
    material("LED | Sunset sky", (.44, .235, .147), .42, emission=1.0),
]
radius, center = 10.5, (-8.4, .75)
tiles, rows, panel_height = 36, 14, 5.85
for col in range(tiles):
    angle = -.99 + 1.98 * (col + .5) / tiles
    x = center[0] + radius * math.sin(angle)
    y = center[1] + radius * math.cos(angle)
    curve = math.sin(col * .33) + .55 * math.cos(col * .58)
    ridge = 2.8 * math.exp(-((col - 9) / 3.8) ** 2) + 2.1 * math.exp(-((col - 22) / 6) ** 2)
    for row in range(rows):
        if row < 3 + curve:
            color_index = 0 if row < 1 or (row + col) % 5 == 0 else 1
        elif row < 4.3 + curve + ridge:
            color_index = 2
        elif row < 7.7:
            color_index = 3
        elif row < 10.6 + .64 * math.cos(col * .19):
            color_index = 4
        else:
            color_index = 5
        panel = cube("Modular curved LED cabinet", (x, y, .16 + panel_height * (row + .5) / rows),
                     (radius * 1.98 / tiles - .010, .13, panel_height / rows - .011),
                     palette[color_index], stage)
        panel.rotation_euler.z = -angle
    if col % 4 == 0:
        cube("LED volume cabinet brace", (x, y + .18, 3.1), (.16, .25, 6.2), black, stage, .026)
    # Conservative cover of the curved cabinet modules, with no collision across the open stage.
    blockers.append(("LED cabinet barrier", (x, y, 3), (.67, .5, 6.0)))
for x in (-15.6, -1.2):
    solid("Stage wing light column", (x, 4.9, 1.85), (.30, .46, 3.7), black, stage, .03)
    cube("Stage wing light strip", (x, 4.66, 1.85), (.075, .03, 3.25), amber, stage)
cube("Rehearsal mark center line", (-8.4, -1, .012), (.044, 5, .023), amber, fine)
for x in (-13.4, -3.4):
    cube("Volume floor safety stripe", (x, 2, .018), (.045, 8, .031), metal, fine)
for x in (-13, -4.8):
    for y in (-7.5, -5.0):
        solid("Road case", (x, y, .40), (1.09, .68, .8), black, stage, .055)
        for side in (-.43, .43):
            cube("Road case aluminum edging", (x + side, y, .415), (.09, .695, .825), metal, stage, .022)
for x in (-9.18, -8.42):
    cube("Camera dolly track", (x, -4.5, .028), (.065, 5.2, .055), black, stage, .018)
cube("Dolly platform", (-8.80, -4.9, .223), (1.14, 1.10, .14), black, stage, .065)
blockers.append(("Dolly platform", (-8.80, -4.9, .21), (2.15, 1.10, .42)))
for x in (-9.18,-8.42):
    for y in (-5.28,-4.52):
        wheel = cylinder("Dolly guide wheel", (x,y,.118), .109, .09, black, stage, vertices=12)
        wheel.rotation_euler.y = math.pi/2
cube("Hydraulic slider base", (-8.8,-4.9,.36), (.70,.64,.147), metal, stage, .044)
cylinder("Camera pedestal", (-8.8, -4.9, .85), .16, .9, metal, stage)
solid("Cinema camera body", (-8.8, -4.83, 1.46), (.48, .69, .45), black, stage, .05)
lens = cylinder("Cinema lens", (-8.8, -4.41, 1.47), .19, .34, black, stage)
lens.rotation_euler.x = math.pi / 2
cube("Cinema lens matte box", (-8.8,-4.205,1.46), (.43,.105,.31), black, stage, .035)
cube("Cinema lens centre glass", (-8.8,-4.148,1.46), (.22,.013,.16), glass, stage)
cube("Camera operator monitor back", (-8.8,-4.88,1.88), (.58,.07,.34), black, stage, .042)
cube("Camera operator monitor", (-8.8,-4.92,1.88), (.49,.015,.254), display, stage, .019)
bar("Operator monitor pivot", (-8.8,-4.9,1.52), (-8.8,-4.9,1.79), .036, metal, stage)
solid("Director's working table", (1.5, -2.3, .39), (2.2, .76, .78), oak, stage, .06)
for x in (.8, 2.15):
    cube("Stage reference monitor", (x, -2.14, 1.18), (.67, .16, .43), black, stage, .03)
    cube("Stage reference display", (x, -2.228, 1.18), (.61, .016, .37), display, stage, .01)
area("Volume turquoise spill", (-11, 7.6, 3.9), (-10, -4, .15), 2650, (.30, .86, .78), 7, "RECTANGLE", 4)
area("Volume gold spill", (-4, 7.5, 4.9), (-6, -3, .2), 2200, (1, .53, .24), 6, "RECTANGLE", 2)
area("Stage key softbox", (-10.2, -3.3, 6.8), (-8.5, -4.8, 1.2), 780, (.94, .77, .61), 2.4)

# Foliage is modeled foliage geometry supported by irregular forks and stems.
def foliage(name, origin, extent, count, group, rng, density):
    vertices = [[], [], []]
    faces = [[], [], []]
    for index in range(count):
        azimuth = index * 2.399963 + rng.uniform(-.39, .39)
        azimuth_vector = Vector((math.cos(azimuth),math.sin(azimuth),0))
        z = rng.uniform(-.89,.99)
        horizontal = math.sqrt(1-z*z) * rng.uniform(.62,1.02)
        point = Vector(origin) + Vector((extent[0]*horizontal*math.cos(azimuth),
                                         extent[1]*horizontal*math.sin(azimuth), extent[2]*z))
        tip_direction = Vector((azimuth_vector.x,azimuth_vector.y,rng.uniform(-.8,.95))).normalized()
        cross = tip_direction.cross(Vector((0,0,1))).normalized()
        length = density * rng.uniform(.53,1.37)
        broad = length * rng.uniform(.26,.57)
        tip = point + tip_direction*length
        midrib = point + tip_direction*length*.48 + Vector((0,0,length*.16))
        wing_l = point + tip_direction*length*.40 - cross*broad
        wing_r = point + tip_direction*length*.40 + cross*broad
        bucket = index % 3
        offset = len(vertices[bucket])
        vertices[bucket].extend((point, wing_l, midrib, tip, wing_r))
        faces[bucket].extend(tuple(offset+j for j in face)
                             for face in ((0,1,2),(1,3,2),(0,2,4),(2,3,4)))
    for i, mat in enumerate(green):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices[i], [], faces[i])
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(f"{name} | leaf tone {i+1}", mesh)
        group.objects.link(obj)

def tapered_branch(name, start, tip, base, end, mat, group):
    origin = Vector(start)
    direction = Vector(tip)-origin
    bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=base,radius2=end,depth=direction.length,
                                   location=origin+direction/2)
    obj = relocate(bpy.context.object, group)
    obj.rotation_euler = direction.to_track_quat("Z","Y").to_euler()
    obj.name = name
    obj.data.materials.append(mat)

plant_rng = random.Random(612)
for x in (-17.8, -10.3, -2.8, 4.7):
    solid("Limestone terraced planter", (x,-17.05,.26), (5.85,1.05,.52), limestone, front, .065)
    cube("Planted soil inset", (x,-17.05,.53), (5.53,.87,.045), soil, front, .06)
    for i in range(8):
        sx = x-2.52+i*.71
        center = (sx, -17.04+plant_rng.uniform(-.087,.087), plant_rng.uniform(.69,.84))
        foliage("Understory foliage", center, (.31,.26,.15), 102, front, plant_rng, .14)
        foliage("Compact understory foliage", center, (.31,.26,.15), 29, front, plant_rng, .19)
for x,y,size in ((-20.8,-18.38,1.0),(-5,-18.42,.85),(22.1,-17.7,1.12),
                 (-23.25,1.3,1.21),(23.4,7.1,1.06),(-23.4,12,.92)):
    solid("Tree curb", (x,y,.18), (1.8,1.75,.36), travertine, front, .07)
    trunk_base = (x,y,.31)
    fork = (x+.12*size,y-.11*size,1.95*size)
    crown = (x+.24*size,y+.10*size,3.55*size)
    tapered_branch("Oak taper | trunk", trunk_base, fork, .12*size, .078*size, oak, front)
    tapered_branch("Oak taper | inner leader", fork, crown, .086*size,.039*size,oak,front)
    for i in range(8):
        azimuth = i*2.399963
        spread = (.64 + plant_rng.random()*.51)*size
        center = (x+spread*math.cos(azimuth),y+spread*math.sin(azimuth),
                  (2.30+plant_rng.random()*1.42)*size)
        root = (fork[0],fork[1],fork[2]+(i%3)*.27*size)
        elbow = tuple((a+b)/2 for a,b in zip(root,center))
        tapered_branch("Oak taper | main fork", root, elbow, .05*size, .033*size, oak, front)
        tapered_branch("Oak taper | fine fork", elbow, center, .038*size, .010*size, oak, front)
        foliage("Branch foliage", center, (.61*size,.53*size,.43*size), 147, front, plant_rng, .22*size)
        foliage("Compact branch foliage", center, (.61*size,.53*size,.43*size), 48, front, plant_rng, .31*size)
for x in (-21, -14, -7, 0, 7, 20):
    cube("Flush wayfinding inset", (x, -19, .006), (.1, .69, .011), metal, fine)
for x in (-17.8, -10.3, -2.8, 4.7):
    area("Façade limestone grazer", (x, -16.6, .58), (x, -15.27, 6.4), 310, (1, .68, .37), .8)

def camera(name, xyz, aim, focal_length):
    lens = bpy.data.cameras.new(name)
    lens.lens = focal_length
    obj = bpy.data.objects.new(name, lens)
    lights.objects.link(obj)
    obj.location = xyz
    obj.rotation_euler = (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj

arrival_camera = camera("Arrival | Limestone and bronze", (28, -49, 7.0), (0,-5.5,3.5), 37)
stage_camera = camera("Volume | On the studio floor", (-16.4, -10.9, 3.0), (-6.6, 3.3, 2.95), 22)
lobby_camera = camera("Production | Arrival lobby", (14.32, -14.45, 1.7), (14.86, -2.25, 1.18), 20)
SCENE.camera = arrival_camera
world = bpy.data.worlds.new("Studio | Warm low sun")
SCENE.world = world
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.27, .39, .58, 1)
world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .37
sun_data = bpy.data.lights.new("Late-afternoon sun", "SUN")
sun_data.energy = 2.25
sun_data.color = (1, .76, .51)
sun_data.angle = math.radians(7)
sun = bpy.data.objects.new("Late-afternoon sun", sun_data)
lights.objects.link(sun)
sun.rotation_euler = Vector((.53, .43, -.60)).to_track_quat("-Z", "Y").to_euler()
SCENE.view_settings.view_transform = "AgX"
SCENE.render.image_settings.file_format = "PNG"
SCENE.render.image_settings.color_mode = "RGB"
SCENE.render.resolution_x = 3840
SCENE.render.resolution_y = 2160
SCENE.render.resolution_percentage = 100
SCENE.render.engine = "BLENDER_EEVEE_NEXT"
SCENE.eevee.taa_render_samples = 12

# V41: enclosed floors, named rooms and openings. One upward plane per room at the finished
# floor, in its own hidden collection (not exported, not rendered), so the engine's floor_areas()
# measures area from geometry instead of the waiver. Room bounds are the interior wall faces.
floors = collection("Enclosed floors")
# V42: the measurement planes carry a material so the visual material audit finds no empty
# slots (V42-B reported 7 missing-slot errors and had to exclude the collection).
floor_measure = material("Enclosed floor measurement plane", (.5, .5, .5), .9)
ROOMS = [
    ("MS-G01", "Soundstage and LED volume", (-21.82, -14.82, 6.82, 14.82), 9.95,
     "sound stage with curved LED volume, rigging grid, camera dolly; acoustic portal to the production wing"),
    ("MS-G02", "Lobby and reception", (7.18, -14.82, 21.82, -5.79), 4.67,
     "arrival, reception desk, waiting lounge; glazed street front"),
    ("MS-G03", "Staff corridor", (12.09, -5.79, 16.91, 14.82), 3.52,
     "spine between lobby, stage portal, production studio, edit suite and control room"),
    ("MS-G04", "Production studio", (7.18, -5.61, 11.91, 8.91), 4.67,
     "production office and conference table for 6"),
    ("MS-G05", "Edit and review suite", (7.18, 9.09, 11.91, 14.82), 4.67,
     "editorial / review room (use proposed; the space existed without an opening before V41)"),
    ("MS-G06", "Control room", (17.09, -5.61, 21.82, 7.91), 4.67,
     "volume control: two desks of three calibrated displays"),
    ("MS-G07", "Talent and green room", (17.09, 8.09, 21.82, 14.82), 4.67,
     "support room open to the corridor (use proposed; unnamed in the source before V41)"),
]
for rid, name, (x0, y0, x1, y1), ceiling, use in ROOMS:
    plane = bpy.data.meshes.new("FLOOR " + rid)
    plane.from_pydata([(x0, y0, .001), (x1, y0, .001), (x1, y1, .001), (x0, y1, .001)], [], [(0, 1, 2, 3)])
    plane.update()
    plane.materials.append(floor_measure)
    floor_obj = bpy.data.objects.new(f"FLOOR | {rid} | {name}", plane)
    floors.objects.link(floor_obj)
floors.hide_render = True
floors.hide_viewport = True
OPENINGS = [
    ("MS-O01", "open entrance", "forecourt / lobby", (14.5, -15.0), 2.90, 3.30),
    ("MS-O02", "acoustic portal", "lobby-corridor / soundstage", (7.0, -8.0), 3.00, 2.80),
    ("MS-O03", "doorway", "corridor / production studio", (12.0, 4.8), 2.00, 3.20),
    ("MS-O04", "doorway", "corridor / control room", (17.0, 0.0), 2.20, 3.20),
    ("MS-O05", "doorway", "corridor / edit and review suite", (12.0, 11.1), 1.00, 2.50),
    ("MS-O06", "open side", "corridor / talent and green room", (17.0, 11.45), 6.73, 3.20),
    ("MS-W01", "fixed structural glazing", "lobby / forecourt", (11.925, -15.0), 2.25, 3.30),
    ("MS-W02", "fixed structural glazing", "lobby / forecourt", (17.075, -15.0), 2.25, 3.30),
]
program = {
    "schema": "bm-room-program/1", "asset": "bm-estate/majestic-studios", "revision": "V41-A",
    "authority": "synthetic architectural study; no parcel placement; not for construction",
    "units": "m", "axes": "Blender Z-up (east, north, up)",
    "rooms": [{"id": rid, "name": name, "level": "ground", "finished_floor_m": 0.0,
               "bounds_xy": [x0, y0, x1, y1], "area_m2": round((x1 - x0) * (y1 - y0), 2),
               "clear_height_m": round(ceiling, 2), "clear_height_basis": "to roof underside; production-wing partitions are 3.2 m and open above, corridor has baffles at 3.52 m",
               "use": use, "floor_object": f"FLOOR | {rid} | {name}"}
              for rid, name, (x0, y0, x1, y1), ceiling, use in ROOMS],
    "openings": [{"id": oid, "type": kind, "between": between, "at_xy": list(at), "clear_width_m": w, "clear_height_m": h}
                 for oid, kind, between, at, w, h in OPENINGS],
    "not_in_this_revision": ["toilets, showers and dressing rooms", "loading dock and scene dock door",
                             "mechanical / electrical rooms and stage power distribution",
                             "fire separation, exits and occupant load", "acoustic isolation design"],
}
program["enclosed_area_m2"] = round(sum(r["area_m2"] for r in program["rooms"]), 2)
(OUT / "majestic-studios.program.json").write_text(json.dumps(program, indent=1) + "\n")

collision_material = material("Collision preview", (.72, .18, .1))
cube("walkable_ground", (0, 0, -.18), (48, 36, .36), collision_material, collisions)
for name, position, size in blockers:
    cube("blocking_" + name, position, size, collision_material, collisions)
collisions.hide_render = True
collisions.hide_viewport = True
for obj in front.objects:
    if obj.name.startswith("Compact"):
        obj.hide_render = True
        obj.hide_set(True)

def gltf_coords(xyz):
    x, y, z = xyz
    return [round(x, 4), round(z, 4), round(-y, 4)]

def collision_record(item):
    name, p, s = item
    center = gltf_coords(p)
    half = [s[0] / 2, s[2] / 2, s[1] / 2]
    return {"name": name, "min": [round(a - b, 4) for a, b in zip(center, half)],
            "max": [round(a + b, 4) for a, b in zip(center, half)]}

points = [
    ("arrival", (14.5, -17.6, 0), "Forecourt"),
    ("entry", (14.5, -15, 0), "Open production entrance"),
    ("lobby", (14.5, -11.2, 0), "Reception"),
    ("cross-aisle", (14.5, -8, 0), "Stage and production junction"),
    ("stage-door", (7, -8, 0), "Open acoustic portal"),
    ("soundstage", (3, -8, 0), "Soundstage floor"),
    ("volume-view", (-3, -3.2, 0), "LED volume viewing position"),
    ("staff-corridor", (14.5, 0, 0), "Staff corridor"),
    ("control-room", (18.2, 0, 0), "Control room"),
    ("production-door", (12, 4.8, 0), "Production studio doorway"),
    ("production-room", (9.5, 4.8, 0), "Production studio"),
]
links = [
    ("arrival", "entry"), ("entry", "lobby"), ("lobby", "cross-aisle"),
    ("cross-aisle", "stage-door"), ("stage-door", "soundstage"), ("soundstage", "volume-view"),
    ("cross-aisle", "staff-corridor"), ("staff-corridor", "control-room"),
    ("staff-corridor", "production-door"), ("production-door", "production-room"),
]
# Split the hall turn so 2D linear routes stay within the corridor clearance.
points.append(("studio-turn", (14.5, 4.8, 0), "Production corridor turn"))
links.remove(("staff-corridor", "production-door"))
links.extend([("staff-corridor", "studio-turn"), ("studio-turn", "production-door")])

navigation = {
    "version": 1,
    "assetId": "majestic-studios",
    "site": "synthetic-study",
    "coordinateSpace": "glTF asset-local, right-handed, +Y up",
    "units": "m",
    "ground": {"height": 0, "minXZ": [-24, -18], "maxXZ": [24, 18]},
    "building": {"width": 44, "depth": 30, "height": 10.29},
    "entryClearWidth": 2.90,
    "stageEntryClearWidth": 3,
    "anchors": [{"id": key, "position": gltf_coords(xyz), "label": name} for key, xyz, name in points],
    "bidirectionalLinks": links,
    "blockers": [collision_record(item) for item in blockers],
}
(OUT / "majestic-studios.navigation.json").write_text(json.dumps(navigation, indent=2) + "\n")
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for editing_area in screen.areas:
        if editing_area.type == "VIEW_3D":
            view = editing_area.spaces.active
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 14
            view.overlay.show_overlays = False
            view.shading.color_type = "MATERIAL"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "majestic-studios.blend"))

# Export evaluated geometry and batch opaque materials with shared topology for the engine.
# This is an asset production export. The experience's existing engine owns runtime loading.
def batch_export(objects, file, evaluate_bevels, preserve_fine=True, preserve_landscape=True):
    selected = list(objects)
    is_collision = file.endswith(".collision.glb")
    temporary = bpy.data.collections.new("Temporary GLB material batches")
    SCENE.collection.children.link(temporary)
    bpy.ops.object.select_all(action="DESELECT")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    geometry = {}
    for obj in selected:
        if not preserve_fine and obj.name in fine.objects:
            continue
        if not preserve_landscape and obj.name.startswith("Oak taper | fine fork"):
            continue
        if obj.type not in {"MESH", "FONT"}:
            continue
        source = obj.evaluated_get(depsgraph) if evaluate_bevels or obj.type == "FONT" else obj
        mesh = source.to_mesh()
        mesh.calc_loop_triangles()
        mat = mesh.materials[0] if mesh.materials else collision_material
        # Preserve separable transparent panes, which are sorted at runtime.
        name = obj.name.split("_", 1)[0] if is_collision else obj.name if mat.name == glass.name else ""
        key = (mat.name, name)
        vertices, faces, shading = geometry.setdefault(key, ([], [], []))
        first = len(vertices)
        vertices.extend(tuple(obj.matrix_basis @ vert.co) for vert in mesh.vertices)
        faces.extend(tuple(first + index for index in tri.vertices) for tri in mesh.loop_triangles)
        shading.extend(mesh.polygons[tri.polygon_index].use_smooth for tri in mesh.loop_triangles)
        source.to_mesh_clear()
    for (mat, name), (vertices, faces, shading) in geometry.items():
        mesh = bpy.data.meshes.new(name or mat)
        mesh.from_pydata(vertices, [], faces)
        src = bpy.data.materials[mat]
        runtime_material = bpy.data.materials.get(mat + " | glTF")
        if not runtime_material:
            runtime_material = src.copy()
            runtime_material.name = mat + " | glTF"
            node = runtime_material.node_tree.nodes.get("Principled BSDF")
            node.inputs["Transmission Weight"].default_value = 0
            node.inputs["Emission Strength"].default_value = min(1, node.inputs["Emission Strength"].default_value)
            for socket in ("Base Color", "Normal", "Roughness"):
                for link in list(node.inputs[socket].links):
                    runtime_material.node_tree.links.remove(link)
        mesh.materials.append(runtime_material)
        for polygon, smooth in zip(mesh.polygons, shading):
            polygon.use_smooth = smooth
        obj = bpy.data.objects.new(name or mat, mesh)
        temporary.objects.link(obj)
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / file), export_format="GLB", use_selection=True,
                             export_yup=True, export_animations=False, export_cameras=False,
                             export_lights=False)
    for obj in list(temporary.objects):
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(temporary)

visuals = [obj for group in visual_groups for obj in group.objects
           if not obj.name.startswith("Compact")]
batch_export(visuals, "majestic-studios.desktop.glb", True)
compact_visuals = [obj for group in visual_groups for obj in group.objects
                   if obj.name.startswith("Compact") or "foliage" not in obj.name]
batch_export(compact_visuals, "majestic-studios.mobile-vr.glb", False, False, False)
batch_export(collisions.objects, "majestic-studios.collision.glb", False)

if "--render" in sys.argv:
    draft = "--draft" in sys.argv
    if draft:
        SCENE.render.resolution_percentage = 25
        SCENE.eevee.taa_render_samples = 8
    camera_jobs = {"arrival": arrival_camera, "volume": stage_camera, "production": lobby_camera}
    wanted = sys.argv[sys.argv.index("--render") + 1:]
    for key, camera_obj in camera_jobs.items():
        if any(job in wanted for job in camera_jobs) and key not in wanted:
            continue
        filename = f"majestic-{key}{'-draft' if draft else ''}.png"
        SCENE.camera = camera_obj
        SCENE.render.filepath = str(OUT / filename)
        bpy.ops.render.render(write_still=True)
