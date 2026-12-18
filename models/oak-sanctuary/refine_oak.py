"""Oak material and landscape refinement on the verified V21-B Blender source."""
import math
import os
import random
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get("OAK_BASE", HERE.parents[1] / "v21b-delivery/oak-sanctuary"))
scene = bpy.context.scene
rng = random.Random(2103)
detail = bpy.data.collections.new("V21-C | Architectural and garden detailing")
scene.collection.children.link(detail)


def principled(name):
    return bpy.data.materials[name].node_tree.nodes.get("Principled BSDF")


def color_ramp(shader, source, stops):
    nodes = shader.id_data.nodes
    ramp = nodes.new("ShaderNodeValToRGB")
    first, last = ramp.color_ramp.elements
    first.position, first.color = stops[0][0], (*stops[0][1], 1)
    last.position, last.color = stops[-1][0], (*stops[-1][1], 1)
    for position, rgb in stops[1:-1]:
        ramp.color_ramp.elements.new(position).color = (*rgb, 1)
    shader.id_data.links.new(source, ramp.inputs["Fac"])
    return ramp.outputs["Color"]


def vector_scale(shader, coords, multipliers):
    node = shader.id_data.nodes.new("ShaderNodeVectorMath")
    node.operation = "MULTIPLY"
    shader.id_data.links.new(coords, node.inputs[0])
    node.inputs[1].default_value = multipliers
    return node.outputs["Vector"]


def noise(shader, coords, scale, detail=3, roughness=.62):
    node = shader.id_data.nodes.new("ShaderNodeTexNoise")
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    node.inputs["Roughness"].default_value = roughness
    shader.id_data.links.new(coords, node.inputs["Vector"])
    return node.outputs["Fac"]


def grain(name, stops, broad, fine, bump, axes=(1, 1, 1)):
    material = bpy.data.materials[name]
    material.diffuse_color = (*stops[len(stops)//2][1], 1)
    shader = principled(name)
    links = material.node_tree.links
    coords = material.node_tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    coords = vector_scale(shader, coords, axes)
    colors = color_ramp(shader, noise(shader, coords, broad, 4), stops)
    links.new(colors, shader.inputs["Base Color"])
    bump_node = material.node_tree.nodes.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = bump[0]
    bump_node.inputs["Distance"].default_value = bump[1]
    links.new(noise(shader, coords, fine, 2), bump_node.inputs["Height"])
    links.new(bump_node.outputs["Normal"], shader.inputs["Normal"])
    return colors, coords


def limestone_courses():
    name = "Warm limestone"
    colors, coords = grain(name, [
        (.06, (.31, .245, .181)), (.46, (.65, .557, .431)),
        (.68, (.75, .665, .536)), (.95, (.91, .81, .665)),
    ], 7, 48, (.45, .013))
    material = bpy.data.materials[name]
    shader = principled(name)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    # Use a horizontal projection from both principal elevations to avoid
    # stretching the coursing on the return walls.
    geometry = nodes.new("ShaderNodeNewGeometry")
    position = nodes.new("ShaderNodeSeparateXYZ")
    normal = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords, position.inputs[0])
    links.new(geometry.outputs["Normal"], normal.inputs[0])
    nx = nodes.new("ShaderNodeMath")
    nx.operation = "ABSOLUTE"
    links.new(normal.outputs["X"], nx.inputs[0])
    horizontal = nodes.new("ShaderNodeMixRGB")
    links.new(nx.outputs[0], horizontal.inputs[0])
    links.new(position.outputs["X"], horizontal.inputs[1])
    links.new(position.outputs["Y"], horizontal.inputs[2])
    uv = nodes.new("ShaderNodeCombineXYZ")
    links.new(horizontal.outputs[0], uv.inputs["X"])
    links.new(position.outputs["Z"], uv.inputs["Y"])
    pattern = nodes.new("ShaderNodeTexBrick")
    pattern.offset = .5
    pattern.inputs["Scale"].default_value = 1
    pattern.inputs["Brick Width"].default_value = .83
    pattern.inputs["Row Height"].default_value = .305
    pattern.inputs["Mortar Size"].default_value = .0035
    pattern.inputs["Mortar Smooth"].default_value = .007
    pattern.inputs["Mortar"].default_value = (.23, .181, .127, 1)
    links.new(uv.outputs[0], pattern.inputs["Vector"])
    links.new(colors, pattern.inputs["Color1"])
    links.new(colors, pattern.inputs["Color2"])
    links.new(pattern.outputs["Color"], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    links.new(pattern.outputs["Fac"], bump.inputs["Height"])
    links.new(shader.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    bump.invert = True
    bump.inputs["Distance"].default_value = .013
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])


limestone_courses()
grain("Honed travertine", [
    (.1, (.42,.33,.25)), (.49, (.72,.638,.507)), (.92, (.865,.783,.638)),
], 3, 42, (.225, .008), (1, 4.6, 1))
for name in ("Smoked oak", "Exterior white oak"):
    grain(name, [
        (.14, (.074,.029,.012)), (.36, (.145,.059,.02)),
        (.57, (.3,.152,.058)), (.85, (.495,.282,.107)),
    ], 4, 22, (.32, .006), (.8, 15, 2.1))
grain("Clay-lime plaster", [
    (.12, (.64,.506,.355)), (.53, (.87,.763,.592)), (.9, (.92,.844,.71)),
], 5, 50, (.23, .005))
grain("River gravel", [
    (.12, (.28,.213,.135)), (.48, (.55,.44,.312)), (.9, (.82,.691,.514)),
], 19, 72, (.55,.018))
for name in ("Emerald native meadow", "Meadow shade", "Meadow dapple"):
    grain(name, [
        (.08, (.049,.062,.023)), (.42, (.158,.174,.058)),
        (.61, (.242,.227,.078)), (.88, (.43,.387,.131)),
    ], .86, 28, (.55,.051))
for name in ("Oak canopy", "Olive canopy"):
    grain(name, [
        (.08, (.039,.075,.019)), (.41, (.115,.188,.043)),
        (.62, (.252,.323,.073)), (.94, (.455,.431,.087)),
    ], 2.6, 26, (.34,.039))
for name in ("Natural swimming pond | deep basin", "Natural swimming pond | shallows"):
    stops = ([(.0,(.009,.066,.058)),(.5,(.023,.243,.202)),(.95,(.041,.335,.275))]
             if "deep" in name else
             [(.0,(.015,.115,.096)),(.5,(.052,.336,.275)),(.95,(.175,.535,.379))])
    grain(name, stops, 1.3, 16, (.4, .025), (.4, 1.7, 1))
    shader = principled(name)
    shader.inputs["Roughness"].default_value = .135
    shader.inputs["Coat Weight"].default_value = .22

def material(name, rgb, roughness=.64, metal=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    return mat


sandstone = material("Drystacked mineral garden walls", (.395,.335,.243))
reed = material("Native fescue and sedge", (.252,.298,.073), .86)
gold = material("Sunlit dry meadow seed heads", (.481,.369,.14), .77)
leaf = material("Coast live oak leaf", (.118,.192,.041), .73)
leaf_warm = material("Coast live oak young leaf", (.235,.302,.055), .73)
bark = material("Coast live oak fractured bark", (.145,.085,.047), .86)
soft_white = material("Ivory boucle terrace upholstery", (.76,.652,.478), .84)
bronze = bpy.data.materials["Dark bronze"]
oak = bpy.data.materials["Exterior white oak"]


def mesh(name, coords, faces, materials, material_indices=(), group=detail):
    data = bpy.data.meshes.new(name)
    data.from_pydata(coords, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    for mat in materials:
        data.materials.append(mat)
    for face, index in zip(data.polygons, material_indices):
        face.material_index = index
    return obj


def box(name, pos, size, mat, easing=.014, angle=0):
    x, y, z = (distance / 2 for distance in size)
    verts = [(-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z), (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z)]
    faces = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    obj = mesh(name, verts, faces, [mat])
    obj.location = pos
    obj.rotation_euler.z = angle
    if easing:
        bevel = obj.modifiers.new("Machined and weathered edges", "BEVEL")
        bevel.width = easing
        bevel.segments = 2
    return obj


# Fascia seams and paired timber inserts expose the structural rhythm. The
# additions sit directly on existing colliders or above head height.
for x in (-14, -10, -6, -2, 2, 6, 10, 14):
    y = -10.8 - 2.8 * (1 - (x / 16) ** 2)
    box("Bronze pergola shoe", (x,y,.075), (.29,.32,.15), bronze)
    box("Oak pergola bracket", (x,y+.17,2.97), (.145,.49,.14), oak)
for x in (-14,-9,-4,1,6,11,16):
    box("Recessed terrace light housing", (x,-9.22,3.02), (.2,.22,.077), bronze)
for y in (-6.2, -4.4):
    box("Terrace chaise frame", (14.45,y,3.69), (2.1,.68,.34), oak, .029)
    box("Terrace chaise cushion", (14.45,y,3.91), (2.04,.62,.16), soft_white, .054)
    back = box("Terrace chaise back", (15.08,y,4.07), (.68,.64,.16), soft_white, .049)
    back.rotation_euler.y = -.45
box("Terrace occasional table", (15.6,-5.28,3.8), (.53,.53,.6), oak, .065)
for x in (2.2, 4.1, 6, 7.9):
    box("Rear terrace integrated tread trim", (x,15.12,-.018), (1.7,.037,.022), bronze, .008)
for side in (-1, 1):
    for j in range(3):
        z = .12 + .235 * j
        for i in range(8):
            x = side * (7.8 + .63 * i)
            box("Low garden drystack", (x,-18.25 + .055*(j % 2),z), (.604,.36,.209), sandstone,.035)

def twig(verts, faces, materials, start, end, radius_a, radius_b):
    direction = (end - start).normalized()
    across = direction.cross(Vector((0,1,0))).normalized() * 1.0
    upward = direction.cross(across)
    index = len(verts)
    for point, radius in ((start,radius_a),(end,radius_b)):
        for j in range(6):
            angle = math.tau*j/6
            verts.append(tuple(point+radius*(math.cos(angle)*across+math.sin(angle)*upward)))
    for j in range(6):
        faces.append((index+j,index+(j+1)%6,index+6+(j+1)%6,index+6+j))
        materials.append(0)


def oak_tree(x, y, size):
    verts, faces, indices = [], [], []
    origin = Vector((x,y,-.09))
    main = origin + Vector((.12,-.22,2.45))*size
    twig(verts,faces,indices,origin,main,.28*size,.17*size)
    for i in range(9):
        direction = math.tau*i/9+rng.uniform(-.24,.24)
        spread = size*rng.uniform(1.4,2.8)
        leader = main + Vector((math.cos(direction)*spread,math.sin(direction)*spread,
                              rng.uniform(.7,2.8)*size))
        twig(verts,faces,indices,main,leader,.125*size,.036*size)
        for j in range(5):
            shoot = leader + Vector((rng.uniform(-1.12,1.12),
                                     rng.uniform(-1.08,1.08),
                                     rng.uniform(-.32,1.04)))*size
            twig(verts,faces,indices,leader,shoot,.035*size,.013*size)
            for _ in range(57):
                center = shoot + Vector((rng.gauss(0,.31),rng.gauss(0,.31),rng.gauss(0,.22)))*size
                length = size*rng.uniform(.10,.19)
                arm = Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-.4,.4))).normalized()*length
                wing = arm.cross(Vector((0,0,1))).normalized()*(length*.49)
                row = len(verts)
                verts.extend([tuple(center-arm),tuple(center+wing),tuple(center+arm),tuple(center-wing)])
                faces.append((row,row+1,row+2,row+3))
                indices.append(1 if rng.random()<.78 else 2)
    mesh("Live oak | hand-shaped trunk and crown", verts,faces,[bark,leaf,leaf_warm],indices)

# Replace foreground placeholders with branched leaf geometry while leaving
# the distant groves and existing runtime proxy untouched.
oak_locations = [(-18,-17), (-24,-11), (23,-3), (22,-16), (22,14), (16,34), (-18,17)]
landscape = bpy.data.collections["Landscape"]
for obj in tuple(landscape.objects):
    if obj.name.startswith(("Oak trunk","Oak crown")) and any(
        math.hypot(obj.location.x-x,obj.location.y-y)<1.5 for x,y in oak_locations
    ):
        obj.hide_render=True
        obj.hide_set(True)
for x,y in oak_locations:
    oak_tree(x,y,rng.uniform(.87,1.19))

def grass_blades():
    verts, faces, indices = [], [], []
    fields = [(-16,-18.7, -5,-17.5), (5,-18.7, 16,-17.5), (-22,-15,-19,-9),
              (17,-17,20,-10), (-17,15,-7,19), (19,21,23,31), (-11,24,-8,31)]
    for x0,y0,x1,y1 in fields:
        for _ in range(110):
            cx,cy = rng.uniform(x0,x1),rng.uniform(y0,y1)
            for _ in range(13):
                angle = rng.uniform(0, math.tau)
                h = rng.uniform(.11,.45)
                w = rng.uniform(.011,.031)
                x,y = cx+rng.uniform(-.13,.13),cy+rng.uniform(-.13,.13)
                dx,dy = math.sin(angle),math.cos(angle)
                i=len(verts)
                verts.extend(((x-dy*w,y+dx*w,-.085), (x+dy*w,y-dx*w,-.085),
                              (x+dx*h*.43,y+dy*h*.43,h-.085)))
                faces.append((i,i+1,i+2))
                indices.append(1 if h>.38 and rng.random()>.25 else 0)
    mesh("Sedge, native grass and seed heads",verts,faces,[reed,gold],indices)

grass_blades()

for x, y, power in ((0,-9.5,270),(-12.7,-8.52,110), (10.5,-8.52,145), (4.6,9,210)):
    data = bpy.data.lights.new("Warm architectural threshold", "AREA")
    data.energy = power
    data.color = (1,.747,.448)
    data.shape = "DISK"
    data.size = .45
    fixture = bpy.data.objects.new(data.name, data)
    fixture.location = x,y,2.65
    detail.objects.link(fixture)

sun = bpy.data.objects["Warm afternoon sun"]
sun.rotation_euler = Vector((.66,.60,-.43)).to_track_quat("-Z","Y").to_euler()
sun.data.energy = 2.1
sun.data.color = (1,.82,.615)
sun.data.angle = math.radians(6)
world = scene.world
shader = world.node_tree.nodes.get("Background")
texture = world.node_tree.nodes.new("ShaderNodeTexSky")
texture.sky_type = "NISHITA"
texture.sun_elevation = math.radians(22)
texture.sun_rotation = math.radians(227)
texture.sun_disc = False
texture.air_density = 1.1
texture.dust_density = 1.18
world.node_tree.links.new(texture.outputs["Color"], shader.inputs[0])
shader.inputs[1].default_value = .28
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .31

def camera(name, xyz, point, lens):
    data = bpy.data.cameras.new(name)
    data.lens,data.clip_end = lens,1300
    obj = bpy.data.objects.new(name,data)
    obj.location = xyz
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()
    detail.objects.link(obj)
    return obj

scene.camera = camera("V21-C | Arrival at golden hour", (29,-43,10.5),(0,-1.3,2.1),45)
camera("V21-C | Pool garden", (30,42,9.1),(5,11.5,2.2),38)
camera("V21-C | Great room", (16.4,5.0,1.68),(9.5,7.2,1.50),23)
scene["v21c_scope"] = "Architectural finish, source vegetation and lighting. Runtime proxy uses verified V21-B geometry."
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.render.resolution_percentage = 100
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 24
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "oak-sanctuary-v21c.blend"), compress=True)
