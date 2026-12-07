"""Fresh two-view silhouette-prism intersection experiment, frozen registration."""
from pathlib import Path
import sys,json,struct,hashlib,copy
sys.path.insert(0,'/tmp/hair-lab-hull/deps')
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,map_coordinates,gaussian_filter
from skimage.measure import marching_cubes
ROOT=Path('/tmp/hair-lab-hull');ROOT.mkdir(exist_ok=True)
SOURCE=Path(__file__).resolve().parent
guide=json.loads((SOURCE/'reference-clump-guides.json').read_text())
extended=json.loads((SOURCE/'extended-traces.json').read_text())
for v in ('front','three'):
 for name,points in extended[v].items():
  if name not in guide['views'][v]:guide['views'][v][name]=points
projections={v:np.array(json.loads((SOURCE/f'projection-{v}.json').read_text())['aligned_projection']) for v in ('front','three')}
# 160 x 144 x 160 grid, roughly 2.6 mm. Frozen masks with 4 px tolerance (below stated 12 px uncertainty).
N=(160,144,160);lo=np.array([-.23,.64,-.23]);hi=np.array([.23,1.00,.23]);spacing=(hi-lo)/(np.array(N)-1)
grid=np.stack(np.meshgrid(*[np.linspace(lo[i],hi[i],N[i]) for i in range(3)],indexing='ij'),-1)
flat=grid.reshape(-1,3);hom=np.column_stack([flat,np.ones(len(flat))]);uv={v:hom@A.T for v,A in projections.items()}
center=np.array([0,.79,-.014]);r=(grid-center)/np.array([.205,.19,.205]);outer=(r*r).sum(-1)
inner=((grid-center)/np.array([.167,.157,.162]))**2
# Anatomical outer ellipsoid bounds the underconstrained volume. Trial 2 has no inner-shell clipping.
bound=(1.16-outer)*95
allp=[];allt=[];reports={};geometries=[]
def extract(field,name):
 field=gaussian_filter(field,.72)
 field[[0,-1],:,:]=-30;field[:,[0,-1],:]=-30;field[:,:,[0,-1]]=-30
 verts,faces,_,_=marching_cubes(field,0,spacing=spacing,step_size=2)
 verts+=lo
 # A few volume-preserving mild Laplacian passes remove voxel stepping.
 neighbors=[set() for _ in verts]
 for tri in faces:
  for a,b in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])):neighbors[a].add(b);neighbors[b].add(a)
 for factor in (.22,-.23,.22,-.23):
  means=np.array([verts[list(ns)].mean(0) if ns else verts[i] for i,ns in enumerate(neighbors)])
  verts+=factor*(means-verts)
 geometries.append((name,verts,faces))
for name in guide['views']['front']:
 fields=[];masks={}
 for view in ('front','three'):
  im=Image.new('L',(768,1152));ImageDraw.Draw(im).polygon([tuple(p) for p in guide['views'][view][name]],fill=255)
  mask=np.array(im)>0;masks[view]=mask
  sdf=distance_transform_edt(mask)-distance_transform_edt(~mask)
  pix=uv[view];sample=map_coordinates(sdf,[pix[:,1],pix[:,0]],order=1,mode='constant',cval=-1000).reshape(N)
  fields.append(sample+4)
 field=np.minimum(np.minimum(fields[0],fields[1]),bound)
 extract(field,name)
 # Vertex silhouette sampled against original polygon boundary. Outward error only is reported separately.
 verts=geometries[-1][1];vh=np.column_stack([verts,np.ones(len(verts))]);reports[name]={}
 for view in ('front','three'):
  sdf=distance_transform_edt(masks[view])-distance_transform_edt(~masks[view]);points=vh@projections[view].T
  samples=map_coordinates(sdf,[points[:,1],points[:,0]],order=1,mode='constant',cval=-1000)
  projected=Image.new('L',(768,1152));draw=ImageDraw.Draw(projected)
  for face in geometries[-1][2]:draw.polygon([tuple(p) for p in points[face]],fill=255)
  pred=np.array(projected)>0;ref=masks[view]
  from scipy.ndimage import binary_erosion
  pb=pred&~binary_erosion(pred);rb=ref&~binary_erosion(ref)
  dpr=distance_transform_edt(~rb)[pb];drp=distance_transform_edt(~pb)[rb]
  reports[name][view]={'silhouette_iou':float((pred&ref).sum()/(pred|ref).sum()),'boundary_chamfer_mean_px':float((dpr.mean()+drp.mean())/2),'boundary_95_px':float(np.percentile(np.r_[dpr,drp],95)),'outward_vertex_max_px':float(max(0,-samples.min()))}
# Fresh recessed scalp coverage, with front cut out below the root to avoid covering fringe leaves.
rr=((grid-center)/np.array([.178,.171,.177]))**2
shell=(.035-np.abs(np.sqrt(rr.sum(-1))-1))*95
# Rear / sides plus a short crown, no forehead band.
coverage=np.maximum((.015-grid[...,2])*350,(grid[...,1]-.875)*550)
shell=np.minimum(shell,coverage);shell=np.minimum(shell,(grid[...,1]-.685)*500)
extract(shell,'fresh_recessed_scalp')
raw=Path('/tmp/claude-skull/final.glb').read_bytes();jl=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+jl]);original=copy.deepcopy(d);binary=bytearray(raw[28+jl:]);old=bytes(binary)
def append(a,typ,ct,target=None):
 a=np.ascontiguousarray(a);binary.extend(b'\0'*(-len(binary)%4));off=len(binary);binary.extend(a.tobytes());vi=len(d['bufferViews']);v={'buffer':0,'byteOffset':off,'byteLength':a.nbytes}
 if target:v['target']=target
 d['bufferViews'].append(v);ai=len(d['accessors']);ac={'bufferView':vi,'componentType':ct,'count':len(a),'type':typ}
 if typ=='VEC3':ac.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 d['accessors'].append(ac);return ai
primitives=[]
for name,p,t in geometries:
 p=np.array(p,dtype='<f4');t=np.array(t,dtype='<u4');normal=np.zeros_like(p)
 fn=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
 if np.sum(fn*(p[t].mean(1)-center))<0:t=t[:,[0,2,1]];fn=-fn
 for i in range(3):np.add.at(normal,t[:,i],fn)
 normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12)
 joints=np.zeros((len(p),4),dtype='u1');joints[:,0]=5;weights=np.zeros((len(p),4),dtype='<f4');weights[:,0]=1
 attrs={'POSITION':append(p,'VEC3',5126,34962),'NORMAL':append(normal,'VEC3',5126,34962),'JOINTS_0':append(joints,'VEC4',5121,34962),'WEIGHTS_0':append(weights,'VEC4',5126,34962)}
 primitives.append({'attributes':attrs,'indices':append(t.reshape(-1),'SCALAR',5125,34963),'material':13,'mode':4})
node=next(n for n in d['nodes'] if n.get('name')=='hair_messy');mesh=d['meshes'][node['mesh']];mesh['primitives']=primitives;mesh.pop('weights',None);mesh.pop('extras',None);node.pop('weights',None)
d['buffers'][0]['byteLength']=len(binary);assert bytes(binary[:len(old)])==old
for k in ('skins','animations','materials','scenes'):assert d[k]==original[k]
assert all(n==original['nodes'][i] for i,n in enumerate(d['nodes']) if n is not node)
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);binary.extend(b'\0'*(-len(binary)%4));chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary
result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;(ROOT/'candidate.glb').write_bytes(result)
report={'sha256':hashlib.sha256(result).hexdigest(),'grid':N,'mask_dilation_px':4,'trace_uncertainty_px':12,'fresh_geometry':[{ 'name':n,'vertices':len(p),'triangles':len(t)}for n,p,t in geometries],'clump_reprojection':reports,'original_binary_prefix_sha256':hashlib.sha256(old).hexdigest(),'preserved':'Original binary prefix, all nonhair nodes, skin, animation, materials and scene metadata; hair_messy primitives replaced only.'}
(ROOT/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
