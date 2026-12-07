"""Local face and ear silhouette correction, preserving expressions and rig.

The same frozen v3 base is required. Only body_head positions and normals change:
slightly fuller middle cheeks, progressively tapered lower jaw, less lower rear
head depth, and broader/rounder, more inward ear bowls.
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
profile=PchipInterpolator([.584,.590,.595,.600,.610,.620,.630,.640,.660,.680,.700,.720,.750,.95],[.52,.58,.70,.80,.91,.98,1.01,1.025,1.075,1.075,1.01,1,1,1])
def smooth(lo,hi,x):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def head_map(q):
 out=q.copy();x,y,z=q.T;target=profile(np.clip(y,.584,.95));gain=np.maximum(target-1,0)*smooth(.124,.138,np.abs(x));shrink=np.minimum(target-1,0);scale=1+args.strength*(gain+shrink);out[:,0]=x*scale
 low=1-smooth(.610,.660,y);rear=smooth(.005,.050,-z);out[:,2]=z*(1-.20*args.strength*low*rear)
 # Preserve chin height and the established neck overlap exactly.
 out[:,1]=y
 return out
out=p.copy();newn=n.copy();report={}
for component in [0,1,2]:
 mask=lab==component;src=p[mask].astype(float)
 if component==0:deform=head_map
 else:
  center=src.mean(0);sign=np.sign(center[0]);angle=np.deg2rad(sign*8);rot=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]]);rotated=(src[:,:2]-center[:2])@rot.T;ext=rotated.max(0)-rotated.min(0);target=np.ptp(src[:,:2],axis=0)*[1.08,.97];scales=target/ext
  def deform(q,center=center,sign=sign,rot=rot,scales=scales):
   mapped=q.copy();xy=(q[:,:2]-center[:2])@rot.T;xy*=scales;xy+=center[:2]+[-sign*.010,.0015];mapped[:,:2]=q[:,:2]+args.strength*(xy-q[:,:2]);return mapped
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
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(result).hexdigest(),'changed_accessors':[pi,ni],'components':report,'scope':'body_head only; face and hair geometry, facial morphs, skinning weights, bones, all animations and customizer metadata unchanged'};args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
