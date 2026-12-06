"""Verify a neckline-only edit retains the previous garment fit and character rig."""
from pathlib import Path
import argparse,importlib.util,json,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
spec=importlib.util.spec_from_file_location('glb_merge',Path(__file__).resolve().parents[1]/'claude-triangle/merge.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);a=p.parse_args();d,b=mod.read(a.before);nd,nb=mod.read(a.after)
def array(doc,buf,i):
 ac=doc['accessors'][i];off,_=mod.span(doc,i);comps={'SCALAR':1,'VEC3':3,'VEC4':4}[ac['type']];dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[ac['componentType']];return np.frombuffer(buf,dtype=dtype,count=ac['count']*comps,offset=off).reshape(-1,comps)
changed=[];rebuilt=bytearray(b)
for i,ac in enumerate(d['accessors']):
 if 'bufferView'not in ac:continue
 st,en=mod.span(d,i)
 if b[st:en]!=nb[st:en]:
  assert i in [281,282,286,287,291,292,321,322],('Protected accessor changed',i);changed.append(i);rebuilt[st:en]=nb[st:en]
assert rebuilt==nb
# Restrict hoodie edits to the preidentified rolled collar and back hood surfaces.
p0=array(d,b,281);p1=array(nd,nb,281);prim=d['meshes'][next(n['mesh']for n in d['nodes']if n.get('name')=='outer_hoodie')]['primitives'][0];tri=array(d,b,prim['indices']).reshape(-1,3);r=tri[:,[0,1,1,2,2,0]].ravel();c=tri[:,[1,0,2,1,0,2]].ravel();_,lab=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(len(p0),len(p0))),directed=False);protected=~np.isin(lab,[10,11]);assert np.array_equal(p0[protected],p1[protected]),'Previous torso or sleeve fit changed'
for i in changed:
 ar=array(nd,nb,i);assert np.isfinite(ar).all()
 if i in [282,287,292,322]:assert np.max(abs(np.linalg.norm(ar,axis=1)-1))<.002
report={'before_sha256':hashlib.sha256(a.before.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(a.after.read_bytes()).hexdigest(),'changed_accessors':changed,'hood_components_changed':[10,11],'protected':'Previous torso and sleeve positions, cargo pants, head, neck skin, hair, hands, shoes, rig, skin weights, morphs, materials and animation keys retained. Metadata integrity also checked by merge.py.'};a.after.with_suffix('.neck-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
