import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(P/'candidate.blend'))
for ob in list(bpy.context.scene.objects):
 if ob.type in ['MESH','ARMATURE']:bpy.data.objects.remove(ob,do_unlink=True)
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
bpy.ops.import_scene.gltf(filepath=str(P/'candidate.glb'))
s=bpy.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE');cam=s.camera;s.render.resolution_x=640;s.render.resolution_y=720;s.render.resolution_percentage=100;s.cycles.samples=16
print('EXPORTED_ACTIONS',[(a.name,list(a.frame_range)) for a in bpy.data.actions])
for name,frame in [('idle',1),('wave',31),('walk',17),('dance',37)]:
 action=next(a for a in bpy.data.actions if name in a.name and any('pose.bones' in f.data_path for f in a.fcurves));rig.animation_data.action=action
 for obj in s.objects:
  if obj.type=='MESH' and obj.data.shape_keys:
   sk=obj.data.shape_keys;sk.animation_data_create();sk.animation_data.action=next((a for a in bpy.data.actions if name in a.name and any('key_blocks' in f.data_path for f in a.fcurves)),None)
 s.frame_set(frame)
 for view,loc in [('front',(0,-10,2.1)),('three',(5,-9,3.0)),('side',(10,0,2.1))]:
  cam.location=loc;cam.rotation_euler=(Vector((0,0,1.98))-cam.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(P/f'exported-{name}-{view}.png');bpy.ops.render.render(write_still=True)
rig.animation_data.action=next(a for a in bpy.data.actions if 'idle' in a.name and any('pose.bones' in f.data_path for f in a.fcurves));s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(P/'exported-review.blend'))
(P/'export-review.json').write_text(json.dumps({'candidate_sha256':hashlib.sha256((P/'candidate.glb').read_bytes()).hexdigest(),'actions':[a.name for a in bpy.data.actions],'meshes':[o.name for o in s.objects if o.type=='MESH'],'renders':'exported-{idle,wave,walk,dance}-{front,three,side}.png'},indent=2))
