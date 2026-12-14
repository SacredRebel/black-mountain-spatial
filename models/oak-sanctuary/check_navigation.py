"""Verify selected unassigned walkthrough centerlines against exported collider geometry."""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
folder=Path(sys.argv[-1]) if '--' in sys.argv else Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(folder/'oak-sanctuary-collision.glb'))
verts=[]
faces=[]
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':
        continue
    offset=len(verts)
    verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
    faces.extend(tuple(i+offset for i in p.vertices) for p in obj.data.polygons)
bvh=BVHTree.FromPolygons(verts,faces)
def flat_route(name,points,z):
    for p,q in zip(points,points[1:]):
        a,b=Vector((*p,z)),Vector((*q,z))
        d=b-a
        left=Vector((-d.y,d.x,0)).normalized()
        for side in (-.24,0,.24):
            for height in (.8,1.55):
                start=a+left*side+Vector((0,0,height))
                hit=bvh.ray_cast(start,d.normalized(),d.length)[0]
                assert hit is None,(name,p,q,tuple(hit) if hit else None)
        for j in range(max(2,math.ceil(d.length/.2))):
            point=a+d*j/max(1,math.ceil(d.length/.2))
            hit=bvh.ray_cast(point+Vector((0,0,.4)),Vector((0,0,-1)),.62)[0]
            assert hit is not None,(name,'floor gap',tuple(point))
    print('PASS',name)
flat_route('arrival to gallery',[(0,-16),(0,-7.7),(.4,-4),(3.3,-3.5),(3.3,-2.65),(0,0)],0)
flat_route('gallery to great room',[(0,0),(11.5,0),(11.5,5.3)],0)
flat_route('upper hall to terrace',[(7.2,0),(10.5,0),(13,1.2)],3.5)
stair_heights=[]
for i in range(20):
    y=-2.73+i*.31 if i<19 else 3.24
    hit=bvh.ray_cast(Vector((-2.8,y,4)),Vector((0,0,-1)),4)[0]
    assert hit is not None
    stair_heights.append(hit.z)
assert all(abs(h-(i+1)*.175)<.015 for i,h in enumerate(stair_heights)),stair_heights
print('PASS 20 stair treads at 175 mm rise')
