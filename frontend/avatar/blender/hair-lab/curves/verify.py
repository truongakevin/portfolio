"""Verify the curve hair candidate independently against the original GLB."""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);a=p.parse_args()
def read(path):
 r=path.read_bytes();l=struct.unpack_from('<I',r,12)[0];return json.loads(r[20:20+l]),r[28+l:]
d,b=read(a.before);nd,nb=read(a.after);assert nb[:len(b)]==b
assert nd['accessors'][:len(d['accessors'])]==d['accessors'];assert nd['bufferViews'][:len(d['bufferViews'])]==d['bufferViews']
for key in d:
 if key not in ['meshes','accessors','bufferViews','buffers']:assert d[key]==nd[key],key
for i,m in enumerate(d['meshes']):
 if i!=19:assert m==nd['meshes'][i],i
pr=nd['meshes'][19]['primitives'][0]
def arr(i):
 ac=nd['accessors'][i];v=nd['bufferViews'][ac['bufferView']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[ac['type']];return np.ndarray((ac['count'],n),dtype={5121:'u1',5125:'<u4',5126:'<f4'}[ac['componentType']],buffer=nb,offset=v.get('byteOffset',0))
p=arr(pr['attributes']['POSITION']);n=arr(pr['attributes']['NORMAL']);ix=arr(pr['indices']);assert np.isfinite(p).all()and np.isfinite(n).all();assert abs(np.linalg.norm(n,axis=1)-1).max()<.003;assert ix.max()<len(p);j=arr(pr['attributes']['JOINTS_0']);w=arr(pr['attributes']['WEIGHTS_0']);assert np.all(j[:,0]==5);assert np.all(w[:,0]==1)and np.all(w[:,1:]==0)
r={'sha256':hashlib.sha256(a.after.read_bytes()).hexdigest(),'binary_prefix_exact':True,'nonhair_metadata_exact':True,'indices_in_range':True,'unit_normals':True,'head_joint':5,'vertices':len(p),'triangles':len(ix)//3,'hats':'No authored morphs. Parent must use V9 hair under hats.'};a.after.with_suffix('.verification.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
