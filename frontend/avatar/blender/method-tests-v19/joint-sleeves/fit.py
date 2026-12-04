exec(open(__file__.replace('fit.py','common.py')).read())
from scipy.interpolate import BSpline
from scipy.spatial import cKDTree
from scipy.optimize import lsq_linear
from scipy.ndimage import gaussian_filter1d
D=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/compare/live-v18');data=json.loads((D/'data.json').read_text())
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def support(p):
 return smooth(1.37,1.49,p[:,1])*(1-smooth(2.02,2.12,p[:,1]))*smooth(.27,.42,abs(p[:,0]))*(1-smooth(.85,.98,abs(p[:,0])))*smooth(.02,.10,pocket_tree.query(p)[0])
knots=[np.r_[np.repeat(a,4),np.linspace(a,b,n-2)[1:-1],np.repeat(b,4)] for a,b,n in [(0.,1.,4),(1.35,2.15,5),(-.9,.8,4)]]
# Each dimension has four/five clamped cubic basis functions.
def basis(p):
 pp=p.copy();pp[:,0]=abs(pp[:,0]);xx=[]
 for axis,k in enumerate(knots):xx.append(BSpline.design_matrix(np.clip(pp[:,axis],k[0],k[-1]),k,3).toarray())
 return np.einsum('ni,nj,nk->nijk',*xx).reshape(len(p),-1)*support(p)[:,None]
verts=[]
for mesh in j['meshes']:
 for prim in mesh['primitives']:
  if prim.get('material') not in [0,4]:continue
  at=prim['attributes'];v=acc(at['POSITION']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);pp=np.einsum('nij,nj->ni',M[:,:3,:3],v)+M[:,:3,3];verts.append(pp[(pp[:,1]>1.37)&(pp[:,1]<2.12)&(abs(pp[:,0])>.27)&(abs(pp[:,0])<.98)])
verts=np.concatenate(verts);controls=[]
def projection(view):
 yaw,pitch=(-30,6)if view=='three'else((180,0)if view=='back'else(0,0));ya,pi=np.deg2rad([yaw,pitch]);co,si,cp,sp=np.cos(ya),np.sin(ya),np.cos(pi),np.sin(pi);a=data[view]['alignment_rule'];sc=1152/4.48415*a['uniform_scale'];t=np.array([(384+.038925*1152/4.48415)*a['uniform_scale']+a['translate'][0],(576+1.94235*cp*1152/4.48415)*a['uniform_scale']+a['translate'][1]]);R=np.array([[co,0,-si],[-si*sp,cp,-co*sp]]);R[1]*=-1;return R*sc,t
for view,weight in [('front',2),('three',1.5),('back',.35)]:
 R,t=projection(view);screen=verts@R.T+t;tree=cKDTree(screen);q=data[view];src=np.array(q['contours']['after']);ref=np.array(q['contours']['reference'])
 def edge(points,y,side):
  near=points[abs(points[:,1]-y)<3];return near[near[:,0].argmin()if side==0 else near[:,0].argmax()]if len(near)else None
 for y in range(560,711,6):
  for side in [0,1]:
   a=edge(src,y,side);b=edge(ref,y,side)
   if a is None or b is None:continue
   dist,index=tree.query(a)
   if dist>6:continue
   delta=np.clip(b-a,-18,18);delta[1]=0;controls.append({'view':view,'point':verts[index].tolist(),'source':a.tolist(),'target':(a+delta).tolist(),'weight':weight,'kind':'outer'})
 for name,guide in q.get('internal',{}).items():
  if 'sleeve' not in name:continue
  for a,b in zip(guide['after'],guide['reference']):
   a=np.array(a);b=np.array(b);dist,index=tree.query(a)
   if dist<8:controls.append({'view':view,'point':verts[index].tolist(),'source':a.tolist(),'target':b.tolist(),'weight':weight*.7,'kind':'inner'})
B=basis(np.array([c['point'] for c in controls]));K=B.shape[1];rows=[];values=[]
for i,c in enumerate(controls):
 R,_=projection(c['view']);R[:,0]*=np.sign(c['point'][0]);R/=np.linalg.norm(R[0]);delta=(np.array(c['target'])-c['source'])/np.linalg.norm(projection(c['view'])[0][0]);
 for axis in [0,1]:rows.append((B[i,:,None]*R[axis]).ravel()*c['weight']);values.append(delta[axis]*c['weight'])
C=np.array(rows);Y=np.array(values);dims=[len(k)-4 for k in knots];reg=[]
for axis in range(3):
 for index in np.ndindex(*dims):
  if index[axis]>=dims[axis]-2:continue
  r=np.zeros((*dims,3));i=list(index)
  for offset,mul in [(0,1),(1,-2),(2,1)]:i[axis]=index[axis]+offset;r[tuple(i)]=mul
  for xyz in range(3):v=np.zeros((*dims,3));v[...,xyz]=r[...,xyz];reg.append(v.ravel()*.09)
reg=np.array(reg);ridge=np.diag(np.tile([.07,.11,.04],K));A=np.vstack([C,reg,ridge]);yy=np.r_[Y,np.zeros(len(reg)+3*K)];sol=lsq_linear(A,yy,bounds=(-.12,.12),tol=1e-9);coeff=sol.x.reshape(K,3)*args.gain;np.savez(P/'field.npz',coeff=coeff,**{f'k{i}':k for i,k in enumerate(knots)});report={'method':'symmetric clamped cubic tensor B-spline displacement, joint front/3q/back projection and inner-guide constraints, bending and axis ridge penalties','controls':controls,'dimensions':dims,'gain':args.gain,'residual_before_px':float(np.sqrt(np.mean(Y**2))*257),'residual_after_px':float(np.sqrt(np.mean((C@coeff.ravel()-Y)**2))*257),'solver':sol.message};(P/'fit.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items()if k!='controls'})
