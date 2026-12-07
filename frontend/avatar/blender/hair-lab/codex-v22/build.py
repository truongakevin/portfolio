"""Extract Codex v22 hair from welded, atlas-coloured head; fit to V9 skull.
Only new hair mesh/accessors/material/image dependencies change in target GLB.
"""
import copy,json,struct,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT=Path(__file__).parent;OUT=Path('/tmp/hair-lab-codex-v22');OUT.mkdir(exist_ok=True)
def read(path):
 raw=Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),bytearray(raw[28+n:])
sd,sb=read('/tmp/codex-original-latest.glb');d,b=read('/tmp/claude-skull/final.glb');original=bytes(b)
def arr(doc,buf,i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];return np.frombuffer(buf,dtype=dt,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k).copy()
p=sd['meshes'][0]['primitives'][0];q=arr(sd,sb,p['attributes']['POSITION']);f=arr(sd,sb,p['indices']).reshape(-1,3);uv=arr(sd,sb,p['attributes']['TEXCOORD_0']);col=arr(sd,sb,p['attributes']['COLOR_0']);norm=arr(sd,sb,p['attributes']['NORMAL'])
_,wi=np.unique(np.round(q,5),axis=0,return_inverse=True);wf=wi[f];ed=np.vstack([wf[:,[0,1]],wf[:,[1,2]],wf[:,[2,0]]]);_,lab=connected_components(coo_matrix((np.ones(len(ed)),(ed[:,0],ed[:,1])),shape=(wi.max()+1,)*2),directed=False);vl=lab[wi];head_label=vl[q[:,1].argmax()]
iv=sd['bufferViews'][sd['images'][0]['bufferView']];import io
im=np.asarray(Image.open(io.BytesIO(sb[iv.get('byteOffset',0):iv.get('byteOffset',0)+iv['byteLength']])).convert('RGB'))/255
x=np.clip((uv[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1);y=np.clip((uv[:,1]*im.shape[0]).astype(int),0,im.shape[0]-1);effective=im[y,x]*col
# Neutral charcoal distinguishes hair from the skin and warm brown eyes.
score=np.minimum.reduce([.36-effective.max(1),.055-(effective[:,0]-effective[:,1]),q[:,1]-(2.60-.22*np.clip((.20-q[:,2])/.3,0,1))]);score=np.maximum(score,q[:,1]-3.32);score[vl!=head_label]=-10
# Retain triangles whose complete surface samples are hair. Face boundary mesh
# already carries most colour seams; half-plane clipping avoids jagged cuts.
P=[];N=[];U=[];C=[];T=[]
for tri in f:
 if np.all(score[tri]<0):continue
 poly=[(q[i],norm[i],uv[i],col[i],score[i])for i in tri];new=[]
 for a,z in zip(poly,poly[1:]+poly[:1]):
  if a[4]>=0:new.append(a)
  if (a[4]>=0)!=(z[4]>=0):
   t=a[4]/(a[4]-z[4]);new.append(tuple(a[k]*(1-t)+z[k]*t for k in range(5)))
 if len(new)<3:continue
 off=len(P)
 for a in new:P.append(a[0]);N.append(a[1]);U.append(a[2]);C.append(a[3])
 for k in range(1,len(new)-1):T.append([off,off+k,off+k+1])
cap_count=len(P)
# Preserve the authored charcoal side-fringe correction in its entirety.
pr=sd['meshes'][0]['primitives'][3];sideq=arr(sd,sb,pr['attributes']['POSITION']);siden=arr(sd,sb,pr['attributes']['NORMAL']);sidef=arr(sd,sb,pr['indices']).reshape(-1,3)
# Head-landmark fit: source ear/jaw region and crown -> current widened V9 head.
# Keep source depth and clump shape proportional, with a broader lateral skull.
scale=np.array([.239,.249,.255]);shift=np.array([.006,-.025,.012])
def fit(v):return np.asarray(v)*scale+shift
P=fit(P).astype('<f4');N=np.asarray(N)/scale;N=(N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)).astype('<f4');U=np.asarray(U,dtype='<f4');C=np.asarray(C,dtype='<f4');T=np.asarray(T,dtype='<u4')
# Remove only disconnected segmentation debris, preserve connected source tips.
_,weld=np.unique(np.round(P,5),axis=0,return_inverse=True);wt=weld[T];ee=np.vstack([wt[:,[0,1]],wt[:,[1,2]],wt[:,[2,0]]]);_,ll=connected_components(coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),shape=(weld.max()+1,)*2),directed=False);labels=ll[weld];main=np.bincount(labels).argmax();keep=labels==main;debris_vertices=int((~keep).sum());T=T[np.all(keep[T],axis=1)];used=np.unique(T);remap=np.full(len(P),-1);remap[used]=np.arange(len(used));T=remap[T].astype('<u4');P=P[used];N=N[used];U=U[used];C=C[used]
sideq=fit(sideq).astype('<f4');siden=siden/scale;siden=(siden/np.maximum(np.linalg.norm(siden,axis=1,keepdims=True),1e-12)).astype('<f4')
def append(raw,target=None):
 b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(raw);v={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
 if target:v['target']=target
 i=len(d['bufferViews']);d['bufferViews'].append(v);return i

def acc(a,typ,ct,target):
 a=np.ascontiguousarray(a);ac={'bufferView':append(a.tobytes(),target),'componentType':ct,'count':len(a),'type':typ}
 if typ=='VEC3':ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 i=len(d['accessors']);d['accessors'].append(ac);return i
imindex=len(d.setdefault('images',[]));d['images'].append({'bufferView':append(bytes(sb[iv.get('byteOffset',0):iv.get('byteOffset',0)+iv['byteLength']])),'mimeType':'image/png','name':'Codex v22 original atlas'})
ti=len(d.setdefault('textures',[]));texture={'source':imindex};source_texture=sd['textures'][0]
if 'sampler'in source_texture:
 texture['sampler']=len(d.setdefault('samplers',[]));d['samplers'].append(copy.deepcopy(sd['samplers'][source_texture['sampler']]))
d['textures'].append(texture);mi=len(d['materials']);mat=copy.deepcopy(sd['materials'][0]);mat['name']='Codex v22 preserved projected hair';mat['pbrMetallicRoughness']['baseColorTexture']['index']=ti;d['materials'].append(mat);smi=len(d['materials']);d['materials'].append(copy.deepcopy(sd['materials'][3]))
def primitive(pos,no,ix,material,uv=None,color=None):
 j=np.zeros((len(pos),4),dtype='u1');j[:,0]=5;w=np.zeros((len(pos),4),dtype='<f4');w[:,0]=1
 attrs={'POSITION':acc(pos,'VEC3',5126,34962),'NORMAL':acc(no,'VEC3',5126,34962),'JOINTS_0':acc(j,'VEC4',5121,34962),'WEIGHTS_0':acc(w,'VEC4',5126,34962)}
 if uv is not None:attrs['TEXCOORD_0']=acc(uv,'VEC2',5126,34962)
 if color is not None:attrs['COLOR_0']=acc(color,'VEC3',5126,34962)
 return {'attributes':attrs,'indices':acc(ix.reshape(-1).astype('<u4'),'SCALAR',5125,34963),'material':material,'mode':4}
node=next(n for n in d['nodes']if n.get('name')=='hair_messy');d['meshes'][node['mesh']]={'name':'Extracted Codex v22 hair','primitives':[primitive(P,N,T,smi),primitive(sideq,siden,sidef,smi)]};node.pop('weights',None);d['buffers'][0]['byteLength']=len(b);assert bytes(b[:len(original)])==original
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);b.extend(b'\0'*(-len(b)%4));ch=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;raw=struct.pack('<4sII',b'glTF',2,len(ch)+12)+ch;(OUT/'candidate.glb').write_bytes(raw)
report={'source_sha256':hashlib.sha256(Path('/tmp/codex-original-latest.glb').read_bytes()).hexdigest(),'target_sha256':hashlib.sha256(Path('/tmp/claude-skull/final.glb').read_bytes()).hexdigest(),'sha256':hashlib.sha256(raw).hexdigest(),'head_component':int(head_label),'removed_disconnected_cap_vertices':debris_vertices,'cap_vertices':len(P),'cap_triangles':len(T),'side_vertices':len(sideq),'fit_scale':scale.tolist(),'fit_shift':shift.tolist(),'base_binary_prefix_exact':True,'method':'Welded head component, neutral charcoal atlas-times-vertex-colour segmentation, boundary clipping, unchanged separate charcoal side fringe. Source UVs/atlas retained as provenance, but visible cap uses the source uniform charcoal side-fringe material to remove inherited skin-colour flecks. Rigid head joint5 on target.'};(OUT/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
