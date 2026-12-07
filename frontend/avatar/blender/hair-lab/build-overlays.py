"""Build fixed-pixel head overlays for registered hair approaches.

No model or reference fitting occurs here. Model PNGs must already be registered
with the shared frozen fixture. Add another approach with
--style improved:Improved:/path/to/aligned-model-images.
"""
from pathlib import Path
import argparse,hashlib,json
from PIL import Image,ImageDraw,ImageFont

ap=argparse.ArgumentParser()
ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]/'public/claude-compare')
ap.add_argument('--style',action='append',default=[],help='key:label:aligned-directory; replaces matching default key')
a=ap.parse_args();out=a.root/'hair-lab';assets=out/'assets';assets.mkdir(exist_ok=True,parents=True)
previous=json.loads((out/'data.json').read_text())if(out/'data.json').exists()else{}
styles={
 'v9':('V9 original',Path('/tmp/claude-hair-v10/baseline'),Path('/tmp/claude-skull/final.glb')),
 'v10':('V10 experiment',Path('/tmp/claude-hair-v10/final-aligned'),Path('/tmp/claude-hair-v10/final-hats.glb')),
 'shell':('Sculpted shell',Path('/tmp/hair-lab-shell/aligned'),Path('/tmp/hair-lab-shell/candidate.glb')),
 'curves':('Curve clumps',Path('/tmp/hair-lab-curves/aligned'),Path('/tmp/hair-lab-curves/candidate.glb')),
 'reshape':('Reshaped V9',Path('/tmp/hair-lab-reshape/aligned'),Path('/tmp/hair-lab-reshape/candidate.glb')),
}
for spec in a.style:
 key,label,path=spec.split(':',2);source=Path(path).parent/'candidate.glb';styles[key]=(label,Path(path),source if source.exists()else None)
roi=(90,20,680,550);bg='#e5dfda';font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def crop(path):
 im=Image.open(path).convert('RGBA');assert im.size==(768,1152),(path,im.size)
 b=Image.new('RGBA',im.size,bg);b.alpha_composite(im);return b.crop(roi).convert('RGB')
data={'default_style':'v9','views':{},'styles':{},'crop':{'source_size':[768,1152],'pixel_box':list(roi),'operation':'Identical integer-pixel crop for every reference and model. No fitting, translation, rotation or rescaling.'},'method':'All model images use the same frozen camera, world normalization and body registration. The original front and three-quarter reference pixels stay unchanged. These are rendered-image overlays, not extracted hair-only contours. Compare clump shape, fringe, gaps and volume visually; overall head alignment also includes the shared face and ears.'}
if previous.get('default_style')in styles:data['default_style']=previous['default_style']
for key,(label,path,glb)in styles.items():
 data['styles'][key]={'label':label,'source_glb_sha256':sha(glb)if glb and glb.exists()else None,'views':{}}
 for field in ['note','back_review']:
  if field in previous.get('styles',{}).get(key,{}):data['styles'][key][field]=previous['styles'][key][field]
for view in ['front','three']:
 refpath=a.root/'assets'/f'reference-{view}.png';ref=crop(refpath);ref.save(assets/f'reference-{view}.png')
 data['views'][view]={'label':'Front'if view=='front'else'¾ view','reference':f'assets/reference-{view}.png','source_reference_sha256':sha(refpath)}
 panels=[('Reference',ref)];models=[]
 for key,(label,path,glb)in styles.items():
  src=path/f'model-{view}.png';im=crop(src);im.save(assets/f'{key}-{view}.png');overlay=Image.blend(ref,im,.5);overlay.save(assets/f'overlay-{key}-{view}.jpg',quality=94)
  data['styles'][key]['views'][view]={'model':f'assets/{key}-{view}.png','overlay':f'assets/overlay-{key}-{view}.jpg','source_registered_model_sha256':sha(src)}
  panels.append((label+' · 50% overlay',overlay));models.append((label,im))
 w,h=ref.size;cols=3;rows=(len(panels)+cols-1)//cols
 sheet=Image.new('RGB',(cols*w,rows*(h+42)),bg);dr=ImageDraw.Draw(sheet)
 for i,(label,im)in enumerate(panels):
  x=(i%cols)*w;y=(i//cols)*(h+42);sheet.paste(im,(x,y+42));dr.text((x+12,y+9),label,font=font,fill='#282621')
 sheet.save(assets/f'all-overlays-{view}.jpg',quality=94)
 # A second sheet preserves every approach at full opacity for clump inspection.
 panels=[('Reference',ref)]+models;sheet=Image.new('RGB',(cols*w,rows*(h+42)),bg);dr=ImageDraw.Draw(sheet)
 for i,(label,im)in enumerate(panels):
  x=(i%cols)*w;y=(i//cols)*(h+42);sheet.paste(im,(x,y+42));dr.text((x+12,y+9),label,font=font,fill='#282621')
 sheet.save(assets/f'all-models-{view}.jpg',quality=94)
(out/'data.json').write_text(json.dumps(data,indent=2));print(json.dumps({'styles':list(styles),'views':list(data['views']),'crop':roi,'output':str(out)},indent=2))
