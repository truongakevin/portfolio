import bpy,json,numpy as np
from mathutils import Vector
from pathlib import Path
P=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(P/'candidate.blend'));r=bpy.data.objects['Kevin_Rig'];s=bpy.context.scene;cam=s.camera
out=P/'loops';out.mkdir(exist_ok=True);s.render.resolution_x=400;s.render.resolution_y=460;s.render.resolution_percentage=100;s.cycles.samples=8;cam.data.ortho_scale=5.1
meshes=[o for o in s.objects if o.type=='MESH'];data={}
for o in meshes:
 v=np.array([v.co[:] for v in o.data.vertices]);e=np.array([e.vertices[:] for e in o.data.edges]);l=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1);data[o.name]=(e,l)
audit={}
for name,N in [('idle',120),('wave',96),('walk',48),('dance',96)]:
 r.animation_data.action=bpy.data.actions[name];record={'max_edge_stretch':0,'min_edge_stretch':1,'min_sole_z':999,'max_sole_z':-999,'worst':None};audit[name]=record
 for f in range(1,N+2):
  s.frame_set(f)
  for ob in meshes:
   if ob.data.shape_keys:
    t=(f-1)/96
    def ease(v):
     v=max(0,min(1,v));return v*v*(3-2*v)
    value=ease(t/.16) if t<.16 else (1 if t<=.70 else (1-ease((t-.70)/.24)))
    ob.data.shape_keys.key_blocks['WaveSleeveRelax'].value=value if name=='wave' else 0
  deps=bpy.context.evaluated_depsgraph_get()
  for o in meshes:
   ev=o.evaluated_get(deps);m=ev.to_mesh();v=np.array([ev.matrix_world@q.co for q in m.vertices]);e,l=data[o.name];ratio=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)/np.maximum(l,1e-8);mask=l>.008
   if mask.any():
    values=np.where(mask,ratio,0);i=int(values.argmax())
    if values[i]>record['max_edge_stretch']:record.update(max_edge_stretch=float(values[i]),worst={'mesh':o.name,'frame':f,'rest_edge':float(l[i]),'change':float(l[i]*(values[i]-1)),'edge':int(i),'rest_position':list(o.data.vertices[int(e[i,0])].co)})
    record['min_edge_stretch']=min(record['min_edge_stretch'],float(ratio[mask].min()))
   if o.name.startswith('Platform'):
    record['min_sole_z']=min(record['min_sole_z'],float(v[:,2].min()));record['max_sole_z']=max(record['max_sole_z'],float(v[:,2].min()))
   ev.to_mesh_clear()
  if False:
   for view,loc in [('front',(0,-10,2.1)),('side',(10,0,2.1))]:
    if view=='side' and name!='walk':continue
    cam.location=loc;cam.rotation_euler=(Vector((0,0,1.98))-cam.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(out/f'{name}-{view}-{f:03}.png');bpy.ops.render.render(write_still=True)
(P/'deformation-audit.json').write_text(json.dumps(audit,indent=2));print('VERIFIED',audit)
