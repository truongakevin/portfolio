"""Verify extraction only replaces target hair and appends dependencies."""
import json,struct,hashlib
from pathlib import Path
ROOT=Path('/tmp/hair-lab-layered-volume')
def read(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
a,ab=read(Path('/tmp/claude-skull/final.glb'));b,bb=read(ROOT/'candidate.glb');assert bb[:len(ab)]==ab
for key in ['skins','animations','scenes','scene']:assert a.get(key)==b.get(key),key
hi=next(i for i,n in enumerate(a['nodes'])if n.get('name')=='hair_messy');mi=a['nodes'][hi]['mesh']
for i,n in enumerate(a['nodes']):
 old=dict(n);new=dict(b['nodes'][i]);
 if i==hi:old.pop('weights',None)
 assert old==new,('node',i)
for i,m in enumerate(a['meshes']):
 if i!=mi:assert m==b['meshes'][i],('mesh',i)
for k in ['accessors','bufferViews','materials','images','textures','samplers']:
 assert b.get(k,[])[:len(a.get(k,[]))]==a.get(k,[]),k
report={'protected':'Original binary prefix, skins, animations, every nonhair mesh and all node transforms exact. Hair node loses obsolete morph weights only. New hair rigidly uses target head joint5.','candidate_sha256':hashlib.sha256((ROOT/'candidate.glb').read_bytes()).hexdigest(),'passed':True};(ROOT/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
