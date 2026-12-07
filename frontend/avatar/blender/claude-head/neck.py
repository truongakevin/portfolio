"""Taper the visible short neck, preserving height, rig and collar geometry.

Source rings are .532, .554, .576, .598, .620 and .642 m high.
A broad hidden base and narrower upper rings create a gentle visible cone:
approximately 60px upper width and 70-76px lower width in the fixed front view.
"""
from pathlib import Path
import argparse,struct,json,hashlib
import numpy as np
from scipy.interpolate import PchipInterpolator
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--strength',type=float,default=1);a=ap.parse_args();raw=a.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+ln]);binary=bytearray(raw[28+ln:]);original=bytes(binary)
def arr(i):
 ac=d['accessors'][i];bv=d['bufferViews'][ac['bufferView']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[ac['type']];dt={5126:'<f4',5123:'<u2',5125:'<u4'}[ac['componentType']];return np.ndarray((ac['count'],n),dtype=dt,buffer=binary,offset=bv.get('byteOffset',0)+ac.get('byteOffset',0))
node=next(n for n in d['nodes']if n.get('name')=='body_neck');pr=d['meshes'][node['mesh']]['primitives'][0];pi=pr['attributes']['POSITION'];ni=pr['attributes']['NORMAL'];assert(pi,ni)==(56,57)
p=arr(pi).copy();norm=arr(ni).copy();assert np.isclose(p[:,1].min(),.532,atol=1e-5)and np.isclose(p[:,1].max(),.642,atol=1e-5)
# Ring .598 is hidden inside the head. Root and upper cap preserve overlap.
HEIGHT=[.532,.554,.576,.598,.620,.642];XSCALE=[1,.94,.80,.72,.88,1];ZSCALE=[1,.98,.90,.82,.94,1]
xprofile=PchipInterpolator(HEIGHT,XSCALE);zprofile=PchipInterpolator(HEIGHT,ZSCALE)
def deform(q):
 out=q.astype(float).copy();y=q[:,1];sx=1+a.strength*(xprofile(np.clip(y,.532,.642))-1);sz=1+a.strength*(zprofile(np.clip(y,.532,.642))-1);out[:,0]=q[:,0]*sx;out[:,2]=-.004+(q[:,2]+.004)*sz;return out
q=deform(p);eps=1e-5;jac=np.empty((len(p),3,3))
for ax in range(3):
 pp=p.astype(float).copy();pm=pp.copy();pp[:,ax]+=eps;pm[:,ax]-=eps;jac[:,:,ax]=(deform(pp)-deform(pm))/(2*eps)
assert np.linalg.det(jac).min()>.25
nn=np.linalg.solve(jac.transpose(0,2,1),norm.astype(float)[...,None]).squeeze(-1);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12);assert np.isfinite(q).all()and np.isfinite(nn).all();arr(pi)[:]=q;arr(ni)[:]=nn;d['accessors'][pi]['min']=q.min(0).tolist();d['accessors'][pi]['max']=q.max(0).tolist()
allowed=np.zeros(len(binary),bool)
for index in [pi,ni]:
 ac=d['accessors'][index];bv=d['bufferViews'][ac['bufferView']];start=bv.get('byteOffset',0)+ac.get('byteOffset',0);allowed[start:start+ac['count']*12]=True
assert not np.any((np.frombuffer(original,np.uint8)!=np.frombuffer(binary,np.uint8))&~allowed)
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_bytes(struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks)
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(a.output.read_bytes()).hexdigest(),'touched_accessors':[pi,ni],'height_preserved':bool(np.array_equal(p[:,1],q[:,1].astype(np.float32))),'ring_height_m':HEIGHT,'x_scale':XSCALE,'depth_scale':ZSCALE,'maximum_displacement_m':float(np.linalg.norm(q-p,axis=1).max()),'minimum_jacobian_determinant':float(np.linalg.det(jac).min()),'protected':'All non-neck accessor bytes and every node, skin, material, animation and customization field unchanged.'};a.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
