"""Same-camera reference/before/after close-ups without image warping."""
from pathlib import Path
import argparse
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--assets',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',24)
for view,roi in [('front',(205,420,565,665)),('three',(180,415,570,670))]:
 panel_w=(roi[2]-roi[0])*2;panel_h=(roi[3]-roi[1])*2;out=Image.new('RGB',(panel_w*3,panel_h+50),'#e5dfda');draw=ImageDraw.Draw(out)
 for i,(label,path) in enumerate([('Reference',a.assets/f'reference-{view}.png'),('Before, version 2',a.before/f'model-{view}.png'),('After, version 3',a.after/f'model-{view}.png')]):
  im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,'#e5dfda');bg.alpha_composite(im);crop=bg.crop(roi).resize((panel_w,panel_h),Image.Resampling.LANCZOS);out.paste(crop,(i*panel_w,50));draw.text((i*panel_w+15,12),label,font=font,fill='#222')
 out.save(a.output/f'neck-closeup-{view}.jpg',quality=95)
