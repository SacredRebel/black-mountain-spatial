import bpy,sys,os,math
from pathlib import Path
root=Path(__file__).resolve().parent
aid,mode=sys.argv[-2:];bpy.ops.wm.open_mainfile(filepath=str(root/'models'/aid/'master.blend'))
s=bpy.context.scene;out=root/'L10';s.render.image_settings.file_format='PNG'
s.cycles.use_denoising=False;s.cycles.samples=8;s.cycles.max_bounces=3;s.render.resolution_percentage=75;s.cycles.sample_clamp_indirect=2
bpy.ops.mesh.primitive_plane_add(size=1800,location=(0,0,-.19))
g=bpy.context.object;mat=bpy.data.materials.new('Review ground');mat.use_nodes=True;g.data.materials.append(mat)
nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.3;noise.inputs['Detail'].default_value=6
tex=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tex.outputs['Object'],noise.inputs[0]);ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.04,.048,.018,1);ramp.color_ramp.elements[1].color=(.39,.34,.15,1);nt.links.new(noise.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
s.render.use_persistent_data=True
for camera in ['Court','Threshold']:
 if mode=='hall' and camera!='Threshold':continue
 s.camera=bpy.data.objects[camera]
 if mode=='movie':
  if camera=='Court':continue
  s.cycles.samples=2;s.cycles.max_bounces=2;s.render.resolution_percentage=40
  s.render.filepath=str(root.parent/aid/'f');s.frame_step=2
  bpy.ops.render.render(animation=True)
 else:
  s.frame_set(1 if camera=='Court' else 96)
  if mode=='proof':s.cycles.samples=2;s.render.resolution_percentage=36
  if camera=='Threshold':
   s.view_settings.exposure=-.7;s.camera.rotation_euler=(1.62 if 'SG' in aid else 1.79,0,0);s.camera.data.lens=16
  if mode=='hall':
   from mathutils import Vector
   s.camera.animation_data_clear()
   s.camera.location=(1.7,-3.05,1.52) if 'SG' in aid else (2.55,-10.1,1.61)
   s.camera.rotation_euler=(Vector((-.55,0,1.58 if 'SG' in aid else 3.6))-s.camera.location).to_track_quat('-Z','Y').to_euler()
   s.camera.data.lens=16 if 'SG' in aid else 18
   s.cycles.samples=6 if 'SG' in aid else 5
  s.render.filepath=str(out/(aid+'-'+camera+'-'+mode+'.png'));bpy.ops.render.render(write_still=True)
