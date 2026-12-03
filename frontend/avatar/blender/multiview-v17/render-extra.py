import bpy,sys,math,json,hashlib,argparse
from pathlib import Path
from mathutils import Vector,Matrix
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--prefix',default='before');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,str(P.parent/'hoodie-v5'));from prototype import load_glb,pose
bpy.ops.wm.open_mainfile(filepath=str(P.parent/'surface-v4/exported-review.blend'));load_glb(args.input);pose('idle',1);s=bpy.context.scene;cam=s.camera;s.cycles.samples=24;s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';cam.data.type='ORTHO';cam.data.ortho_scale=4.48415
report={'source':str(args.input),'sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),'views':{},'pose_rule':'Back uses idle frame1. Tpose is static audit: idle torso/legs, upper arms/forearms/hands aligned horizontally in world with construction-rest twist preserved. No source GLB modifications.'}
def camera(yaw):
 rad=math.radians(yaw);target=Vector((-.038925*math.cos(rad),-.038925*math.sin(rad),1.94235));cam.location=target+Vector((12*math.sin(rad),-12*math.cos(rad),0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.resolution_x=768;s.render.resolution_y=1152;s.render.resolution_percentage=100;camera(180);s.render.filepath=str(P/f'{args.prefix}-back.png');bpy.ops.render.render(write_still=True);report['views']['back']={'yaw':180,'pitch':0,'resolution':[768,1152],'ortho_scale':cam.data.ortho_scale,'pose':'idle1'}
rig=next(o for o in s.objects if o.type=='ARMATURE');rig.animation_data.action=None
for ob in s.objects:
 if ob.type=='MESH' and ob.data.shape_keys:
  if ob.data.shape_keys.animation_data:ob.data.shape_keys.animation_data.action=None
  for key in ob.data.shape_keys.key_blocks:
   if key.name!='Basis':key.value=0
joints={}
for side,sign in [('L',-1),('R',1)]:
 direction=Vector((sign,0,0));head=rig.matrix_world@rig.pose.bones['upper_arm.'+side].head
 for name in ['upper_arm','forearm','hand']:
  pb=rig.pose.bones[name+'.'+side];rest=rig.matrix_world@pb.bone.matrix_local;rotation=rest.to_3x3();old_y=rotation.col[1].normalized();align=old_y.rotation_difference(direction).to_matrix();W=(align@rotation).to_4x4();W.translation=head;pb.matrix=rig.matrix_world.inverted()@W;bpy.context.view_layer.update();tail=head+direction*pb.bone.length;joints[pb.name]={'head':list(head),'tail':list(tail),'length':pb.bone.length};head=tail
bpy.context.view_layer.update()
for name,q in joints.items():
 pb=rig.pose.bones[name];actual_head=rig.matrix_world@pb.head;actual_tail=rig.matrix_world@pb.tail;q['evaluated_head']=list(actual_head);q['evaluated_tail']=list(actual_tail);assert abs(actual_head.z-actual_tail.z)<1e-5,(name,'nonhorizontal');assert abs(actual_head.y-actual_tail.y)<1e-5,(name,'nonfrontal')
s.render.resolution_x=1152;s.render.resolution_y=768;cam.data.ortho_scale=4.48415*1152/768;camera(0);s.render.filepath=str(P/f'{args.prefix}-tpose.png');bpy.ops.render.render(write_still=True);report['views']['tpose']={'yaw':0,'pitch':0,'resolution':[1152,768],'ortho_scale':cam.data.ortho_scale,'pose':'horizontal Tpose, static','joints':joints}
(P/f'{args.prefix}-extra-provenance.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
