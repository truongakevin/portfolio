"""Widen cheek sides while preserving head height, facial contact and rig.

The frozen version7 base is required. Only main head X positions and normals
change, with a smooth outer-cheek gain. Height, depth, ears and facial contact
under the features and upper temple are preserved.
"""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.interpolate import PchipInterpolator
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--strength',type=float,default=1);args=ap.parse_args()
raw=args.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);original=bytes(binary)
def arr(i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],n),dtype=dt,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
node=next(n for n in doc['nodes']if n.get('name')=='body_head');prim=doc['meshes'][node['mesh']]['primitives'][0];pi=prim['attributes']['POSITION'];ni=prim['attributes']['NORMAL'];p=arr(pi).copy();n=arr(ni).copy();tri=arr(prim['indices']).reshape(-1,3);r=tri[:,[0,1,1,2,2,0]].ravel();c=tri[:,[1,0,2,1,0,2]].ravel();count,lab=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(p),len(p))),directed=False);assert count==3
profile=PchipInterpolator([.584,.600,.610,.625,.640,.655,.670,.685,.720,.95],[0,0,.018,.040,.050,.040,.008,0,0,0])
def smooth(lo,hi,x):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def head_map(q):
 out=q.copy();x,y,z=q.T
 gain=profile(np.clip(y,.584,.95))*smooth(.085,.135,np.abs(x))
 out[:,0]=x*(1+args.strength*gain)
 return out
out=p.copy();newn=n.copy();report={}
for component in [0,1,2]:
 mask=lab==component;src=p[mask].astype(float)
 if component==0:deform=head_map
 else:continue
 dst=deform(src);eps=1e-5;jac=np.empty((len(src),3,3))
 for axis in range(3):
  pp=src.copy();pm=src.copy();pp[:,axis]+=eps;pm[:,axis]-=eps;jac[:,:,axis]=(deform(pp)-deform(pm))/(2*eps)
 det=np.linalg.det(jac);assert det.min()>.2,(component,det.min());nn=np.linalg.solve(jac.transpose(0,2,1),n[mask].astype(float)[...,None]).squeeze(-1);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12);out[mask]=dst;newn[mask]=nn
 report[str(component)]={'vertices':int(mask.sum()),'max_displacement_m':float(np.linalg.norm(dst-src,axis=1).max()),'minimum_jacobian_determinant':float(det.min()),'before_bounds':[src.min(0).tolist(),src.max(0).tolist()],'after_bounds':[dst.min(0).tolist(),dst.max(0).tolist()]}
arr(pi)[:]=out;arr(ni)[:]=newn;doc['accessors'][pi]['min']=out.min(0).tolist();doc['accessors'][pi]['max']=out.max(0).tolist();js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;args.output.parent.mkdir(exist_ok=True,parents=True);args.output.write_bytes(result)
allowed=np.zeros(len(binary),bool)
for i in [pi,ni]:
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];start=v.get('byteOffset',0)+a.get('byteOffset',0);allowed[start:start+a['count']*12]=1
assert not np.any((np.frombuffer(original,np.uint8)!=np.frombuffer(binary,np.uint8))&~allowed)
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(result).hexdigest(),'changed_accessors':[pi,ni],'components':report,'scope':'Main head X only. Head height/depth, ears, neck, face feature meshes, hair, clothing, palette, morphs, rig and animations unchanged'};args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
