"""Keep the prior hair surface and normals exact at each full hat morph."""
from pathlib import Path
import argparse,json,struct,hashlib,copy
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
def read(path):
 raw=path.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+jl]),bytearray(raw[28+jl:])
d,b=read(a.input);original=bytes(b);original_doc=copy.deepcopy(d);od,ob=read(a.before)
def arr(doc,buf,i):
 ac=doc['accessors'][i];out=np.zeros((ac['count'],3),dtype='<f4')
 if 'bufferView'in ac:
  v=doc['bufferViews'][ac['bufferView']];out[:]=np.ndarray(out.shape,dtype='<f4',buffer=buf,offset=v.get('byteOffset',0)+ac.get('byteOffset',0))
 if 'sparse'in ac:
  sp=ac['sparse'];iv=doc['bufferViews'][sp['indices']['bufferView']];vv=doc['bufferViews'][sp['values']['bufferView']]
  ids=np.frombuffer(buf,dtype={5123:'<u2',5125:'<u4',5121:'u1'}[sp['indices']['componentType']],count=sp['count'],offset=iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0))
  vals=np.ndarray((sp['count'],3),dtype='<f4',buffer=buf,offset=vv.get('byteOffset',0)+sp['values'].get('byteOffset',0));out[ids]=vals
 return out
n=next(n for n in d['nodes']if n.get('name')=='hair_messy');m=d['meshes'][n['mesh']];pr=m['primitives'][0];changed=[];errors={}
for name,target in zip(m['extras']['targetNames'],pr['targets']):
 if name not in ['HatBeanie','HatBucket']:continue
 for kind,i in target.items():
  baseid=pr['attributes'][kind];old=arr(od,ob,baseid).astype(float)+arr(od,ob,i).astype(float);now=arr(d,b,baseid);delta=np.asarray(old-now,dtype='<f4');b.extend(b' '*(-len(b)%4));offset=len(b);b.extend(delta.tobytes());view=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':delta.nbytes});ac=d['accessors'][i];ac.pop('sparse',None);ac['bufferView']=view;ac['min']=delta.min(0).tolist();ac['max']=delta.max(0).tolist();d['buffers'][0]['byteLength']=len(b)
  err=float(abs(now.astype(float)+arr(d,b,i)-old).max());assert err<1e-6;errors[name+' '+kind]=err;changed.append(i)
assert bytes(b[:len(original)])==original,'Existing binary data changed'
expected=copy.deepcopy(original_doc)
for i in changed:expected['accessors'][i]=d['accessors'][i]
expected['bufferViews']+=d['bufferViews'][len(original_doc['bufferViews']):];expected['buffers'][0]['byteLength']=len(b)
assert d==expected,'Metadata changed outside hat target storage'
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;a.output.write_bytes(result)
r={'changed_accessors':changed,'sha256':hashlib.sha256(result).hexdigest(),'maximum_absolute_error':errors,'method':'New hat deltas = previous basis plus previous hat delta minus new basis. Full hat surfaces and normals reproduce version9 within float precision. Default hair remains version10.'};a.output.with_suffix('.hat-fit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
