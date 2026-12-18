"""Blender 4.3 source for a synthetic, metric Living Water Sanctuary study."""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

DESTINATION = Path(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else Path.cwd()
DESTINATION.mkdir(parents=True, exist_ok=True)
rng = random.Random(421)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.name = "Living Water Sanctuary | Synthetic study"
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "METERS"

def collection(name):
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group

architecture = collection("01 | Limestone and oak pavilion")
site = collection("02 | Synthetic study landscape")
foliage = collection("03 | Planting")
detail = collection("04 | Fine planting and furnishings")
water_group = collection("05 | Lagoon surface")
collision = collection("06 | Hidden collision study")
photography = collection("07 | Cameras and lighting")

def move_to(obj, group):
    for current in list(obj.users_collection):
        current.objects.unlink(obj)
    group.objects.link(obj)
    return obj

def material(name, rgb, roughness, noise_scale=None):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*rgb, 1)
    result.use_nodes = True
    nodes = result.node_tree.nodes
    links = result.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    if noise_scale:
        coordinates = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 3
        links.new(coordinates.outputs["Object"], noise.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.18
        bump.inputs["Distance"].default_value = 0.035
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = .2
        ramp.color_ramp.elements[0].color = (*(c * .69 for c in rgb), 1)
        ramp.color_ramp.elements[1].position = .82
        ramp.color_ramp.elements[1].color = (*(c * 1.17 for c in rgb), 1)
        links.new(noise.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    return result

stone = material("Warm hone limestone", (.63, .54, .41), .68, 13)
cut_stone = material("Pale limestone paving", (.77, .66, .49), .67, 14)
dark_stone = material("River basalt", (.115, .135, .12), .84, 6)
oak = material("Quarter-sawn oak", (.34, .185, .079), .48, 8)
oak_light = material("Honey oak soffit", (.55, .333, .15), .58, 9)
metal = material("Patinated bronze", (.18, .108, .046), .35)
metal.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = .64
linen = material("Natural flax", (.65, .53, .36), .82, 32)
deep_green = material("Live oak | shade", (.027, .067, .029), .92, 18)
mid_green = material("Live oak | light", (.086, .153, .040), .87, 23)
bright_green = material("River grasses", (.187, .28, .078), .84)
dark_green = material("Emerald reeds", (.036, .165, .074), .82)
mud = material("Mineral shore", (.39, .31, .18), .91, 5)
lawn = material("Native meadow", (.119, .156, .057), .95, 3)
trunk = material("Live oak bark", (.14, .092, .056), .91, 14)
water = material("Turquoise lagoon", (.025, .16, .14), .205, 17)
water_shader = water.node_tree.nodes.get("Principled BSDF")
water_shader.inputs["IOR"].default_value = 1.333
water_shader.inputs["Coat Weight"].default_value = .27
water_shader.inputs["Coat Roughness"].default_value = .14
water.node_tree.nodes.get("Bump").inputs["Strength"].default_value = .30
water.node_tree.nodes.get("Bump").inputs["Distance"].default_value = .033
for mat in (oak, oak_light):
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    coords = nodes.get("Texture Coordinate")
    grain = nodes.new("ShaderNodeVectorMath")
    grain.operation = "MULTIPLY"
    grain.inputs[1].default_value = (5.8,.55,8.2)
    links.new(coords.outputs["Object"],grain.inputs[0])
    links.new(grain.outputs["Vector"],nodes.get("Noise Texture").inputs["Vector"])
water_rt = material("Turquoise lagoon | realtime", (.02, .24, .21), .19)
# V41: laminated low-iron glass for the promenade and bridge guards (was open cable / 2 m baluster bays).
guard_glass = material("Laminated low-iron glass guard", (.78, .86, .84), .04)
guard_glass.node_tree.nodes.get("Principled BSDF").inputs["Transmission Weight"].default_value = 1
guard_glass.node_tree.nodes.get("Principled BSDF").inputs["IOR"].default_value = 1.52
water_rt.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = .22

def mesh_obj(name, vertices, faces, mat, group):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj

def active(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def bevel(obj, width=.06):
    mod = obj.modifiers.new("Eased edges", "BEVEL")
    mod.width = width
    mod.segments = 2
    normals = obj.modifiers.new("Surface normals", "WEIGHTED_NORMAL")
    normals.keep_sharp = True

def box(name, center, size, mat, group=architecture, angle=0, eased=0):
    x, y, z = (part / 2 for part in size)
    vertices = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    obj = mesh_obj(name, vertices, faces, mat, group)
    obj.location = center
    obj.rotation_euler.z = angle
    if eased:
        bevel(obj, eased)
    return obj

def cylinder(name, center, radius, height, mat, group=architecture, resolution=32):
    vertices = [polar(radius, i*math.tau/resolution, z)
                for z in (-height/2,height/2) for i in range(resolution)]
    faces = [tuple(reversed(range(resolution))), tuple(range(resolution,2*resolution))]
    faces += [(i,(i+1)%resolution,(i+1)%resolution+resolution,i+resolution)
              for i in range(resolution)]
    obj = mesh_obj(name, vertices, faces, mat, group)
    obj.location = center
    for face in list(obj.data.polygons)[2:]:
        face.use_smooth = True
    return obj

def polar(radius, theta, z):
    return (radius * math.cos(theta), radius * math.sin(theta), z)

def annulus(name, profile, mat, group=architecture, segments=96, closed=True):
    vertices = [polar(radius, i * math.tau / segments, z)
                for radius, z in profile for i in range(segments)]
    band_count = len(profile) if closed else len(profile) - 1
    faces = []
    for band in range(band_count):
        next_band = (band + 1) % len(profile)
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((band*segments+i, band*segments+j, next_band*segments+j, next_band*segments+i))
    return mesh_obj(name, vertices, faces, mat, group)

def span(name, p1, p2, radius, material_slot, group=architecture, resolution=10):
    p1, p2 = Vector(p1), Vector(p2)
    delta = p2 - p1
    obj = cylinder(name, (p1 + p2) / 2, radius, delta.length, material_slot, group, resolution)
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return obj

def turf_edge(theta):
    return 1 + .07 * math.sin(3 * theta + .7) + .036 * math.sin(7 * theta - .9)

BASIN_RINGS = [(1, -1.22), (19, -1.10), (23.8, -.65), (26.5, -.13), (29, 0),
               (33.5, .05), (37.0, .12), (45, .42), (51, .60)]

def grade(x, y):
    """V41: elevation of the graded basin mesh at (x, y), from the same rings, ripple and
    path cut that build it (linear between rings; chord error of the 128-gon is < 2 mm here)."""
    theta = math.atan2(y / .85, x)
    rho = math.hypot(x, y / .85) / turf_edge(theta)
    rings = BASIN_RINGS
    if rho <= rings[0][0]:
        base = rings[0][1]
    elif rho >= rings[-1][0]:
        base = rings[-1][1]
    else:
        k = next(i for i in range(len(rings) - 1) if rings[i + 1][0] >= rho)
        (r0, e0), (r1, e1) = rings[k], rings[k + 1]
        f = (rho - r0) / (r1 - r0)
        ripple = lambda r: (.08 * math.sin(theta * 8 - .8) + .05 * math.cos(theta * 11)) * min(r / 34, 1)
        h0, h1 = e0 + ripple(r0), e1 + ripple(r1)
        if (abs(x) < 4.0 and y < -27) or (abs(y) < 4.0 and x > 32):
            h0, h1 = min(h0, .21), min(h1, .21)
        return h0 + f * (h1 - h0)
    return base

# Ground mesh wraps an irregular basin. Separate review-only collision is below.
basin_rings = BASIN_RINGS
vertices = []
segments = 128
for radius, elevation in basin_rings:
    for i in range(segments):
        theta = i * math.tau / segments
        t = turf_edge(theta)
        x, y, _ = polar(radius * t, theta, 0)
        ripple = (.08 * math.sin(theta * 8 - .8) + .05 * math.cos(theta * 11)) * min(radius / 34, 1)
        y *= .85
        height = elevation + ripple
        if (abs(x) < 4.0 and y < -27) or (abs(y) < 4.0 and x > 32):
            height = min(height, .21)
        vertices.append((x, y, height))
faces = []
for band in range(len(basin_rings) - 1):
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((band*segments+i, (band+1)*segments+i, (band+1)*segments+j, band*segments+j))
basin = mesh_obj("Graded landscape and natural shoreline", vertices, faces, mud, site)
basin.data.materials.append(lawn)
for index, face in enumerate(basin.data.polygons):
    face.material_index = 0 if index // segments < 4 else 1
    face.use_smooth = True
# Vertex colour and low-amplitude geometric ripples survive the extension-free export.
water_vertices, water_faces, water_colors = [], [], []
water_segments = 128
rings = [(.01,(.014,.091,.096)),(8,(.014,.103,.103)),(13,(.016,.118,.113)),
         (17.5,(.019,.132,.115)),(20.5,(.024,.166,.132)),(22,(.037,.204,.151)),
         (23.5,(.067,.228,.156)),(25,(.118,.249,.16)),(27,(.17,.27,.17)),(30,(.27,.31,.205))]
for radius, color in rings:
    for i in range(water_segments):
        theta = i * math.tau / water_segments
        x, y, _ = polar(radius*turf_edge(theta),theta,0)
        y *= .85
        wave = .014 * math.sin(x*1.63 + y*2.41) + .011 * math.sin(y*2.1-x*.69)
        water_vertices.append((x,y,-.234+wave))
        shift = .93 + .12 * math.sin(x*.59 - y*.43)
        water_colors.append((*(c*shift for c in color),1))
for band in range(len(rings)-1):
    for i in range(water_segments):
        j = (i+1) % water_segments
        water_faces.append((band*water_segments+i,(band+1)*water_segments+i,
                            (band+1)*water_segments+j,band*water_segments+j))
lagoon = mesh_obj("Lagoon | depth colour and ripples, no collision",
                 water_vertices,water_faces,water,water_group)
for face in lagoon.data.polygons:
    face.use_smooth = True
depth_attr = lagoon.data.color_attributes.new(name="Lagoon depth",type="FLOAT_COLOR",domain="POINT")
for attribute,color in zip(depth_attr.data,water_colors):
    attribute.color = color
lagoon.data.color_attributes.active_color = depth_attr
for mat in (water, water_rt):
    nodes = mat.node_tree.nodes
    colors = nodes.new("ShaderNodeVertexColor")
    colors.layer_name = depth_attr.name
    mat.node_tree.links.new(colors.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])

# High-detail continuous roof and clear, human-scaled covered circulation.
cylinder("Limestone island foundation", (0, 0, -.33), 11.0, 1.1, dark_stone, site, 96)
# V41: slab bears on the foundation top (+0.22); finished floor stays +0.35.
cylinder("Public promenade | finished floor 0.35m", (0, 0, .285), 10.85, .13, cut_stone, architecture, 96)
# V41: coping on the foundation top, flush with the floor (was sunk into the foundation).
annulus("Plinth edge", [(10.85,.22),(11.03,.22),(11.03,.35),(10.85,.35)], stone)
annulus("Roof | curved limestone parapet", [(3.22,5.13),(7.05,4.63),(8.88,4.41),(9.12,4.48),(9.23,4.74),(9.03,4.84),(7.12,4.97),(3.22,5.46)], stone)
annulus("Oculus | bronze rain lip", [(3.14,5.09),(3.27,5.08),(3.27,5.47),(3.15,5.49)], metal)
annulus("Roof | continuous oak soffit", [(3.24,5.105),(7.04,4.605),(8.88,4.385),(8.87,4.425),(7.03,4.65),(3.24,5.15)], oak_light)
annulus("Roof | patinated drip edge", [(9.16,4.48),(9.24,4.49),(9.24,4.68),(9.14,4.67)], metal)
annulus("Oculus court | circular seat wall", [(1.75,.35),(2.50,.35),(2.50,.77),(1.75,.77)], stone)
cylinder("Central court planting soil", (0,0,.56), 1.74, .10, mud)
for i in range(48):
    theta = i * math.tau / 48
    start, end = polar(3.26, theta, 5.06), polar(8.86, theta, 4.30)
    beam = box("Roof | radial oak rafter", (Vector(start) + Vector(end)) / 2,
               ((Vector(end) - Vector(start)).length, .086, .14), oak, angle=theta, eased=.011)
    beam.rotation_euler.y = .13

# V41: curved glulam ring beam on the 12 columns; every rafter bears on it (birdsmouth seat).
annulus("Roof | glulam ring beam", [(7.24,4.13),(7.54,4.13),(7.54,4.43),(7.24,4.43)], oak_light)
for i in range(12):
    theta = (i + .5) * math.tau / 12
    x, y, _ = polar(7.64, theta, 0)
    cylinder("Socket | bronze column base", (x,y,.51), .235, .30, metal, resolution=20)
    # V41: column bears on the shoe top (+0.66) instead of being sunk 0.1 m into it.
    # V41: the column stops under a glulam ring beam (+4.13) instead of passing through a rafter
    # and the soffit into the parapet; 36 of the 48 rafters previously had no bearing at the
    # column line at all.
    span("Solid oak column", (x,y,.66), polar(7.39,theta,4.13), .169, oak, resolution=16)
    cylinder("COL_BLOCK_Column_%02d" % i, (x,y,2.55), .249, 4.4, None, collision, 12)

for theta in [math.tau * f for f in (.085, .17, .42, .60, .84, .92)]:
    x, y, _ = polar(6.47, theta, 0)
    box("Contemplation bench | limestone base", (x,y,.53), (.86,2.36,.36), stone, angle=theta, eased=.055)
    box("Bench | oak seat", (x,y,.77), (.92,2.47,.12), oak, angle=theta, eased=.04)   # V41: on the base top (+0.71)
    for offset in (-.67, .67):
        box("Bench | flax cushion", (x-math.sin(theta)*offset,y+math.cos(theta)*offset,.8675),
            (.66,.68,.075), linen, detail, angle=theta, eased=.04)
    box("COL_BLOCK_Bench", (x,y,.604), (.92,2.47,.54), None, collision, angle=theta)

def oriented_box(name, along, lateral, z, size, mat, theta, group=architecture, eased=0):
    x = along * math.cos(theta) - lateral * math.sin(theta)
    y = along * math.sin(theta) + lateral * math.cos(theta)
    return box(name, (x,y,z), size, mat, group, angle=theta, eased=eased)

# Approach and exit both connect to designed garden paths.
for side, theta, far, outer in [("South", -math.pi/2, 29.0, 43.0), ("East", 0, 34.0, 43.0)]:
    begin = 10.1
    span_len = far - begin
    middle = (far + begin) / 2
    # Recess the visual slab 10 mm at the lapped thresholds to avoid coplanar faces.
    oriented_box(side+" bridge | limestone deck", middle,0,.19,(span_len,3.24,.30),cut_stone,theta,eased=.045)
    oriented_box("COL_WALK_"+side+"Bridge",middle,0,.295,(span_len,3.24,.11),None,theta,collision)
    oriented_box(side+" garden walk", (outer + far) / 2, 0, .157, (outer + .5 - far,3.42,.386),cut_stone,theta)
    oriented_box("COL_WALK_"+side+"Garden",(outer + far) / 2,0,.295,(outer+.5-far,3.42,.11),None,theta,collision)
    for lateral in (-1.51, 1.51):
        posts = list(range(2, int(span_len * 2) - 1, 4))
        for i in posts:
            distance = begin + i / 2
            # V41: post from deck top (+0.34) to handrail underside (+1.33); was 5 mm proud of the rail.
            oriented_box(side+" bridge | bronze baluster",distance,lateral,.835,(.093,.093,.99),metal,theta)
        # V41: the 2 m bays were open between posts. Glass infill, deck top to rail underside,
        # inboard of the posts, one pane per bay (concept guard: 1.11 m above deck, 0 mm openings).
        stops = [begin + .95] + [begin + i / 2 for i in posts] + [begin + span_len - .25]
        for a, b in zip(stops[:-1], stops[1:]):
            inner = lateral - math.copysign(.075, lateral)
            # 5 mm setting blocks below and gasket above
            oriented_box(side+" bridge | glass guard panel",(a + b) / 2,inner,.835,(b - a - .02,.021,.98),guard_glass,theta)
        # V41: the rail starts clear of the promenade guard post at the threshold (it ran into it).
        oriented_box(side+" bridge | oak handrail",(begin + .65 + far - .175) / 2,lateral,1.39,(span_len-.825,.128,.12),oak,theta,eased=.025)
        oriented_box("COL_BLOCK_"+side+"Guard",middle,lateral,.90,(span_len-.35,.17,1.10),None,theta,collision)  # unchanged envelope
    for fraction in (.25, .60, .86):
        for lateral in (-1.03, 1.03):
            # V41: pier stands on the pond bed and stops at the deck underside (+0.04);
            # it was 1.23 m tall regardless of grade and ran 0.095 m up into the deck.
            along = begin+span_len*fraction
            px, py = along*math.cos(theta) - lateral*math.sin(theta), along*math.sin(theta) + lateral*math.cos(theta)
            bed = max(grade(px + dx, py + dy) for dx in (-.39, 0, .39) for dy in (-.39, 0, .39))
            oriented_box(side+" bridge | foundation pier", along,lateral,(bed + .04) / 2,(.78,.68,.04 - bed),stone,theta)
    for i in range(1,int(span_len)):
        oriented_box("Deck | narrow recessed joint",begin+i,0,.3404,(.013,2.87,.001),dark_stone,theta,detail)
    # V41: seats sit on grade (they floated 0.09-0.19 m) and stay clear of the approach plaza
    # (the east pair at far+6.3 ran into it).
    for distance in (far + 1.6, far + 4.2):
        for lateral in (-2.7,2.7):
            sx, sy = distance*math.cos(theta) - lateral*math.sin(theta), distance*math.sin(theta) + lateral*math.cos(theta)
            ground = max(grade(sx + u*math.cos(theta) - v*math.sin(theta), sy + u*math.sin(theta) + v*math.cos(theta))
                         for u in (-.84, 0, .84) for v in (-.32, 0, .32))
            oriented_box("Garden | low limestone seat",distance,lateral,ground + .22,(2.1,.8,.44),stone,theta,eased=.06)
    oriented_box("Approach plaza", outer-1.0,0,.188,(4.0,6.4,.304),cut_stone,theta,eased=.04)
    oriented_box("COL_WALK_"+side+"Plaza",outer-1.0,0,.295,(4.0,6.4,.11),None,theta,collision)

cylinder("COL_WALK_Promenade", (0,0,.30),10.855,.10,None,collision,96)
cylinder("COL_BLOCK_OculusSeat", (0,0,.56),2.51,.45,None,collision,40)
# Discrete chord guards leave only the two intended apertures to the bridge decks.
# V41: the guard was 1.08 m cable segments centred on each chord, overlapping their neighbours,
# with a bollard at every second chord only: half the cables hung in the air, and the top cable
# sat 0.88 m above the +0.35 finished floor with 0.32 m openings. Now: a bronze post at every
# chord vertex, a laminated glass panel and an oak cap per chord, cap top +1.42 (1.07 m above
# the floor). Concept criteria only; a licensed engineer must confirm guard loads and code.
GUARD_R, FFL, CAP_TOP = 10.78, .35, 1.42
def guard_chord(i):
    a = i * math.tau / 64
    return min(abs(math.atan2(math.sin(a-t), math.cos(a-t))) for t in (0, -math.pi/2)) >= .18
posts = set()
for i in range(64):
    if not guard_chord(i):
        continue
    a = i * math.tau / 64
    x,y,_ = polar(GUARD_R*math.cos(math.pi/64),a,0)
    box("COL_BLOCK_PromenadeEdge_%02d" % i,(x,y,.90),(1.11,.15,1.10),None,collision,angle=a+math.pi/2)
    chord = 2 * GUARD_R * math.sin(math.pi / 64)
    box("Promenade | glass guard panel", (x,y,(FFL + CAP_TOP - .065) / 2), (chord - .10,.021,CAP_TOP - .065 - FFL),
        guard_glass, angle=a+math.pi/2)
    box("Promenade | oak guard cap", (x,y,CAP_TOP - .03), (chord - .01,.09,.06), oak, angle=a+math.pi/2, eased=.012)
    posts.update((i, i + 1))
for k in sorted(posts):
    a = (k - .5) * math.tau / 64
    x,y,_ = polar(GUARD_R,a,0)
    cylinder("Promenade | bronze guard post", (x,y,(FFL + CAP_TOP - .06) / 2), .04, CAP_TOP - .06 - FFL, metal, resolution=12)

ico_prototypes = {}

def ico(name, center, size, mat, group, subdivisions=2):
    key = (mat.name, subdivisions)
    if key not in ico_prototypes:
        surface = bpy.data.meshes.new(key[0]+" | planting geometry")
        model = bmesh.new()
        bmesh.ops.create_icosphere(model,subdivisions=subdivisions,radius=1.0)
        for vertex in model.verts:
            x, y, z = vertex.co
            variation = 1 + .135 * math.sin(10*x+8*y)*math.cos(8*z-4*x) + .08*math.sin(17*z+9*x)
            vertex.co *= variation
        model.to_mesh(surface)
        model.free()
        surface.materials.append(mat)
        for poly in surface.polygons:
            poly.use_smooth = True
        ico_prototypes[key] = surface
    obj = bpy.data.objects.new(name, ico_prototypes[key])
    obj.location = center
    obj.scale = size
    obj.rotation_euler.z = rng.uniform(0, math.tau)
    group.objects.link(obj)
    return obj


def leaf_sprays(center, width, count, mat):
    vertices, faces = [], []
    for _ in range(count):
        angle = rng.uniform(0,math.tau)
        h = rng.uniform(-.75,.94)
        radius = math.sqrt(1-h*h)*width
        x, y, _ = polar(radius*rng.uniform(.78,1.14),angle,0)
        start = Vector((center[0]+x,center[1]+y*.90,center[2]+h*width*.64))
        direction = Vector((math.cos(angle),math.sin(angle),rng.uniform(-.75,.65))).normalized()
        side = direction.cross(Vector((.1,.4,1.0))).normalized()
        length = rng.uniform(.09,.26)*width
        for sign in (-1,1):
            root = start+direction*length*.4
            leaf_tip = start+direction*length+side*length*.34*sign
            edge = (root+leaf_tip)/2
            off = side*length*.18
            offset = len(vertices)
            vertices.extend((root,edge+off,leaf_tip,edge-off))
            faces.append((offset,offset+1,offset+2,offset+3))
    return mesh_obj("Live oak | individual foliage sprays",vertices,faces,mat,detail)


def tree(x,y,z,size):
    shoulder = (x+size*.053,y-size*.045,z+size*.37)
    crown = (x-size*.072,y+size*.031,z+size*.68)
    span("Mature live oak | root trunk",(x,y,z-.10),shoulder,size*.073,trunk,foliage,10)
    span("Mature live oak | tapered upper trunk",shoulder,crown,size*.049,trunk,foliage,10)
    for j in range(7):
        angle = j * math.tau / 7 + rng.uniform(-.28,.28)
        dx,dy,_ = polar(size*rng.uniform(.13,.38),angle,0)
        end = (x+dx,y+dy,z+size*rng.uniform(.56,.99))
        elbow = (x+dx*.70,y+dy*.61,z+size*.51)
        span("Mature live oak | crooked limb",shoulder,elbow,size*.036,trunk,foliage,6)
        span("Mature live oak | ascending branch",elbow,end,size*.022,trunk,foliage,6)
        width = size*rng.uniform(.22,.36)
        primary = deep_green if j%3 else mid_green
        ico("Live oak | irregular canopy",end,(width,width*.92,width*.58),primary,foliage)
        leaf_sprays(end,width,52,mid_green if j%3 else deep_green)


tree(0,0,.61,4.15)
for theta_deg,radius,size in [(21,36,7),(45,34,6.5),(65,36,7),(81,37,5),(106,35,5),(133,34,8),(162,33,7),(188,36,6),(214,37,6),(232,33,5),(248,34,6),(259,35,6),(285,33,6),(301,33,6.5),(319,34,7),(333,33,7),(345,37,6)]:
    x,y,_ = polar(radius, math.radians(theta_deg), 0)
    tree(x,y*.85,.06,size)

def grass_cluster(x,y,z,scale,mat,group):
    vertices, faces = [], []
    for _ in range(8):
        angle = rng.uniform(0,math.tau)
        dx,dy,_ = polar(scale*rng.uniform(.15,.60),angle,0)
        height = rng.uniform(.40,1.00)*scale
        width = rng.uniform(.028,.051)*scale
        base = len(vertices)
        vertices += [(x-width,y,z),(x+width,y,z),(x+dx*.3+width,y+dy*.3,z+height*.57),
                     (x+dx,y+dy,z+height),(x+dx*.3-width,y+dy*.3,z+height*.57)]
        faces += [(base,base+1,base+2,base+4),(base+4,base+2,base+3)]
    return mesh_obj("Tuft | native river grasses",vertices,faces,mat,group)

for i in range(312):
    angle = rng.uniform(0,math.tau)
    r = rng.uniform(26.4,36.1)*turf_edge(angle)
    x,y,_ = polar(r,angle,0)
    y *= .85
    if (abs(x)<2.3 and y<0) or (abs(y)<2.3 and x>0):
        continue
    grass_cluster(x,y,-.17,rng.uniform(.40,1.44),dark_green if i%3 else bright_green,foliage if i%4==0 else detail)
for i in range(43):
    angle = rng.uniform(0,math.tau)
    r = rng.uniform(26,29.3)*turf_edge(angle)
    x,y,_ = polar(r,angle,0)
    y *= .85
    if (abs(x)<2.4 and y<0) or (abs(y)<2.4 and x>0):
        continue
    size = rng.uniform(.20,.94)
    ico("Shoreline | river basalt", (x,y,-.18),(size,size*.66,size*.47),dark_stone,site,2)
    if i % 3 == 0:
        ico("Shoreline | basalt scatter",(x+size*.66,y+size*.39,-.13),(size*.41,size*.51,size*.29),dark_stone,site,1)
for i in range(77):
    theta = rng.uniform(0,math.tau)
    radius = rng.uniform(29,38)*turf_edge(theta)
    x,y,_ = polar(radius,theta,0)
    y *= .85
    if (abs(x)<3.1 and y<0) or (abs(y)<3.1 and x>0):
        continue
    width = rng.uniform(.26,.72)
    ico("Bank shrub | uneven cover",(x,y,.21),(width,width*.83,width*.64),
        deep_green if i%5 else mid_green,foliage,2)
for i in range(21):
    x,y,_ = polar(rng.uniform(.65,1.64),rng.uniform(0,math.tau),0)
    grass_cluster(x,y,.62,rng.uniform(.27,.46),bright_green,detail)

# Camera and physically based late-afternoon light.
world = bpy.data.worlds.new("Hazy afternoon sky")
scene.world = world
world.use_nodes = True
nodes = world.node_tree.nodes
sky = nodes.new("ShaderNodeTexSky")
sky.sky_type = "NISHITA"
sky.sun_rotation = math.radians(216)
sky.sun_elevation = math.radians(29)
sky.sun_disc = False
sky.air_density = 1.06
sky.dust_density = 1.32
world.node_tree.links.new(sky.outputs["Color"], nodes.get("Background").inputs["Color"])
nodes.get("Background").inputs["Strength"].default_value = .28
sun_data = bpy.data.lights.new("Late-afternoon sunlight", "SUN")
sun_data.energy = 2.05
sun_data.angle = math.radians(6.0)
sun_data.color = (1.0,.81,.59)
sun = bpy.data.objects.new(sun_data.name,sun_data)
photography.objects.link(sun)
sun.rotation_euler = (-Vector((-.68,-.47,.57))).to_track_quat("-Z","Y").to_euler()

def camera(name,loc,target,lens):
    cam = bpy.data.objects.new(name,bpy.data.cameras.new(name))
    photography.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens = lens
    return cam

hero = camera("Hero | pavilion across water", (18.5,-18.0,7.7), (.2,.0,1.55), 33)
interior = camera("Interior | covered oculus court", (-5.5,-6,1.85), (1.1,1.7,1.93), 20)
scene.camera = hero
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.adaptive_threshold = .055
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.use_denoising = False
scene.render.threads_mode = "FIXED"
scene.render.threads = 2
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
# L58: floor definitions. Living Water is an open pavilion (no walls), so its enclosed area is 0 m2;
# what the production engine lacked was a measured definition of its floors. Three annular measurement
# planes at the +0.35 finished floor record the open court, the covered promenade (under the roof, to the
# inner drip edge) and the open plinth terrace. Same 96-segment polygons as the promenade slab. Hidden,
# excluded from every export (the visual and collision exports select other collections only).
floor_defs = collection("Floor definitions")
floor_measure = material("Floor definition measurement plane", (.5, .5, .5), .9)
FLOOR_ZONES = [
    ("LW-F01", "Oculus court ring (open to sky)", 2.50, 3.24),
    ("LW-F02", "Covered promenade (under roof)", 3.24, 9.16),
    ("LW-F03", "Plinth terrace (open)", 9.16, 10.85),
]
for zid, zname, r_in, r_out in FLOOR_ZONES:
    n = 96
    verts = [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), .351) for r in (r_out, r_in) for i in range(n)]
    quads = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    mesh_obj(f"FLOOR | {zid} | {zname}", verts, quads, floor_measure, floor_defs)
floor_defs.hide_render = True
floor_defs.hide_viewport = True
collision.hide_render = True
collision.hide_viewport = True
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(DESTINATION/"living-water.blend"),compress=True)

# Export selection only. Separate archive and runtime meshes keep the source editable.
def export(filepath):
    bpy.ops.export_scene.gltf(filepath=str(filepath), export_format="GLB",
                             use_selection=True, export_apply=True, export_yup=True,
                             export_materials="EXPORT", export_extras=True)

collision.hide_viewport = False
bpy.ops.object.select_all(action="DESELECT")
for obj in collision.objects:
    obj.select_set(True)
# The released collision model has a stable identity across visual refreshes.
display_name = scene.name
scene.name = "Scene"
export(DESTINATION/"living-water-collision.glb")
scene.name = display_name
collision.hide_viewport = True

# Consolidate render-only object partitions in memory by material. Fine foliage
# remains separately selectable so the mobile/VR LOD can omit those meshes.
lagoon.data.materials.clear()
lagoon.data.materials.append(water_rt)
flat_materials = {mat.name: mat for mat in bpy.data.materials if not mat.use_nodes or
                  not mat.node_tree.nodes.get("Color Ramp")}
# V42: runtime glass is alpha-blended with no transmission or IOR, so the GLBs need no
# KHR_materials_transmission / KHR_materials_ior (V42-B strict preflight failed on V41 glass).
glass_rt = material("Laminated low-iron glass guard | realtime", (.78, .86, .84), .05)
glass_rt.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = .28
for attribute, value in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
    if hasattr(glass_rt, attribute):
        setattr(glass_rt, attribute, value)
flat_materials[guard_glass.name] = glass_rt
for group in (architecture, site, foliage, detail, water_group):
    materials = {}
    for obj in list(group.objects):
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        for idx, mat in enumerate(obj.data.materials):
            if mat.name not in flat_materials:
                original = mat.node_tree.nodes.get("Principled BSDF")
                flat_materials[mat.name] = material(mat.name + " | realtime",
                                                    mat.diffuse_color[:3], original.inputs["Roughness"].default_value)
            obj.data.materials[idx] = flat_materials[mat.name]
        if len(obj.data.materials) < 2:
            materials.setdefault(obj.active_material.name, []).append(obj)
    for name, objects in materials.items():
        active(objects[0])
        for obj in objects:
            obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        if len(objects) > 1:
            bpy.ops.object.join()
        bpy.context.object.name = f"{group.name.split(' | ')[1]} | {name}"

def visual(groups, filename):
    bpy.ops.object.select_all(action="DESELECT")
    for group in groups:
        for obj in group.objects:
            obj.select_set(True)
    export(DESTINATION/filename)

visual((architecture, site, foliage, detail, water_group),"living-water.glb")
visual((architecture, site, foliage, water_group),"living-water-mobile.glb")

nav = {
    "schemaVersion": 1,
    "id": "living-water-study",
    "name": "Living Water Sanctuary",
    "siteClassification": "synthetic architectural study",
    "geographicPlacement": None,
    "units": "metres",
    "coordinateSystem": "glTF RH Y-up. Blender [x,y,z] maps to [x,z,-y].",
    "finishedFloorElevationM": .35,
    "collision": {
        "path": "living-water-collision.glb",
        "walkablePrefix": "COL_WALK_", "blockingPrefix": "COL_BLOCK_",
        "studyGroundOnly": True, "terrainCollision": False,
    },
    "variants": {"desktop": "living-water.glb", "mobile": "living-water-mobile.glb", "vr": "living-water-mobile.glb"},
    "anchors": {
        "south-plaza": [0,.35,42],
        "south-garden": [0,.35,33],
        "south-bridge": [0,.35,19.5],
        "south-threshold": [0,.35,8.8],
        "covered-south": [0,.35,4.5],
        "covered-east": [4.5,.35,0],
        "east-threshold": [8.8,.35,0],
        "east-bridge": [22,.35,0],
        "east-garden": [38,.35,0],
        "east-plaza": [42,.35,0],
    },
    "route": ["south-plaza", "south-garden", "south-bridge", "south-threshold", "covered-south",
              "covered-east", "east-threshold", "east-bridge", "east-garden", "east-plaza"],
    "measured": {"pavilionPromenadeDiameterM": 21.7, "oculusDiameterM": 6.44,
                 "minimumRoofHeightM": 4.385, "bridgeDeckWidthM": 3.24,
                 "nominalClearWidthBetweenRailFacesM": 2.85},
}
(DESTINATION/"navigation.json").write_text(json.dumps(nav, indent=2)+"\n")
