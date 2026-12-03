import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=P/'contour-raw.glb');ap.add_argument('--output',type=Path,default=P/'candidate.glb');args=ap.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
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
anchors=[]
for mm in j['meshes']:
 for pr in mm['primitives']:
  if pr.get('material') in [5,8,10]:
   at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);mat=(bones[ids]*w[:,:,None,None]).sum(1);anchors.append(np.einsum('nij,nj->ni',mat[:,:3,:3],v)+mat[:,:3,3])
shoe_tree=cKDTree(np.concatenate(anchors))
headanchors=[]
for mm in j['meshes']:
 for pr in mm['primitives']:
  at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);mat=(bones[ids]*w[:,:,None,None]).sum(1);pp=np.einsum('nij,nj->ni',mat[:,:3,:3],v)+mat[:,:3,3];hd=(w*np.isin(ids,protected)).sum(1)>.8
  if hd.any():headanchors.append(pp[hd])
head_tree=cKDTree(np.concatenate(headanchors))
records=[];pp=[];nn=[]
for mesh in j['meshes']:
 for pr in mesh['primitives']:
  at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);mat=(bones[ids]*w[:,:,None,None]).sum(1);A=mat[:,:3,:3];pts=np.einsum('nij,nj->ni',A,v)+mat[:,:3,3];n=acc(at['NORMAL']);normal=np.linalg.solve(A.transpose(0,2,1),n[:,:,None])[:,:,0];normal/=np.linalg.norm(normal,axis=1)[:,None];records.append((at,A,len(pp),len(v)));pp.extend(pts);nn.extend(normal)
pp=np.array(pp);nn=np.array(nn);tree=cKDTree(pp);smooth=nn.copy();scale=1152/4.48415;px=384+(pp[:,0]+.038925)*scale;py=576-(pp[:,1]-1.94235)*scale;ax=abs(px-395)
def ss(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
strength=ss(470,490,py)*(1-ss(535,558,py))*ss(70,100,ax)*(1-ss(175,195,ax));strength*=ss(.004,.035,head_tree.query(pp)[0]);ix=np.where(strength>.001)[0]
for i in ix:
 near=np.array(tree.query_ball_point(pp[i],.045));dist=np.linalg.norm(pp[near]-pp[i],axis=1);agree=np.maximum(nn[near]@nn[i],0)**.5;weights=np.exp(-dist**2/.025**2)*agree;n=(nn[near]*weights[:,None]).sum(0);n/=max(np.linalg.norm(n),1e-9);smooth[i]=nn[i]*(1-.85*strength[i])+n*.85*strength[i];smooth[i]/=np.linalg.norm(smooth[i])
for at,A,o,count in records:
 n=acc(at['NORMAL']);world=smooth[o:o+count];rest=np.einsum('nji,nj->ni',A,world);rest/=np.linalg.norm(rest,axis=1)[:,None];mask=strength[o:o+count]>.001;n[mask]=rest[mask]
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);print('hood normals',len(ix),hashlib.sha256(out).hexdigest())
