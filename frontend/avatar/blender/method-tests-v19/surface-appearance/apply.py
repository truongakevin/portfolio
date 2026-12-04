"""Appearance-only garment tests, preserve geometry, rig, skin and footwear."""
from pathlib import Path
import json,struct,hashlib,argparse,io
import numpy as np,cv2
from PIL import Image
from scipy.spatial.transform import Rotation as Rot
P=Path(__file__).parent;pa=argparse.ArgumentParser();pa.add_argument('--input',type=Path,required=True);pa.add_argument('--output',type=Path,required=True);pa.add_argument('--mode',choices=['normals','albedo','combined'],required=True);args=pa.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:])
def acc(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return np.ndarray((a['count'],{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
nodes=json.loads(json.dumps(j['nodes']));anim=next(a for a in j['animations']if a['name']=='idle')
for ch in anim['channels']:
 if ch['target']['path']in ['translation','rotation','scale']:nodes[ch['target']['node']][ch['target']['path']]=acc(anim['samplers'][ch['sampler']]['output'])[0].tolist()
parents={c:i for i,n in enumerate(nodes)for c in n.get('children',[])};G={}
def world(i):
 if i not in G:
  n=nodes[i];m=np.eye(4);m[:3,:3]=Rot.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);G[i]=world(parents[i])@m if i in parents else m
 return G[i]
for i in range(len(nodes)):world(i)
sk=j['skins'][0];ib=acc(sk['inverseBindMatrices']);bones=np.stack([G[n]@ib[k].reshape(4,4).T for k,n in enumerate(sk['joints'])]);iv=j['bufferViews'][j['images'][0]['bufferView']];im=Image.open(io.BytesIO(bytes(b[iv.get('byteOffset',0):iv.get('byteOffset',0)+iv['byteLength']]))).convert('RGBA');pixels=np.array(im);H,W=pixels.shape[:2];clothmap=np.zeros((H,W),np.uint8);protectedmap=np.zeros((H,W),np.uint8);normalreport=[]
for mesh in j['meshes']:
 for pr in mesh['primitives']:
  if pr.get('material')!=0:continue
  at=pr['attributes'];v=acc(at['POSITION']);n=acc(at['NORMAL']);uv=acc(at['TEXCOORD_0']);ids=acc(at['JOINTS_0']);weights=acc(at['WEIGHTS_0']);M=(bones[ids]*weights[:,:,None,None]).sum(1);posed=np.einsum('nij,nj->ni',M[:,:3,:3],v)+M[:,:3,3];idx=acc(pr['indices']).reshape(-1,3);xy=np.column_stack((uv[:,0]*(W-1),uv[:,1]*(H-1))).round().astype(int);xy[:,0]=np.clip(xy[:,0],0,W-1);xy[:,1]=np.clip(xy[:,1],0,H-1);rgb=pixels[xy[:,1],xy[:,0],:3].astype(float);neutral=(np.ptp(rgb,axis=1)<16)&(rgb.mean(1)>65)&(rgb.mean(1)<175);region=(posed[:,1]>1.30)&(posed[:,1]<2.425);mask=region&neutral
  for tri in idx:
   if region[tri].all():cv2.fillConvexPoly(clothmap,xy[tri],1)
   elif (~region[tri]).all():cv2.fillConvexPoly(protectedmap,xy[tri],1)
  if args.mode in ['normals','combined']:
   # Recompute area-weighted normals from true rest triangles, welded only at
   # coincident positions. This does not smooth across nearby folded layers.
   area=np.cross(v[idx[:,1]]-v[idx[:,0]],v[idx[:,2]]-v[idx[:,0]]);summed=np.zeros_like(v)
   for k in range(3):np.add.at(summed,idx[:,k],area)
   _,inverse=np.unique(np.rint(v*1e5).astype(np.int64),axis=0,return_inverse=True);pooled=np.zeros((inverse.max()+1,3));np.add.at(pooled,inverse,summed);new=pooled[inverse];new/=np.maximum(np.linalg.norm(new,axis=1)[:,None],1e-9);dot=(n*new).sum(1);use=mask&(dot>.0);target=.8*new+.2*n;target/=np.maximum(np.linalg.norm(target,axis=1)[:,None],1e-9);angles=np.degrees(np.arccos(np.clip((n[use]*target[use]).sum(1),-1,1)));n[use]=target[use];normalreport.append({'mesh':mesh['name'],'vertices':int(use.sum()),'mean_angle_change_deg':float(angles.mean()),'max_angle_change_deg':float(angles.max()),'rejected_opposed_normals':int((mask&(dot<=0)).sum())})
# Only neutral mid-gray pixels used by garment surfaces and unused by any
# non-garment surface are eligible. Bright zipper/tee and colored skin survive.
rgb=pixels[:,:,:3].astype(float);bright=(rgb.mean(2)>175).astype('uint8');zipperguard=cv2.dilate(bright,np.ones((9,9),np.uint8))>0;eligible=(clothmap>0)&(protectedmap==0)&(~zipperguard)&(np.ptp(rgb,axis=2)<16)&(rgb.mean(2)>65)&(rgb.mean(2)<175)
if args.mode in ['albedo','combined']:
 pixels[eligible,:3]=np.rint(rgb[eligible]*.91).clip(0,255).astype('uint8');bio=io.BytesIO();Image.fromarray(pixels).save(bio,format='PNG');data=bio.getvalue();b+=b'\0'*((-len(b))%4);offset=len(b);b+=data;b+=b'\0'*((-len(b))%4);j['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(data)});j['images'][0]['bufferView']=len(j['bufferViews'])-1;j['buffers'][0]['byteLength']=len(b)
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);report={'mode':args.mode,'source_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(out).hexdigest(),'normals':normalreport,'texture_eligible_pixels':int(eligible.sum()),'garment_projection_overlap_protected_pixels':int(((clothmap>0)&(protectedmap>0)).sum()),'roughness_unchanged':True};args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));Image.fromarray(eligible.astype('uint8')*255).save(P/'texture-eligible.png');print(report)
