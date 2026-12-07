"""Connected sculpted hair shell experiment, no layered loose clumps."""
from pathlib import Path
import json,struct,hashlib,copy
import numpy as np
from scipy.interpolate import PchipInterpolator
BASE=Path('/tmp/claude-skull/final.glb');OUT=Path('/tmp/hair-lab-shell/candidate.glb');OUT.parent.mkdir(exist_ok=True,parents=True)
raw=BASE.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);old=bytes(binary)
N=112;M=40
# Front scalloped fringe transitions into longer temple and nape regions.
control=np.array([[-np.pi,.625],[-2.6,.635],[-2,.66],[-1.6,.69],[-1.35,.70],[-1.12,.775],[-.91,.742],[-.68,.795],[-.39,.735],[-.14,.80],[.14,.746],[.39,.795],[.66,.742],[.92,.80],[1.16,.735],[1.40,.70],[1.70,.68],[2.2,.645],[np.pi,.625]])
edge=PchipInterpolator(control[:,0],control[:,1]);vs=[]
for j in range(M+1):
 t=j/M
 for k in range(N):
  phi=-np.pi+2*np.pi*k/N
  yedge=float(edge(phi));thetaMax=np.arccos(np.clip((yedge-.79)/.19,-1,1));theta=t*thetaMax
  # Swept, continuous ridges form the large upper locks within one surface.
  sweep=phi+.28*np.sin(theta)*np.exp(-max(0,abs(phi)-1.3)**2)
  front=max(0,np.cos(phi))
  ridge=(.028*np.cos(5*sweep-1.8*theta)+.006*np.cos(9*sweep+.5*theta))*np.sin(theta)**1.4*front
  ridge+=.028*np.exp(-((phi+.50-.65*theta)/.30)**2)*np.sin(theta)**1.5*front
  radius=np.sin(theta)
  flare=.022*np.exp(-((abs(phi)-1.4)/.20)**2)*np.exp(-((theta-1.55)/.35)**2)
  x=(.198+ridge+flare)*radius*np.sin(phi)
  y=.79+.19*np.cos(theta)
  z=-.014+(.192+ridge)*radius*np.cos(phi)
  # Reference-inspired diagonal front swelling, integrated with the cap.
  z+=.012*np.exp(-((phi+.3+.7*(theta-.8))/.5)**2)*np.sin(theta)**2*front
  vs.append([x,y,z])
# Inner rim seals thickness at the fringe, temple and nape edge.
for k in range(N):
 p=np.array(vs[M*N+k]);p[0]*=.95;p[2]=-.014+(p[2]+.014)*.95;p[1]+=.006;vs.append(p.tolist())
faces=[]
for j in range(M):
 for k in range(N):
  a=j*N+k;b=j*N+(k+1)%N;c=(j+1)*N+k;e=(j+1)*N+(k+1)%N
  faces.extend([[a,c,b],[b,c,e]])
for k in range(N):
 a=M*N+k;b=M*N+(k+1)%N;c=(M+1)*N+k;e=(M+1)*N+(k+1)%N
 faces.extend([[a,c,b],[b,c,e]])
p=np.array(vs,dtype='<f4');tri=np.array(faces,dtype='<u4');n=np.zeros_like(p);fn=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
for i in range(3):np.add.at(n,tri[:,i],fn)
# Ensure outward orientation by upper/front radial agreement.
rad=p-np.array([0,.79,-.014]);sign=1 if (n*rad).sum()>0 else -1
if sign<0:tri=tri[:,[0,2,1]];n*=-1
n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12);n[:N]=[0,1,0]
def append(a,typ,ct,target=None):
 a=np.ascontiguousarray(a);binary.extend(b'\0'*(-len(binary)%4));off=len(binary);binary.extend(a.tobytes());vi=len(d['bufferViews']);v={'buffer':0,'byteOffset':off,'byteLength':a.nbytes}
 if target:v['target']=target
 d['bufferViews'].append(v);ai=len(d['accessors']);ac={'bufferView':vi,'componentType':ct,'count':len(a),'type':typ}
 if typ=='VEC3':ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 d['accessors'].append(ac);return ai
j=np.zeros((len(p),4),dtype='u1');j[:,0]=5;w=np.zeros((len(p),4),dtype='<f4');w[:,0]=1
attrs={'POSITION':append(p,'VEC3',5126,34962),'NORMAL':append(n,'VEC3',5126,34962),'JOINTS_0':append(j,'VEC4',5121,34962),'WEIGHTS_0':append(w,'VEC4',5126,34962)}
indices=append(tri.reshape(-1),'SCALAR',5125,34963)
node=next(n for n in d['nodes']if n.get('name')=='hair_messy');mesh=d['meshes'][node['mesh']];mesh['primitives']=[{'attributes':attrs,'indices':indices,'material':13,'mode':4}];mesh.pop('weights',None);mesh.pop('extras',None);node.pop('weights',None)
d['buffers'][0]['byteLength']=len(binary);assert bytes(binary[:len(old)])==old
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;OUT.write_bytes(result)
report={'sha256':hashlib.sha256(result).hexdigest(),'vertices':len(p),'triangles':len(tri),'method':'Connected sculpted radial shell with integrated swept ridges and scalloped fringe. Existing binary prefix unchanged. Only messy mesh primitive replaced and buffer/accessor storage appended.','hats':'No authored hat morphs. Use baseline hairstyle under hats if integrated.'};OUT.with_suffix('.json').write_text(json.dumps(report,indent=2));print(report)
