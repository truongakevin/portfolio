import json,struct,io,hashlib,argparse
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).parent
cli=argparse.ArgumentParser();cli.add_argument('--input',type=Path,default=P.parent/'proportions-v3/candidate.glb');cli.add_argument('--output',type=Path,default=P/'candidate.glb');cli.add_argument('--expected-sha',default='bf6def4149a6da7d041f8be05dac941581edc9bb68e56fa1937b12618d8d89d2');args=cli.parse_args();source=args.input;raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==args.expected_sha,'Unexpected source SHA';n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);original=bytes(b)
def acc(i):
 q=j['accessors'][i];v=j['bufferViews'][q['bufferView']];return np.ndarray((q['count'],{'VEC2':2,'VEC3':3,'VEC4':4}[q['type']]),dtype='<f4',buffer=b,offset=v.get('byteOffset',0)+q.get('byteOffset',0))
# Match all already-identified skin surfaces to the flat central cheek albedo.
skin=np.array([.905,.479,.258],dtype=np.float32)
imdesc=j['images'][0];bv=j['bufferViews'][imdesc['bufferView']];im=Image.open(io.BytesIO(b[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGBA');assert im.size==(976,1024),'Unexpected atlas dimensions';assert j['materials'][0]['name']=='Projected front with uniform sides';p=np.array(im);rgb=p[:,:,:3].astype(float);yy,xx=np.indices(p.shape[:2]);mask=(xx>280)&(xx<670)&(yy>195)&(yy<425)&(rgb[:,:,0]>180)&(rgb[:,:,0]>rgb[:,:,1]*1.12)&(rgb[:,:,1]>rgb[:,:,2]*1.12)
mask &= ~((xx>=460)&(xx<=510)&(yy>=325)&(yy<=370))
texture_pixels=int(mask.sum())
srgb=np.where(skin<=.0031308,skin*12.92,1.055*skin**(1/2.4)-.055);p[mask,:3]=np.round(srgb*255).astype('uint8');out=io.BytesIO();Image.fromarray(p).save(out,format='PNG');payload=out.getvalue();b.extend(b'\0'*((-len(b))%4));j['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':len(payload)});imdesc['bufferView']=len(j['bufferViews'])-1;b.extend(payload)
changed=0
for mesh in j['meshes']:
 for q in mesh['primitives']:
  mi=q.get('material',-1)
  if mi in (1,7):j['materials'][mi]['pbrMetallicRoughness']['baseColorFactor']=[*map(float,skin),1]
  if mi not in (0,4) or 'COLOR_0' not in q['attributes']:continue
  c=acc(q['attributes']['COLOR_0']);v=acc(q['attributes']['POSITION']);mask=(v[:,1]>2.32)&(c[:,0]>.30)&(c[:,0]>c[:,1]*1.3)&(c[:,1]>c[:,2]*1.3)
  c[mask,:3]=skin;changed+=int(mask.sum())
b.extend(b'\0'*((-len(b))%4));j['buffers'][0]['byteLength']=len(b);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);dest=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(dest)
(P/'patch-report.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'candidate_sha256':hashlib.sha256(dest).hexdigest(),'skin_vertex_count':changed,'texture_pixels':texture_pixels,'geometry_normals_animations':'unchanged accessors, only selected COLOR_0 contents and image/material edits'},indent=2))
