"""Refine the closest Reshaped V9 approach using local cap/fringe overlap and convex sweep volume."""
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
for k in range(cnt):
 ids=np.flatnonzero(lab==k);q=p[ids].astype(float);o=q.copy()
 # Retract the hidden frontal cap strip behind existing fringe roots.
 if k in [0,1]:
  front=smooth(.08,.15,q[:,2]);central=1-smooth(.11,.145,abs(q[:,0]));band=smooth(.795,.825,q[:,1])*(1-smooth(.865,.900,q[:,1]));o[:,2]-=.026*front*central*band
  # Close the existing near-side canopy slit with a local support volume.
  side=smooth(.125,.160,abs(q[:,0]))*(1-smooth(.190,.205,abs(q[:,0])));height=smooth(.835,.875,q[:,1])*(1-smooth(.920,.950,q[:,1]));cover=side*height*smooth(-.015,.045,q[:,2]);o[:,0]+=np.sign(q[:,0])*.010*cover;o[:,2]+=.014*cover
 if k==1:
  # Rear-side support closes the measured alpha hole at (171,197,11,16)
  # in the frozen three-quarter frame, without moving the visible fringe.
  hole=smooth(.11,.16,abs(q[:,0]))*np.exp(-.5*((q[:,1]-.835)/.025)**2-.5*((q[:,2]+.075)/.045)**2)
  o[:,0]+=np.sign(q[:,0])*.022*hole
 if len(ids)==402:
  rings=q[:400].reshape(25,16,3);centers=rings.mean(1);t=np.r_[np.repeat(np.linspace(0,1,25),16),0,1];cen=np.vstack([np.repeat(centers,16,axis=0),centers[0],centers[-1]]);rad=q-cen
  if k==33:
   w=np.sin(np.pi*t)**.8
   belly=np.exp(-.5*((t-.58)/.16)**2)*smooth(.005,.035,-rad[:,1])
   o[:,1]-=.020*belly
   o[:,2]=cen[:,2]+rad[:,2]*(1+.08*w)+.003*w
  if k in [27,28,29]:
   o[:,1]+=.006*(1-smooth(0,.45,t))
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
