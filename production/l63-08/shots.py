import bpy,math
from mathutils import Vector
def point(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def stage(s,aid):
 house='SG' in aid
 s.world=bpy.data.worlds.new('Afternoon');s.world.use_nodes=True;nt=s.world.node_tree;sky=nt.nodes.new('ShaderNodeTexSky');sky.sun_elevation=.51;sky.sun_rotation=2.35;sky.sun_disc=False
 nt.links.new(sky.outputs[0],nt.nodes.get('Background').inputs[0]);nt.nodes.get('Background').inputs[1].default_value=.27
 def lamp(name,kind,loc,power,color):
  l=bpy.data.lights.new(name,kind);l.energy=power;l.color=color;o=bpy.data.objects.new(name,l);s.collection.objects.link(o);o.location=loc;return o
 sun=lamp('Low sun','SUN',(-22,-18,25),3.8,(1,.81,.58));point(sun,(0,0,0));sun.data.angle=.12
 for k in range(8):
  a=k*math.pi/4;r=3 if house else 9
  o=lamp('Lantern','POINT',(r*math.cos(a),r*math.sin(a),2.76 if house else 3.4),95 if house else 260,(1,.59,.3));o.data.shadow_soft_size=.6
 lamp('Oculus','POINT',(0,0,4.6 if house else 7),500 if house else 1500,(1,.88,.7)).data.shadow_soft_size=2
 s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=False;s.cycles.max_bounces=5
 s.render.resolution_x=1440;s.render.resolution_y=810;s.render.resolution_percentage=100
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 s.frame_end=96;s.render.fps=24
 for name,views,lens in [('Court',[(18,-35,11),(0,-38,7),(-17,-34,6)] if house else [(26,-49,19),(0,-53,15),(-23,-45,12)],34),('Threshold',[(0,-12.4,1.57),(0,-7.8,1.6),(0,-2.05,1.63)] if house else [(0,-18,1.6),(0,-12.7,1.6),(0,-3.6,1.65)],18)]:
  cam=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,cam);s.collection.objects.link(o);cam.lens=lens;cam.clip_start=.035
  for frame,loc in zip([1,48,96],views):
   o.location=loc;point(o,(0,-3,2.1) if name=='Court' else (0,0,(1.6 if frame<96 else 2.15) if house else (2 if frame<96 else 3.75)))
   for attr in ['location','rotation_euler']:o.keyframe_insert(data_path=attr,frame=frame)
  if name=='Court':s.camera=o
 s.frame_set(1)
