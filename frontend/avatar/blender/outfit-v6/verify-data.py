import json,struct,hashlib,argparse,numpy as np
from pathlib import Path
P=Path(__file__).parent
parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=P.parent/'surface-v4/candidate.glb');parser.add_argument('--candidate',type=Path,default=P/'candidate.glb');args=parser.parse_args()
def read(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
j,b=read(args.input);k,c=read(args.candidate)
def data(j,b,i):
 a=j['accessors'][i];ids=([a['bufferView']]if'bufferView'in a else [])+([a['sparse'][q]['bufferView']for q in ['indices','values']]if'sparse'in a else []);return [b[j['bufferViews'][q].get('byteOffset',0):j['bufferViews'][q].get('byteOffset',0)+j['bufferViews'][q]['byteLength']]for q in ids]
allowed=set();head=0
for mesh in j['meshes']:
 for p in mesh['primitives']:
  if p.get('material')not in[0,2,6,9,11]:continue
  allowed.update(p['attributes'][n]for n in['POSITION','NORMAL']);allowed.update(t['POSITION']for t in p.get('targets',[])if'POSITION'in t)
  a=p['attributes']['POSITION'];v=np.frombuffer(data(j,b,a)[0],'<f4').reshape(-1,3);v2=np.frombuffer(data(k,c,a)[0],'<f4').reshape(-1,3);mask=v[:,1]>2.6;assert np.array_equal(v[mask],v2[mask]);n=p['attributes']['NORMAL'];n1=np.frombuffer(data(j,b,n)[0],'<f4').reshape(-1,3);n2=np.frombuffer(data(k,c,n)[0],'<f4').reshape(-1,3);assert np.array_equal(n1[mask],n2[mask]);head+=int(mask.sum())
for i in range(len(j['accessors'])):
 if i not in allowed:assert data(j,b,i)==data(k,c,i),i
for field in['animations','nodes','skins','materials','meshes']:assert j[field]==k[field],field
for a,z in zip(j['accessors'],k['accessors']):assert {q:v for q,v in a.items()if q not in ['min','max']}=={q:v for q,v in z.items()if q not in ['min','max']}
out={'sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),'head_vertices_and_normals_unchanged':head,'non_geometry_accessors_identical':True,'scene_and_animation_definitions_identical':True,'clips':[a['name']for a in k['animations']]};(P/'verification.json').write_text(json.dumps(out,indent=2));print(out)
