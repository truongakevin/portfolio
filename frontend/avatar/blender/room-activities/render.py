import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
out=Path('/tmp/room-avatar-activities/render');out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='/tmp/room-avatar-activities/room-avatar.glb')
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for tr in rig.animation_data.nla_tracks:tr.mute=True
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.render.resolution_x=700;scene.render.resolution_y=700;scene.render.resolution_percentage=100;scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.view_settings.look='Medium High Contrast';scene.render.image_settings.file_format='PNG'
world=bpy.data.worlds.new('Studio');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.7,.7,.7,1);world.node_tree.nodes['Background'].inputs[1].default_value=.65;scene.world=world
for name,loc,pow in [('Key',(-2,-3,4),250),('Fill',(3,-1,2),150),('Rim',(0,3,4),200)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=pow;d.shape='DISK';d.size=3;o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,.4))-o.location).to_track_quat('-Z','Y').to_euler()
d=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',d);scene.collection.objects.link(cam);scene.camera=cam;d.type='ORTHO';d.ortho_scale=1.15
for name in ['Sleep','DeskWork','LoungePhone','ToiletSit']:
 action=next(a for a in bpy.data.actions if a.name.startswith(name+'_')or a.name==name);rig.animation_data.action=action;scene.frame_set(0);
 for o in bpy.data.objects:
  if o.type=='MESH'and o.data.shape_keys:
   if o.data.shape_keys.animation_data:
    for tr in o.data.shape_keys.animation_data.nla_tracks:tr.mute=True
    o.data.shape_keys.animation_data.action=None
   for k in o.data.shape_keys.key_blocks:k.value=1 if name=='Sleep'and k.name=='Blink'else 0
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ps=[]
 for o in [o for o in bpy.data.objects if o.type=='MESH' and o.get('mk_slot')]:
  ev=o.evaluated_get(dg);me=ev.to_mesh();ps.extend(ev.matrix_world@v.co for v in me.vertices);ev.to_mesh_clear()
 lo=Vector([min(p[i]for p in ps)for i in range(3)]);hi=Vector([max(p[i]for p in ps)for i in range(3)]);target=(lo+hi)/2;d.ortho_scale=max(hi-lo)*1.2
 for view,yaw,pitch in [('three',-25,8),('side',90,0)]:
  rad=math.radians(yaw);el=math.radians(pitch);cam.location=target+Vector((3*math.sin(rad)*math.cos(el),-3*math.cos(rad)*math.cos(el),3*math.sin(el)));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(out/f'{name}-{view}.png');bpy.ops.render.render(write_still=True)
