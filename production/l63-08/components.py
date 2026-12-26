import bpy,math
from pathlib import Path
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC'
def mat(key,col):
 m=bpy.data.materials.new(key);m.diffuse_color=(*col,1);m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(*col,1);return m
wood=mat('Oiled cedar',(.34,.15,.07));stone=mat('Travertine',(.6,.47,.34));trim=mat('Patinated bronze',(.13,.1,.05));glass=mat('Glass',(.15,.37,.41));glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.28
def group(name,x,y):
 global c,p
 c=bpy.data.collections.new(name);s.collection.children.link(c);p=Vector((x,y,0));c.instance_offset=p;c.asset_mark()
def block(name,center,dims,m=wood,rot=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(center)+p)
 o=bpy.context.object;o.name=name;o.dimensions=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.rotation_euler[1]=rot
 for a in list(o.users_collection):a.objects.unlink(o)
 c.objects.link(o);o.data.materials.append(m);be=o.modifiers.new('Edge radius','BEVEL');be.width=.009;be.segments=3
 return o
def repeat(o,count,offset):
 md=o.modifiers.new('Linear spacing','NODES');tree=bpy.data.node_groups.new(o.name+' • spacing','GeometryNodeTree');md.node_group=tree
 for k in ['INPUT','OUTPUT']:tree.interface.new_socket(name='Geometry',in_out=k,socket_type='NodeSocketGeometry')
 for key,typ,val in [('Count','NodeSocketInt',count),('Pitch','NodeSocketVector',offset)]:
  a=tree.interface.new_socket(name=key,in_out='INPUT',socket_type=typ);a.default_value=val;md[a.identifier]=val
 def node(kind,x,y):
  n=tree.nodes.new(kind);n.location=(x,y);return n
 g=node('NodeGroupInput',-560,0);line=node('GeometryNodeMeshLine',-340,100);ins=node('GeometryNodeInstanceOnPoints',-80,0);end=node('NodeGroupOutput',210,0)
 for a,b in [(g.outputs['Count'],line.inputs['Count']),(g.outputs['Pitch'],line.inputs['Offset']),(line.outputs[0],ins.inputs['Points']),(g.outputs[0],ins.inputs['Instance']),(ins.outputs[0],end.inputs[0])]:tree.links.new(a,b)
group('01 • Batten door',0,0)
for i in [-1,1]:block('Jamb',(i*.565,0,1.2),(.09,.2,2.4))
block('Head',(0,0,2.43),(1.22,.2,.09));block('Leaf',(0,0,1.19),(1.02,.05,2.36))
repeat(block('Batten',(-.47,-.037,1.2),(.055,.024,2.32)),12,(.085,0,0))
block('Pull',(.4,-.1,1.04),(.03,.04,.42),trim)
for i in [.86,1.23]:block('Stand-off',(.4,-.07,i),(.022,.1,.025),trim)
group('02 • Four light window',4,0)
repeat(block('Mullion',(-1.2,0,1),(.055,.12,2),trim),5,(.6,0,0))
for z in [.03,1.97]:block('Rail',(0,0,z),(2.46,.12,.06),trim)
block('Glazing',(0,0,1),(2.4,.018,1.9),glass);block('Sill',(0,0,-.04),(2.65,.4,.08),stone)
group('03 • Timber stair',8,0)
repeat(block('Treads',(0,0,.135),(1.4,.31,.07)),10,(0,.3,.17))
for i in [-1,1]:
 o=block('Stringer',(i*.52,1.4,.73),(.085,3.28,.2));o.rotation_euler.x=.516
 repeat(block('Baluster',(i*.66,0,.66),(.034,.034,1),trim),10,(0,.3,.17))
 o=block('Handrail',(i*.66,1.35,1.94),(.07,3.36,.074));o.rotation_euler.x=.516
group('04 • Pitched roof',0,6)
for k in [-1,1]:
 block('Standing seam roof',(k*1.19,0,3.6),(2.67,4.8,.1),trim,k*.46)
 repeat(block('Rafter',(k*1.19,-2.2,3.45),(2.66,.094,.17),wood,k*.46),12,(0,.4,0))
block('Ridge',(0,0,4.01),(.16,4.86,.22))
group('05 • Portal frame',6,6)
for k in [-1,1]:
 block('Pier',(k*2,0,1.5),(.18,.18,3));block('Brace',(k*1.62,0,2.55),(1.04,.14,.15),wood,k*.785)
block('Lintel',(0,0,3),(4.68,.2,.23))
group('06 • Coursed wall',12,6)
for j in range(7):
 repeat(block('Ashlar',(-1.8+.3*(j%2),0,.145+j*.29),(.59,.38,.281),stone),7-j%2,(.6,0,0))
 if j%2:
  for k in [-1,1]:block('Half stone',(1.95*k,0,.145+j*.29),(.29,.38,.281),stone)
group('07 • Slatted bench',12,0)
for k in [-1,1]:
 for y in [-.18,.18]:block('Leg',(k*.87,y,.22),(.065,.065,.44),trim)
 block('Bearer',(k*.87,0,.4),(.09,.54,.07))
repeat(block('Seat', (0,-.2,.46),(2.1,.09,.045)),5,(0,.1,0))
group('08 • Pergola',18,6)
for k in [-1,1]:
 for j in [-1,1]:block('Post',(k*1.85,j*1.6,1.35),(.16,.16,2.7))
 block('Beam',(0,k*1.6,2.7),(4.5,.15,.24))
repeat(block('Sun blade',(-2,0,2.91),(.085,3.95,.18)),21,(.2,0,0))
bpy.context.view_layer.update()
for c in s.collection.children:
 assert len(c.objects)>0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parent/'Components.blend'),compress=True)
