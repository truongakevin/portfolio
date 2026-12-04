exec(open(__file__.replace('apply.py','common.py')).read())
import io
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
assert hashlib.sha256(raw).hexdigest()=='10b6388bd93e4b53ab32c652a4f418478994176a2091f3af302cefa3b75830c6','This frozen method test requires v18 input'
assert 0.8<=args.factor<=1
bv=j['bufferViews'][j['images'][0]['bufferView']];px=np.array(Image.open(io.BytesIO(bytes(b[bv['byteOffset']:bv['byteOffset']+bv['byteLength']]))).convert('RGB'))/255;px=np.where(px<=.04045,px/12.92,((px+.055)/1.055)**2.4)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
report=[];protected=[k for k,n in enumerate(skin['joints'])if nodes[n].get('name')in ['head','neck']]
for mesh in j['meshes']:
 for pr in mesh['primitives']:
  material=pr.get('material');at=pr['attributes']
  if material in [6,9]:
   # Separate cloth/pocket-opening meshes have no source vertex-color attribute.
   # Add a constant multiplier, leaving base color material and geometry unchanged.
   count=j['accessors'][at['POSITION']]['count'];data=np.full((count,3),args.factor,dtype='<f4').tobytes();b+=b'\0'*((-len(b))%4);offset=len(b);b+=data;j['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(data),'target':34962});j['accessors'].append({'bufferView':len(j['bufferViews'])-1,'componentType':5126,'count':count,'type':'VEC3'});at['COLOR_0']=len(j['accessors'])-1;report.append({'mesh':mesh['name'],'material':material,'new_uniform_COLOR_0':args.factor,'vertices':count});continue
  if material not in [0,4]:continue
  v=acc(at['POSITION']);uv=acc(at['TEXCOORD_0']);col=acc(at['COLOR_0']);ids=acc(at['JOINTS_0']);w=acc(at['WEIGHTS_0']);M=(bones[ids]*w[:,:,None,None]).sum(1);posed=np.einsum('nij,nj->ni',M[:,:3,:3],v)+M[:,:3,3];tx=np.array([map_coordinates(px[:,:,k],np.array([uv[:,1]*(len(px)-1),uv[:,0]*(px.shape[1]-1)]),order=1,mode='nearest')for k in range(3)]).T;eff=tx*col[:,:3];lum=eff.mean(1);chroma=np.ptp(eff,axis=1);hp=(w*np.isin(ids,protected)).sum(1)
  region=smooth(1.27,1.34,posed[:,1])*(1-smooth(2.48,2.56,posed[:,1]))*(1-smooth(.2,.6,hp));neutral=(1-smooth(.025,.07,chroma));gray=smooth(.10,.16,lum)*(1-smooth(.23,.33,lum));mask=region*neutral*gray
  # Diffuse only uncertain transitions. Fully gray fabric stays at exactly1,
  # protected skin/tee/zipper/dark areas stay exactly0.
  sure=(mask>.999);protect=(region<.001)|(chroma>.075)|(lum<.08)|(lum>.4);confidence=np.where(sure|protect,1e5,1.);target=mask.copy();target[sure]=1;target[protect]=0;faces=acc(pr['indices']).ravel().reshape(-1,3);edges=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]);edges=np.r_[edges,edges[:,::-1]];W=coo_matrix((np.ones(len(edges)),(edges[:,0],edges[:,1])),shape=(len(v),len(v))).tocsr();W.data[:]=1;L=diags(np.asarray(W.sum(1)).ravel())-W;weight=np.clip(spsolve(diags(confidence)+2*L,confidence*target),0,1);weight[protect]=0;weight[sure]=1;old=col.copy();col[:,:3]*=1-(1-args.factor)*weight[:,None]
  uvuniform=np.linalg.norm(uv-uv[0],axis=1)<1e-5
  report.append({'mesh':mesh['name'],'material':material,'vertices':len(v),'changed':int((weight>1e-5).sum()),'full_gray_factor_vertices':int(sure.sum()),'protected_vertices':int(protect.sum()),'effective_gray_mean_before':eff[sure].mean(0).tolist(),'effective_gray_mean_after':(tx*col[:,:3])[sure].mean(0).tolist(),'mean_weight':float(weight.mean())})
b+=b'\0'*((-len(b))%4);j['buffers'][0]['byteLength']=len(b);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b;args.output.write_bytes(out);args.output.with_suffix('.json').write_text(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(out).hexdigest(),'linear_COLOR_0_multiplier':args.factor,'texture_unchanged':True,'changes':report},indent=2));print(report)
