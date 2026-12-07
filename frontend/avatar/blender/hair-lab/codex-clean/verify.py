"""Verify only hair topology/positions/normals have been replaced."""
from pathlib import Path
import json,struct,copy,hashlib
import numpy as np
OUT=Path('/tmp/hair-lab-codex-clean')
def read(p):
 r=Path(p).read_bytes();n=struct.unpack_from('<I',r,12)[0];return json.loads(r[20:20+n]),r[28+n:],r
s,sb,_=read('/tmp/hair-lab-codex-v22/candidate.glb');d,b,r=read(OUT/'candidate.glb');expected=copy.deepcopy(s);node=next(n for n in d['nodes']if n.get('name')=='hair_messy');mi=node['mesh'];expected['meshes'][mi]=d['meshes'][mi];expected['accessors']=d['accessors'];expected['bufferViews']=d['bufferViews'];expected['buffers'][0]['byteLength']=d['buffers'][0]['byteLength'];assert d==expected;assert b[:len(sb)]==sb
assert d['accessors'][:len(s['accessors'])]==s['accessors'];assert d['bufferViews'][:len(s['bufferViews'])]==s['bufferViews']
def arr(i):
 ac=d['accessors'][i];v=d['bufferViews'][ac['bufferView']];k={'VEC3':3,'VEC4':4,'SCALAR':1}[ac['type']];return np.frombuffer(b,dtype={5126:'<f4',5125:'<u4',5121:'u1'}[ac['componentType']],count=ac['count']*k,offset=v.get('byteOffset',0)+ac.get('byteOffset',0)).reshape(-1,k)
for p in d['meshes'][mi]['primitives']:
 j=arr(p['attributes']['JOINTS_0']);w=arr(p['attributes']['WEIGHTS_0']);nn=arr(p['attributes']['NORMAL']);assert np.all(j[:,0]==5);assert np.all(w[:,0]==1);assert np.all(w[:,1:]==0);assert np.max(abs(np.linalg.norm(nn,axis=1)-1))<.001
report={'passed':True,'sha256':hashlib.sha256(r).hexdigest(),'protected':'All nonhair meshes, rig, five animation arrays, materials and original binary prefix exact. Only hair mesh pointers/name and appended accessors/views change.','head_joint':5,'primitives':len(d['meshes'][mi]['primitives'])};(OUT/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
