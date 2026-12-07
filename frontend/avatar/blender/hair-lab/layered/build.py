"""Broad faceted leaf slabs over retained v22 rear coverage, with buried roots.
The leaf slabs use explicit front-view outlines and a skull-following depth field.
They are flattened broad faces, not swept elliptical tubes or voxel intersections.
"""
from pathlib import Path
import json,struct,hashlib,copy
import numpy as np
from scipy.interpolate import CubicSpline
ROOT=Path(__file__).parent;OUT=Path('/tmp/hair-lab-layered');OUT.mkdir(exist_ok=True)
def read(p):
 raw=Path(p).read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),bytearray(raw[28+n:])
d,b=read('/tmp/claude-skull/final.glb');sd,sb=read('/tmp/hair-lab-codex-v22/candidate.glb');old=bytes(b);old_doc=copy.deepcopy(d)
def array(doc,bb,i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];types={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4};dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];return np.frombuffer(bb,dtype=dt,count=a['count']*types[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1).copy()
node=next(x for x in d['nodes']if x.get('name')=='hair_messy');sn=next(x for x in sd['nodes']if x.get('name')=='hair_messy');P=[];T=[];groups=[]
def add(q,t,name):
 off=len(P);P.extend(q.tolist());T.extend((t+off).tolist());groups.append({'name':name,'vertices':len(q),'triangles':len(t)})
# Preserve the coherent rear and exterior side-flare coverage of the old model,
# but remove its entire frontal canopy so new locks cannot hide behind that cap.
for pi,pr in enumerate(sd['meshes'][sn['mesh']]['primitives']):
 q=array(sd,sb,pr['attributes']['POSITION']);t=array(sd,sb,pr['indices']).reshape(-1,3);c=q[t].mean(1)
 keep=(c[:,2]<.055)|((abs(c[:,0])>.166)&(c[:,1]<.81))|(c[:,1]<.68)
 t=t[keep];ids=np.unique(t);r=np.full(len(q),-1);r[ids]=np.arange(len(ids));add(q[ids],r[t],f'retained-rear-and-sides-{pi}')
# Hidden continuous support fills crown/side cutouts between independently
# overlapping leaf slabs. It recedes behind their front faces.
S=[];F=[];ns=72;nr=25
for j in range(nr+1):
 for k in range(ns):
  phi=-np.pi+2*np.pi*k/ns;edge=.66+.17*max(0,np.cos(phi))**2;theta=(j/nr)*np.arccos((edge-.79)/.178)
  sx=.203*np.sin(theta)*np.sin(phi);sy=.79+.178*np.cos(theta);sz=-.012+.168*np.sin(theta)*np.cos(phi)
  sy+=.010*np.exp(-(sx/.07)**2)*np.clip((sy-.92)/.048,0,1)
  S.append([sx,sy,sz])
for j in range(nr):
 for k in range(ns):
  a=j*ns+k;bb=j*ns+(k+1)%ns;c=(j+1)*ns+k;e=(j+1)*ns+(k+1)%ns;F.extend([[a,c,bb],[bb,c,e]])
add(np.array(S),np.array(F),'hidden-continuous-crown-support')
M=np.array(json.load(open(ROOT/'projection-front.json'))['aligned_projection'])
def xy(uv,z):return np.linalg.solve(M[:,:2],uv-M[:,2]*z-M[:,3])
def depth(x,y):
 # Skull coverage field, crown roots recede while lower leaf faces advance.
 return -.014+.187*np.sqrt(max(0,1-(x/.218)**2-((y-.79)/.204)**2))
def sampled(poly,n=48):
 q=np.asarray(poly,float);q=np.vstack([q,q[0]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];return CubicSpline(s/s[-1],q,bc_type='periodic')(np.linspace(0,1,n,endpoint=False))
def leaf(name,poly,advance,relief=.014):
 B=sampled(poly);center=B.mean(0);verts=[];rings=9;sides=len(B)
 for layer in [0,1]:
  for j in range(rings+1):
   r=.001+(1-.001)*j/rings
   for uv in center+(B-center)*r:
    zz=.15
    for k in range(3):
     x,y=xy(uv,zz);zz=depth(x,y)+advance
    # Broad relatively flat middle, thin tapered boundary. Upper root is buried.
    rootfade=np.clip((.985-y)/.09,0,1);bulge=relief*(1-r**4)*rootfade
    zz+=bulge if layer==0 else -.018*(1-r**2)
    x,y=xy(uv,zz);verts.append([x,y,zz])
 tri=[];R=(rings+1)*sides
 for layer in [0,1]:
  for j in range(rings):
   for k in range(sides):
    a=layer*R+j*sides+k;c=layer*R+(j+1)*sides+k;bb=layer*R+j*sides+(k+1)%sides;e=layer*R+(j+1)*sides+(k+1)%sides;tri.extend([[a,bb,c],[bb,e,c]]if layer==0 else[[a,c,bb],[bb,c,e]])
 for k in range(sides):
  a=rings*sides+k;bb=rings*sides+(k+1)%sides;c=R+rings*sides+k;e=R+rings*sides+(k+1)%sides;tri.extend([[a,c,bb],[bb,c,e]])
 q=np.array(verts);t=np.array(tri);fn=np.cross(q[t[:rings*sides*2,1]]-q[t[:rings*sides*2,0]],q[t[:rings*sides*2,2]]-q[t[:rings*sides*2,0]])
 if fn[:,2].sum()<0:t=t[:,[0,2,1]]
 add(q,t,name)
# Low layers first, broad shared crown roots overlap and enter the rear support.
leaf('left-crown-cover',[[350,68],[302,72],[252,97],[214,137],[185,191],[177,225],[211,224],[251,187],[289,141],[330,109]],.011,.016)
leaf('left-temple',[[230,146],[267,183],[269,242],[252,304],[255,362],[222,337],[207,291],[205,225]],.006,.010)
leaf('right-temple',[[485,103],[540,143],[568,211],[582,267],[595,314],[558,304],[530,265],[510,210]],.008,.010)
leaf('left-fringe',[[270,163],[331,148],[369,192],[359,243],[318,291],[276,315],[265,278],[259,221]],.019,.012)
leaf('center-fringe',[[351,148],[395,140],[432,190],[439,235],[427,278],[417,308],[391,281],[369,237]],.024,.012)
leaf('right-fringe',[[408,137],[467,137],[501,177],[510,224],[495,276],[448,318],[428,291],[420,228]],.026,.012)
leaf('right-crown',[[386,66],[427,64],[471,91],[492,132],[492,175],[463,215],[410,244],[373,251],[380,215],[395,170],[395,115]],.036,.020)
leaf('main-sweep',[[386,65],[405,73],[399,112],[374,159],[329,202],[272,226],[207,227],[224,196],[258,153],[306,109],[348,81]],.044,.025)
q=np.array(P,dtype='<f4');t=np.array(T,dtype='<u4');normal=np.zeros_like(q);fn=np.cross(q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]])
for k in range(3):np.add.at(normal,t[:,k],fn)
normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12)
def append(vals,typ,ct,target):
 vals=np.ascontiguousarray(vals);b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(vals.tobytes());vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':vals.nbytes,'target':target});ac={'bufferView':vi,'componentType':ct,'count':len(vals),'type':typ}
 if typ=='VEC3':ac.update(min=vals.min(0).tolist(),max=vals.max(0).tolist())
 ai=len(d['accessors']);d['accessors'].append(ac);return ai
j=np.zeros((len(q),4),dtype='u1');j[:,0]=5;w=np.zeros((len(q),4),dtype='<f4');w[:,0]=1
attrs={'POSITION':append(q,'VEC3',5126,34962),'NORMAL':append(normal,'VEC3',5126,34962),'JOINTS_0':append(j,'VEC4',5121,34962),'WEIGHTS_0':append(w,'VEC4',5126,34962)};ix=append(t.reshape(-1),'SCALAR',5125,34963);mat=d['meshes'][node['mesh']]['primitives'][0]['material'];d['meshes'][node['mesh']]={'name':'Broad layered leaf hair','primitives':[{'attributes':attrs,'indices':ix,'material':mat,'mode':4}]};node.pop('weights',None);d['buffers'][0]['byteLength']=len(b);assert bytes(b[:len(old)])==old
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);ch=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;raw=struct.pack('<4sII',b'glTF',2,len(ch)+12)+ch;(OUT/'candidate.glb').write_bytes(raw)
report={'method':'Broad flattened polygon leaf slabs, explicit front silhouette, skull-following depth, buried crown roots, retained v22 rear/side coverage. No round tube sweeps or visual hull intersections.','sha256':hashlib.sha256(raw).hexdigest(),'vertices':len(q),'triangles':len(t),'groups':groups,'base_binary_prefix_exact':True,'head_joint':5};(OUT/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
