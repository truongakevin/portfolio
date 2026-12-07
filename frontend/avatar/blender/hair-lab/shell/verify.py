from pathlib import Path
import json,struct,copy,hashlib
import numpy as np
base=Path('/tmp/claude-skull/final.glb');new=Path('/tmp/hair-lab-shell/candidate.glb')
def read(p):
 b=p.read_bytes();jl=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+jl]),b[28+jl:]
d,b=read(base);nd,nb=read(new);assert nb[:len(b)]==b,'Source binary altered'
node=next(n for n in d['nodes']if n.get('name')=='hair_messy');mi=node['mesh'];expected=copy.deepcopy(d);expected['meshes'][mi]=nd['meshes'][mi];expected['accessors']+=nd['accessors'][len(d['accessors']):];expected['bufferViews']+=nd['bufferViews'][len(d['bufferViews']):];expected['buffers'][0]['byteLength']=len(nb);assert nd==expected,'Unrelated metadata changed'
pr=nd['meshes'][mi]['primitives'][0]
def arr(i):
 ac=nd['accessors'][i];v=nd['bufferViews'][ac['bufferView']];n={'VEC3':3,'VEC4':4,'SCALAR':1}[ac['type']];return np.frombuffer(nb,dtype={5126:'<f4',5121:'u1',5125:'<u4'}[ac['componentType']],offset=v.get('byteOffset',0),count=ac['count']*n).reshape(-1,n)
p=arr(pr['attributes']['POSITION']);n=arr(pr['attributes']['NORMAL']);j=arr(pr['attributes']['JOINTS_0']);w=arr(pr['attributes']['WEIGHTS_0']);ix=arr(pr['indices']);assert np.isfinite(p).all();assert np.isfinite(n).all();assert abs(np.linalg.norm(n,axis=1)-1).max()<.001;assert (j[:,0]==5).all();assert (w[:,0]==1).all();assert ix.max()<len(p)
r={'sha256':hashlib.sha256(new.read_bytes()).hexdigest(),'source_binary_prefix_exact':True,'other_meshes_nodes_rig_materials_animations_exact':True,'all_vertices_head_joint':5,'vertices':len(p),'triangles':len(ix)//3,'hats':'No fit morphs, integration must use baseline hair under hats.'};new.with_suffix('.verification.json').write_text(json.dumps(r,indent=2));print(r)
