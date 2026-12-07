"""Refine authored messy-hair loft clumps, keeping rig and all other meshes exact."""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
raw=a.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);original=bytes(binary)
def arr(i):
 ac=doc['accessors'][i];v=doc['bufferViews'][ac['bufferView']];return np.ndarray((ac['count'],{'SCALAR':1,'VEC3':3,'VEC4':4}[ac['type']]),dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[ac['componentType']],buffer=binary,offset=v.get('byteOffset',0)+ac.get('byteOffset',0))
node=next(n for n in doc['nodes']if n.get('name')=='hair_messy');pr=doc['meshes'][node['mesh']]['primitives'][0];pi=pr['attributes']['POSITION'];ni=pr['attributes']['NORMAL'];p=arr(pi).copy();oldn=arr(ni).copy();tri=arr(pr['indices']).reshape(-1,3);r=tri[:,[0,1,1,2,2,0]].ravel();c=tri[:,[1,0,2,1,0,2]].ravel();cnt,lab=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(p),len(p))),directed=False);assert cnt==39
out=p.copy();report={}
def smooth(lo,hi,x):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def leaf(points,width,depth,rootwidth=.012,side=False):
 points=np.array(points,float);t=np.linspace(0,1,25);u=1-t
 centers=u[:,None]**3*points[0]+3*u[:,None]**2*t[:,None]*points[1]+3*u[:,None]*t[:,None]**2*points[2]+t[:,None]**3*points[3]
 tangent=3*u[:,None]**2*(points[1]-points[0])+6*u[:,None]*t[:,None]*(points[2]-points[1])+3*t[:,None]**2*(points[3]-points[2])
 across=np.c_[-tangent[:,1],tangent[:,0],np.zeros(25)];across/=np.linalg.norm(across,axis=1,keepdims=True)
 if side:across=np.tile(np.array([np.sign(points[0,0])*.25,0,1])/np.sqrt(1.0625),(25,1))
 depthaxis=np.tile([0,0,1],(25,1))
 if side:
  depthaxis=np.cross(tangent,across);depthaxis/=np.linalg.norm(depthaxis,axis=1,keepdims=True)
 widths=width*np.sin(np.pi*t)**.75+rootwidth*(1-t)**5+.001*t**8
 thickness=depth*np.sin(np.pi*t)**.7+.002*(1-t)+.001*t
 theta=np.linspace(0,2*np.pi,16,endpoint=False)*(1 if side else -1)
 rings=centers[:,None,:]+across[:,None,:]*widths[:,None,None]*np.cos(theta)[None,:,None]+depthaxis[:,None,:]*thickness[:,None,None]*np.sin(theta)[None,:,None]
 return np.vstack([rings.reshape(-1,3),centers[0],centers[-1]])
for k in range(cnt):
 ids=np.flatnonzero(lab==k);q=p[ids].astype(float);o=q.copy()
 if k in [0,1]:
  w=smooth(.08,.145,q[:,2])*(1-smooth(.810,.880,q[:,1]));o[:,1]+=.035*w
  if k==1:
   fill=smooth(.12,.17,abs(q[:,0]))*np.exp(-((q[:,1]-.89)/.06)**2);o[:,0]+=np.sign(q[:,0])*.018*fill
 if len(ids)==402:
  rings=q[:400].reshape(25,16,3);centers=rings.mean(1);t=np.r_[np.repeat(np.linspace(0,1,25),16),0,1];cen=np.vstack([np.repeat(centers,16,axis=0),centers[0],centers[-1]])
  if k==33:
   o=leaf([(.000,.940,.010),(-.030,.940,.170),(-.130,.880,.190),(-.200,.810,.100)],.060,.023,.020)
   high=o[:,1]>.955;o[high,1]=.955+(o[high,1]-.955)*.35
  if k in [23,24]:
   # Existing lock has safe scalp contact. Keep its curve while slimming its plate.
   w=smooth(.18,.82,t);o[:,2]=cen[:,2]+(q[:,2]-cen[:,2])*(1-.30*w)
   o[:,0]=cen[:,0]+(q[:,0]-cen[:,0])*(1-.25*w)
  if k in [27,28,29]:
   taper=smooth(.55,1,t)
   o[:,0]=cen[:,0]+(q[:,0]-cen[:,0])*(1-.12*taper)
   if k==27:o[:,0]+=.006*t**2;o[:,1]-=.004*t**2
  if k==34:
   o[:,1]-=.028*smooth(.915,.987,q[:,1])
  if k in [35,36,37,38]:
   # Retain overall side width, soften spikes into slightly upturned leaves.
   w=smooth(.15,.24,abs(q[:,0]));o[:,1]+=.009*w*w
   o[:,2]=cen[:,2]+(q[:,2]-cen[:,2])*.75
 if k in [2,3,4,5]:
  center=q.mean(0);o=center+(q-center)*np.array([.7,.6,.7]);o[:,1]-=.020
 out[ids]=o
 if not np.array_equal(o,q):report[k]={'vertices':len(ids),'max_displacement_m':float(np.linalg.norm(o-q,axis=1).max())}
# Geometric smooth normals for the changed loft surfaces only.
norm=oldn.copy();acc=np.zeros_like(out,dtype=float);face=np.cross(out[tri[:,1]]-out[tri[:,0]],out[tri[:,2]]-out[tri[:,0]])
for j in range(3):np.add.at(acc,tri[:,j],face)
acc/=np.maximum(np.linalg.norm(acc,axis=1,keepdims=True),1e-12)
for k in report:
 ids=np.flatnonzero(lab==k);ns=acc[ids]
 if k in [33]:
  rings=out[ids][:400].reshape(25,16,3);radial=(rings-rings.mean(1)[:,None,:]).reshape(-1,3);sign=1 if np.sum(ns[:400]*radial)>0 else -1;ns*=sign
 else:
  flip=np.sum(ns*oldn[ids],axis=1)<0;ns[flip]*=-1
 norm[ids]=ns
arr(pi)[:]=out;arr(ni)[:]=norm;doc['accessors'][pi]['min']=out.min(0).tolist();doc['accessors'][pi]['max']=out.max(0).tolist();js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(result)
allowed=np.zeros(len(binary),bool)
for i in [pi,ni]:
 ac=doc['accessors'][i];v=doc['bufferViews'][ac['bufferView']];st=v.get('byteOffset',0)+ac.get('byteOffset',0);allowed[st:st+ac['count']*12]=1
assert not np.any((np.frombuffer(original,np.uint8)!=np.frombuffer(binary,np.uint8))&~allowed)
r={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(result).hexdigest(),'changed_accessors':[pi,ni],'components':report,'scope':'Messy hair positions/normals only. Topology, rig, weights, morph deltas, animation keys, scalp/head, alternate styles, materials and outfit are byte-exact.'};a.output.with_suffix('.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
