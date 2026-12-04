"""Shape cargo legs with a continuous outer-envelope tuck, preserving the rig.

The narrowed mid-leg and retained lower-shin fullness produce a clearer A-line.
Only cargo POSITION/NORMAL accessors are patched. UVs, indices, weights, clips,
customizer extras and all other models remain untouched.
"""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
from scipy.interpolate import PchipInterpolator

# glTF Y-up coordinates, metres. Smooth outer-side displacement at fixed height.
HEIGHT=np.array([.045,.07,.09,.10,.12,.145,.17,.19,.205,.22,.26,.329])
TUCK=np.array([0,0,0,-.002,-.008,-.007,-.012,-.018,-.010,0,0,0])
curve=PchipInterpolator(HEIGHT,TUCK,extrapolate=False)
def deform(p):
 q=p.copy().astype(float);y=p[:,1];d=np.nan_to_num(curve(y),nan=0)
 # Keep inner leg/crotch seam fixed, including the centerline join.
 t=np.clip((np.abs(p[:,0])-.045)/.10,0,1);w=t*t*(3-2*t)
 q[:,0]+=np.sign(p[:,0])*d*w
 # A convex front on each leg replaces the broad planar shin panel. The same
 # continuous field carries pocket surfaces along, rather than leaving a seam.
 local=(np.abs(p[:,0])-.09)/.09
 dome=np.clip(1-local*local,0,1)**2
 front=np.clip((p[:,2]+.005)/.065,0,1);front=front*front*(3-2*front)
 height=np.exp(-((y-.185)/.080)**4)
 q[:,2]+=.007*dome*front*height
 # Curved hem opening rises over the shoe center, with deeper side drape.
 # Sole and footwear vertices are separate accessors and cannot be affected.
 arch=np.clip(1-(local/.82)**2,0,1)**2
 lower=np.exp(-((y-.085)/.034)**2)
 hem_front=np.clip((p[:,2]+.030)/.075,0,1)
 q[:,1]+=.011*arch*lower*hem_front
 return q

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 raw=a.input.read_bytes();jlen,jtype=struct.unpack_from('<II',raw,12);doc=json.loads(raw[20:20+jlen]);off=20+jlen;blen,btype=struct.unpack_from('<II',raw,off);binary=bytearray(raw[off+8:off+8+blen]);original=bytes(binary)
 def arr(index):
  ac=doc['accessors'][index];bv=doc['bufferViews'][ac['bufferView']];return np.ndarray((ac['count'],3),dtype='<f4',buffer=binary,offset=bv.get('byteOffset',0)+ac.get('byteOffset',0),strides=(bv.get('byteStride',12),4))
 node=next(n for n in doc['nodes'] if n.get('extras',{}).get('mk_slot')=='pants' and n.get('extras',{}).get('mk_variant')=='cargo');prim=doc['meshes'][node['mesh']]['primitives'][0];pi=prim['attributes']['POSITION'];ni=prim['attributes']['NORMAL'];p=arr(pi).copy();norm=arr(ni).copy();q=deform(p)
 eps=1e-5; jac=np.empty((len(p),3,3),float)
 for axis in range(3):
  pp=p.copy().astype(float);pm=p.copy().astype(float);pp[:,axis]+=eps;pm[:,axis]-=eps;jac[:,:,axis]=(deform(pp)-deform(pm))/(2*eps)
 assert np.min(np.linalg.det(jac))>.2, 'Folded local deformation'
 nn=np.linalg.solve(jac.transpose(0,2,1),norm.astype(float)[...,None]).squeeze(-1);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
 arr(pi)[:]=q;arr(ni)[:]=nn;doc['accessors'][pi]['min']=q.min(0).tolist();doc['accessors'][pi]['max']=q.max(0).tolist()
 encoded=json.dumps(doc,separators=(',',':')).encode();encoded+=b' '*(-len(encoded)%4);chunks=struct.pack('<II',len(encoded),jtype)+encoded+struct.pack('<II',len(binary),btype)+binary;a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks)
 # Verify binary mutations are constrained to owned positions and normals.
 ranges=[]
 for i in [pi,ni]:
  ac=doc['accessors'][i];bv=doc['bufferViews'][ac['bufferView']];ranges.append((bv.get('byteOffset',0)+ac.get('byteOffset',0),bv['byteLength']))
 permitted=np.zeros(len(binary),bool)
 for start,length in ranges:permitted[start:start+length]=True
 changed=np.frombuffer(original,np.uint8)!=np.frombuffer(binary,np.uint8);assert not np.any(changed&~permitted)
 report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(a.output.read_bytes()).hexdigest(),'position_accessor':pi,'normal_accessor':ni,'changed_vertices':int(np.any(abs(q-p)>1e-8,axis=1).sum()),'max_displacement_m':float(np.max(np.linalg.norm(q-p,axis=1))),'x_envelope_height_m':HEIGHT.tolist(),'outer_tuck_m':TUCK.tolist(),'front_dome_max_m':.007,'center_front_hem_arch_max_m':.011,'minimum_deformation_jacobian_determinant':float(np.linalg.det(jac).min()),'unchanged_binary_outside_owned_accessors':True,'normals_minmax_lengths':[float(np.linalg.norm(nn,axis=1).min()),float(np.linalg.norm(nn,axis=1).max())]}
 a.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
