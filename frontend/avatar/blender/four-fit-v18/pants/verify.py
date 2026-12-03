from pathlib import Path
import json,struct,hashlib,numpy as np
P=Path(__file__).parent;source=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/models/kevin.glb')
def parse(p):
 raw=p.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+ln]),raw[28+ln:]
def acc(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
a,b=parse(source);c,d=parse(P/'candidate.glb');assert a['nodes']==c['nodes'];assert a['skins']==c['skins'];assert a['animations']==c['animations'];assert a['meshes']==c['meshes'];changed=[]
protected=set()
for mesh in a['meshes']:
 for pr in mesh['primitives']:
  for attr,ix in pr['attributes'].items():
   if attr not in ['POSITION','NORMAL']:protected.add(ix)
  protected.add(pr['indices'])
  if pr.get('material')!=0:protected.update(pr['attributes'].values())
protected_bones=[k for k,n in enumerate(a['skins'][0]['joints'])if a['nodes'][n].get('name')in ['head','neck']or a['nodes'][n].get('name','').startswith(('upper_arm.','forearm.','hand.'))]
for mesh in a['meshes']:
 for pr in mesh['primitives']:
  at=pr['attributes'];ids=acc(a,b,at['JOINTS_0']);weights=acc(a,b,at['WEIGHTS_0']);mask=(weights*np.isin(ids,protected_bones)).sum(1)>1e-6
  assert np.array_equal(acc(a,b,at['POSITION'])[mask],acc(c,d,at['POSITION'])[mask]),'Protected limb/head coordinates changed'
for an in a['animations']:
 for sampler in an['samplers']:protected.update([sampler['input'],sampler['output']])
for sk in a['skins']:protected.add(sk['inverseBindMatrices'])
for ix in protected:assert acc(a,b,ix).tobytes()==acc(c,d,ix).tobytes(),ix
for i,(aa,cc)in enumerate(zip(a['accessors'],c['accessors'])):
 if 'bufferView' in aa and acc(a,b,i).tobytes()!=acc(c,d,i).tobytes():changed.append(i)
report={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256((P/'candidate.glb').read_bytes()).hexdigest(),'nodes_skins_clips_mesh_structure_identical':True,'uv_indices_joint_weights_animation_arrays_unchanged':True,'nonmain_materials_unchanged':True,'head_neck_arm_hand_weighted_vertices_unchanged':True,'changed_accessors':changed,'clips':[x['name']for x in a['animations']]};(P/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
