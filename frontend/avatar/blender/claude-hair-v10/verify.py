"""Check messy hair edit integrity without permitting changes to the outfit or rig."""
from pathlib import Path
import argparse,importlib.util,json,hashlib,copy
import numpy as np
spec=importlib.util.spec_from_file_location('glb_merge',Path(__file__).resolve().parents[1]/'claude-triangle/merge.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);a=p.parse_args();d,b=mod.read(a.before);nd,nb=mod.read(a.after);allowed=set();normal_ids=set()
for node in d['nodes']:
 if node.get('name') in ['hair_messy']:
  for prim in d['meshes'][node['mesh']]['primitives']:
   for key in ['POSITION','NORMAL']:
    if key in prim['attributes']:allowed.add(prim['attributes'][key])
   if 'NORMAL' in prim['attributes']:normal_ids.add(prim['attributes']['NORMAL'])
expected=copy.deepcopy(d);rebuilt=bytearray(b);changed=[]
for i,ac in enumerate(d['accessors']):
 if 'bufferView'not in ac:continue
 st,en=mod.span(d,i)
 if b[st:en]!=nb[st:en]:
  assert i in allowed,('Unexpected protected accessor edit',i);changed.append(i);rebuilt[st:en]=nb[st:en];expected['accessors'][i]=nd['accessors'][i]
  vals=np.frombuffer(nb,dtype='<f4',offset=st,count=ac['count']*3).reshape(-1,3);assert np.isfinite(vals).all()
  if i in normal_ids:assert np.max(abs(np.linalg.norm(vals,axis=1)-1))<.002
assert nb==rebuilt,'Binary edit outside allowed messy hair accessors';assert nd==expected,'Rig, scene, morph metadata or topology changed'
report={'before_sha256':hashlib.sha256(a.before.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(a.after.read_bytes()).hexdigest(),'changed_accessors':changed,'protected':'Head, ears, skin shading, all clothing, neck, alternative hair styles, facial expression meshes and morphs, hands, shoes, rig, nodes, UVs, skinning weights, indices, animation samplers and keys are byte-exact.'};a.after.with_suffix('.hair-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
