"""Fit hair around the wider skull without changing crown height or the rig."""
from pathlib import Path
import argparse,json,struct,hashlib
import numpy as np
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
raw=a.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);original=bytes(binary)
def arr(i):
 ac=doc['accessors'][i];v=doc['bufferViews'][ac['bufferView']];return np.ndarray((ac['count'],3),dtype='<f4',buffer=binary,offset=v.get('byteOffset',0)+ac.get('byteOffset',0))
def sm(lo,hi,x):
 t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def deform(p):
 q=p.copy();x,y,z=p.T
 gain=.12*sm(.05,.115,abs(x))*(1-sm(.155,.225,abs(x)))*sm(.640,.690,y)*(1-sm(.820,.930,y))
 q[:,0]=x*(1+gain)
 return q
report=[];allowed=np.zeros(len(binary),bool)
for no in doc['nodes']:
 if no.get('extras',{}).get('mk_slot')!='hair':continue
 for pr in doc['meshes'][no['mesh']]['primitives']:
  pi=pr['attributes']['POSITION'];ni=pr['attributes']['NORMAL'];p=arr(pi).copy();n=arr(ni).copy();q=deform(p.astype(float));ep=1e-5;jac=np.empty((len(p),3,3))
  for ax in range(3):
   pp=p.astype(float);pm=pp.copy();pp[:,ax]+=ep;pm[:,ax]-=ep;jac[:,:,ax]=(deform(pp)-deform(pm))/(2*ep)
  nn=np.linalg.solve(jac.transpose(0,2,1),n[...,None]).squeeze(-1);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
  arr(pi)[:]=q;arr(ni)[:]=nn;doc['accessors'][pi]['min']=q.min(0).tolist();doc['accessors'][pi]['max']=q.max(0).tolist()
  for i in [pi,ni]:
   ac=doc['accessors'][i];v=doc['bufferViews'][ac['bufferView']];st=v.get('byteOffset',0)+ac.get('byteOffset',0);allowed[st:st+ac['count']*12]=1
  report.append({'name':no['name'],'changed_accessors':[pi,ni],'max_displacement_m':float(np.linalg.norm(q-p,axis=1).max()),'minimum_jacobian':float(np.linalg.det(jac).min()),'height_exact':bool(np.array_equal(q[:,1],p[:,1]))})
assert not np.any((np.frombuffer(original,np.uint8)!=np.frombuffer(binary,np.uint8))&~allowed)
js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;a.output.write_bytes(result);r={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(result).hexdigest(),'hair_fit':report,'scope':'Hair POSITION and NORMAL only. Hair Y and Z exact. Outer tips beyond abs(X) .225m and crown above Y .930m exact. All skull, face, outfit, materials and rig exact.'};a.output.with_suffix('.hair-fit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
