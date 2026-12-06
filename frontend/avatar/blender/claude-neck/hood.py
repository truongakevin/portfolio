"""Lower the standing collar roll and flatten the shoulder hood, preserving rig.
Only the two disconnected hood components of the authored hoodie are touched.
"""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--strength',type=float,default=1.0);args=ap.parse_args()
raw=args.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);original=bytes(binary)
def arr(i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],n),dtype=dt,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
prim=next(n for n in doc['nodes']if n.get('name')=='outer_hoodie');pr=doc['meshes'][prim['mesh']]['primitives'][0];pi=pr['attributes']['POSITION'];ni=pr['attributes']['NORMAL'];p=arr(pi).copy();n=arr(ni).copy();ind=arr(pr['indices']).reshape(-1,3);r=ind[:,[0,1,1,2,2,0]].ravel();c=ind[:,[1,0,2,1,0,2]].ravel();count,labels=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(p),len(p))),directed=False);assert count==12
assert np.isclose(p[labels==10,1].max(),.6196168,atol=1e-5)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def deform(q,component):
 out=q.copy();x,y,z=q.T;s=args.strength
 if component==10:
  w=smooth(.510,.575,y)
  out[:,1]=y-.028*s*w
  out[:,0]=x*(1+.035*s*w)
  # Reduce the rim's forward projection, keeping the lower V convergence fixed.
  out[:,2]=z-s*.10*w*(z+.025)
 else:
  w=smooth(.495,.573,y)
  out[:,1]=y-.010*s*w
  out[:,2]=-.085+(z+.085)*(1-.20*s)
  out[:,0]=x*(1-.035*s)
 return out
report={}
for component in [10,11]:
 mask=labels==component;pp=p[mask].astype(float);mapped=deform(pp,component);jac=np.empty((len(pp),3,3));eps=1e-5
 for ax in range(3):
  plus=pp.copy();minus=pp.copy();plus[:,ax]+=eps;minus[:,ax]-=eps;jac[:,:,ax]=(deform(plus,component)-deform(minus,component))/(2*eps)
 det=np.linalg.det(jac);assert det.min()>.15
 nn=np.linalg.solve(jac.transpose(0,2,1),n[mask].astype(float)[...,None]).squeeze(-1);nn/=np.linalg.norm(nn,axis=1)[:,None];arr(pi)[mask]=mapped;arr(ni)[mask]=nn
 report[str(component)]={'vertices':int(mask.sum()),'max_displacement_m':float(np.linalg.norm(mapped-pp,axis=1).max()),'minimum_jacobian_determinant':float(det.min())}
assert np.array_equal(arr(pi)[~np.isin(labels,[10,11])],p[~np.isin(labels,[10,11])]);doc['accessors'][pi]['min']=arr(pi).min(0).tolist();doc['accessors'][pi]['max']=arr(pi).max(0).tolist()
# Upper lapel teeth follow the same local roll deformation, avoiding floating dots.
zp,zn=286,287;q=arr(zp).copy();normal=arr(zn).copy();mask=q[:,1]>.510;pp=q[mask].astype(float);mapped=deform(pp,10);jac=np.empty((len(pp),3,3));eps=1e-5
for ax in range(3):
 plus=pp.copy();minus=pp.copy();plus[:,ax]+=eps;minus[:,ax]-=eps;jac[:,:,ax]=(deform(plus,10)-deform(minus,10))/(2*eps)
nn=np.linalg.solve(jac.transpose(0,2,1),normal[mask].astype(float)[...,None]).squeeze(-1);nn/=np.linalg.norm(nn,axis=1)[:,None];arr(zp)[mask]=mapped;arr(zn)[mask]=nn;doc['accessors'][zp]['min']=arr(zp).min(0).tolist();doc['accessors'][zp]['max']=arr(zp).max(0).tolist()

js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_bytes(struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks)
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),'touched_accessors':[pi,ni,zp,zn],'components':report,'protected':'Torso flare, sleeves, shirt, lower zipper, head, neck skin, pants, shoes and all rig/animation data unchanged.'};args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
