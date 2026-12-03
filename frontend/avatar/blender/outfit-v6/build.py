import json,struct,hashlib,io,argparse
from PIL import Image
from pathlib import Path
import numpy as np
P=Path(__file__).parent;parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=P.parent/'surface-v4/candidate.glb');parser.add_argument('--output',type=Path,default=P/'candidate.glb');args=parser.parse_args();raw=args.input.read_bytes();assert hashlib.sha256(raw).hexdigest()=='e47ad8b9aa06a2006b25a8d695d3bb06f1ecfc6441c21f44ea42e138952244ee';L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);b=bytearray(raw[28+L:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]),dtype='<f4',buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
def s(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def deform(v):
 o=v.copy();x,y,z=v.T;ax=abs(x)
 body=(1-s(.43,.63,ax))*s(1.17,1.40,y)*(1-s(1.95,2.15,y))
 o[:,0]+=x*.08*body;o[:,2]+=(z+.10)*.18*body
 sleeve=s(.48,.68,ax)*(1-s(1.12,1.29,ax))*s(1.80,1.99,y)*(1-s(2.38,2.52,y))
 o[:,1]+=(y-2.12)*.17*sleeve;o[:,2]+=(z+.20)*.17*sleeve
 hood=s(2.13,2.30,y)*(1-s(2.45,2.54,y))*(1-s(-.02,.12,z))*(1-s(.49,.65,ax))
 hood*=0 # Pin the complete neck/hood junction in this pass.
 # Calf drape expands around each leg center without widening the hips/crotch.
 trouser=s(.34,.48,y)*(1-s(.97,1.19,y))*s(.10,.22,ax)
 center=np.sign(x)*.30;o[:,0]+=(x-center)*(.025+.045*s(.70,.90,y))*trouser;o[:,2]+=(z+.03)*.045*trouser
 pool=s(.34,.48,y)*(1-s(.57,.72,y))*s(.18,.30,ax)
 o[:,2]+=.018*pool*s(.02,.18,z)
 return o
iv=j['bufferViews'][j['images'][0]['bufferView']];image=np.asarray(Image.open(io.BytesIO(b[iv['byteOffset']:iv['byteOffset']+iv['byteLength']]))).astype(float)/255
changed=[]
for mesh in j['meshes']:
 for q in mesh['primitives']:
  if q.get('material') not in [0,2,6,9,11]:continue
  attrs=q['attributes'];v=acc(attrs['POSITION']);n=acc(attrs['NORMAL']);old=v.copy();new=deform(old);allowed=np.ones(len(v),dtype=bool)
  if q.get('material')==0:
   uv=acc(attrs['TEXCOORD_0']);pix=image[np.clip((uv[:,1]*image.shape[0]).astype(int),0,image.shape[0]-1),np.clip((uv[:,0]*image.shape[1]).astype(int),0,image.shape[1]-1),:3];pix=np.where(pix<=.04045,pix/12.92,((pix+.055)/1.055)**2.4);color=pix*acc(attrs['COLOR_0'])[:,:3];cloth=(color.min(1)>.065)&((color.max(1)-color.min(1))<.08);allowed=(old[:,1]<2.30)|cloth;new[~allowed]=old[~allowed]
  mask=np.linalg.norm(new-old,axis=1)>1e-8
  if not mask.any():continue
  # Inverse Jacobian transports normals through the exact shape deformation.
  eps=.0001;J=np.empty((len(v),3,3))
  for axis in range(3):
   d=np.zeros_like(v);d[:,axis]=eps;J[:,:,axis]=(deform(old+d)-deform(old-d))/(2*eps)
  nn=np.linalg.solve(np.transpose(J,(0,2,1)),n[:,:,None])[:,:,0];nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-8);n[mask]=nn[mask];v[:]=new
  pa=j['accessors'][attrs['POSITION']];pa['min']=new.min(0).tolist();pa['max']=new.max(0).tolist()
  # Preserve the wave correction in the new garment volume, including sparse storage.
  for target in q.get('targets',[]):
   if 'POSITION'not in target:continue
   a=j['accessors'][target['POSITION']]
   if 'sparse'in a:
    sp=a['sparse'];iv=j['bufferViews'][sp['indices']['bufferView']];ids=np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],count=sp['count'],offset=iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));vv=j['bufferViews'][sp['values']['bufferView']];delta=np.ndarray((sp['count'],3),'<f4',b,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0));mapped=deform(old[ids]+delta.copy())-new[ids];delta[allowed[ids]]=mapped[allowed[ids]]
   elif 'bufferView'in a:
    delta=acc(target['POSITION']);mapped=deform(old+delta.copy())-new;delta[allowed]=mapped[allowed]
   if 'min'in a:a['min']=np.minimum(delta.min(0),0).tolist()
   if 'max'in a:a['max']=np.maximum(delta.max(0),0).tolist()
  changed.append({'mesh':mesh['name'],'material':q.get('material'),'vertices_changed':int(mask.sum()),'max_displacement':float(np.linalg.norm(new-old,axis=1).max()),'indices':np.where(mask)[0].tolist()})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);(P/'changes.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'candidate_sha256':hashlib.sha256(out).hexdigest(),'modified':changed,'joints_animations_materials':'definitions unchanged'},indent=2));print([(x['mesh'],x['vertices_changed'],x['max_displacement'])for x in changed])
