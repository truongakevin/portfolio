"""Combine disjoint garment accessor edits and verify protected avatar data."""
from pathlib import Path
import argparse,copy,json,struct,hashlib

def read(path):
 raw=Path(path).read_bytes();assert raw[:4]==b'glTF';ln,kind=struct.unpack_from('<II',raw,12);assert kind==0x4e4f534a
 doc=json.loads(raw[20:20+ln]);offset=20+ln;bn,bk=struct.unpack_from('<II',raw,offset);assert bk==0x004e4942
 return doc,bytearray(raw[offset+8:offset+8+bn])
def span(doc,i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];size={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[a['componentType']];comps={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];assert 'byteStride'not in v
 off=v.get('byteOffset',0)+a.get('byteOffset',0);return off,off+a['count']*comps*size

def write(path,doc,binary):
 body=json.dumps(doc,separators=(',',':')).encode();body+=b' '*(-len(body)%4);chunks=struct.pack('<II',len(body),0x4e4f534a)+body+struct.pack('<II',len(binary),0x004e4942)+binary;Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,12+len(chunks))+chunks)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--candidate',type=Path,action='append',required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--allow-node',action='append');a=ap.parse_args();base,bb=read(a.base);doc=copy.deepcopy(base);binary=bytearray(bb);used=set();report={}
 allowed={}
 for n in base['nodes']:
  if n.get('name')in (a.allow_node or ['outer_hoodie','pants_cargo','shirt_tee']):
   for p in base['meshes'][n['mesh']]['primitives']:
    for semantic in ['POSITION','NORMAL','TANGENT']:
     if semantic in p['attributes']:allowed[p['attributes'][semantic]]=n['name']+':'+semantic
 for candidate in a.candidate:
  cd,cb=read(candidate);assert len(cb)==len(bb);changed=[]
  for i in range(len(base['accessors'])):
   if 'bufferView' not in base['accessors'][i]:continue
   st,en=span(base,i)
   if bb[st:en]!=cb[st:en]:
    assert i in allowed,('Protected accessor changed',i);assert i not in used,('Overlapping edits',i);used.add(i);changed.append(i);binary[st:en]=cb[st:en];doc['accessors'][i]=copy.deepcopy(cd['accessors'][i])
  expected=copy.deepcopy(base)
  for i in changed:expected['accessors'][i]=cd['accessors'][i]
  assert cd==expected,'Metadata, topology, rig or animation structure changed'
  rebuilt=bytearray(bb)
  for i in changed:
   st,en=span(base,i);rebuilt[st:en]=cb[st:en]
  assert rebuilt==cb,'Binary edits outside allowed garment accessor spans'
  report[str(candidate)]={str(i):allowed[i] for i in changed}
 write(a.output,doc,binary)
 report['output_sha256']=hashlib.sha256(a.output.read_bytes()).hexdigest();report['allowed_nodes']=a.allow_node or ['outer_hoodie','pants_cargo','shirt_tee'];report['invariants']='All nodes, skins, bind matrices, animation keys, UVs, weights, morphs and topology unchanged. Binary edits restricted to the explicitly allowed geometry accessors.'
 a.output.with_suffix('.verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
