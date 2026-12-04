from pathlib import Path
exec((Path(__file__).parent/'common.py').read_text())
import io
from PIL import Image
from scipy.ndimage import map_coordinates
assert hashlib.sha256(raw).hexdigest()=='10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6';assert 0<args.factor<=.2
names=[nodes[n]['name']for n in skin['joints']];arm=[k for k,n in enumerate(names)if n.startswith(('upper_arm.','forearm.'))];restbone=np.linalg.inv(ib.reshape(-1,4,4).transpose(0,2,1));axis={}
for side in ['L','R']:
 rr=np.array([restbone[names.index(n+'.'+side),:3,3]for n in ['upper_arm','forearm','hand']]);axis[side]=rr[np.argsort(abs(rr[:,0]))]
bv=j['bufferViews'][j['images'][0]['bufferView']];px=np.array(Image.open(io.BytesIO(bytes(b[bv['byteOffset']:bv['byteOffset']+bv['byteLength']]))).convert('RGB'))/255;px=np.where(px<=.04045,px/12.92,((px+.055)/1.055)**2.4)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
items=[];positions=[];strengths=[]
for mesh in j['meshes']:
 for pr in mesh['primitives']:
  at=pr['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);A=M[:,:3,:3];t=M[:,:3,3];posed=np.einsum('nij,nj->ni',A,v)+t;s=np.zeros(len(v))
  if pr.get('material')in[0]:
   uv=acc(at['TEXCOORD_0']);col=acc(at['COLOR_0']);tx=np.array([map_coordinates(px[:,:,k],np.array([uv[:,1]*(len(px)-1),uv[:,0]*(px.shape[1]-1)]),order=1,mode='nearest')for k in range(3)]).T
   if 'baseColorTexture'not in j['materials'][pr['material']]['pbrMetallicRoughness']:tx[:]=1
   eff=tx*col[:,:3];neutral=(np.ptp(eff,axis=1)<.075)&(eff.mean(1)>.07)&(eff.mean(1)<.32);aw=(w*np.isin(ids,arm)).sum(1);hp=(w*np.isin(ids,protected)).sum(1);s=neutral*(1-smooth(.01,.10,hp))
  items.append((mesh,pr,A,t));positions.append(v.copy());strengths.append(s)
allv=np.concatenate(positions);alls=np.concatenate(strengths);_,inv=np.unique(np.rint(allv*1e5).astype(np.int64),axis=0,return_inverse=True);gs=np.ones(inv.max()+1);np.minimum.at(gs,inv,alls);alls=gs[inv];offset=0;report=[]
for (mesh,pr,A,t),old in zip(items,positions):
 at=pr['attributes'];v=acc(at['POSITION']);n=acc(at['NORMAL']);s=alls[offset:offset+len(old)];offset+=len(old)
 def warp(p):
  ax=abs(p[:,0]);cent=np.where(p[:,0]<0,np.interp(ax,abs(axis['L'][:,0]),axis['L'][:,1]),np.interp(ax,abs(axis['R'][:,0]),axis['R'][:,1]));posed=np.einsum('nij,nj->ni',A,p)+t;support=smooth(.68,.84,ax)*(1-smooth(.98,1.08,ax))*smooth(1.75,1.90,p[:,1])*(1-smooth(2.32,2.45,p[:,1]));q=p.copy();q[:,1]-=args.factor*(p[:,1]-cent)*support*s;return q
 new=warp(old);mask=np.linalg.norm(new-old,axis=1)>1e-7
 if not mask.any():continue
 eps=.0001;J=np.empty_like(A)
 for k in range(3):
  d=np.zeros_like(old);d[:,k]=eps;J[:,:,k]=(warp(old+d)-warp(old-d))/(2*eps)
 assert np.linalg.det(J).min()>.25,('rest fold',np.linalg.det(J).min());ix=acc(pr['indices']).ravel().reshape(-1,3);N0=np.cross(old[ix[:,1]]-old[ix[:,0]],old[ix[:,2]]-old[ix[:,0]]);N1=np.cross(new[ix[:,1]]-new[ix[:,0]],new[ix[:,2]]-new[ix[:,0]]);den=np.linalg.norm(N0,axis=1)*np.linalg.norm(N1,axis=1);fm=mask[ix].any(1)&(den>1e-12);cos=(N0*N1).sum(1)/np.maximum(den,1e-12);assert cos[fm].min()>.25,('triangle fold',cos[fm].min());nn=np.linalg.solve(J.transpose(0,2,1),n[:,:,None])[:,:,0];nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-9);n[mask]=nn[mask];v[mask]=new[mask];j['accessors'][at['POSITION']]['min']=v.min(0).tolist();j['accessors'][at['POSITION']]['max']=v.max(0).tolist()
 for target in pr.get('targets',[]):
  if 'POSITION'not in target:continue
  ac=j['accessors'][target['POSITION']]
  if 'sparse'in ac:
   sp=ac['sparse'];bv=j['bufferViews'][sp['indices']['bufferView']];ids=np.frombuffer(b,{5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']],sp['count'],bv.get('byteOffset',0)+sp['indices'].get('byteOffset',0));bv=j['bufferViews'][sp['values']['bufferView']];d=np.ndarray((sp['count'],3),'<f4',b,bv.get('byteOffset',0)+sp['values'].get('byteOffset',0))
  else:ids=np.arange(len(v));d=acc(target['POSITION'])
  d[:]=np.einsum('nij,nj->ni',J[ids],d.copy())
  if 'min'in ac:ac['min']=np.minimum(d.min(0),0).tolist()
  if 'max'in ac:ac['max']=np.maximum(d.max(0),0).tolist()
 posed=np.einsum('nij,nj->ni',A,old)+t;assert posed[mask,1].max()<2.12001;report.append({'mesh':mesh['name'],'material':pr.get('material'),'changed':int(mask.sum()),'max_rest_displacement':float(np.linalg.norm(new-old,axis=1).max()),'min_rest_Jacobian':float(np.linalg.det(J).min()),'min_face_normal_cosine':float(cos[fm].min()),'max_changed_idle_height':float(posed[mask,1].max())})
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);args.output.with_suffix('.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(out).hexdigest(),'cross_section_compression':args.factor,'changes':report},indent=2));print(report)
