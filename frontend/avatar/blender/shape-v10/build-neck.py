import json,struct,hashlib,io,argparse
from PIL import Image
from pathlib import Path
import numpy as np
P=Path(__file__).parent;parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=P.parent/'outfit-v6/candidate.glb');parser.add_argument('--output',type=Path,default=P/'candidate.glb');args=parser.parse_args();raw=args.input.read_bytes();assert hashlib.sha256(raw).hexdigest()=='c51bdd9293e2c2bc9844b06573ad73cced48ae172616898c245a51edd1ebb9bb';L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);b=bytearray(raw[28+L:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]),dtype='<f4',buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
def s(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
role=None
material=None
def deform(v):
 o=v.copy();x,y,z=v.T;ax=abs(x)
 if role=='NeckSurface':
  o[:,0]*=.60+.30*s(2.42,2.4624,y)
  o[:,1]+=.08*s(2.40,2.4624,y)
 elif material==1:
  neck=(1-s(.27,.38,ax))*(1-s(2.40,2.48,y))
  pass # Existing jaw/neck transition remains intact; narrow replacement surface only.
 elif material in [0,2,11]:
  # Shift inner collar and shirt toward the narrower neck. Outer shoulders,
  # upper hood and all main head vertices stay exactly fixed.
  opening=s(2.08,2.23,y)*(1-s(2.31,2.40,y))*(1-s(.31,.51,ax))*s(-.35,-.20,z)
  pass # Collar footprint already matches; retain all original collar vertices.
 if material in [2,11]:o[:,1]+=.040*s(2.15,2.29,y)
 return o
iv=j['bufferViews'][j['images'][0]['bufferView']];image=np.asarray(Image.open(io.BytesIO(b[iv['byteOffset']:iv['byteOffset']+iv['byteLength']]))).astype(float)/255
changed=[]
for mesh in j['meshes']:
 for q in mesh['primitives']:
  role=mesh['name'];material=q.get('material')
  if material not in [0,1,2,7,11]:continue
  attrs=q['attributes'];v=acc(attrs['POSITION']);n=acc(attrs['NORMAL']);old=v.copy();new=deform(old);allowed=np.ones(len(v),dtype=bool)
  mask=np.linalg.norm(new-old,axis=1)>1e-8
  if not mask.any():continue
  # Inverse Jacobian transports normals through the exact shape deformation.
  eps=.0001;J=np.empty((len(v),3,3))
  for axis in range(3):
   d=np.zeros_like(v);d[:,axis]=eps;J[:,:,axis]=(deform(old+d)-deform(old-d))/(2*eps)
  print('minimumJacobian',role,material,float(np.linalg.det(J).min()));nn=np.linalg.solve(np.transpose(J,(0,2,1)),n[:,:,None])[:,:,0];nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-8);n[mask]=nn[mask];v[:]=new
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
