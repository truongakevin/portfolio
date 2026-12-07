"""Compare reference, prior revision and changed head with an identical crop."""
from pathlib import Path
import argparse
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('--before-label',default='Before, version 6');p.add_argument('--after-label',default='After, version 7');p.add_argument('--prefix',default='color');p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--assets',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
for view,roi in [('front',(100,20,680,550)),('three',(90,20,660,550))]:
 w,h=roi[2]-roi[0],roi[3]-roi[1];o=Image.new('RGB',(w*3,h+45),'#e5dfda');dr=ImageDraw.Draw(o)
 for i,(label,path) in enumerate([('Reference',a.assets/f'reference-{view}.png'),(a.before_label,a.before/f'model-{view}.png'),(a.after_label,a.after/f'model-{view}.png')]):
  im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,'#e5dfda');bg.alpha_composite(im);o.paste(bg.crop(roi),(i*w,45));dr.text((i*w+14,10),label,font=f,fill='#222')
 o.save(a.output/f'{a.prefix}-closeup-{view}.jpg',quality=95)
# Full-figure sheets make clothing colors visible without overlay blending.
for view in ['front','three']:
 ref=Image.open(a.assets/f'reference-{view}.png').convert('RGBA');w,h=ref.size
 o=Image.new('RGB',(w*3,h+45),'#e5dfda');dr=ImageDraw.Draw(o)
 for i,(label,path) in enumerate([('Reference',a.assets/f'reference-{view}.png'),(a.before_label,a.before/f'model-{view}.png'),(a.after_label,a.after/f'model-{view}.png')]):
  im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,'#e5dfda');bg.alpha_composite(im);o.paste(bg.convert('RGB'),(i*w,45));dr.text((i*w+14,10),label,font=f,fill='#222')
 o.save(a.output/f'color-sheet-{view}.jpg',quality=94)
