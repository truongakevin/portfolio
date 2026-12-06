"""Lower the white tee crew neckline, preserving the existing skin and outfit.
Only shirt_tee POSITION321/NORMAL322 change. No rig/topology edits.
"""
import argparse,hashlib,json,struct
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--drop',type=float,default=.020);a=p.parse_args()
raw=a.input.read_bytes();ln,kind=struct.unpack_from('<II',raw,12);doc=json.loads(raw[20:20+ln]);offset=20+ln;blen,bkind=struct.unpack_from('<II',raw,offset);binary=bytearray(raw[offset+8:offset+8+blen]);original=bytes(binary)
def arr(i):
 ac=doc['accessors'][i];bv=doc['bufferViews'][ac['bufferView']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[ac['componentType']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[ac['type']];return np.ndarray((ac['count'],n),dtype=dt,buffer=binary,offset=bv.get('byteOffset',0)+ac.get('byteOffset',0),strides=(bv.get('byteStride',n*np.dtype(dt).itemsize),np.dtype(dt).itemsize))
node=next(n for n in doc['nodes']if n.get('name')=='shirt_tee');pr=doc['meshes'][node['mesh']]['primitives'][0];pi,ni=pr['attributes']['POSITION'],pr['attributes']['NORMAL'];assert (pi,ni)==(321,322)
pos=arr(pi);normal=arr(ni);base=pos.copy();oldnorm=normal.copy();indices=arr(pr['indices']).reshape(-1,3);r=indices[:,[0,1,1,2,2,0]].ravel();c=indices[:,[1,0,2,1,0,2]].ravel();_,labels=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(pos),len(pos))),directed=False)
# Components 0 and1 are body and neckline ring. Sleeves2/3 stay exact.
mask=np.isin(labels,[0,1]);assert pos[labels==1,1].min()>.568 and pos[labels==1,1].max()<.581

def smooth(lo,hi,v):
 t=np.clip((v-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def deform(q):
 out=q.copy();x,y,z=q.T
 height=smooth(.515,.565,y)
 front=smooth(-.02,.030,z)
 center=np.clip(1-(x/.064)**2,0,1)
 drop=(.006+(a.drop-.006)*front*center)*height
 out[:,1]-=drop
 return out
q=base[mask].astype(float);new=deform(q);jac=np.empty((len(q),3,3));eps=1e-5
for axis in range(3):
 plus=q.copy();minus=q.copy();plus[:,axis]+=eps;minus[:,axis]-=eps;jac[:,:,axis]=(deform(plus)-deform(minus))/(2*eps)
det=np.linalg.det(jac);assert det.min()>.2
norm=np.linalg.solve(jac.transpose(0,2,1),oldnorm[mask].astype(float)[...,None]).squeeze(-1);norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-12)
pos[mask]=new;normal[mask]=norm;doc['accessors'][pi]['min']=pos.min(0).tolist();doc['accessors'][pi]['max']=pos.max(0).tolist()
allowed=np.zeros(len(binary),bool)
for i in [pi,ni]:
 ac=doc['accessors'][i];bv=doc['bufferViews'][ac['bufferView']];start=bv.get('byteOffset',0)+ac.get('byteOffset',0);allowed[start:start+ac['count']*12]=True
changed=np.frombuffer(original,np.uint8)!=np.frombuffer(binary,np.uint8);assert not np.any(changed&~allowed);assert np.array_equal(pos[~mask],base[~mask])
js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),kind)+js+struct.pack('<II',len(binary),bkind)+binary;out=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(out)
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),'touched_accessors':[pi,ni],'changed_vertices':int(np.any(abs(pos-base)>1e-8,axis=1).sum()),'max_displacement_m':float(np.linalg.norm(new-q,axis=1).max()),'minimum_deformation_jacobian_determinant':float(det.min()),'design':'Front-center crew neckline lowered20mm maximum, sides6mm; smooth U-shaped scoop; shoulders and sleeves unchanged. Existing neck skin only.','protected':'All geometry except tee body/collar position+normal spans, every other buffer, node, skin, animation and customizer metadata unchanged.'}
a.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
