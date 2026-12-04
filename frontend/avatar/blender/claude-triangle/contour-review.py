"""Create contour-only and outer-silhouette difference views for a frozen revision."""
import json
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[2]/'public/claude-compare';d=json.load(open(P/'data.json'));font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20);sheet=Image.new('RGB',(1536,1216),'white')
def mask(points,size):
 m=np.zeros((size[1],size[0]),np.uint8);cv2.fillPoly(m,[np.asarray(points,np.int32)],1);return m
for view,q in d['views'].items():
 for version,state in [('after',q),('before',q['before'])]:
  size=q['size'];r=mask(state['contours']['reference'],size);m=mask(state['contours']['model'],size);diff=np.full((size[1],size[0],3),255,np.uint8);diff[(r&m)>0]=[239,239,239];diff[(r>0)&(m==0)]=[248,147,184];diff[(m>0)&(r==0)]=[112,199,240];path=f'assets/difference-{version}-{view}.png';Image.fromarray(diff).save(P/path);state['difference']=path
  clean=Image.new('RGB',tuple(size),'white');draw=ImageDraw.Draw(clean)
  for kind,color in [('reference','#e3287b'),('model','#0096db')]:
   pts=state['contours'][kind];draw.line([tuple(x)for x in pts+[pts[0]]],fill=color,width=3)
   for g in state['internal'].values():draw.line([tuple(x)for x in g[kind]],fill=color,width=3)
  clean.save(P/f'assets/contours-{version}-{view}.png')
  if version=='after'and view in ['front','three']:
   x=0 if view=='front' else 768;sheet.paste(clean,(x,42));ImageDraw.Draw(sheet).text((x+15,10),'Front'if view=='front'else'Three-quarter',font=font,fill='#222')
  if version=='after':
   widths=clean.copy();dw=ImageDraw.Draw(widths)
   for row in q['width_samples']:
    y=row['row'];dw.line([(5,y),(size[0]-5,y)],fill='#aeb5bd',width=1);dw.text((8,y-22),f"{row['width_px']['reference']:.0f} / {row['width_px']['model']:.0f} px",font=font,fill='#333')
   widths.save(P/f'assets/width-review-{view}.png')
ImageDraw.Draw(sheet).text((15,1180),'Pink: reference   Blue: current Codex revision   Inner guides: approximate, +/-10 px',font=font,fill='#333');sheet.save(P/'assets/current-contour-review.png')
d['method']['difference']='Difference fill compares outer silhouettes only: pink is reference-only area; blue is model-only area; gray is overlap. Inner lines are manual shaded-edge guides, not an automatic interior segmentation.'
(P/'data.json').write_text(json.dumps(d,separators=(',',':')));print('Built contour and silhouette-difference images for',d['revision']['id'])
