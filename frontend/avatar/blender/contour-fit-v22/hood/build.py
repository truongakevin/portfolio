import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=P/'before.glb');ap.add_argument('--output',type=Path,default=P/'candidate.glb');ap.add_argument('--dx',type=float,default=.018);ap.add_argument('--dz',type=float,default=-.018);ap.add_argument('--profile',choices=['uniform','lower-tips'],default='uniform');ap.add_argument('--tip-drop',type=float,default=.018);ap.add_argument('--contact-guard',type=float,default=0);args=ap.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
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
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
records=[];pp=[];allfaces=[];offset=0;hh=[]
for mesh in j['meshes']:
 for pr in mesh['primitives']:
  at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);A=M[:,:3,:3];t=M[:,:3,3];p=np.einsum('nij,nj->ni',A,v)+t;records.append((pr,A,t,offset,len(v)));pp.extend(p);hh.extend((w*np.isin(ids,protected)).sum(1));allfaces.extend(acc(pr['indices']).reshape(-1,3)+offset);offset+=len(v)
p=np.array(pp);faces=np.array(allfaces);h=np.array(hh);_,unique,inv=np.unique(np.round(p*1e6).astype('int64'),axis=0,return_index=True,return_inverse=True);u=p[unique];uf=inv[faces];head=np.zeros(len(u));np.maximum.at(head,inv,h)
cloth=np.zeros(len(p),bool)
for pr,A,t,o,n in records:
 if pr.get('material')in[0,4]:cloth[o:o+n]=True
protect=np.zeros(len(u),bool);np.logical_or.at(protect,inv,(h>.42)|~cloth)
contact_tree=cKDTree(u[protect&(u[:,1]>2.10)&(abs(u[:,0])<1.2)])
def ramp(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def warp(points):
 x=points[:,0];ax=abs(x);y=points[:,1];z=points[:,2];support=ramp(.23,.35,ax)*(1-ramp(.60,.69,ax))*ramp(2.10,2.24,y)*(1-ramp(2.38,2.47,y))*ramp(-.76,-.62,z)*(1-ramp(.18,.32,z))
 if args.profile=='lower-tips':
  support=ramp(.24,.35,ax)*(1-ramp(.60,.69,ax))*ramp(2.10,2.18,y)*(1-ramp(2.39,2.47,y))*ramp(-.76,-.62,z)*(1-ramp(.18,.32,z));top=ramp(2.25,2.35,y);dx=args.dx*(1-top)-.007*top;dy=-args.tip_drop*top;delta=np.stack([np.sign(x)*dx*support,dy*support,args.dz*support],axis=1)
 else:delta=np.stack([np.sign(x)*args.dx*support,np.zeros(len(x)),args.dz*support],axis=1)
 if args.contact_guard>0:
  distance=contact_tree.query(points)[0];delta*=ramp(args.contact_guard,args.contact_guard*2,distance)[:,None]
 return points+delta
move=warp(u)-u;move[protect]=0;changed=np.where(np.linalg.norm(move,axis=1)>1e-8)[0];J=np.tile(np.eye(3),(len(u),1,1));eps=.0002
for axis in range(3):
 off=np.zeros(3);off[axis]=eps;J[:,:,axis]=(warp(u+off)-warp(u-off))/(2*eps)
J[protect]=np.eye(3);assert np.linalg.det(J[changed]).min()>.1
newp=p+move[inv];beforetris=p[faces];oldnorm=np.cross(beforetris[:,1]-beforetris[:,0],beforetris[:,2]-beforetris[:,0]);oldarea=np.linalg.norm(oldnorm,axis=1);tris=newp[faces];fn=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);area=np.linalg.norm(fn,axis=1);cos=(fn*oldnorm).sum(1)/np.maximum(oldarea*area,1e-20);affected=np.any(np.linalg.norm(move[inv[faces]],axis=2)>1e-8,axis=1)&(oldarea>1e-10);assert cos[affected].min()>0;gain=1.
morphchanges=0
for pr,A,t,o,n in records:
 at=pr['attributes'];v=acc(at['POSITION']);nn=acc(at['NORMAL']);mask=np.linalg.norm(move[inv[o:o+n]],axis=1)>1e-8;v[mask]=np.linalg.solve(A[mask],(newp[o:o+n][mask]-t[mask])[:,:,None])[:,:,0];oldworld=np.linalg.solve(A.transpose(0,2,1),nn[:,:,None])[:,:,0];nw=np.linalg.solve(J[inv[o:o+n]].transpose(0,2,1),oldworld[:,:,None])[:,:,0];nr=np.einsum('nji,nj->ni',A,nw);nr/=np.maximum(np.linalg.norm(nr,axis=1)[:,None],1e-9);nn[mask]=nr[mask];ac=j['accessors'][at['POSITION']];ac['min']=v.min(0).tolist();ac['max']=v.max(0).tolist();RJ=np.linalg.solve(A,J[inv[o:o+n]]@A)
 for target in pr.get('targets',[]):
  if 'POSITION'not in target:continue
  aa=j['accessors'][target['POSITION']]
  if 'sparse'in aa:
   sp=aa['sparse'];iv=j['bufferViews'][sp['indices']['bufferView']];ix=np.frombuffer(b,{5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],sp['count'],iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));vv=j['bufferViews'][sp['values']['bufferView']];d=np.ndarray((sp['count'],3),'<f4',b,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0))
  else:ix=np.arange(n);d=acc(target['POSITION'])
  hit=mask[ix];morphchanges+=int(hit.sum());d[hit]=np.einsum('nij,nj->ni',RJ[ix[hit]],d[hit].copy())
  if 'min'in aa:aa['min']=np.minimum(d.min(0),0).tolist()
  if 'max'in aa:aa['max']=np.maximum(d.max(0),0).tolist()
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);report={'sha256':hashlib.sha256(out).hexdigest(),'changed_unique_vertices':len(changed),'max_displacement':float(np.linalg.norm(move,axis=1).max()),'gain':gain,'min_face_cos':float(cos[affected].min()),'min_face_area_ratio':float((area[affected]/oldarea[affected]).min()),'min_local_jacobian':float(np.linalg.det(J[changed]).min()),'morph_vertices_updated':morphchanges,'contact_guard':args.contact_guard,'tip_drop':args.tip_drop,'profile':args.profile,'dx':args.dx,'dz':args.dz,'source_sha256':hashlib.sha256(raw).hexdigest()};args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(report)
