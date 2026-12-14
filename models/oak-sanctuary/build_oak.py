"""Unassigned design study. Run with Blender 4.3: blender -b -t 4 -P build_oak.py."""
import bpy, math, json, os
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi

out=Path(os.environ.get('V18_OUTPUT',str(Path(__file__).resolve().parent)))
out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
s.name='Oak Sanctuary | Unassigned concept'
s.unit_settings.system='METRIC'
s['status']='Unassigned architectural concept. No parcel, entitlement, engineering, or access claim.'
s['unit']='metre'
s['axes']='X east-like, Y north-like, Z up; asset-local only'
groups={}
for n in ('Enclosed floors','Architecture','Interiors','Landscape','Lighting and cameras'):
    c=bpy.data.collections.new(n);s.collection.children.link(c);groups[n]=c
def move(o,g):
    for c in list(o.users_collection): c.objects.unlink(o)
    groups[g].objects.link(o)
def mat(n, rgb, rough=.65, metal=0):
    m=bpy.data.materials.new(n);m.diffuse_color=(*rgb,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    return m
stone=mat('Warm limestone',(.57,.43,.29));plaster=mat('Clay-lime plaster',(.86,.71,.49));oak=mat('Smoked oak',(.22,.102,.049))
bronze=mat('Dark bronze',(.14,.085,.041),.35,.55)
floor=mat('Honed travertine',(.69,.53,.36),.43)
glass=mat('Low-iron glazing',(.23,.41,.40),.17,.23)
p=glass.node_tree.nodes.get('Principled BSDF');p.inputs['Alpha'].default_value=.23
glass.diffuse_color=(.23,.41,.40,.23);glass.surface_render_method='DITHERED'
linen=mat('Oat linen',(.76,.66,.48));sage=mat('Sage textile',(.23,.35,.27))
leaf=mat('Oak canopy',(.17,.29,.11));leaf2=mat('Olive canopy',(.29,.38,.14))
earth=mat('Unassigned demonstration ground',(.31,.24,.15))
water=mat('Pool water illustration',(.048,.34,.31),.21,.22)
lamp=mat('Warm light fixtures',(.92,.65,.29),.33)
def box(n,x,y,z,w,d,h,m,g='Architecture',bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    o=bpy.context.object;o.name=n
    for v in o.data.vertices: v.co.x*=w;v.co.y*=d;v.co.z*=h
    o.data.materials.append(m);move(o,g)
    if bevel:
        b=o.modifiers.new('Softened edges','BEVEL');b.width=min(bevel,.45*min(w,d,h));b.segments=2  # V35-C: clamp so thin pieces (throw, mat, rug, mirror) never collapse
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
floor_pieces=[]
def slab(n,x0,x1,y0,y1,z):
    o=box(n,(x0+x1)/2,(y0+y1)/2,z-.125,x1-x0,y1-y0,.25,floor,'Enclosed floors')
    floor_pieces.append(o)
slab('Ground enclosed floor',-18,18,-9,9,0)
for k,(x0,x1,y0,y1) in enumerate([(-18,-4,-9,9),(-1.6,8.8,-9,9),(-4,-1.6,-9,-2.9),(-4,-1.6,3.5,9)]):
    slab('Upper floor around stair opening '+str(k+1),x0,x1,y0,y1,3.5)
def wall(n,axis,fixed,a,b,z,h=3.3,m=plaster,depth=.24):
    if b<=a:return
    return box(n,(a+b)/2 if axis=='x' else fixed,fixed if axis=='x' else (a+b)/2,z+h/2,b-a if axis=='x' else depth,depth if axis=='x' else b-a,h,m)
def windows(n,axis,fixed,a,b,z,tall=2.55):
    wall(n+' sill',axis,fixed,a,b,z,.27,stone)
    wall(n+' lintel',axis,fixed,a,b,z+.27+tall,.48,oak)
    wall(n+' glazing',axis,fixed,a+.06,b-.06,z+.27,tall,glass,.04)
    for j in range(4):
        x=a+(b-a)*j/3
        wall(n+' mullion',axis,fixed,x-.037,x+.037,z+.24,tall+.06,bronze,.12)
def partition(n,axis,fixed,a,b,z,door):
    wall(n,axis,fixed,a,door-.56,z,3.18)
    wall(n,axis,fixed,door+.56,b,z,3.18)
    wall(n+' door header',axis,fixed,door-.56,door+.56,z+2.25,.93,oak)
def shell(z,xmax):
    for y in [-8.88,8.88]:
        # Two generous door openings through each principal facade.
        door=0 if y<0 else 4.6
        for a,b in [(-18,-16),(-11,-10),(-5,door-1.1),(door+1.1,5.85),(xmax-1,xmax)]:
            wall('Limestone facade pier','x',y,a,b,z,3.3,stone)
        for a,b in [(-16,-11),(-10,-5),(5.85,xmax-1)]:
            windows('Timber framed bay','x',y,a,b,z)
        wall('Open threshold header','x',y,door-1.1,door+1.1,z+2.55,.75,oak)
    for x in [-17.88,xmax-.12]:
        for a,b in [(-8.9,-5.9),(-1.5,1.5),(5.9,8.9)]:
            if z and x>0 and a==-1.5:
                wall('Terrace door jamb','y',x,a,-.65,z,3.3,stone)
                wall('Terrace door jamb','y',x,.65,b,z,3.3,stone)
                wall('Terrace doorway header','y',x,-.65,.65,z+2.4,.9,oak)
            else:
                wall('Stone end wall','y',x,a,b,z,3.3,stone)
        for a,b in [(-5.9,-1.5),(1.5,5.9)]: windows('End bay','y',x,a,b,z)
shell(0,18)
shell(3.5,8.8)
box('Ground floor roof and terrace cap',13.4,0,3.375,9.2,18.5,.25,stone)
box('Upper roof',-4.6,0,6.94,27.7,19.2,.34,oak,bevel=.11)
box('Upper planted roof surface',-4.6,0,7.135,26.5,18.1,.12,leaf)
for y in [-9.5,9.5]:
    box('Copper roof edge',-4.6,y,6.94,27.8,.14,.24,bronze)
box('Upper terrace deck',13.35,0,3.48,9.07,17.8,.08,oak)
# Terrace boundary guards and a genuinely open doorway from the upper circulation.
for y in [-8.65,8.65]:
    wall('Terrace rail','x',y,8.95,17.65,4.45,.06,bronze,.08)
wall('Terrace rail','y',17.65,-8.65,8.65,4.45,.06,bronze,.08)
for y in [-8.65,8.65]:
    for x in [9,11.1,13.3,15.5,17.65]:box('Terrace post',x,y,4,.08,.08,1,bronze)
# Room partitions and thresholds. Corridor runs east-west.
for z,xmax in [(0,18),(3.5,8.8)]:
    for y in [-2.95,4.05]:
        for a,b,d in [(-17.85,-9.5,-13.5),(-9.5,-4,-6.6),(-1.55,6.4 if z==0 else xmax-.15,3.3)]+([(6.4,xmax-.15,11.5)] if z==0 else []):
            partition('Habitable room partition','x',y,a,b,z,d)
    for x in [-9.5,6.8] if z==0 else [-9.5,5.3]:
        wall('Suite division','y',x,-8.75,-2.95,z)
        wall('Suite division','y',x,4.05,8.75,z)
for k in range(20):
    top=3.5*(k+1)/20
    box('Oak stair tread %02d'%(k+1),-2.8,(-2.73+k*.31 if k<19 else 3.24),top/2,2.28,(.315 if k<19 else .52),top,oak)
for x in [-3.99,-1.61]:
    rail=box('Inclined stair rail',x,.2,2.73,.075,7.05,.075,bronze)
    rail.rotation_euler.x=.51
# Furnished rooms, deliberately open central circulation.
def furnishing(n,x,y,z,w,d,h,m):return box(n,x,y,z,w,d,h,m,'Interiors',.035)
for z,rooms in [(0,[(-13,-6),(-13,6.5),(13,-6)]),(3.5,[(-13,-6),(-13,6.5),(2,-6),(2,6.5)])]:
    for x,y in rooms:
        furnishing('Oak bed base',x,y,z+.18,2.15,2.28,.35,oak)
        furnishing('Linen mattress',x,y,z+.43,2.03,2.12,.24,linen)
        furnishing('Textile throw',x,y-.63,z+.565,2.02,.8,.055,sage)
        furnishing('Oak headboard',x,y+1.05,z+.79,2.25,.18,1.15,oak)
        for dx in [-.51,.51]:furnishing('Pillow',x+dx,y+.72,z+.61,.78,.46,.13,linen)
        furnishing('Night table',x+1.58,y+.75,z+.34,.54,.57,.67,oak)
for x,y in [(-7,-6),(-7,6.5),(10,6.7),(6.8,6.7)]:
    z=3.5 if x==6.8 else 0
    furnishing('Stone vanity',x,y,z+.44,1.1,.58,.88,stone)
    furnishing('Ceramic basin',x,y,z+.94,.55,.37,.12,linen)
    furnishing('Soaking bath',x,y+1.25,z+.29,1.55,.73,.58,linen)
for x in [1,2.1,3.2,4.3]:
    furnishing('Oak kitchen cabinet',x,-8.15,.48,1.08,.67,.96,oak)
furnishing('Travertine kitchen island',3.1,-6.3,.52,3.3,1.14,1.04,stone)
furnishing('Dining table',2.8,6.35,.73,3.5,1.15,.13,oak)
for x in [1.6,2.8,4]:
    for y in [5.45,7.25]:furnishing('Dining chair',x,y,.48,.48,.54,.96,sage)
for x,y in [(12,5.6),(13,7.75),(-6.9,1.55)]:
    furnishing('Linen lounge sofa',x,y,.36,2.65,1.05,.64,linen)
    furnishing('Lounge backrest',x,y+.39,.68,2.65,.22,.68,sage)
furnishing('Great room coffee table',12.8,6.65,.35,1.55,.7,.43,oak)
for x in [-16,-15,-14]:
    furnishing('Library shelving',x,2.75,1,.78,.35,2,oak)
furnishing('Library desk',-13.7,1.4,.7,2.1,.7,.14,oak)
furnishing('Wellness mat',-6.8,1.2,3.54,1,2,.07,sage)
# Curved repeated colonnade, stone terraces, pooled water and oak canopy.
box('Study ground',0,0,-.32,68,52,.46,earth,'Landscape')
box('Front paved approach',0,-13,-.13,16,8,.2,floor,'Landscape')
box('Rear outdoor terrace',3.5,12.25,-.14,29,6.65,.19,floor,'Landscape')
box('Pool coping',5.2,17.1,-.22,15,4.8,.15,stone,'Landscape',.12)
box('Pool water surface',5.2,17.1,-.133,14.65,4.42,.026,water,'Landscape',.08)
box('Outdoor kitchen block',-7,13,.48,3.4,.68,.98,oak,'Landscape',.04)
for k in range(17):
    x=-16+k*2
    y=-10.8-2.8*(1-(x/16)**2)
    box('Curved arrival colonnade',x,y,1.59,.27,.3,3.23,oak,'Architecture',.025)
    box('Pergola roof slat',x,(y-8.65)/2,3.26,.16,abs(y+8.65)+.35,.15,oak)
    if k:
        xx=x-2;yy=-10.8-2.8*(1-(xx/16)**2)
        beam=box('Segmented curved fascia',(x+xx)/2,(y+yy)/2,3.21,math.hypot(x-xx,y-yy)+.05,.23,.26,oak)
        beam.rotation_euler.z=math.atan2(y-yy,x-xx)
for i,(x,y) in enumerate([(-24,-11),(-23,5),(23,-3),(22,14),(-18,17),(-11,21),(13,22),(22,-16),(-18,-17)]):
    height=3.7+(i%3)*.4
    bpy.ops.mesh.primitive_cylinder_add(vertices=9,radius=.23,depth=height,location=(x,y,height/2))
    o=bpy.context.object;o.name='Oak trunk';o.data.materials.append(oak);move(o,'Landscape')
    for j in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x+cos(j*2.1)*1.2,y+sin(j*2.1)*1.2,height+.45))
        o=bpy.context.object;o.name='Oak crown';o.scale=(1.95,1.6,1.38);o.data.materials.append(leaf if j%2 else leaf2);move(o,'Landscape')
for i in range(12):
    x=-14+i*2.4
    box('Planted approach bed',x,-16.7,.04,1.34,.75,.27,leaf2,'Landscape',.06)
# Dedicated, enumerable inspection and navigation anchors.
nav=[]
for name,xyz in [('Arrival',(0,-16,0)),('Front door',(0,-8.88,0)),('Gallery',(0,0,0)),('Stair foot',(-2.8,-2.9,0)),('Upper landing',(-2.8,3.55,3.5)),('Great room',(11.5,5.3,0)),('Rear terrace',(4.6,11.4,0))]:
    nav.append({'name':name,'position_m':xyz})
    o=bpy.data.objects.new('NAV '+name,None);o.location=xyz;groups['Interiors'].objects.link(o)
def camera(n,pos,target,lens):
    d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);groups['Lighting and cameras'].objects.link(o)
    o.location=pos;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    d.lens=lens;d.clip_end=180;return o
exterior=camera('Exterior', (40,-48,25),(0,0,2.8),43)
interior=camera('Great room',(16.1,4.95,1.62),(8,7.1,1.45),24)
s.camera=exterior
def light(n,kind,pos,energy,color,rotation=None):
    d=bpy.data.lights.new(n,kind);o=bpy.data.objects.new(n,d);groups['Lighting and cameras'].objects.link(o)
    o.location=pos;d.energy=energy;d.color=color
    if rotation:o.rotation_euler=rotation
    return d
light('Warm afternoon sun','SUN',(0,0,20),2.6,(1,.86,.68),(.50,-.48,-.45)).angle=.17
for x,y,z in [(12,6.3,2.9),(3,-6,2.9),(-13,-6,2.8),(3,6,6.2)]:
    light('Interior fill','AREA',(x,y,z),370,(1,.84,.62)).shape='DISK'
    box('Warm ceiling luminaire',x,y,z+.04,.43,.43,.08,lamp,'Interiors',.03)
s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.49,.59,.68,1);bg.inputs[1].default_value=.52
s.render.engine='BLENDER_EEVEE_NEXT'
s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
# Actual gross plan measurement from top polygons of modeled enclosed slabs.
area=sum(p.area for o in floor_pieces for p in o.data.polygons if p.normal.z>.99)
assert abs(area-1114.84)<1,area
s['enclosed_floor_area_m2']=area
bpy.ops.wm.save_as_mainfile(filepath=str(out/'oak-sanctuary.blend'),compress=True)
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=91
for o in bpy.context.view_layer.objects:o.select_set(o.type in {'MESH'} and o.name!='Study ground')
bpy.ops.export_scene.gltf(filepath=str(out/'oak-sanctuary.glb'),export_format='GLB',use_selection=True,export_apply=True,export_lights=False,export_cameras=False)
for o in bpy.context.view_layer.objects:
    for mod in o.modifiers: mod.show_viewport=False
    if o.name.startswith(('Oak crown','Planted approach bed')) and o.location.y>16: o.select_set(False)
bpy.ops.export_scene.gltf(filepath=str(out/'oak-sanctuary-mobile.glb'),export_format='GLB',use_selection=True,export_apply=True,export_lights=False,export_cameras=False)
for o in bpy.context.view_layer.objects:
    o.select_set(o.type=='MESH' and o.name.startswith((
        'Ground enclosed floor','Upper floor around','Upper terrace deck','Oak stair tread',
        'Limestone facade pier','Open threshold header','Timber framed bay glazing',
        'Stone end wall','Terrace door jamb','End bay glazing','Habitable room partition',
        'Suite division','Front paved approach','Rear outdoor terrace','Study ground',
    )))
bpy.ops.export_scene.gltf(filepath=str(out/'oak-sanctuary-collision.glb'),export_format='GLB',use_selection=True,export_apply=True,export_lights=False,export_cameras=False)
meta={'id':'oak-sanctuary-concept','version':'0.1.0','authority':'proposal','placement':None,'units':'m','source_license':'Original procedural concept geometry and materials; no imported textures','footprint_m':[36,18],'roof_height_m':7.2,'gross_enclosed_m2':area,'gross_enclosed_sqft':area/.09290304,'target_m2':1114.84,'measurement':'Top faces of enclosed slabs; excludes stair void, roof, upper terrace, pool and landscaping','navigation_anchors':nav,'validation_limits':['No game integration or XR device verification','Unassigned site','Separate simplified collision candidate; no in-engine or wheelchair/egress code certification']}
(out/'oak-sanctuary.json').write_text(json.dumps(meta,indent=2)+'\n')
print('V18_SOURCE_READY',area)
