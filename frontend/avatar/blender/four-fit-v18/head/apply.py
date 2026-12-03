"""Move the head and its nod pivot forward rigidly, bridge only exposed neck."""
import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,default=P/'candidate.glb');args=ap.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
parents={c:i for i,n in enumerate(j['nodes'])for c in n.get('children',[])}
def worlds(nodes):
 G={}
 def world(i):
  if i not in G:
   n=nodes[i];m=np.eye(4);m[:3,:3]=Rot.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);G[i]=world(parents[i])@m if i in parents else m
  return G[i]
 for i in range(len(nodes)):world(i)
 return G
skin=j['skins'][0];ib=acc(skin['inverseBindMatrices']);headnode=next(i for i,n in enumerate(j['nodes'])if n.get('name')=='head');headjoint=skin['joints'].index(headnode)
def idle_nodes():
 nodes=json.loads(json.dumps(j['nodes']));anim=next(a for a in j['animations']if a['name']=='idle')
 for ch in anim['channels']:
  path=ch['target']['path']
  if path in ['translation','rotation','scale']:nodes[ch['target']['node']][path]=acc(anim['samplers'][ch['sampler']]['output'])[0].tolist()
 return nodes
oldnodes=idle_nodes();oldG=worlds(oldnodes);oldbones=np.stack([oldG[n]@ib[k].reshape(4,4).T for k,n in enumerate(skin['joints'])]);restG=worlds(j['nodes']);delta=np.array([0,0,.25]);localdelta=np.linalg.solve(restG[parents[headnode]][:3,:3],delta)
old_head_rest=restG[headnode].copy();j['nodes'][headnode]['translation']=(np.array(j['nodes'][headnode].get('translation',[0,0,0]))+localdelta).tolist();updated_accessors=[]
for anim in j['animations']:
 for ch in anim['channels']:
  if ch['target']=={'node':headnode,'path':'translation'}:
   ix=anim['samplers'][ch['sampler']]['output'];v=acc(ix);v+=localdelta;j['accessors'][ix]['min']=v.min(0).tolist();j['accessors'][ix]['max']=v.max(0).tolist();updated_accessors.append(ix)
new_head_rest=worlds(j['nodes'])[headnode];oldib=ib[headjoint].reshape(4,4).T.copy();ib[headjoint]=(np.linalg.inv(new_head_rest)@old_head_rest@oldib).T.reshape(16)
newnodes=idle_nodes();newG=worlds(newnodes);newbones=np.stack([newG[n]@ib[k].reshape(4,4).T for k,n in enumerate(skin['joints'])]);
def smooth(a,b,t):
 t=np.clip((t-a)/(b-a),0,1);return t*t*(3-2*t)
def warp(p,material):
 q=p.copy()
 if material not in [0,1,3,4,7]:return q
 # Rigid head begins above the exposed neck. Low posterior hair belongs to head.
 full=(p[:,1]>=2.43)|((p[:,2]<-.55)&(p[:,1]>2.27))
 neck=smooth(2.34,2.43,p[:,1])*(1-smooth(.19,.25,abs(p[:,0])))*smooth(-.35,-.28,p[:,2]) if material in [1,4,7] else np.zeros(len(p))
 strength=np.maximum(full.astype(float),neck)
 q[:,2]+=.25*strength
 return q
report=[]
for mesh in j['meshes']:
 for prim in mesh['primitives']:
  at=prim['attributes'];v=acc(at['POSITION']);n=acc(at['NORMAL']);old=v.copy();ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(oldbones[ids]*w[:,:,None,None]).sum(1);N=(newbones[ids]*w[:,:,None,None]).sum(1);A=M[:,:3,:3];t=M[:,:3,3];C=N[:,:3,:3];u=N[:,:3,3];posed=np.einsum('nij,nj->ni',A,old)+t;newposed=warp(posed,prim.get('material'));new=np.linalg.solve(C,(newposed-u)[:,:,None])[:,:,0];mask=np.linalg.norm(new-old,axis=1)>1e-7
  if not mask.any():continue
  eps=.0001;J=np.empty_like(A)
  for k in range(3):
   d=np.zeros_like(posed);d[:,k]=eps;J[:,:,k]=(warp(posed+d,prim.get('material'))-warp(posed-d,prim.get('material')))/(2*eps)
  assert np.linalg.det(J).min()>.1,('Fold',np.linalg.det(J).min());restJ=np.linalg.solve(C,J@A);nn=np.linalg.solve(restJ.transpose(0,2,1),n[:,:,None])[:,:,0];nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-9);n[mask]=nn[mask];v[mask]=new[mask];a=j['accessors'][at['POSITION']];a['min']=v.min(0).tolist();a['max']=v.max(0).tolist()
  for target in prim.get('targets',[]):
   if 'POSITION'not in target:continue
   a=j['accessors'][target['POSITION']]
   if 'sparse'in a:
    sp=a['sparse'];iv=j['bufferViews'][sp['indices']['bufferView']];ix=np.frombuffer(b,{5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],sp['count'],iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));vv=j['bufferViews'][sp['values']['bufferView']];d=np.ndarray((sp['count'],3),'<f4',b,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0))
   else:ix=np.arange(len(old));d=acc(target['POSITION'])
   pp=np.einsum('nij,nj->ni',A[ix],old[ix]+d.copy())+t[ix];d[:]=np.linalg.solve(C[ix],(warp(pp,prim.get('material'))-u[ix])[:,:,None])[:,:,0]-v[ix]
   if 'min'in a:a['min']=np.minimum(d.min(0),0).tolist()
   if 'max'in a:a['max']=np.maximum(d.max(0),0).tolist()
  physical=np.linalg.norm(newposed-posed,axis=1)>1e-7
  report.append({'mesh':mesh['name'],'material':prim.get('material'),'changed_rest':int(mask.sum()),'changed_idle':int(physical.sum()),'idle_changed_bounds':[posed[physical].min(0).tolist(),posed[physical].max(0).tolist()]if physical.any()else None,'max_displacement':float(np.linalg.norm(newposed-posed,axis=1).max()),'min_jacobian':float(np.linalg.det(restJ).min())})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);(P/'changes.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(out).hexdigest(),'delta_world':delta.tolist(),'local_head_translation_delta':localdelta.tolist(),'head_translation_track_accessors':updated_accessors,'head_bind_matrix_updated':True,'changes':report},indent=2));print(report)
