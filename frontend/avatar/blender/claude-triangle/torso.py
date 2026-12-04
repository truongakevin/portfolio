"""Reference-guided torso envelope, preserving rig, skin and non-garment arrays.

Upper torso is narrower while the belly/hem retains volume. Hood and sleeves are
identified as disconnected source components and protected. Pockets and lower
zipper follow the same deformation. Output remains an editable customizer GLB.
"""
import argparse,json,struct,hashlib
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.interpolate import PchipInterpolator
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--strength',type=float,default=1.0);args=ap.parse_args()
raw=args.input.read_bytes();jlen=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jlen]);bstart=20+jlen+8;binary=bytearray(raw[bstart:]);source=bytes(binary)
def array(i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],n),dtype=dt,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',n*np.dtype(dt).itemsize),np.dtype(dt).itemsize))
prims=doc['meshes'][23]['primitives'];p0=array(281).copy();inds=array(prims[0]['indices']).reshape(-1,3);r=inds[:,[0,1,1,2,2,0]].ravel();c=inds[:,[1,0,2,1,0,2]].ravel();_,labels=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(p0),len(p0))),directed=False)
tee_pr=doc['meshes'][29]['primitives'][0];ti=array(tee_pr['indices']).reshape(-1,3);tr=ti[:,[0,1,1,2,2,0]].ravel();tc=ti[:,[1,0,2,1,0,2]].ravel();_,tee_labels=connected_components(coo_matrix((np.ones(len(tr)),(tr,tc)),shape=(len(array(321)),len(array(321)))),directed=False)
# Baseline components verified by connected geometry and bounding boxes.
components=[0,1,2,3,6,9]
for i in components:
 p=p0[labels==i];assert len(p)>100 and np.abs(p[:,0]).max()<.15 and p[:,1].max()<.58
profile=PchipInterpolator([.29,.33,.36,.40,.44,.48,.52,.55,.575],[.94,.94,.91,.86,.81,.80,.90,1,1],extrapolate=True)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def deform(points):
 p=points.copy();x,y,z=p.T;sc=1+args.strength*(profile(np.clip(y,.29,.575))-1)
 p[:,0]=x*sc
 # Preserve the back drape; give the front lower belly a gently rounded profile.
 front=smooth(.005,.07,z);belly=np.exp(-((y-.375)/.055)**2)
 p[:,2]=z*(1-.10*args.strength*(1-sc)/.20)+args.strength*.006*belly*front
 # A slight rising side hem replaces the ruler-straight rectangular lower edge.
 hem=1-smooth(.325,.37,y);p[:,1]=y+args.strength*.0045*(np.abs(x)/.138)**2*hem
 return p
changed=[];report={}
for ai,ni in [(281,282),(286,287),(291,292),(321,322)]:
 a=array(ai);orig=a.copy();normal=array(ni);n=normal.copy()
 if ai==281:mask=np.isin(labels,components)
 elif ai==321:mask=tee_labels==0
 else:mask=orig[:,1]<.458
 pp=orig[mask]
 # Upper zipper belongs to the unchanged collar; blend its lower end smoothly.
 def apply_local(q):
  out=deform(q)
  if ai in [286,291]:out=q+(out-q)*(1-smooth(.437,.458,q[:,1]))[:,None]
  if ai==321:
   w=args.strength*smooth(.525,.55,q[:,1])*smooth(.045,.085,np.abs(q[:,0]));out[:,0]*=1-.19*w;out[:,2]*=1-.16*w
  return out
 mapped=apply_local(pp)
 jac=np.empty((len(pp),3,3));eps=1e-5
 for ax in range(3):
  plus=pp.copy();minus=pp.copy();plus[:,ax]+=eps;minus[:,ax]-=eps;jac[:,:,ax]=(apply_local(plus)-apply_local(minus))/(2*eps)
 newn=np.linalg.solve(jac.transpose(0,2,1),n[mask]);newn/=np.maximum(np.linalg.norm(newn,axis=1)[:,None],1e-9)
 assert np.isfinite(mapped).all() and np.isfinite(newn).all()
 a[mask]=mapped;normal[mask]=newn
 doc['accessors'][ai]['min']=a.min(0).tolist();doc['accessors'][ai]['max']=a.max(0).tolist();changed.extend([ai,ni]);report[str(ai)]={'changed_vertices':int(mask.sum()),'max_displacement_m':float(np.linalg.norm(mapped-pp,axis=1).max())}
# Rewrite JSON metadata bounds only, every other chunk/data value is preserved.
js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary
out=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_bytes(out)
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),'touched_accessors':changed,'torso_components':components,'strength':args.strength,'changes':report,'protected':'Hood, outer sleeves, head, hands, pants, shoes, every skin/animation/accessory array unchanged. Hidden tee underlayer follows narrow torso; tee neckline protected.'}
args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
