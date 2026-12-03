import json,struct,io,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image
P=Path(__file__).parent;cli=argparse.ArgumentParser();cli.add_argument('--input',type=Path,default=P/'albedo-only/candidate.glb');cli.add_argument('--output',type=Path,default=P/'candidate.glb');cli.add_argument('--expected-sha',default='06128172c98af2765808a5ead23153d2dd34d699f1e7a0ba063aeb7cf6fbd1f2');args=cli.parse_args();raw=args.input.read_bytes();assert hashlib.sha256(raw).hexdigest()==args.expected_sha,'Unexpected input SHA';L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);b=bytearray(raw[28+L:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]),dtype='<f4',buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
v=j['bufferViews'][j['images'][0]['bufferView']];im=np.asarray(Image.open(io.BytesIO(b[v['byteOffset']:v['byteOffset']+v['byteLength']]))).astype(float)/255
assert im.shape[:2]==(1024,976),'Unexpected atlas dimensions'
points=[];normals=[];masks=[]
for mesh in j['meshes']:
 for p in mesh['primitives']:
  if p.get('material')not in [0,1,4]:continue
  a=p['attributes'];pos=acc(a['POSITION']);nor=acc(a['NORMAL']);color=acc(a['COLOR_0']).copy()
  if p['material']==0:
   uv=acc(a['TEXCOORD_0']);pix=im[np.clip((uv[:,1]*len(im)).astype(int),0,len(im)-1),np.clip((uv[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1),:3];pix=np.where(pix<=.04045,pix/12.92,((pix+.055)/1.055)**2.4);color[:,:3]*=pix
  if p['material']==1:color[:,:3]=[.905,.479,.258]
  mask=(pos[:,1]>2.40)&(pos[:,1]<3.5)&(pos[:,2]>-.05)&(abs(pos[:,0])<.74)&(color[:,0]>.30)&(color[:,0]>color[:,1]*1.25)&(color[:,1]>color[:,2]*1.2)
  mask |= (pos[:,1]>2.60)&(pos[:,1]<3.12)&(pos[:,2]>.22)&(abs(pos[:,0])<.56)
  points.append(pos[mask].copy());normals.append(nor[mask].copy());masks.append((nor,mask,pos))
points=np.concatenate(points);ns=np.concatenate(normals);tree=cKDTree(points);dist,ids=tree.query(points,k=100,distance_upper_bound=.19);valid=ids<len(points);ids=np.minimum(ids,len(points)-1);w=np.exp(-(dist/.10)**2)*valid
# Local normals soften small generated bumps, not silhouette or shape.
for _ in range(4):
 smooth=(ns[ids]*w[:,:,None]).sum(1)/np.maximum(w.sum(1)[:,None],1e-8);smooth/=np.maximum(np.linalg.norm(smooth,axis=1)[:,None],1e-8);ns=.25*ns+.75*smooth;ns/=np.linalg.norm(ns,axis=1)[:,None]
o=0
for nor,mask,pos in masks:
 n=int(mask.sum());original=nor[mask].copy();q=pos[mask];fade=np.clip((q[:,2]+.05)/.16,0,1)*np.clip((.74-abs(q[:,0]))/.12,0,1)*np.clip((q[:,1]-2.40)/.12,0,1);new=original*(1-fade[:,None])+ns[o:o+n]*fade[:,None];new/=np.linalg.norm(new,axis=1)[:,None];nor[mask]=new;o+=n
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);print('smoothed',o,hashlib.sha256(out).hexdigest())
