"""Keep Kevin's four selected hair comparisons. Original assets remain archived."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[2]/'public/claude-compare/hair-lab';assets=root/'assets';p=root/'data.json';d=json.loads(p.read_text());roi=tuple(d['crop']['pixel_box']);bg='#e5dfda'
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
bald={'label':'Bald','note':'V9 head with hair hidden, same frozen registration','views':{}}
for view in ['front','three']:
 src=Path('/tmp/claude-skull/bald-aligned')/f'model-{view}.png';im=Image.open(src).convert('RGBA');base=Image.new('RGBA',im.size,bg);base.alpha_composite(im);im=base.crop(roi).convert('RGB');im.save(assets/f'bald-{view}.png');ref=Image.open(assets/f'reference-{view}.png').convert('RGB');Image.blend(ref,im,.5).save(assets/f'overlay-bald-{view}.jpg',quality=94)
 bald['views'][view]={'model':f'assets/bald-{view}.png','overlay':f'assets/overlay-bald-{view}.jpg','source_registered_model_sha256':hashlib.sha256(src.read_bytes()).hexdigest()}
d['styles']={'bald':bald,**{k:d['styles'][k]for k in ['volume','curves','v9']}};d['default_style']='volume';p.write_text(json.dumps(d,indent=2))
for view in ['front','three']:
 for kind in ['models','overlays']:
  panels=[('Reference',Image.open(assets/f'reference-{view}.png').convert('RGB'))]
  for q in d['styles'].values():panels.append((q['label'],Image.open(root/q['views'][view]['model'if kind=='models'else'overlay']).convert('RGB')))
  w,h=panels[0][1].size;sheet=Image.new('RGB',(w*3,(h+42)*2),bg);dr=ImageDraw.Draw(sheet)
  for i,(label,im)in enumerate(panels):x=i%3*w;y=i//3*(h+42);sheet.paste(im,(x,y+42));dr.text((x+12,y+9),label,font=font,fill='#282621')
  sheet.save(assets/f'all-{kind}-{view}.jpg',quality=94)
