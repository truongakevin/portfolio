"""Measure exported sampled skin geometry, rather than authoring-time matrices."""
import bpy,json,math,hashlib
from pathlib import Path
OUT=Path('/tmp/room-avatar-activities');bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(OUT/'room-avatar.glb'));rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for tr in rig.animation_data.nla_tracks:tr.mute=True
scene=bpy.context.scene;scene.render.fps=24
report={'modelSha256':hashlib.sha256((OUT/'room-avatar.glb').read_bytes()).hexdigest(),'bytes':(OUT/'room-avatar.glb').stat().st_size,'standingHeight':.98,'axes':{'up':'+Y','front':'+Z','sleepHeadToward':'-Z','sleepFace':'+Y'},'sleepClipContainsLyingRotation':True,'activities':{}}
def gl(v):return [v.x,v.z,-v.y]
for name,duration in [('Sleep',10),('DeskWork',8),('LoungePhone',8),('ToiletSit',12),('CouchTV',8),('BrushTeeth',8),('Shower',8)]:
 action=next(a for a in bpy.data.actions if a.name.startswith(name+'_MK_Rig'));rig.animation_data.action=action;samples=[]
 for t in [0,.25,.5,.75,1]:
  scene.frame_set(round(t*duration*24));bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();points=[]
  for o in [o for o in bpy.data.objects if o.type=='MESH' and o.get('mk_slot')]:
   ev=o.evaluated_get(dg);me=ev.to_mesh();points.extend(gl(ev.matrix_world@v.co)for v in me.vertices);ev.to_mesh_clear()
  assert all(math.isfinite(x)for p in points for x in p)
  samples.append({'phase':t,'bounds':{'min':[min(p[i]for p in points)for i in range(3)],'max':[max(p[i]for p in points)for i in range(3)]},'hips':gl(rig.pose.bones['hips'].head),'hands':{s:gl(rig.pose.bones['hand.'+s].head)for s in ['L','R']},'feet':{s:gl(rig.pose.bones['foot.'+s].head)for s in ['L','R']}})
 report['activities'][name]={'duration':duration,'contactAnchor':[.038,-.247,-.396]if name=='Sleep'else[0,.235,.085]if name=='LoungePhone'else[0,.235,.036]if name=='CouchTV'else[0,0,0]if name in('BrushTeeth','Shower')else[0,.235,0],'contact':'left-side mattress plane'if name=='Sleep'else'underside of pants beneath hips','samples':samples}
(OUT/'metadata.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
