"""Make source.glb from an Avatar studio export: python3 trim_source.py EXPORT.glb

Keeps every outfit, face and accessory, and only the hairstyles the studio offers.
Works on the glTF directly, so the kept geometry is byte-for-byte unchanged.
"""
import json,struct,sys
from pathlib import Path
HAIR={'lab_volume','lab_curves','messy'}
raw=Path(sys.argv[1]).read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);data=raw[28+n:]
drop={i for i,node in enumerate(d['nodes'])if node.get('extras',{}).get('mk_slot')=='hair'and node['extras'].get('mk_variant')not in HAIR}
assert HAIR<={node.get('extras',{}).get('mk_variant')for node in d['nodes']},'a studio hairstyle is missing'
for i in drop:
 for key in ('mesh','skin'):d['nodes'][i].pop(key,None)
 d['nodes'][i].pop('extras',None)
# The room has its own clips.
d.pop('animations',None)
# Keep only what the remaining meshes and skins still point at.
used_meshes=sorted({node['mesh']for node in d['nodes']if'mesh'in node})
d['meshes']=[d['meshes'][i]for i in used_meshes]
for node in d['nodes']:
 if'mesh'in node:node['mesh']=used_meshes.index(node['mesh'])
holders=[]
for mesh in d['meshes']:
 for p in mesh['primitives']:
  holders+=[(p['attributes'],k)for k in p['attributes']]+([(p,'indices')]if'indices'in p else[])
  for target in p.get('targets',[]):holders+=[(target,k)for k in target]
holders+=[(skin,'inverseBindMatrices')for skin in d.get('skins',[])if'inverseBindMatrices'in skin]
assert not d.get('images')
used=sorted({h[k]for h,k in holders});d['accessors']=[d['accessors'][i]for i in used]
for h,k in holders:h[k]=used.index(h[k])
# Morph targets may be sparse, which point at views of their own.
pointers=[x for a in d['accessors']for x in (a,a.get('sparse',{}).get('indices'),a.get('sparse',{}).get('values'))if x and'bufferView'in x]
views=sorted({x['bufferView']for x in pointers});blob=bytearray();kept=[]
for i in views:
 view=dict(d['bufferViews'][i]);start=view.get('byteOffset',0)
 blob.extend(b'\0'*(-len(blob)%4));view['byteOffset']=len(blob);blob.extend(data[start:start+view['byteLength']]);kept.append(view)
for x in pointers:x['bufferView']=views.index(x['bufferView'])
d['bufferViews']=kept;blob.extend(b'\0'*(-len(blob)%4));d['buffers']=[{'byteLength':len(blob)}]
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
body=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(blob),0x004e4942)+blob
out=Path(__file__).resolve().with_name('source.glb');out.write_bytes(struct.pack('<4sII',b'glTF',2,len(body)+12)+body)
print(out,out.stat().st_size,'dropped hair',len(drop))
