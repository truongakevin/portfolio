"""Reference-shaped layered fringe and softened flares, retaining all rig data."""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
raw=args.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);original=bytes(binary)
def arr(i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],n),dtype=dt,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
node=next(n for n in doc['nodes']if n.get('name')=='hair_messy');prim=doc['meshes'][node['mesh']]['primitives'][0];pi=prim['attributes']['POSITION'];ni=prim['attributes']['NORMAL'];p=arr(pi).copy();n=arr(ni).copy();tri=arr(prim['indices']).reshape(-1,3);r=tri[:,[0,1,1,2,2,0]].ravel();c=tri[:,[1,0,2,1,0,2]].ravel();count,lab=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(p),len(p))),directed=False);assert count==39
out=p.copy();nn=n.copy();report={}
def smooth(lo,hi,x):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
for k in range(count):
 mask=lab==k;src=p[mask].astype(float);center=src.mean(0)
 def deform(q,k=k,center=center):
  o=q.copy();x,y,z=q.T
  # Keep the continuous crown and major sweep exactly as authored. Moving
  # these separate surfaces exposed shelves and sharp roots in rejected trials.
  # Uneven low fringe lengths and more tapered ends under the top sweep.
  if k in [27,28,29]:
   w=1-smooth(.73,.84,y);drop={27:-.006,28:-.010,29:-.004}[k];o[:,1]-=drop*w
   o[:,0]=center[0]+(x-center[0])*(1-.17*w)
  # Sideburns curve down beside the cheek instead of broad triangular plates.
  if k in [23,24]:
   w=1-smooth(.69,.81,y);o[:,0]=center[0]+(x-center[0])*(1-.30*w);o[:,1]-=.017*w;o[:,2]+=.006*w
  # Shorten outward pointed flares, lift their tips into small curled ends.
  if k in [35,36,37,38]:
   sign=np.sign(center[0]);ax=np.abs(x);w=smooth(.17,.25,ax)
   o[:,0]=sign*(ax-.006*w);o[:,1]+=0*w
   o[:,2]=center[2]+(z-center[2])*.84
  return o
 dst=deform(src)
 if np.array_equal(dst,src):continue
 jac=np.empty((len(src),3,3));eps=1e-5
 for axis in range(3):
  pp=src.copy();pm=src.copy();pp[:,axis]+=eps;pm[:,axis]-=eps;jac[:,:,axis]=(deform(pp)-deform(pm))/(2*eps)
 det=np.linalg.det(jac);assert det.min()>.0005,(k,det.min());norm=np.linalg.solve(jac.transpose(0,2,1),n[mask].astype(float)[...,None]).squeeze(-1);norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12);out[mask]=dst;nn[mask]=norm
 report[k]={'vertices':int(mask.sum()),'max_displacement_m':float(np.linalg.norm(dst-src,axis=1).max()),'minimum_jacobian':float(det.min())}
arr(pi)[:]=out;arr(ni)[:]=nn;doc['accessors'][pi]['min']=out.min(0).tolist();doc['accessors'][pi]['max']=out.max(0).tolist();js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;args.output.parent.mkdir(exist_ok=True,parents=True);args.output.write_bytes(result)
allowed=np.zeros(len(binary),bool)
for i in [pi,ni]:
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];st=v.get('byteOffset',0)+a.get('byteOffset',0);allowed[st:st+a['count']*12]=1
assert not np.any((np.frombuffer(original,np.uint8)!=np.frombuffer(binary,np.uint8))&~allowed)
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(result).hexdigest(),'changed_accessors':[pi,ni],'components':report,'scope':'hair_messy position and normals only; topology, animation, weights, morphs and every non-hair accessor unchanged'};args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
