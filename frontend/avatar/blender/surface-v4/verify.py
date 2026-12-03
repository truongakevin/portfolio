import json,struct,hashlib
from pathlib import Path
P=Path(__file__).parent
def read(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
j,b=read(P.parent/'proportions-v3/candidate.glb');k,c=read(P/'candidate.glb');colors={p['attributes']['COLOR_0'] for m in j['meshes'] for p in m['primitives'] if 'COLOR_0'in p['attributes'] and p.get('material')in[0,4]}
def payload(j,b,i):
 a=j['accessors'][i];ids=([a['bufferView']] if 'bufferView' in a else [])+([a['sparse'][q]['bufferView'] for q in ['indices','values']] if 'sparse' in a else []);return [b[j['bufferViews'][q].get('byteOffset',0):j['bufferViews'][q].get('byteOffset',0)+j['bufferViews'][q]['byteLength']] for q in ids]
assert j['animations']==k['animations'];assert j['skins']==k['skins'];assert j['nodes']==k['nodes'];assert j['meshes']==k['meshes'];assert j['accessors']==k['accessors']
for i in range(len(j['accessors'])):
 if i not in colors and i not in {p['attributes']['NORMAL'] for m in j['meshes'] for p in m['primitives'] if p.get('material')in[0,1,4]}:assert payload(j,b,i)==payload(k,c,i),i
report={'all_noncolor_nonnormal_accessor_bytes_identical':True,'animation_definitions_identical':True,'skin_node_mesh_definitions_identical':True,'clips':[a['name'] for a in k['animations']],'candidate_sha256':hashlib.sha256((P/'candidate.glb').read_bytes()).hexdigest()};(P/'verification.json').write_text(json.dumps(report,indent=2));print(report)
from PIL import Image,ImageDraw
for view in ['front','three','side']:
 a=Image.open(P.parent/f'proportions-v3/exported-idle-{view}.png');b=Image.open(P/f'exported-idle-{view}.png');out=Image.new('RGB',(1280,750),'white');out.paste(a,(0,30));out.paste(b,(640,30));d=ImageDraw.Draw(out);d.text((10,8),'Frozen proportions baseline',fill='black');d.text((650,8),'Skin color + local normal cleanup',fill='black');out.save(P/f'comparison-{view}.jpg')
