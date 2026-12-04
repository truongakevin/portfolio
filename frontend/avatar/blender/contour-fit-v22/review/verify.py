import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
P=Path(__file__).parent;pa=argparse.ArgumentParser();pa.add_argument('--input',type=Path,default=P/'before.glb');pa.add_argument('--candidate',type=Path,default=P/'candidate.glb');args=pa.parse_args()
def read(p):
 r=p.read_bytes();n=struct.unpack_from('<I',r,12)[0];return json.loads(r[20:20+n]),r[28+n:]
j,b=read(args.input);k,c=read(args.candidate)
def array(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1,'VEC2':2}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
for key in ['skins','animations','images','textures','materials']:assert j[key]==k[key],key
for anim in j['animations']:
 for sam in anim['samplers']:
  for name in ['input','output']:
   idx=sam[name];assert np.array_equal(array(j,b,idx),array(k,c,idx)),('animation changed',idx)
for skin in j['skins']:
 idx=skin['inverseBindMatrices'];assert np.array_equal(array(j,b,idx),array(k,c,idx))
assert j['nodes']==k['nodes'][:len(j['nodes'])]
head=shoes=0
for mi,mesh in enumerate(j['meshes']):
 assert len(mesh['primitives'])==len(k['meshes'][mi]['primitives'])
 for pi,pr in enumerate(mesh['primitives']):
  other=k['meshes'][mi]['primitives'][pi];assert pr==other,('primitive metadata',mi,pi)
  idx=pr['indices'];assert np.array_equal(array(j,b,idx),array(k,c,idx)),('topology',mi,pi)
  at=pr['attributes'];ids=array(j,b,at['JOINTS_0']);w=array(j,b,at['WEIGHTS_0']);verts=array(j,b,at['POSITION']);new=array(k,c,at['POSITION']);norm=array(j,b,at['NORMAL']);newnorm=array(k,c,at['NORMAL']);mask=((w*(ids==5)).sum(1)>.99999)&(verts[:,1]>2.48);assert np.array_equal(verts[mask],new[mask]);assert np.array_equal(norm[mask],newnorm[mask]);head+=int(mask.sum())
  if pr.get('material') in [5,8,10]:assert np.array_equal(verts,new);assert np.array_equal(norm,newnorm);shoes+=len(verts)
  for name,idx in at.items():
   if name not in ['POSITION','NORMAL']:assert np.array_equal(array(j,b,idx),array(k,c,idx)),name
report={'sha256':hashlib.sha256(args.candidate.read_bytes()).hexdigest(),'animation_keys_exactly_identical':True,'original_bones_nodes_bind_matrices_unchanged':True,'head_position_normal_vertices_identical':head,'shoe_position_normal_vertices_identical':shoes,'original_weights_uvs_colors_identical':True,'primitive_topology_and_material_metadata_identical':True,'clips':[a['name']for a in k['animations']]};(P/'verification.json').write_text(json.dumps(report,indent=2));print(report)
