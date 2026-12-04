import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=P/'before.glb');ap.add_argument('--output',type=Path,default=P/'candidate.glb');ap.add_argument('--gain',type=float,default=.75);args=ap.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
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
skin=j['skins'][0];ib=acc(skin['inverseBindMatrices']);bones=np.stack([G[n]@ib[k].reshape(4,4).T for k,n in enumerate(skin['joints'])]);protected=[k for k,n in enumerate(skin['joints'])if nodes[n].get('name')in ['head','neck']]


from scipy.spatial import cKDTree
pocket=[]
for mm in j['meshes']:
 for pr in mm['primitives']:
  if pr.get('material')not in [6,9]:continue
  at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);mat=(bones[ids]*w[:,:,None,None]).sum(1);pocket.append(np.einsum('nij,nj->ni',mat[:,:3,:3],v)+mat[:,:3,3])
pocket_tree=cKDTree(np.concatenate(pocket))
from scipy.interpolate import BSpline
f=np.load(P/'field.npz');coeff=f['coeff'];knots=[f['k'+str(i)] for i in range(3)]
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def warp(p):
 pp=p.copy();pp[:,0]=abs(pp[:,0]);bb=[BSpline.design_matrix(np.clip(pp[:,i],k[0],k[-1]),k,3).toarray()for i,k in enumerate(knots)];B=np.einsum('ni,nj,nk->nijk',*bb).reshape(len(p),-1);delta=B@coeff;delta[:,0]*=np.sign(p[:,0]);support=smooth(1.37,1.49,p[:,1])*(1-smooth(2.02,2.12,p[:,1]))*smooth(.27,.42,abs(p[:,0]))*(1-smooth(.85,.98,abs(p[:,0])))*smooth(.02,.10,pocket_tree.query(p)[0]);return p+delta*support[:,None]
report=[]
for mesh in j['meshes']:
 for prim in mesh['primitives']:
  at=prim['attributes'];v=acc(at['POSITION']);n=acc(at['NORMAL']);old=v.copy();ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);A=M[:,:3,:3];t=M[:,:3,3];posed=np.einsum('nij,nj->ni',A,old)+t;strength=1-(w*np.isin(ids,protected)).sum(1);strength=np.clip(strength,0,1);strength[:]=0 if prim.get('material') not in [0,4] else strength
  newposed=posed+(warp(posed)-posed)*strength[:,None];new=np.linalg.solve(A,(newposed-t)[:,:,None])[:,:,0];
  # Smooth the inverse-skinned displacement on the rest mesh graph, with hard support anchors.
  from scipy.sparse import coo_matrix,diags
  from scipy.sparse.linalg import spsolve
  faces=acc(prim['indices']).ravel().reshape(-1,3);edges=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]);edges=np.r_[edges,edges[:,::-1]];W=coo_matrix((np.ones(len(edges)),(edges[:,0],edges[:,1])),shape=(len(old),len(old))).tocsr();W.data[:]=1;degree=np.asarray(W.sum(1)).ravel();L=diags(degree)-W;active=np.linalg.norm(new-old,axis=1)>1e-7;anchors=np.where(active,1.,1e7);H=diags(anchors)+16*L;new=old+np.column_stack([spsolve(H,(new-old)[:,k]) for k in range(3)]);new[~active]=old[~active];mask=np.linalg.norm(new-old,axis=1)>1e-7
  if not mask.any():continue
  eps=.0001;J=np.empty_like(A)
  for k in range(3):
   d=np.zeros_like(posed);d[:,k]=eps;J[:,:,k]=(warp(posed+d)-warp(posed-d))/(2*eps)
  J=np.eye(3)[None]+(J-np.eye(3)[None])*strength[:,None,None];assert np.linalg.det(J).min()>.1,('Unsafe local fold',np.linalg.det(J).min());restJ=np.linalg.solve(A,J@A);
  # Fit local affine gradients of smoothed deltas on original one-ring for normal transport.
  disp=new-old
  for ii in np.flatnonzero(mask):
   near=W.indices[W.indptr[ii]:W.indptr[ii+1]]
   if len(near)>=3:
    X=old[near]-old[ii];Y=disp[near]-disp[ii];grad=np.linalg.solve(X.T@X+1e-5*np.eye(3),X.T@Y).T;restJ[ii]=np.eye(3)+grad
  assert np.linalg.det(restJ).min()>.15,('local rest fold',np.linalg.det(restJ).min());
  # Area-weighted geometric normal transport preserves original shading without noisy affine inversion.
  faces=acc(prim['indices']).ravel().reshape(-1,3)
  def geonorm(p):
   g=np.zeros_like(p);face=np.cross(p[faces[:,1]]-p[faces[:,0]],p[faces[:,2]]-p[faces[:,0]])
   for col in range(3):np.add.at(g,faces[:,col],face)
   return g/np.maximum(np.linalg.norm(g,axis=1)[:,None],1e-9)
  na,nb=geonorm(old),geonorm(new);ax=np.cross(na,nb);sn=np.linalg.norm(ax,axis=1);cs=(na*nb).sum(1);ax/=np.maximum(sn[:,None],1e-9);nn=n*cs[:,None]+np.cross(ax,n)*sn[:,None]+ax*(ax*n).sum(1)[:,None]*(1-cs[:,None]);nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-9);n[mask]=nn[mask];v[mask]=new[mask];a=j['accessors'][at['POSITION']];a['min']=v.min(0).tolist();a['max']=v.max(0).tolist()
  for target in prim.get('targets',[]):
   if 'POSITION'not in target:continue
   a=j['accessors'][target['POSITION']]
   if 'sparse'in a:
    sp=a['sparse'];iv=j['bufferViews'][sp['indices']['bufferView']];ix=np.frombuffer(b,{5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],sp['count'],iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));vv=j['bufferViews'][sp['values']['bufferView']];d=np.ndarray((sp['count'],3),'<f4',b,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0))
   else:ix=np.arange(len(old));d=acc(target['POSITION'])
   d[:]=np.einsum('nij,nj->ni',restJ[ix],d.copy())
   if 'min'in a:a['min']=np.minimum(d.min(0),0).tolist()
   if 'max'in a:a['max']=np.maximum(d.max(0),0).tolist()
  ix=acc(prim['indices']).ravel().reshape(-1,3);a0=old[ix[:,1]]-old[ix[:,0]];b0=old[ix[:,2]]-old[ix[:,0]];a1=new[ix[:,1]]-new[ix[:,0]];b1=new[ix[:,2]]-new[ix[:,0]];n0=np.cross(a0,b0);n1=np.cross(a1,b1);den=np.linalg.norm(n0,axis=1)*np.linalg.norm(n1,axis=1);fm=mask[ix].any(1)&(den>1e-12);cos=(n0*n1).sum(1)/np.maximum(den,1e-12);assert cos[fm].min()>.2,('triangle inversion',cos[fm].min());assert posed[mask,1].max()<=2.12001;print('face cosine',float(cos[fm].min()))
  report.append({'min_face_normal_cosine':float(cos[fm].min()),'changed_y_range':posed[mask,1].min().item().__str__()+'..'+posed[mask,1].max().item().__str__(),'mesh':mesh['name'],'material':prim.get('material'),'changed':int(mask.sum()),'max_displacement':float(np.linalg.norm(new-old,axis=1).max()),'min_jacobian':float(np.linalg.det(restJ).min())})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);(P/'changes.json').write_text(json.dumps({'sha256':hashlib.sha256(out).hexdigest(),'changes':report},indent=2));print(report)
