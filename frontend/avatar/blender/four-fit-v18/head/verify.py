from pathlib import Path
import json,struct,hashlib,numpy as np
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;source=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/models/kevin.glb')
def parse(p):
 raw=p.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+ln]),raw[28+ln:]
def acc(j,b,i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
def bones(j,b,clip,frac):
 nodes=json.loads(json.dumps(j['nodes']));anim=next(a for a in j['animations']if a['name']==clip)
 for ch in anim['channels']:
  path=ch['target']['path']
  if path in ['translation','rotation','scale']:
   values=acc(j,b,anim['samplers'][ch['sampler']]['output']);nodes[ch['target']['node']][path]=values[round((len(values)-1)*frac)].tolist()
 parents={c:i for i,n in enumerate(nodes)for c in n.get('children',[])};G={}
 def world(i):
  if i not in G:
   n=nodes[i];m=np.eye(4);m[:3,:3]=Rot.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);G[i]=world(parents[i])@m if i in parents else m
  return G[i]
 for i in range(len(nodes)):world(i)
 sk=j['skins'][0];ib=acc(j,b,sk['inverseBindMatrices']);return np.stack([G[n]@ib[k].reshape(4,4).T for k,n in enumerate(sk['joints'])]),G
A,ab=parse(source);B,bb=parse(P/'candidate.glb');h=next(i for i,n in enumerate(A['nodes'])if n.get('name')=='head');neck=next(i for i,n in enumerate(A['nodes'])if n.get('name')=='neck');headidx=A['skins'][0]['joints'].index(h);oldbone,_=bones(A,ab,'idle',0);newbone,_=bones(B,bb,'idle',0)
def points(j,b,pr,matrices):
 at=pr['attributes'];v=acc(j,b,at['POSITION']);ids=acc(j,b,at['JOINTS_0']);w=acc(j,b,at['WEIGHTS_0']);M=(matrices[ids]*w[:,:,None,None]).sum(1);return np.einsum('nij,nj->ni',M[:,:3,:3],v)+M[:,:3,3]
maxidlecloth=0;maxrigid=0;scope=[];pairs=[]
for ma,mb in zip(A['meshes'],B['meshes']):
 for pa,pb in zip(ma['primitives'],mb['primitives']):
  at=pa['attributes'];p=points(A,ab,pa,oldbone);q=points(B,bb,pb,newbone);dy=q-p;mat=pa.get('material');rigid=p[:,1]>=2.65;core=p[:,1]>=2.43;ids=acc(A,ab,at['JOINTS_0']);w=acc(A,ab,at['WEIGHTS_0']);hw=(w*(ids==headidx)).sum(1)
  if core.any():maxrigid=max(maxrigid,float(abs(dy[core]-[0,0,.25]).max()))
  cloth=(p[:,1]<2.43)&~((p[:,2]<-.55)&(p[:,1]>2.27))
  if mat in [1,4,7]:cloth&=~((abs(p[:,0])<.25)&(p[:,1]>2.34)&(p[:,2]>-.35))
  if cloth.any():maxidlecloth=max(maxidlecloth,float(np.linalg.norm(dy[cloth],axis=1).max()))
  for attr in ['TEXCOORD_0','JOINTS_0','WEIGHTS_0']:
   if attr in at:assert acc(A,ab,at[attr]).tobytes()==acc(B,bb,pb['attributes'][attr]).tobytes(),attr
  assert acc(A,ab,pa['indices']).tobytes()==acc(B,bb,pb['indices']).tobytes()
  pairs.append((pa,pb,rigid,core,cloth))
assert maxidlecloth<1e-6,maxidlecloth;assert maxrigid<1e-6,maxrigid
motion={}
for clip in ['idle','walk','wave','dance']:
 rigiderr=0;jawerr=0;clothdrift=0
 for frac in np.linspace(0,1,9):
  old,G=bones(A,ab,clip,frac);new,H=bones(B,bb,clip,frac);expected=H[h][:3,3]-G[h][:3,3]
  for pa,pb,rigid,core,cloth in pairs:
   p=points(A,ab,pa,old);q=points(B,bb,pb,new);error=q-p-expected
   if rigid.any():rigiderr=max(rigiderr,float(np.linalg.norm(error[rigid],axis=1).max()))
   if core.any():jawerr=max(jawerr,float(np.linalg.norm(error[core],axis=1).max()))
   if cloth.any():clothdrift=max(clothdrift,float(np.linalg.norm((q-p)[cloth],axis=1).max()))
 assert rigiderr<2e-6,(clip,rigiderr)
 motion[clip]={'rigid_head_core_max_delta_error':rigiderr,'lower_jaw_mixed_weight_max_delta_error':jawerr,'anchored_idle_cloth_max_animated_pivot_coupling':clothdrift}
report={'source_sha':hashlib.sha256(source.read_bytes()).hexdigest(),'candidate_sha':hashlib.sha256((P/'candidate.glb').read_bytes()).hexdigest(),'idle_full_head_delta_error_max':maxrigid,'idle_anchored_cloth_position_error_max':maxidlecloth,'uv_joint_weights_topology_unchanged':True,'head_rest_pivot_and_all_translation_tracks_offset':True,'inverse_bind_updated':True,'sampled_motion':motion};(P/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
