from pathlib import Path
import json,struct,hashlib,numpy as np
from PIL import Image
P=Path(__file__).parent;S=P.parents[1]/'four-fit-v18'
def load(p):
 r=p.read_bytes();n=struct.unpack_from('<I',r,12)[0];return json.loads(r[20:20+n]),np.frombuffer(r[28+n:],np.uint8)
source=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/models/kevin.glb');a,ab=load(source);results={}
for name in ['mild','candidate']:
 b,bb=load(P/(name+'.glb'));allowed=np.zeros(len(ab),bool)
 for m in a['meshes']:
  for pr in m['primitives']:
   if pr.get('material') in [0,4]:
    ac=a['accessors'][pr['attributes']['COLOR_0']];bv=a['bufferViews'][ac['bufferView']];start=bv.get('byteOffset',0)+ac.get('byteOffset',0);allowed[start:start+ac['count']*12]=True
 assert np.array_equal(ab[~allowed],bb[:len(ab)][~allowed]);assert a['materials']==b['materials']and a['images']==b['images']and a['textures']==b['textures']and a['nodes']==b['nodes']and a['skins']==b['skins']and a['animations']==b['animations'];assert a['accessors']==b['accessors'][:len(a['accessors'])]
 for ma,mb in zip(a['meshes'],b['meshes']):
  for pa,pb in zip(ma['primitives'],mb['primitives']):
   if pa.get('material')not in[6,9]:assert pa==pb
   else:
    q=json.loads(json.dumps(pb));q['attributes'].pop('COLOR_0');assert pa==q
 alpha={}
 for view in (['front','three']if name=='mild'else['front','three','back','tpose']):
  x=np.array(Image.open(S/f'after-{view}.png'))[:,:,3];y=np.array(Image.open(P/f'{name}-{view}.png'))[:,:,3];alpha[view]=int(np.count_nonzero(x!=y));assert alpha[view]==0
 results[name]={'sha256':hashlib.sha256((P/(name+'.glb')).read_bytes()).hexdigest(),'only_existing_COLOR_0_and_appended_pocket_COLOR_0_bytes_changed':True,'all_original_noncolor_buffers_identical':True,'materials_textures_images_nodes_skins_animation_json_identical':True,'original_accessors_identical':True,'new_COLOR_0_attributes_materials':[6,9],'rendered_alpha_differing_pixels':alpha}
report={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'results':results,'appearance_scope':'linear RGB vertex-color multipliers only; no geometry, normal, UV, rig, morph, animation or texture edits'};(P/'verification.json').write_text(json.dumps(report,indent=2));print(report)
