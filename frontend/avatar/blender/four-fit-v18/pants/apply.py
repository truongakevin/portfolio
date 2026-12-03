import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/models/kevin.glb'));ap.add_argument('--output',type=Path,default=P/'candidate.glb');args=ap.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
nodes=json.loads(json.dumps(j['nodes']));anim=next(a for a in j['animations']if a['name']=='idle')
for ch in anim['channels']:
 path=ch['target']['path']
 if path in ['translation','rotation','scale']:nodes[ch['target']['node']][path]=acc(anim['samplers'][ch['sampler']]['output'])[0].tolist()
parents={c:i for i,n in enumerate(nodes)for c in n.get('children',[])};G={}
def world(i):
 if i not in G:
  n=nodes[i];m=np.eye(4);m[:3,:3]=Rot.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);G[i]=world(parents[i])@m if i in parents else m
 return G[i]
for i in range(len(nodes)):world(i)
skin=j['skins'][0];ib=acc(skin['inverseBindMatrices']);bones=np.stack([G[n]@ib[k].reshape(4,4).T for k,n in enumerate(skin['joints'])]);protected=[k for k,n in enumerate(skin['joints'])if nodes[n].get('name') in ['head','neck'] or nodes[n].get('name','').startswith(('upper_arm.','forearm.','hand.'))]
from scipy.spatial import cKDTree
anchors=[]
for mm in j['meshes']:
 for pr in mm['primitives']:
  if pr.get('material') in [5,8,10]:
   at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);mat=(bones[ids]*w[:,:,None,None]).sum(1);anchors.append(np.einsum('nij,nj->ni',mat[:,:3,:3],v)+mat[:,:3,3])
shoe_tree=cKDTree(np.concatenate(anchors))
def smooth(a,b,t):
 t=np.clip((t-a)/(b-a),0,1);return t*t*(3-2*t)
profile=json.loads((P/'width-profile.json').read_text())
def warp(p):
 q=p.copy();y=p[:,1];ax=abs(p[:,0]);region=smooth(.24,.38,y)*(1-smooth(.99,1.13,y))
 # Lower fabric volume remains centered on each leg. Depth affects the oblique
 # outline while preserving near-matching frontal width.
 depth=.18*np.exp(-((y-.43)/.22)**2)*region
 front=smooth(-.18,.17,p[:,2]);q[:,2]+=depth*front
 # Small, smooth extra drape over outer ankles, tapering before the soles.
 width=np.interp(y,profile['y'],profile['dx'])*smooth(.12,.19,y)*(1-smooth(.90,1.0,y))*smooth(.12,.36,ax)
 q[:,0]+=np.sign(p[:,0])*width
 return q
report=[]
for mesh in j['meshes']:
 for prim in mesh['primitives']:
  at=prim['attributes'];v=acc(at['POSITION']);n=acc(at['NORMAL']);old=v.copy();ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);A=M[:,:3,:3];t=M[:,:3,3];posed=np.einsum('nij,nj->ni',A,old)+t;strength=1-(w*np.isin(ids,protected)).sum(1);strength=np.clip(strength,0,1);strength[strength<.999999]=0;strength[:]=0 if prim.get('material') != 0 else strength
  newposed=posed+(warp(posed)-posed)*strength[:,None];new=np.linalg.solve(A,(newposed-t)[:,:,None])[:,:,0];mask=np.linalg.norm(new-old,axis=1)>1e-7
  if not mask.any():continue
  eps=.0001;J=np.empty_like(A)
  for k in range(3):
   d=np.zeros_like(posed);d[:,k]=eps;J[:,:,k]=(warp(posed+d)-warp(posed-d))/(2*eps)
  J=np.eye(3)[None]+(J-np.eye(3)[None])*strength[:,None,None];assert np.linalg.det(J).min()>.1,('Unsafe local fold',np.linalg.det(J).min());restJ=np.linalg.solve(A,J@A);nn=np.linalg.solve(restJ.transpose(0,2,1),n[:,:,None])[:,:,0];nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-9);n[mask]=nn[mask];v[mask]=new[mask];a=j['accessors'][at['POSITION']];a['min']=v.min(0).tolist();a['max']=v.max(0).tolist()
  for target in prim.get('targets',[]):
   if 'POSITION'not in target:continue
   a=j['accessors'][target['POSITION']]
   if 'sparse'in a:
    sp=a['sparse'];iv=j['bufferViews'][sp['indices']['bufferView']];ix=np.frombuffer(b,{5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],sp['count'],iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));vv=j['bufferViews'][sp['values']['bufferView']];d=np.ndarray((sp['count'],3),'<f4',b,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0))
   else:ix=np.arange(len(old));d=acc(target['POSITION'])
   pp=np.einsum('nij,nj->ni',A[ix],old[ix]+d.copy())+t[ix];wp=pp+(warp(pp)-pp)*strength[ix,None];d[:]=np.linalg.solve(A[ix],(wp-t[ix])[:,:,None])[:,:,0]-v[ix]
   if 'min'in a:a['min']=np.minimum(d.min(0),0).tolist()
   if 'max'in a:a['max']=np.maximum(d.max(0),0).tolist()
  report.append({'mesh':mesh['name'],'material':prim.get('material'),'changed':int(mask.sum()),'max_displacement':float(np.linalg.norm(new-old,axis=1).max()),'min_jacobian':float(np.linalg.det(restJ).min()),'changed_posed_bounds':[posed[mask].min(0).tolist(),posed[mask].max(0).tolist()]})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);(P/'changes.json').write_text(json.dumps({'input_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(out).hexdigest(),'changes':report},indent=2));print(report)
