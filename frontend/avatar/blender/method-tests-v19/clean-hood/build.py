import json,struct,argparse
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--variant',choices=['soft','compact','drape'],default='soft');args=ap.parse_args();raw=args.input.read_bytes();ln=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+ln]);b=bytearray(raw[28+ln:]);dt={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'};sz={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def read(i):
 a=j['accessors'][i];n=sz[a['type']];v=np.zeros((a['count'],n),dtype=dt[a['componentType']])
 if 'bufferView'in a:
  bv=j['bufferViews'][a['bufferView']];v[:]=np.ndarray(v.shape,v.dtype,b,bv.get('byteOffset',0)+a.get('byteOffset',0))
 if 'sparse'in a:
  s=a['sparse'];bv=j['bufferViews'][s['indices']['bufferView']];ix=np.frombuffer(b,dt[s['indices']['componentType']],s['count'],bv.get('byteOffset',0)+s['indices'].get('byteOffset',0));bv=j['bufferViews'][s['values']['bufferView']];v[ix]=np.ndarray((s['count'],n),v.dtype,b,bv.get('byteOffset',0)+s['values'].get('byteOffset',0))
 return v

def write(v,typ,component=5126):
 v=np.array(v,dtype=dt[component]);b.extend(b'\0'*(-len(b)%4));bv=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':v.nbytes});b.extend(v.tobytes());a={'bufferView':bv,'componentType':component,'count':len(v),'type':typ}
 if typ=='VEC3':a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
 j['accessors'].append(a);return len(j['accessors'])-1
acc=read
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


from collections import Counter,defaultdict
from scipy.spatial import cKDTree
import trimesh,hashlib
records=[];pp=[];faces=[];offset=0;hh=[];fowner=[]
for pr in j['meshes'][0]['primitives']:
 at=pr['attributes'];v=read(at['POSITION']);ids=read(at['JOINTS_0']).astype(int);w=read(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);posed=np.einsum('nij,nj->ni',M[:,:3,:3],v)+M[:,:3,3];ff=read(pr['indices']).reshape(-1,3);records.append((pr,offset,len(v),len(faces),len(ff)));pp.extend(posed);hh.extend((w*np.isin(ids,protected)).sum(1));faces.extend(ff+offset);fowner.extend([len(records)-1]*len(ff));offset+=len(v)
p=np.array(pp);faces=np.array(faces);h=np.array(hh);_,unique,inv=np.unique(np.round(p*1e6).astype('int64'),axis=0,return_index=True,return_inverse=True);u=p[unique];uf=inv[faces];head=np.zeros(len(u));np.maximum.at(head,inv,h)
x=abs(u[:,0]);y=u[:,1];z=u[:,2];hit=(x<.65)&(y>2.18)&(y<2.53)&(z>-.64)&(z<.32)&(head<.60);sel=hit[uf].any(1)
sel &= np.array([records[k][0].get('material') in [0,4]for k in fowner])
# Preserve original white tee and central zipper V.
cent=p[faces].mean(1);sel &= ((h[faces].max(1)<.32)&(cent[:,1]<2.42))if args.variant!='soft'else np.ones(len(faces),dtype=bool);sel &= ~((abs(cent[:,0])<.19)&(cent[:,2]>.035))
from scipy.interpolate import CubicSpline
control=np.array([[-.17,2.17,.20],[-.32,2.28,.15],[-.44,2.33,.015],[-.42,2.36,-.25],[-.29,2.37,-.43],[0,2.37,-.49],[.29,2.37,-.43],[.42,2.36,-.25],[.44,2.33,.015],[.32,2.28,.15],[.17,2.17,.20]])
if args.variant=='compact':control[:,1]-=.035;control[:,0]*=.98
lowerfaces=np.array([records[k][0].get('material')in[0,4]for k in fowner])&(cent[:,1]>1.97)&(cent[:,1]<2.17)&(h[faces].max(1)<.2);lowertri=p[faces[lowerfaces]]
if args.variant=='drape':control[:,1]-=.025;control[:,0]*=.98
curve=CubicSpline(np.arange(len(control)),control,bc_type='natural');tt=np.linspace(0,len(control)-1,65);c=curve(tt);tan=curve(tt,1);rad=np.stack([tan[:,2],np.zeros(len(tan)),-tan[:,0]],axis=1);rad/=np.linalg.norm(rad,axis=1)[:,None];rad*=-1 if rad[0,0]>0 else 1
# The radial points away from the neckline on each side and at the rear.
if rad[len(rad)//2,2]>0:rad*=-1
rh=.080 if args.variant=='soft'else .064;rv=.092 if args.variant=='soft'else .077
if args.variant=='drape':rh=.108;rv=.061
newpoints=[];newfaces=[];nrings=24
for i,center in enumerate(c):
 for k in range(nrings):
  angle=2*np.pi*k/nrings;point=center+rad[i]*rh*np.cos(angle)+np.array([0,rv*np.sin(angle),0]);newpoints.append(point)
for i in range(len(c)-1):
 for k in range(nrings):
  a=i*nrings+k;bb=i*nrings+(k+1)%nrings;d=(i+1)*nrings+k;e=(i+1)*nrings+(k+1)%nrings;newfaces.extend([[a,bb,e],[a,e,d]])
# Rounded closed end caps flow into the existing zipper opening.
for i in [0,len(c)-1]:
 newpoints.append(c[i]);q=len(newpoints)-1
 for k in range(nrings):
  a=i*nrings+k;bb=i*nrings+(k+1)%nrings;newfaces.append([q,bb,a]if i==0 else[q,a,bb])
# Broad descending cloth skirt under the fold, buried into the existing shoulder shell.
base=len(newpoints);levels=7
for i,center in enumerate(c):
 top=center+rad[i]*rh*.72+np.array([0,-rv*.70,0]);bottom=top.copy();bottom[1]=min(2.105,top[1]-.09);bottom+=rad[i]*.025;close=trimesh.triangles.closest_point(lowertri,np.tile(bottom,(len(lowertri),1)));bottom=close[np.linalg.norm(close-bottom,axis=1).argmin()]-rad[i]*.018 if args.variant!='soft'else bottom
 for k in range(levels):
  t=k/(levels-1);point=top*(1-t)+bottom*t;point+=rad[i]*((.004 if args.variant=='drape'else .012)*np.sin(np.pi*t));newpoints.append(point)
for i in range(len(c)-1):
 for k in range(levels-1):
  a=base+i*levels+k;bb=a+1;d=base+(i+1)*levels+k;e=d+1;newfaces.extend([[a,bb,e],[a,e,d]])
loops=[]
npnt=np.array(newpoints);nf=np.array(newfaces);sourceids=np.where(sel & (h[faces].max(1)<.5))[0];tri=p[faces[sourceids]];tree=cKDTree(tri.mean(1));_,near=tree.query(npnt,k=min(16,len(tri)));testtri=tri[near].reshape(-1,3,3);pts=np.repeat(npnt,near.shape[1],axis=0);closest=trimesh.triangles.closest_point(testtri,pts);dist=np.linalg.norm(closest-pts,axis=1).reshape(len(npnt),-1);pick=dist.argmin(1);local=near[np.arange(len(npnt)),pick];chosen=sourceids[local];bary=trimesh.triangles.points_to_barycentric(tri[local],closest.reshape(len(npnt),-1,3)[np.arange(len(npnt)),pick]);owners=np.array(fowner)[chosen]
# Replace cut triangles, keeping every original vertex and unaffected face.
for k,(pr,o,n,fo,fc)in enumerate(records):
 old=read(pr['indices']).reshape(-1,3);pr['indices']=write(old[~sel[fo:fo+fc]].reshape(-1,1),'SCALAR',5125)
# Sample source attributes per point from the original source triangles.
color=np.ones((len(npnt),3));uv=np.zeros((len(npnt),2));ids=np.zeros((len(npnt),4),dtype=int);weights=np.zeros((len(npnt),4));targetnames={name for pr,*_ in records for target in pr.get('targets',[])for name in target};nt=max(len(pr.get('targets',[]))for pr,*_ in records);morph=[{name:np.zeros((len(npnt),3))for name in targetnames}for t in range(nt)]
for k,(pr,o,n,fo,fc)in enumerate(records):
 hitids=np.where(owners==k)[0]
 if not len(hitids):continue
 vertexids=faces[chosen[hitids]]-o;bar=bary[hitids];at=pr['attributes'];uv[hitids]=np.einsum('ni,nij->nj',bar,read(at['TEXCOORD_0'])[vertexids]);cc=read(at['COLOR_0']).astype(float);cca=j['accessors'][at['COLOR_0']];cc/=65535 if cca.get('normalized')and cca['componentType']==5123 else 255 if cca.get('normalized')and cca['componentType']==5121 else 1;color[hitids]=np.einsum('ni,nij->nj',bar,cc[vertexids]);sourceJ=read(at['JOINTS_0']).astype(int);sourceW=read(at['WEIGHTS_0'])
 for a,vi,ba in zip(hitids,vertexids,bar):
  totals={}
  for jid,ww in zip(sourceJ[vi].ravel(),(sourceW[vi]*ba[:,None]).ravel()):totals[int(jid)]=totals.get(int(jid),0)+float(ww)
  top=sorted(totals.items(),key=lambda q:-q[1])[:4];top +=[(0,0)]*(4-len(top));ids[a]=[q for q,w in top];weights[a]=[w for q,w in top];weights[a]/=weights[a].sum()
 for ti,target in enumerate(pr.get('targets',[])):
  for name,idx in target.items():morph[ti][name][hitids]=np.einsum('ni,nij->nj',bar,read(idx)[vertexids])
M=(bones[ids]*weights[:,:,None,None]).sum(1);rest=np.linalg.solve(M[:,:3,:3],(npnt-M[:,:3,3])[:,:,None])[:,:,0];norm=np.zeros_like(npnt);tt=npnt[nf];fn=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0])
for axis in range(3):np.add.at(norm,nf[:,axis],fn)
norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-9);nr=np.einsum('nji,nj->ni',M[:,:3,:3],norm);nr/=np.maximum(np.linalg.norm(nr,axis=1)[:,None],1e-9)
patch={'attributes':{'COLOR_0':write(np.ones_like(color),'VEC3'),'POSITION':write(rest,'VEC3'),'NORMAL':write(nr,'VEC3'),'TEXCOORD_0':write(uv,'VEC2'),'JOINTS_0':write(ids,'VEC4',5123),'WEIGHTS_0':write(weights,'VEC4')},'indices':write(nf.reshape(-1,1),'SCALAR',5125),'material':0,'targets':[{name:write(v,'VEC3')for name,v in t.items()}for t in morph]};j['materials'].append({'name':'Clean neutral gray hood cloth','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.135,.130,.128,1],'metallicFactor':0,'roughnessFactor':.92}});patch['material']=len(j['materials'])-1;j['meshes'][0]['primitives'].append(patch)
j['buffers'][0]['byteLength']=len(b);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4);b.extend(b'\0'*(-len(b)%4));out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);print({'sha256':hashlib.sha256(out).hexdigest(),'removed_faces':int(sel.sum()),'variant':args.variant,'patch_vertices':len(npnt),'patch_faces':len(nf)})
