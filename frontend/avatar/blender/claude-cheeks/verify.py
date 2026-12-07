"""Check cheek-width edit integrity without permitting changes to the outfit or rig."""
from pathlib import Path
import argparse,importlib.util,json,hashlib,copy
import numpy as np
spec=importlib.util.spec_from_file_location('glb_merge',Path(__file__).resolve().parents[1]/'claude-triangle/merge.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);a=p.parse_args();d,b=mod.read(a.before);nd,nb=mod.read(a.after);expected=copy.deepcopy(d);rebuilt=bytearray(b);changed=[]
for i,ac in enumerate(d['accessors']):
 if 'bufferView'not in ac:continue
 st,en=mod.span(d,i)
 if b[st:en]!=nb[st:en]:
  assert i in [51,52],('Unexpected protected accessor edit',i);changed.append(i);rebuilt[st:en]=nb[st:en];expected['accessors'][i]=nd['accessors'][i]
  vals=np.frombuffer(nb,dtype='<f4',offset=st,count=ac['count']*3).reshape(-1,3);assert np.isfinite(vals).all()
  if i==52:assert np.max(abs(np.linalg.norm(vals,axis=1)-1))<.002
assert nb==rebuilt,'Binary edit outside allowed cheek position/normal accessors';assert nd==expected,'Rig, scene, morph metadata or topology changed'

from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def readarr(doc,binary,i):
 ac=doc['accessors'][i];st,en=mod.span(doc,i);return np.frombuffer(binary,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[ac['componentType']],offset=st,count=(en-st)//{5126:4,5123:2,5125:4}[ac['componentType']])
node=next(n for n in d['nodes'] if n.get('name')=='body_head');pr=d['meshes'][node['mesh']]['primitives'][0];pi=pr['attributes']['POSITION'];p0=readarr(d,b,pi).reshape(-1,3);p1=readarr(nd,nb,pi).reshape(-1,3);assert np.array_equal(p0[:,1:],p1[:,1:]),'Height or depth changed'
tri=readarr(d,b,pr['indices']).reshape(-1,3);rr=tri[:,[0,1,1,2,2,0]].ravel();cc=tri[:,[1,0,2,1,0,2]].ravel();_,labels=connected_components(coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(len(p0),len(p0))),directed=False);assert np.array_equal(p0[labels!=0],p1[labels!=0]),'Ears changed'

report={'before_sha256':hashlib.sha256(a.before.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(a.after.read_bytes()).hexdigest(),'changed_accessors':changed,'protected':'Head height/depth, ears, neck, all clothing, material palette, hair, facial expression meshes and morphs, hands, shoes, rig, nodes, UVs, skinning weights, indices, animation samplers and keys are byte-exact.'};a.after.with_suffix('.cheek-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
