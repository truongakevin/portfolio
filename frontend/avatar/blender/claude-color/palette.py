"""Apply reference-directed palette changes, preserving every GLB binary byte."""
from pathlib import Path
import argparse,copy,json,struct,hashlib
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
raw=a.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);before=copy.deepcopy(doc);tail=raw[20+jl:]
# Values are authored as sRGB palette chips, then encoded in glTF linear light.
palette={'MK_Skin':'#f6ad8b','MK_Hair':'#2c2928','MK_Hoodie':'#5a565b','MK_Pants':'#191718','MK_Shirt':'#f1eeee','MK_ShoeSole':'#f1eded','MK_Laces':'#f3f0ef'}
def linear(h):
 x=[int(h[i:i+2],16)/255 for i in [1,3,5]]
 return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in x]
changes={}
for i,m in enumerate(doc['materials']):
 name=m.get('name')
 if name not in palette:continue
 p=m.setdefault('pbrMetallicRoughness',{});old=copy.deepcopy(p);p['baseColorFactor']=linear(palette[name])+[p.get('baseColorFactor',[1,1,1,1])[3]]
 if name=='MK_Hair':p['roughnessFactor']=.95
 changes[name]={'srgb':palette[name],'before':old,'after':copy.deepcopy(p)}
js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+tail;out=struct.pack('<4sII',b'glTF',2,12+len(chunks))+chunks;a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_bytes(out)
expected=copy.deepcopy(before)
for i,m in enumerate(doc['materials']):
 if m.get('name') in palette:expected['materials'][i]['pbrMetallicRoughness']=m['pbrMetallicRoughness']
assert doc==expected
n=struct.unpack_from('<I',out,12)[0];assert out[20+n:]==tail
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),'changes':changes,'invariants':'GLB binary chunk byte-exact. Geometry, normals, UVs, skinning, rig, animation keys, facial morphs, scene and customization metadata unchanged. Only listed material PBR factors change.'};a.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
