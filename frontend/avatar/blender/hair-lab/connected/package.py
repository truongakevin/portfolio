"""Append remeshed hair arrays on exact original V9 target bytes."""
from pathlib import Path
import json,struct,copy,hashlib
import numpy as np
ROOT=Path('/tmp/hair-lab-connected');raw=Path('/tmp/claude-skull/final.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);old=copy.deepcopy(d);b=bytearray(raw[28+n:]);prefix=bytes(b)
a=np.load(ROOT/'mesh.npz');p=a['positions'];tri=a['triangles'];assert np.isfinite(p).all();assert np.max(abs(p[:,0]))<.3 and p[:,1].min()>.52 and p[:,1].max()<1.06 and np.max(abs(p[:,2]))<.32,('Hair bounds exploded',p.min(0),p.max(0));volume=np.einsum('ij,ij->i',p[tri[:,0]],np.cross(p[tri[:,1]],p[tri[:,2]])).sum()/6
if volume<0:tri=tri[:,[0,2,1]]
normal=np.zeros_like(p);fn=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
for k in range(3):np.add.at(normal,tri[:,k],fn)
normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12)
def acc(a,typ,ct,target):
 a=np.ascontiguousarray(a);b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(a.tobytes());vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes,'target':target});ac={'bufferView':vi,'componentType':ct,'count':len(a),'type':typ}
 if typ=='VEC3':ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 ai=len(d['accessors']);d['accessors'].append(ac);return ai
j=np.zeros((len(p),4),dtype='u1');j[:,0]=5;w=np.zeros((len(p),4),dtype='<f4');w[:,0]=1
attrs={'POSITION':acc(p,'VEC3',5126,34962),'NORMAL':acc(normal,'VEC3',5126,34962),'JOINTS_0':acc(j,'VEC4',5121,34962),'WEIGHTS_0':acc(w,'VEC4',5126,34962)};ix=acc(tri.reshape(-1),'SCALAR',5125,34963);node=next(x for x in d['nodes']if x.get('name')=='hair_messy');mi=node['mesh'];mat=d['meshes'][mi]['primitives'][0]['material'];d['meshes'][mi]={'name':'Connected voxel sculpt','primitives':[{'attributes':attrs,'indices':ix,'material':mat,'mode':4}]};node.pop('weights',None);d['buffers'][0]['byteLength']=len(b)
assert bytes(b[:len(prefix)])==prefix
for key in ['skins','animations','materials']:assert d[key]==old[key]
assert all(x==y for i,(x,y)in enumerate(zip(d['meshes'],old['meshes']))if i!=mi)
s=json.dumps(d,separators=(',',':')).encode();s+=b' '*(-len(s)%4);ch=struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x004e4942)+b;result=struct.pack('<4sII',b'glTF',2,len(ch)+12)+ch;(ROOT/'candidate.glb').write_bytes(result)
r=json.load(open(ROOT/'remesh.json'));r.update(sha256=hashlib.sha256(result).hexdigest(),source_sha256=hashlib.sha256(Path('/tmp/hair-lab-codex-v22/candidate.glb').read_bytes()).hexdigest(),base_binary_prefix_exact=True,all_nonhair_meshes_exact=True,skins_and_animations_exact=True,head_joint=5,bounds_min=p.min(0).tolist(),bounds_max=p.max(0).tolist());(ROOT/'report.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
