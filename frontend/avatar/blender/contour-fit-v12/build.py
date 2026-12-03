import json,struct,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
P=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=P.parent/'shoulder-hood-v11/candidate.glb');ap.add_argument('--output',type=Path,default=P/'candidate.glb');args=ap.parse_args();raw=args.input.read_bytes();assert hashlib.sha256(raw).hexdigest()=='7997ce98887f4e6a548283c64ba5ce436dd634cd8edb0d2a855c85a79ecbc2c2';ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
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
anchors=[]
for mm in j['meshes']:
 for pr in mm['primitives']:
  if pr.get('material') in [5,8,10]:
   at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);mat=(bones[ids]*w[:,:,None,None]).sum(1);anchors.append(np.einsum('nij,nj->ni',mat[:,:3,:3],v)+mat[:,:3,3])
shoe_tree=cKDTree(np.concatenate(anchors))
headanchors=[]
for mm in j['meshes']:
 for pr in mm['primitives']:
  at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);mat=(bones[ids]*w[:,:,None,None]).sum(1);pp=np.einsum('nij,nj->ni',mat[:,:3,:3],v)+mat[:,:3,3];hd=(w*np.isin(ids,protected)).sum(1)>.8
  if hd.any():headanchors.append(pp[hd])
head_tree=cKDTree(np.concatenate(headanchors))
audit=json.loads((P/'baseline-profile.json').read_text());audit['profiles']=[r for r in audit['profiles'] if r['reference'] and r['candidate']];rows=np.array([r['y']for r in audit['profiles']]);dl=gaussian_filter1d(np.array([r['reference']['left']-r['candidate']['left']for r in audit['profiles']],float),1.0);dr=gaussian_filter1d(np.array([r['reference']['right']-r['candidate']['right']for r in audit['profiles']],float),1.0);edgesL=np.array([r['candidate']['left']for r in audit['profiles']]);edgesR=np.array([r['candidate']['right']for r in audit['profiles']]);align=audit['alignment']['candidate'];scale=1152/4.48415*align['uniform_scale'];tx=(384+.038925*1152/4.48415)*align['uniform_scale']+align['translate'][0];ty=(576+1.94235*1152/4.48415)*align['uniform_scale']+align['translate'][1]
def s(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def warp(p):
 q=p.copy();px=p[:,0]*scale+tx;py=ty-p[:,1]*scale;cx=395.;left=px<cx;edge=np.where(left,np.interp(py,rows,edgesL),np.interp(py,rows,edgesR));delta=np.where(left,np.interp(py,rows,dl),np.interp(py,rows,dr));dist=abs(px-cx);ed=abs(edge-cx)
 # Fit the garment envelope by row, leaving the central torso and neck anchored.
 region=.60*s(448,462,py)*(1-s(535,550,py))+.80*s(535,550,py)*(1-s(730,760,py))+s(850,890,py)*(1-s(990,1010,py));influence=s(65, np.maximum(ed,70),dist);q[:,0]+=delta*influence*region*s(.005,.055,shoe_tree.query(p)[0])*s(.004,.035,head_tree.query(p)[0])/scale
 # Inner sleeve seam guides: localized smooth shift toward the adopted curve.
 yy=np.array([537,568,608,649,689,722]);curL=np.array([307,296,283,270,260,259]);refL=np.array([307,298,287,276,265,264]);cur=np.where(left,np.interp(py,yy,curL),790-np.interp(py,yy,curL));dd=np.interp(py,yy,refL-curL)*np.where(left,1,-1);band=np.exp(-((px-cur)/22)**2)*s(535,560,py)*(1-s(710,735,py));q[:,0]+=dd*band/scale
 return q
report=[]
for mesh in j['meshes']:
 for prim in mesh['primitives']:
  at=prim['attributes'];v=acc(at['POSITION']);n=acc(at['NORMAL']);old=v.copy();ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);A=M[:,:3,:3];t=M[:,:3,3];posed=np.einsum('nij,nj->ni',A,old)+t;strength=np.ones(len(old))
  newposed=posed+(warp(posed)-posed)*strength[:,None];new=np.linalg.solve(A,(newposed-t)[:,:,None])[:,:,0];mask=np.linalg.norm(new-old,axis=1)>1e-7
  if not mask.any():continue
  eps=.0001;J=np.empty_like(A)
  for k in range(3):
   d=np.zeros_like(posed);d[:,k]=eps;J[:,:,k]=(warp(posed+d)-warp(posed-d))/(2*eps)
  J=np.eye(3)[None]+(J-np.eye(3)[None])*strength[:,None,None];restJ=np.linalg.solve(A,J@A);nn=np.linalg.solve(restJ.transpose(0,2,1),n[:,:,None])[:,:,0];nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-9);n[mask]=nn[mask];v[mask]=new[mask];a=j['accessors'][at['POSITION']];a['min']=v.min(0).tolist();a['max']=v.max(0).tolist()
  for target in prim.get('targets',[]):
   if 'POSITION'not in target:continue
   a=j['accessors'][target['POSITION']]
   if 'sparse'in a:
    sp=a['sparse'];iv=j['bufferViews'][sp['indices']['bufferView']];ix=np.frombuffer(b,{5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],sp['count'],iv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));vv=j['bufferViews'][sp['values']['bufferView']];d=np.ndarray((sp['count'],3),'<f4',b,vv.get('byteOffset',0)+sp['values'].get('byteOffset',0))
   else:ix=np.arange(len(old));d=acc(target['POSITION'])
   pp=np.einsum('nij,nj->ni',A[ix],old[ix]+d.copy())+t[ix];wp=pp+(warp(pp)-pp)*strength[ix,None];d[:]=np.linalg.solve(A[ix],(wp-t[ix])[:,:,None])[:,:,0]-v[ix]
   if 'min'in a:a['min']=np.minimum(d.min(0),0).tolist()
   if 'max'in a:a['max']=np.maximum(d.max(0),0).tolist()
  report.append({'mesh':mesh['name'],'material':prim.get('material'),'changed':int(mask.sum()),'max_displacement':float(np.linalg.norm(new-old,axis=1).max()),'min_jacobian':float(np.linalg.det(restJ).min())})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);(P/'changes.json').write_text(json.dumps({'sha256':hashlib.sha256(out).hexdigest(),'changes':report},indent=2));print(report)
