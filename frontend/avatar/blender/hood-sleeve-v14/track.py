import bpy,json,math,sys,numpy as np
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;sys.path.insert(0,str(P.parent/'hoodie-v5'));from prototype import load_glb,pose
bpy.ops.wm.open_mainfile(filepath=str(P.parent/'surface-v4/exported-review.blend'));d=json.loads((P/'controls-3d.json').read_text());out={}
for version in ['before','candidate']:
 load_glb(P/f'{version}.glb');pose('idle',1);dep=bpy.context.evaluated_depsgraph_get();cs=[]
 for c in d['controls']:
  o=next(o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)==c['vertex_count']).evaluated_get(dep);loc=sum(((o.matrix_world@o.data.vertices[i].co)*w for i,w in zip(c['vertices'],c['barycentric'])),Vector((0,0,0)));p=np.array([loc.x,loc.z,-loc.y]);three=c['view']=='three';yaw=math.radians(-30 if three else 0);pitch=math.radians(6 if three else 0);al=d['alignment'][c['view']];scale=1152/4.48415;u=384+(np.cos(yaw)*p[0]-np.sin(yaw)*p[2]+.038925)*scale;v=576-(-np.sin(yaw)*np.sin(pitch)*p[0]+np.cos(pitch)*(p[1]-1.94235)-np.cos(yaw)*np.sin(pitch)*p[2])*scale;projected=[u*al['uniform_scale']+al['translate'][0],v*al['uniform_scale']+al['translate'][1]];cs.append(dict(c,projected=projected))
 out[version]=cs
(P/'tracked-landmarks.json').write_text(json.dumps(out,indent=2))
