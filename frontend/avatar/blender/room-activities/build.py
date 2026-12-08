"""Selected Mini Kevin room rig, four quiet activity loops in actual bone basis."""
import bpy,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
OUT=Path('/tmp/room-avatar-activities');OUT.mkdir(exist_ok=True)
SOURCE=Path('/tmp/hair-lab-layered-volume/candidate.glb')
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(SOURCE))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
# Export only authored default outfit, with all covered base surfaces hidden.
meshes=[o for o in bpy.data.objects if o.type=='MESH'];hides=set()
for o in meshes:
 if o.get('mk_default') or o.get('mk_always'):hides.update(filter(None,o.get('mk_hides','').split(',')))
for o in meshes:
 keep=bool(o.get('mk_default') or o.get('mk_always'))and not(o.get('mk_slot')=='body' and o.get('mk_variant')in hides)
 if not keep:bpy.data.objects.remove(o,do_unlink=True)
for tr in list(rig.animation_data.nla_tracks):rig.animation_data.nla_tracks.remove(tr)
rig.animation_data.action=None
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
for o in bpy.data.objects:
 if o.type=='MESH' and o.data.shape_keys:
  if o.data.shape_keys.animation_data:o.data.shape_keys.animation_data_clear()
  for k in o.data.shape_keys.key_blocks:k.value=0
scene=bpy.context.scene;scene.render.fps=24
rest={b.name:b.matrix_local.to_quaternion()for b in rig.data.bones}
rest_direction={b.name:(b.tail_local-b.head_local).normalized()for b in rig.data.bones}
def direction(name,v):
 p=rig.pose.bones[name];b=rig.data.bones[name];parent=p.parent
 chain=(parent.matrix.to_quaternion()@parent.bone.matrix_local.to_quaternion().inverted()@rest[name])if parent else rest[name]
 desired=rest_direction[name].rotation_difference(Vector(v).normalized())@rest[name]
 p.rotation_quaternion=chain.inverted()@desired;bpy.context.view_layer.update()
def reset():
 for p in rig.pose.bones:p.rotation_mode='QUATERNION';p.location=(0,0,0);p.scale=(1,1,1);p.rotation_quaternion=(1,0,0,0)
 bpy.context.view_layer.update()
def pose(activity,t):
 reset();wave=math.sin(t*2*math.pi);quiet=math.sin(t*2*math.pi)
 # Upright body directions. Sleep whole-rig orientation is applied last.
 lean=-.04 if activity=='DeskWork' else .28 if activity=='LoungePhone' else 0
 direction('spine',(0,lean,1));direction('chest',(0,lean,1))
 if activity=='Sleep':direction('neck',(0,-.65,1));direction('head',(0,-.65,1))
 elif activity=='LoungePhone':direction('neck',(0,-.16,1));direction('head',(0,-.16,1))
 elif activity=='DeskWork':direction('head',(0,-.12,1))
 for side,s in [('L',1),('R',-1)]:
  if activity=='Sleep':
   direction('thigh.'+side,(s*.045,-.02,-1));direction('shin.'+side,(0,.04,-1));direction('foot.'+side,(0,-1,-.35))
   direction('upper_arm.'+side,(s*.15,-.06,-1));direction('forearm.'+side,(-s*.15,-.08,-1));direction('hand.'+side,(-s*.05,-.1,-1))
  else:
   spread=.10 if activity=='ToiletSit' else .03
   direction('thigh.'+side,(s*spread,-1,-.015));direction('shin.'+side,(s*.025,.04,-1));direction('foot.'+side,(0,-1,-.20))
   if activity=='DeskWork':
    direction('upper_arm.'+side,(s*.16,-.40,-.90));direction('forearm.'+side,(-s*.34,-1,.43+(.045*wave if side=='L' else -.045*wave)));direction('hand.'+side,(0,-1,-.10))
   elif activity=='LoungePhone':
    direction('upper_arm.'+side,(s*.02,-.32,-1));direction('forearm.'+side,(-s*.46,-.76,.42));direction('hand.'+side,(-s*.30,-.85,.45))
   else:
    direction('upper_arm.'+side,(s*.08,-.35,-.94));direction('forearm.'+side,(-s*.18,-.9,-.6));direction('hand.'+side,(0,-1,-.12))
  direction('fingers.'+side,(-s*.35,-.82,.12)if activity=='LoungePhone'else(0,-1,-.06)if activity=='DeskWork'else(0,-.1,-1))
 # Very small chest/neck breathing through rotation, not limb scale.
 p=rig.pose.bones['chest'];p.rotation_quaternion=p.rotation_quaternion@Quaternion((1,0,0),.003*quiet)
 if activity=='Sleep':rig.pose.bones['root'].rotation_quaternion=Quaternion((1,0,0),-math.pi/2)
 if activity=='LoungePhone':
  p=rig.pose.bones['fingertips.R'];p.rotation_quaternion=Quaternion((1,0,0),.06+.06*wave)
 bpy.context.view_layer.update()
metadata={'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'units':'meters in authored GLB; integration scales uniformly to room','axes':{'up':'+Y','standing_front':'+Z','sleep_head_toward':'-Z','sleep_face':'+Y'},'activities':{}}
for name,duration in [('Sleep',6),('DeskWork',3),('LoungePhone',4),('ToiletSit',5)]:
 action=bpy.data.actions.new(name);rig.animation_data.action=action
 frames=int(duration*24)
 for frame in range(0,frames+1,6):
  rig.animation_data.action=None;scene.frame_set(frame);pose(name,frame/frames);rig.animation_data.action=action
  for p in rig.pose.bones:p.keyframe_insert('rotation_quaternion',frame=frame,group=p.name)
 track=rig.animation_data.nla_tracks.new();track.name=name;strip=track.strips.new(name,0,action);strip.name=name;track.mute=True
 pose(name,0)
 dg=bpy.context.evaluated_depsgraph_get();points=[]
 for o in [o for o in bpy.data.objects if o.type=='MESH']:
  ev=o.evaluated_get(dg);me=ev.to_mesh();points.extend(ev.matrix_world@v.co for v in me.vertices);ev.to_mesh_clear()
 def gl(v):return [v.x,v.z,-v.y]
 bounds={'min':[min(gl(v)[i]for v in points)for i in range(3)],'max':[max(gl(v)[i]for v in points)for i in range(3)]}
 seat=[0,.235,0]if name!='Sleep'else[0,-.080,-.36]
 metadata['activities'][name]={'duration':duration,'contactAnchor':seat,'contact':'seat center under hips'if name!='Sleep'else'mattress body-back contact, longitudinal center','bounds':bounds,'hands':{side:gl(rig.pose.bones['hand.'+side].head)for side in ['L','R']}}
rig.animation_data.action=None
for tr in rig.animation_data.nla_tracks:tr.mute=False
# Body remains canonical selected appearance, separate phone attachment is integration-owned.
rig['room_activity_rig']=True
scene.frame_start=0;scene.frame_end=144
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'room-avatar.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT/'room-avatar.glb'),export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_force_sampling=True,export_frame_range=False,export_skins=True,export_morph=True,export_extras=True,export_yup=True)
metadata['sha256']=hashlib.sha256((OUT/'room-avatar.glb').read_bytes()).hexdigest();metadata['bytes']=(OUT/'room-avatar.glb').stat().st_size
(OUT/'metadata.json').write_text(json.dumps(metadata,indent=2));print(json.dumps(metadata,indent=2))
