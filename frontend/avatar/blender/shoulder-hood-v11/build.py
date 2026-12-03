import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;pa=argparse.ArgumentParser();pa.add_argument('--input',type=Path,default=P.parent/'shape-v10/neck-source.glb');pa.add_argument('--output',type=Path,default=P/'candidate.glb');pa.add_argument('--expected-sha',default='ff81b160614830c58042a8d81c745678c8c6cf61b6a1e33523b1f9bc722cdd8e');args=pa.parse_args();raw=args.input.read_bytes();assert hashlib.sha256(raw).hexdigest()==args.expected_sha,'Unexpected neck-stage source';L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);b=bytearray(raw[28+L:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]),dtype={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4'}[a['componentType']],buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
parents={c:i for i,n in enumerate(j['nodes'])for c in n.get('children',[])}
def worlds():
 G={}
 def calc(i):
  if i in G:return G[i]
  n=j['nodes'][i];M=np.eye(4);M[:3,:3]=Rot.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1]*3));M[:3,3]=n.get('translation',[0]*3);G[i]=calc(parents[i])@M if i in parents else M;return G[i]
 for i in range(len(j['nodes'])):calc(i)
 return G
oldG=worlds();names={n.get('name'):i for i,n in enumerate(j['nodes'])};deltas={}
for side,sign in [('L',-1),('R',1)]:
 i=names['upper_arm.'+side];d=np.array([-sign*.17,0,0]);deltas[i]=d;j['nodes'][i]['translation']=(np.array(j['nodes'][i]['translation'])+d).tolist()
 i=names['hand.'+side];t=np.array(j['nodes'][i]['translation']);d=-t/np.linalg.norm(t)*.040;deltas[i]=d;j['nodes'][i]['translation']=(t+d).tolist()
newG=worlds()
for skin in j['skins']:
 ib=acc(skin['inverseBindMatrices'])
 for k,node in enumerate(skin['joints']):
  old=ib[k].reshape(4,4).T.copy()
  if np.array_equal(newG[node],oldG[node]):continue
  ib[k]=(np.linalg.inv(newG[node])@oldG[node]@old).T.ravel()
# Preserve the original clip timing and body action. Adapt arm local translation
# keys and mildly increase relaxed abduction, fading that change in raised waves.
for animation in j['animations']:
 for ch in animation['channels']:
  node=ch['target']['node'];path=ch['target']['path'];out=acc(animation['samplers'][ch['sampler']]['output'])
  if path=='translation'and node in deltas:out[:]+=deltas[node]
  if path=='rotation'and node in [names['upper_arm.L'],names['upper_arm.R']]:
   sign=-1 if node==names['upper_arm.L']else 1;q=Rot.from_quat(out.copy());u=q.apply(np.tile([0,1,0],(len(out),1)));w=np.clip((-u[:,1]-.30)/.50,0,1);dq=Rot.from_rotvec(np.c_[np.zeros(len(out)),np.zeros(len(out)),sign*np.radians(10)*w]);out[:]=(dq*q).as_quat()
def s(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def field(v):
 o=v.copy();x,y,z=v.T;ax=abs(x);sign=np.sign(x);region=s(.26,.55,ax)*s(1.65,1.93,y)*(1-s(2.42,2.62,y))
 o[:,0]-=sign*(.17+.040*np.clip((ax-.9841)/.405,0,1))*region
 # Middle/lower sleeve bulge with upper root and cuff radius preserved.
 bulge=s(.57,.77,ax)*(1-s(1.13,1.30,ax))*s(1.80,1.97,y)*(1-s(2.39,2.55,y))
 cy=np.interp(ax,[.4312,.9841,1.3891],[2.1467,2.1496,2.1923]);cz=np.interp(ax,[.4312,.9841,1.3891],[-.20,-.20,-.1953]);o[:,1]+=(y-cy)*.28*bulge;o[:,2]+=(z-cz)*.20*bulge
 hood=s(2.16,2.29,y)*(1-s(2.42,2.52,y))*s(.22,.36,ax)*(1-s(.54,.72,ax))*(1-s(.12,.30,z))
 o[:,0]+=sign*.10*hood
 o[:,1]-=.015*hood
 o[:,2]+=.070*hood
 return o
report=[];jointnodes=j['skins'][0]['joints'];protected=[k for k,n in enumerate(jointnodes)if j['nodes'][n].get('name')in['head','neck']]
for mesh in j['meshes']:
 for q in mesh['primitives']:
  if q.get('material')in[1,3,7]:continue
  at=q['attributes'];v=acc(at['POSITION']);n=acc(at['NORMAL']);old=v.copy();strength=np.ones(len(v))
  if 'JOINTS_0'in at:
   ids=acc(at['JOINTS_0']);weights=acc(at['WEIGHTS_0']);strength=1-(weights*np.isin(ids,protected)).sum(1);strength=np.clip(strength,0,1)
  new=old+(field(old)-old)*strength[:,None];mask=np.linalg.norm(new-old,axis=1)>1e-8
  if not mask.any():continue
  J=np.empty((len(v),3,3));eps=.0001
  for k in range(3):
   d=np.zeros_like(old);d[:,k]=eps;J[:,:,k]=(field(old+d)-field(old-d))/(2*eps)
  J=np.eye(3)[None,:,:]+(J-np.eye(3)[None,:,:])*strength[:,None,None];det=np.linalg.det(J);assert det.min()>.1,det.min();nn=np.linalg.solve(J.transpose(0,2,1),n[:,:,None])[:,:,0];nn/=np.linalg.norm(nn,axis=1)[:,None];n[mask]=nn[mask];v[:]=new;aa=j['accessors'][at['POSITION']];aa['min']=new.min(0).tolist();aa['max']=new.max(0).tolist()
  for target in q.get('targets',[]):
   if 'POSITION'not in target:continue
   a=j['accessors'][target['POSITION']]
   if 'sparse'in a:
    sp=a['sparse'];iv=j['bufferViews'][sp['indices']['bufferView']];ids=np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],count=sp['count'],offset=iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));vv=j['bufferViews'][sp['values']['bufferView']];delta=np.ndarray((sp['count'],3),'<f4',b,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0));p=old[ids]+delta.copy();delta[:]=p+(field(p)-p)*strength[ids,None]-new[ids]
   else:
    delta=acc(target['POSITION']);p=old+delta.copy();delta[:]=p+(field(p)-p)*strength[:,None]-new
   if 'min'in a:a['min']=np.minimum(delta.min(0),0).tolist()
   if 'max'in a:a['max']=np.maximum(delta.max(0),0).tolist()
  report.append({'mesh':mesh['name'],'material':q.get('material'),'changed':int(mask.sum()),'max_displacement':float(np.linalg.norm(new-old,axis=1).max()),'minimum_jacobian':float(det.min())})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);(P/'arm-changes.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'candidate_sha256':hashlib.sha256(out).hexdigest(),'changes':report,'node_translation_changes':{str(k):v.tolist()for k,v in deltas.items()}},indent=2));print(report)
