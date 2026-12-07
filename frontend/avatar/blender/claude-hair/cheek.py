"""Broaden the cheek-to-jaw shading transition with area-weighted custom normals.

The source normals are not inverted. The head surface concentrates curvature in
its lower rings; a large flat face turns sharply into the underside. Smooth the
normal field continuously over that transition without changing the silhouette,
facial contact geometry, expression meshes, or any rigged positions.
"""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--radius',type=float,default=.11);a=ap.parse_args()
raw=a.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);original=bytes(binary)
def arr(i):
 q=doc['accessors'][i];v=doc['bufferViews'][q['bufferView']];return np.ndarray((q['count'],{'SCALAR':1,'VEC3':3,'VEC4':4}[q['type']]),dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[q['componentType']],buffer=binary,offset=v.get('byteOffset',0)+q.get('byteOffset',0))
node=next(n for n in doc['nodes']if n.get('name')=='body_head');pr=doc['meshes'][node['mesh']]['primitives'][0];pi=pr['attributes']['POSITION'];ni=pr['attributes']['NORMAL'];p=arr(pi).copy();n=arr(ni).copy();t=arr(pr['indices']).reshape(-1,3);r=t[:,[0,1,1,2,2,0]].ravel();c=t[:,[1,0,2,1,0,2]].ravel();count,lab=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(p),len(p))),directed=False);assert count==3
mask=lab==0;ids=np.flatnonzero(mask);pts=p[mask];ns=n[mask];area=np.zeros(len(p));farea=np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1)
for k in range(3):np.add.at(area,t[:,k],farea/3)
tree=cKDTree(pts);smooth=ns.copy();sigma=a.radius/2
for i,neighbors in enumerate(tree.query_ball_point(pts,a.radius)):
 dis=np.linalg.norm(pts[neighbors]-pts[i],axis=1);weights=np.exp(-.5*(dis/sigma)**2)*area[ids[neighbors]];smooth[i]=(ns[neighbors]*weights[:,None]).sum(0)/weights.sum()
smooth/=np.linalg.norm(smooth,axis=1,keepdims=True)
def s(lo,hi,x):
 v=np.clip((x-lo)/(hi-lo),0,1);return v*v*(3-2*v)
# No ear changes. Fully blend front lower cheek, continuously fade toward scalp,
# rear and chin underside. The visible face receives the broadest normal field.
strength=(1-s(.700,.780,pts[:,1]))*s(-.03,.08,pts[:,2])
out=ns*(1-strength[:,None])+smooth*strength[:,None];out/=np.linalg.norm(out,axis=1,keepdims=True);arr(ni)[mask]=out
js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_bytes(result)
ac=doc['accessors'][ni];v=doc['bufferViews'][ac['bufferView']];st=v.get('byteOffset',0)+ac.get('byteOffset',0);en=st+ac['count']*12;assert binary[:st]==original[:st]and binary[en:]==original[en:]
angle=np.degrees(np.arccos(np.clip(np.sum(ns*out,axis=1),-1,1)));report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(result).hexdigest(),'changed_accessors':[ni],'radius_m':a.radius,'max_normal_rotation_degrees':float(angle.max()),'mean_normal_rotation_degrees':float(angle.mean()),'cause':'Geometric curvature concentrated in the bottom rings; original stored normals agree with geometry. Area-weighted normal smoothing broadens the transition.','invariants':'All positions, head/ear outlines, face contact, morphs, topology, materials, skinning, clothing, hair and animations unchanged.'};a.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
