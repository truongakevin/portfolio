"""Topology-aware Codex v22 cleanup. No volume remesh, no nonhair edits."""
from pathlib import Path
import argparse,copy,json,struct,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ap=argparse.ArgumentParser();ap.add_argument('--trial',type=int,default=1);a=ap.parse_args()
OUT=Path('/tmp/hair-lab-codex-clean');OUT.mkdir(exist_ok=True)
source=Path('/tmp/hair-lab-codex-v22/candidate.glb');raw=source.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);prefix=bytes(b);old=copy.deepcopy(d)
def arr(i):
 ac=d['accessors'][i];v=d['bufferViews'][ac['bufferView']];k={'VEC3':3,'SCALAR':1}[ac['type']];return np.frombuffer(b,dtype={5126:'<f4',5125:'<u4'}[ac['componentType']],count=ac['count']*k,offset=v.get('byteOffset',0)+ac.get('byteOffset',0)).reshape(-1,k).copy()
def acc(v,typ,ct,target):
 v=np.ascontiguousarray(v);b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(v.tobytes());vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':v.nbytes,'target':target});ac={'bufferView':vi,'componentType':ct,'type':typ,'count':len(v)}
 if typ=='VEC3':ac.update(min=v.min(0).tolist(),max=v.max(0).tolist())
 i=len(d['accessors']);d['accessors'].append(ac);return i
node=next(x for x in d['nodes']if x.get('name')=='hair_messy');mesh=d['meshes'][node['mesh']];reports=[]
for ip,pr in enumerate(mesh['primitives']):
 p=arr(pr['attributes']['POSITION']);f=arr(pr['indices']).reshape(-1,3);nn=arr(pr['attributes']['NORMAL']);u,inv=np.unique(np.round(p,5),axis=0,return_inverse=True);q=np.zeros_like(u);norm=np.zeros_like(u);counts=np.bincount(inv)
 for k in range(3):np.add.at(q[:,k],inv,p[:,k]);np.add.at(norm[:,k],inv,nn[:,k])
 q/=counts[:,None];norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12);wf=inv[f];keep=np.all(np.diff(np.sort(wf,axis=1),axis=1)>0,axis=1);wf=wf[keep];before=q.copy()
 # Open edge graph from welded geometry, so clipped triangles share a boundary.
 edges=np.sort(np.vstack([wf[:,[0,1]],wf[:,[1,2]],wf[:,[2,0]]]),axis=1);e,ct=np.unique(edges,axis=0,return_counts=True);boundary=e[ct==1];bv=np.unique(boundary);adj=[[]for _ in q]
 for i,j in boundary:adj[i].append(j);adj[j].append(i)
 # High-frequency smoothing only along open boundaries. Keep broad clump volume.
 for _ in range(10 if a.trial>1 else 6):
  new=q.copy()
  for i in bv:
   if len(adj[i])!=2:continue
   step=.35*(q[adj[i]].mean(0)-q[i]);new[i]+=step
  delta=new-before;length=np.linalg.norm(delta,axis=1);limit=.006 if a.trial==1 else .008;new=before+delta*np.minimum(1,limit/np.maximum(length,1e-12))[:,None];q=new
 # Boundary displacement diffuses two rings with low weight, avoiding sharp seam.
 disp=q-before
 graph=[set()for _ in q]
 for tri in wf:
  for i,j in [(tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])]:graph[i].add(j);graph[j].add(i)
 fixed=set(bv.tolist());frontier=set(fixed)
 for weight in [.4,.15]:
  nxt=set()
  for i in frontier:nxt.update(graph[i])
  nxt-=fixed
  for i in nxt:
   near=list(graph[i]&fixed)
   if near:disp[i]=disp[near].mean(0)*weight
  fixed|=nxt;frontier=nxt
 q=before+disp
 # Reference constrained silhouette fit: slightly restrain low sideflare width,
 # lift only the rear nape and give crown 4-5px more height. No face/head changes.
 side=np.clip((np.abs(q[:,0])-.16)/.07,0,1)*np.clip((.84-q[:,1])/.08,0,1)
 q[:,0]*=1-.035*side
 rear=np.clip((.665-q[:,1])/.06,0,1)*np.clip((-q[:,2]-.025)/.09,0,1)
 q[:,1]+=.010*rear
 q[:,1]+=.005*np.clip((q[:,1]-.85)/.12,0,1)
 # Recompute coherent normals after cleanup, blending source smooth directions.
 geo=np.zeros_like(q);fn=np.cross(q[wf[:,1]]-q[wf[:,0]],q[wf[:,2]]-q[wf[:,0]])
 for k in range(3):np.add.at(geo,wf[:,k],fn)
 geo/=np.maximum(np.linalg.norm(geo,axis=1,keepdims=True),1e-12);bad=(geo*norm).sum(1)<0;geo[bad]*=-1
 norm=.55*norm+.45*geo;norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12)
 # Remove only the 16-vertex detached side-strip component, not major locks.
 ee=np.vstack([wf[:,[0,1]],wf[:,[1,2]],wf[:,[2,0]]]);_,labels=connected_components(coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),shape=(len(q),len(q))),directed=False);sizes=np.bincount(labels);mask=sizes[labels]>=40;wf=wf[np.all(mask[wf],axis=1)];used=np.unique(wf);remap=np.full(len(q),-1);remap[used]=np.arange(len(used));wf=remap[wf].astype('<u4');q=q[used].astype('<f4');norm=norm[used].astype('<f4');j=np.zeros((len(q),4),dtype='u1');j[:,0]=5;w=np.zeros((len(q),4),dtype='<f4');w[:,0]=1
 pr['attributes']={'POSITION':acc(q,'VEC3',5126,34962),'NORMAL':acc(norm,'VEC3',5126,34962),'JOINTS_0':acc(j,'VEC4',5121,34962),'WEIGHTS_0':acc(w,'VEC4',5126,34962)};pr['indices']=acc(wf.reshape(-1),'SCALAR',5125,34963)
 reports.append({'primitive':ip,'before_vertices':len(p),'after_vertices':len(q),'triangles':len(wf),'boundary_edges':len(boundary),'maximum_vertex_move_m':float(np.max(np.linalg.norm(q-before[used],axis=1))),'removed_small_component_vertices':int((~mask).sum())})

if a.trial>1:mesh['primitives']=mesh['primitives'][:1]
mesh['name']='Codex boundary cleanup and reference fit';assert bytes(b[:len(prefix)])==prefix;d['buffers'][0]['byteLength']=len(b)
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);b.extend(b'\0'*(-len(b)%4));chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks
(OUT/'candidate.glb').write_bytes(result);report={'trial':a.trial,'sha256':hashlib.sha256(result).hexdigest(),'source_sha256':hashlib.sha256(raw).hexdigest(),'base_binary_prefix_exact':True,'method':'Position weld, boundary-only smoothing with bounded displacement and two-ring falloff, coherent normal correction, slight lower-flare restraint and rear-nape lift. No volume remesh.','primitives':reports};(OUT/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
