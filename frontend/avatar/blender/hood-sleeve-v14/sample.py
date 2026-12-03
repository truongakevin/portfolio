import bpy,json,math,sys,numpy as np
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;sys.path.insert(0,str(P.parent/'hoodie-v5'));from prototype import load_glb,pose
bpy.ops.wm.open_mainfile(filepath=str(P.parent/'surface-v4/exported-review.blend'));load_glb(P/'before.glb');pose('idle',1);d=json.loads((P/'controls-2d.json').read_text());out=[];dep=bpy.context.evaluated_depsgraph_get()
for c in d['controls']:
 v=c['view'];a=d['alignment'][v];u=(c['source'][0]-a['translate'][0])/a['uniform_scale'];vpx=(c['source'][1]-a['translate'][1])/a['uniform_scale'];yaw=math.radians(-30 if v=='three'else 0);pitch=math.radians(6 if v=='three'else 0);target=Vector((-.038925*math.cos(yaw),-.038925*math.sin(yaw),1.94235));forward=Vector((-math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),-math.sin(pitch)));right=Vector((math.cos(yaw),math.sin(yaw),0));up=right.cross(forward);origin=target-forward*12+right*((u-384)*4.48415/1152)+up*((576-vpx)*4.48415/1152);hit,loc,n,face,obj,m=bpy.context.scene.ray_cast(dep,origin,forward)
 if not hit:print('MISS',c);continue
 c['point']=[loc.x,loc.z,-loc.y];c['object']=obj.original.name;ev=obj.evaluated_get(dep);ids=list(ev.data.polygons[face].vertices);points=np.array([tuple(ev.matrix_world@ev.data.vertices[i].co)for i in ids]);bc=np.linalg.lstsq(np.vstack([points.T,np.ones(len(ids))]),np.r_[np.array(loc),1],rcond=None)[0];c['vertex_count']=len(ev.data.vertices);c['vertices']=ids;c['barycentric']=bc.tolist();out.append(c)
(P/'controls-3d.json').write_text(json.dumps(dict(controls=out,alignment=d['alignment']),indent=2));print('sampled',len(out),'of',len(d['controls']))
