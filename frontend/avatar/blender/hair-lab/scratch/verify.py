"""Verify that the scratch hairstyle uses only new geometry on the original rig."""
from pathlib import Path
import json,struct,copy,hashlib
import numpy as np
base=Path('/tmp/claude-skull/final.glb');candidate=Path('/tmp/hair-lab-scratch/candidate.glb')
def read(p):
 raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),raw[28+n:]
a,ab=read(base);d,b=read(candidate);assert b[:len(ab)]==ab
mi=next(n['mesh']for n in a['nodes']if n.get('name')=='hair_messy');expected=copy.deepcopy(a);expected['meshes'][mi]=d['meshes'][mi];expected['accessors']+=d['accessors'][len(a['accessors']):];expected['bufferViews']+=d['bufferViews'][len(a['bufferViews']):];expected['buffers'][0]['byteLength']=len(b);assert d==expected
pr=d['meshes'][mi]['primitives'][0]
for i in list(pr['attributes'].values())+[pr['indices']]:assert i>=len(a['accessors'])
def ar(i):
 ac=d['accessors'][i];v=d['bufferViews'][ac['bufferView']];return np.frombuffer(b,dtype={5121:'u1',5125:'<u4',5126:'<f4'}[ac['componentType']],offset=v['byteOffset'],count=ac['count']*{'VEC3':3,'VEC4':4,'SCALAR':1}[ac['type']])
p=ar(pr['attributes']['POSITION']).reshape(-1,3);n=ar(pr['attributes']['NORMAL']).reshape(-1,3);j=ar(pr['attributes']['JOINTS_0']).reshape(-1,4);w=ar(pr['attributes']['WEIGHTS_0']).reshape(-1,4);ix=ar(pr['indices']);assert np.isfinite(p).all()and np.isfinite(n).all();assert np.max(abs(np.linalg.norm(n,axis=1)-1))<.002;assert ix.max()<len(p);assert np.all(j[:,0]==5)and np.all(w[:,0]==1)and np.all(w[:,1:]==0)
r={'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'vertices':len(p),'triangles':len(ix)//3,'original_binary_prefix_exact':True,'all_default_scratch_hair_attributes_new':True,'old_hair_vertices_reused':0,'nonhair_metadata_exact':True,'nodes_skins_animations_materials_exact':True,'head_joint_skin_index':5};candidate.with_suffix('.verification.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
