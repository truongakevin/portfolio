"""Fresh traced polygon volumes and new scalp shell, no original hair geometry.
Front and three-quarter projections are frozen; manual boundaries carry12px
uncertainty. Depth is solved from both images then regularized outside the skull.
"""
from pathlib import Path
import json,struct,hashlib,copy
import numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator
ROOT=Path(__file__).resolve().parent;OUT=Path('/tmp/hair-lab-scratch');OUT.mkdir(exist_ok=True)
raw=Path('/tmp/claude-skull/final.glb').read_bytes();jl=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+jl]);binary=bytearray(raw[28+jl:]);old=bytes(binary);old_doc=copy.deepcopy(d)
P={v:np.array(json.load(open(ROOT/f'projection-{v}.json'))['aligned_projection'])for v in ['front','three']}
guides=json.load(open(ROOT/'reference-guides.json'));traces={v:copy.deepcopy(guides['views'][v])for v in ['front','three']}
# Additional manual visible boundaries in the same registered images.
traces['front'].update(center_fringe=[[366,219],[390,203],[419,219],[434,251],[425,281],[417,309],[394,292],[375,260],[366,219]],right_fringe=[[434,211],[469,208],[499,231],[502,258],[485,285],[448,316],[429,292],[424,254],[434,211]],right_temple=[[495,139],[538,164],[561,216],[573,262],[593,311],[568,313],[544,297],[526,259],[510,209],[495,139]],left_flare=[[190,166],[221,180],[210,229],[192,257],[161,277],[140,267],[131,248],[146,250],[163,244],[173,220],[190,166]],right_flare=[[573,171],[594,212],[614,242],[638,252],[655,246],[650,267],[628,284],[598,279],[573,252],[573,171]])
traces['front']['left_lower_flip']=[[200,260],[218,279],[214,306],[195,324],[165,330],[144,320],[140,304],[155,306],[177,296],[190,281],[200,260]]
traces['front']['right_lower_flip']=[[584,260],[602,281],[621,295],[643,306],[653,302],[648,320],[628,331],[601,325],[584,309],[580,280],[584,260]]
traces['three'].update(center_fringe=[[363,213],[389,202],[416,219],[432,252],[427,283],[419,313],[395,291],[375,259],[363,213]],right_fringe=[[431,209],[467,207],[496,231],[501,259],[485,288],[450,317],[430,294],[422,252],[431,209]],right_temple=[[493,137],[537,162],[564,213],[579,259],[600,311],[576,316],[548,300],[528,263],[513,209],[493,137]],left_flare=[[183,166],[211,180],[202,229],[181,257],[149,278],[130,268],[121,249],[138,251],[154,244],[164,221],[183,166]],right_flare=[[565,171],[588,212],[609,243],[635,253],[651,248],[646,269],[625,287],[594,282],[568,255],[565,171]])
traces['three']['left_lower_flip']=[[190,260],[208,279],[204,306],[185,324],[155,330],[134,320],[130,304],[145,306],[167,296],[180,281],[190,260]]
traces['three']['right_lower_flip']=[[577,260],[596,281],[617,296],[640,308],[650,303],[645,322],[624,333],[596,327],[579,310],[573,281],[577,260]]
# Fresh shell dimensions derive from the bald skull bounds, not original hair.
points=[];faces=[];groups=[];reports=[]
def add(points0,tri,name):
 off=len(points);points.extend(np.asarray(points0).tolist());faces.extend((np.asarray(tri)+off).tolist());groups.append({'name':name,'start':off,'count':len(points0)})
N=96;M=30;ps=[];ts=[]
edge=PchipInterpolator([-np.pi,-2.3,-1.6,-1.15,-.6,0,.6,1.15,1.6,2.3,np.pi],[.642,.65,.69,.75,.805,.812,.805,.75,.69,.65,.642])
for j in range(M+1):
 for k in range(N):
  phi=-np.pi+2*np.pi*k/N;t=j/M;th=t*np.arccos(np.clip((edge(phi)-.79)/.19,-1,1));ps.append([.191*np.sin(th)*np.sin(phi),.79+.19*np.cos(th),-.020+.177*np.sin(th)*np.cos(phi)])
for j in range(M):
 for k in range(N):
  a=j*N+k;b=j*N+(k+1)%N;c=(j+1)*N+k;e=(j+1)*N+(k+1)%N;ts.extend([[a,c,b],[b,c,e]])
# Add new nape scallops directly into the shell, no retained back pieces.
for i,q in enumerate(ps):
 if q[2]<-.06 and q[1]<.75:q[1]-=.010*(.5+.5*np.cos(14*np.arctan2(q[0],-q[2])))
add(ps,ts,'fresh-scalp-and-nape')
def resample(poly,n=64):
 a=np.array(poly,float)
 if np.linalg.norm(a[-1]-a[0])>.1:a=np.vstack([a,a[0]])
 dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];keep=np.r_[True,np.diff(dist)>1e-6];a=a[keep];dist=dist[keep];s=CubicSpline(dist/dist[-1],a,bc_type='periodic');return s(np.linspace(0,1,n,endpoint=False))
def solve_depth(f,t):
 A=np.vstack([P['front'][:,:3],P['three'][:,:3]]);b=np.r_[f-P['front'][:,3],t-P['three'][:,3]];return np.linalg.lstsq(A,b,rcond=None)[0]
def xy_for(u,z):return np.linalg.solve(P['front'][:,:2],u-P['front'][:,2]*z-P['front'][:,3])
def capfront(x,y):
 # Convex coverage constraint, using the newly generated scalp envelope.
 return -.020+.177*np.sqrt(max(0,1-(x/.191)**2-((y-.79)/.19)**2))
def puff(name,depth=.025,front_bias=.008):
 f=resample(traces['front'][name]);t=resample(traces['three'][name]);B=np.array([solve_depth(ff,tt)for ff,tt in zip(f,t)]);rawB=B.copy()
 # Smooth the inferred depth; trace points are only approximate correspondences.
 z=B[:,2].copy();z=.25*np.roll(z,1)+.5*z+.25*np.roll(z,-1)
 for i in range(len(B)):
  xy=xy_for(f[i],z[i]);minimum=capfront(*xy)+front_bias;z[i]=max(z[i],minimum);B[i,:2]=xy_for(f[i],z[i]);B[i,2]=z[i]
 center_uv=f.mean(0);center=B.mean(0);center[2]=max(center[2],capfront(*center[:2])+front_bias+depth*.35);center[:2]=xy_for(center_uv,center[2]);verts=[];tri=[];sides=len(B);rings=10
 for layer in ['front','back']:
  for j in range(rings+1):
   r=.001+(1-.001)*j/rings;uv=center_uv+(f-center_uv)*r;zz=center[2]+(B[:,2]-center[2])*r
   bulge=depth*(1-r*r)**.7
   zz+=bulge if layer=='front'else-.012*(1-r*r)**.7
   for u,zz0 in zip(uv,zz):
    xy=xy_for(u,zz0)
    if layer=='front':
     zz0=max(zz0,capfront(*xy)+front_bias+bulge*.35);xy=xy_for(u,zz0)
    verts.append([*xy,zz0])
 for layer in range(2):
  start=layer*(rings+1)*sides
  for j in range(rings):
   for k in range(sides):
    a=start+j*sides+k;b=start+j*sides+(k+1)%sides;c=start+(j+1)*sides+k;e=start+(j+1)*sides+(k+1)%sides
    tri.extend([[a,b,c],[b,e,c]]if layer==0 else[[a,c,b],[b,c,e]])
 for k in range(sides):
  a=rings*sides+k;b=rings*sides+(k+1)%sides;c=(2*rings+1)*sides+k;e=(2*rings+1)*sides+(k+1)%sides;tri.extend([[a,c,b],[b,c,e]])
 q=np.array(verts);tri=np.array(tri);fn=np.cross(q[tri[:,1]]-q[tri[:,0]],q[tri[:,2]]-q[tri[:,0]]);front_count=rings*sides*2
 if fn[:front_count,2].sum()<0:tri=tri[:,[0,2,1]]
 residual={}
 for v,target in [('front',f),('three',t)]:
  pred=np.c_[B,np.ones(len(B))]@P[v].T;residual[v]={'mean_px':float(np.linalg.norm(pred-target,axis=1).mean()),'max_px':float(np.linalg.norm(pred-target,axis=1).max())}
 reports.append({'name':name,'reference_boundaries':{'front':f.tolist(),'three':t.tolist()},'projected_boundaries':{v:(np.c_[B,np.ones(len(B))]@P[v].T).tolist()for v in P},'depth_regularization_max_m':float(abs(B[:,2]-rawB[:,2]).max()),'boundary_projection_residual':residual})
 add(q,tri,name)
# Broad overlapping roots on a fresh shell; outer leaf tips remain reference traced.
for name,depth in [('left_temple',.022),('right_temple',.022),('left_flare',.014),('right_flare',.014),('left_lower_flip',.012),('right_lower_flip',.012),('left_lower_fringe',.029),('center_fringe',.025),('right_fringe',.026),('right_crown_lower_edge',.036),('main_sweep',.040)]:puff(name,depth)
p=np.asarray(points,dtype='<f4');tri=np.asarray(faces,dtype='<u4');normal=np.zeros_like(p);fn=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
for k in range(3):np.add.at(normal,tri[:,k],fn)
normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12);normal[:N]=[0,1,0]
def append(a,typ,ct,target):
 a=np.ascontiguousarray(a);binary.extend(b'\0'*(-len(binary)%4));off=len(binary);binary.extend(a.tobytes());vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes,'target':target});ai=len(d['accessors']);ac={'bufferView':vi,'componentType':ct,'count':len(a),'type':typ}
 if typ=='VEC3':ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 d['accessors'].append(ac);return ai
j=np.zeros((len(p),4),dtype='u1');j[:,0]=5;w=np.zeros((len(p),4),dtype='<f4');w[:,0]=1;attrs={'POSITION':append(p,'VEC3',5126,34962),'NORMAL':append(normal,'VEC3',5126,34962),'JOINTS_0':append(j,'VEC4',5121,34962),'WEIGHTS_0':append(w,'VEC4',5126,34962)};ix=append(tri.reshape(-1),'SCALAR',5125,34963)
node=next(n for n in d['nodes']if n.get('name')=='hair_messy');mi=node['mesh'];mat=d['meshes'][mi]['primitives'][0]['material'];d['meshes'][mi]={'name':'Fresh reference traced hair','primitives':[{'attributes':attrs,'indices':ix,'material':mat,'mode':4}]};node.pop('weights',None);d['buffers'][0]['byteLength']=len(binary);assert bytes(binary[:len(old)])==old
expected=copy.deepcopy(old_doc);expected['meshes'][mi]=d['meshes'][mi];expected['bufferViews']=d['bufferViews'];expected['accessors']=d['accessors'];expected['buffers'][0]['byteLength']=len(binary);expected['nodes']=d['nodes'];assert d==expected
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;out=OUT/'candidate.glb';out.write_bytes(result)
report={'sha256':hashlib.sha256(result).hexdigest(),'vertices':len(p),'triangles':len(tri),'all_hair_geometry_new':True,'original_binary_prefix_exact':True,'original_hair_vertices_reused':0,'head_joint':5,'groups':groups,'trace_fit':reports,'method':'Fresh scalp ellipsoid and puffed reference polygon volumes, with frozen dual-view affine projection. Manual boundary depths are regularized outside new scalp. No old cap/rear/strand geometry retained.'};out.with_suffix('.json').write_text(json.dumps(report,indent=2));(OUT/'traces.json').write_text(json.dumps(traces,indent=2));print(json.dumps(report,indent=2))
