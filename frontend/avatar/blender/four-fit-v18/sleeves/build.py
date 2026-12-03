import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=P/'before.glb');ap.add_argument('--output',type=Path,default=P/'candidate.glb');ap.add_argument('--angle',type=float,default=18);args=ap.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
nodes=json.loads(json.dumps(j['nodes']));anim=next(a for a in j['animations']if a['name']=='idle')
for ch in anim['channels']:
 path=ch['target']['path']
 if path in ['translation','rotation','scale']:nodes[ch['target']['node']][path]=acc(anim['samplers'][ch['sampler']]['output'])[0].tolist()
parents={c:i for i,n in enumerate(nodes)for c in n.get('children',[])};G={}
def world(i):
 if i not in G:
  n=nodes[i];m=np.eye(4);m[:3,:3]=Rot.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);G[i]=world(parents[i])@m if i in parents else m
 return G[i]
for i in range(len(nodes)):world(i)
skin=j['skins'][0];ib=acc(skin['inverseBindMatrices']);bones=np.stack([G[n]@ib[k].reshape(4,4).T for k,n in enumerate(skin['joints'])]);protected=[k for k,n in enumerate(skin['joints'])if nodes[n].get('name')in ['head','neck']]


report=[]
for anim in j['animations']:
 for ch in anim['channels']:
  ni=ch['target'].get('node');name=nodes[ni].get('name','')
  if ch['target']['path']!='rotation' or name not in ['hand.L','hand.R']:continue
  old=acc(anim['samplers'][ch['sampler']]['output']);sign=1 if name.endswith('.L') else -1
  parentrot=Rot.from_matrix(G[parents[ni]][:3,:3]);adjust=parentrot.inv()*Rot.from_rotvec([0,0,np.deg2rad(args.angle*sign)])*parentrot
  old[:]=(adjust*Rot.from_quat(old.copy())).as_quat();report.append({'clip':anim['name'],'joint':name,'keys':len(old)})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out)
(P/'changes.json').write_text(json.dumps({'angle':args.angle,'changes':report,'sha256':hashlib.sha256(out).hexdigest()},indent=2));print(report)
