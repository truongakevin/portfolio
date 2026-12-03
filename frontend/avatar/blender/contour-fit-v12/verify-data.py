import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
P=Path(__file__).parent;pa=argparse.ArgumentParser();pa.add_argument('--input',type=Path,default=P.parent/'shoulder-hood-v11/candidate.glb');pa.add_argument('--candidate',type=Path,default=P/'candidate.glb');args=pa.parse_args()
def read(p):
 r=p.read_bytes();n=struct.unpack_from('<I',r,12)[0];return json.loads(r[20:20+n]),r[28+n:]
j,b=read(args.input);k,c=read(args.candidate)
def raw(j,b,i):
 a=j['accessors'][i];ids=([a['bufferView']]if'bufferView'in a else [])+([a['sparse'][q]['bufferView']for q in['indices','values']]if'sparse'in a else []);return [b[j['bufferViews'][q].get('byteOffset',0):j['bufferViews'][q].get('byteOffset',0)+j['bufferViews'][q]['byteLength']]for q in ids]
def array(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],count=a['count']*{'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
allowed=set();head=0;pants=0
for mesh in j['meshes']:
 for q in mesh['primitives']:
  at=q['attributes'];allowed.update(at[t]for t in['POSITION','NORMAL']);allowed.update(t['POSITION']for t in q.get('targets',[])if'POSITION'in t)
  v=array(j,b,at['POSITION']);w=array(k,c,at['POSITION']);n=array(j,b,at['NORMAL']);nn=array(k,c,at['NORMAL']);low=np.full(len(v),q.get('material') in [5,8,10]);assert np.array_equal(v[low],w[low]);assert np.array_equal(n[low],nn[low]);pants+=int(low.sum())
  if 'JOINTS_0'in at:
   ids=array(j,b,at['JOINTS_0']);weights=array(j,b,at['WEIGHTS_0']);mask=(weights*(ids==5)).sum(1)>.99999;mask&=v[:,1]>2.48;assert np.array_equal(v[mask],w[mask]);assert np.array_equal(n[mask],nn[mask]);head+=int(mask.sum())
for skin in j['skins']:
 allowed.add(skin['inverseBindMatrices']);old=array(j,b,skin['inverseBindMatrices']);new=array(k,c,skin['inverseBindMatrices']);
 for z,node in enumerate(skin['joints']):
  if not j['nodes'][node].get('name','').startswith(('upper_arm','forearm','hand')):assert np.array_equal(old[z],new[z])
for anim in j['animations']:
 for ch in anim['channels']:
  name=j['nodes'][ch['target']['node']].get('name','');path=ch['target']['path'];change=(path=='translation'and name.startswith(('upper_arm','hand')))or(path=='rotation'and name.startswith('upper_arm'))
  if change:allowed.add(anim['samplers'][ch['sampler']]['output'])
for i in range(len(j['accessors'])):
 if i not in allowed:assert raw(j,b,i)==raw(k,c,i),i
for key in['nodes','materials','images','textures','meshes','skins','animations']:assert j[key]==k[key],key
for a,z in zip(j['accessors'],k['accessors']):assert {q:v for q,v in a.items()if q not in['min','max']}=={q:v for q,v in z.items()if q not in['min','max']}
report={'candidate_sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),'head_position_normal_vertices_identical':head,'shoe_surface_position_normal_vertices_identical':pants,'weights_uv_color_texture_materials_identical':True,'nonarm_animation_data_identical':True,'nonarm_inverse_bind_matrices_identical':True,'clips':[a['name']for a in k['animations']],'joint_count':len(j['skins'][0]['joints'])};(P/'verification.json').write_text(json.dumps(report,indent=2));print(report)
