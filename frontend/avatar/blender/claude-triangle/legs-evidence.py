"""Render evidence uses the exact pre-edit image/camera transforms, never refits."""
import argparse,json
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw
ap=argparse.ArgumentParser();ap.add_argument('--render-dir',type=Path,required=True);a=ap.parse_args()
pub=Path(__file__).resolve().parents[2]/'public/claude-compare';d=json.load(open(pub/'data.json'));old=json.load(open(pub/'assets/render-provenance.json'));align=json.load(open(pub/'assets/alignment.json'));report={}
for v in ['front','three']:
 im=Image.open(a.render_dir/f'raw-{v}.png').convert('RGBA')
 if v=='front':
  ini=old['views'][v]['registration'];first=np.array([[ini['uniform_scale'],0,ini['translate'][0]],[0,ini['uniform_scale'],ini['translate'][1]],[0,0,1]]);second=np.vstack([align[v]['matrix'],[0,0,1]]);matrix=(second@first)[:2]
 else:matrix=np.array(align[v]['total_raw_to_aligned_matrix'])
 arr=cv2.warpAffine(np.array(im),matrix,(768,1152),flags=cv2.INTER_CUBIC);after=Image.fromarray(arr);after.save(a.render_dir/f'aligned-{v}.png');ref=Image.open(pub/f'assets/reference-{v}.png').convert('RGBA');base=Image.open(pub/f'assets/model-{v}.png').convert('RGBA');sheet=Image.new('RGB',(1536,1152),'#e5dfda')
 for i,mod in enumerate([base,after]):
  bg=Image.new('RGBA',(768,1152),'#e5dfda');bg.alpha_composite(mod);ov=Image.blend(ref,bg,.5).convert('RGB');draw=ImageDraw.Draw(ov);draw.line([tuple(x) for x in d['views'][v]['contours']['reference']],fill='#ef4385',width=2);cs,_=cv2.findContours((np.array(mod)[:,:,3]>127).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);draw.line([tuple(x) for x in max(cs,key=cv2.contourArea).reshape(-1,2)],fill='#159dd7',width=2);sheet.paste(ov,(i*768,0));ImageDraw.Draw(sheet).text((i*768+25,20),'BEFORE' if i==0 else 'AFTER',fill='#222')
 sheet.save(a.render_dir/f'before-after-{v}.jpg')
 rmask=np.zeros((1152,768),np.uint8);cv2.fillPoly(rmask,[np.array(d['views'][v]['contours']['reference'])],1);masks=[rmask,np.array(base)[:,:,3]>127,arr[:,:,3]>127];rows=[]
 for y in range(825,1001,25):
  spans=[]
  for m in masks:
   x=np.flatnonzero(m[y]);spans.append(int(x[-1]-x[0]))
  rows.append({'row':y,'reference':spans[0],'before':spans[1],'after':spans[2]})
 report[v]={'matrix':matrix.tolist(),'outer_span_px':rows}
(a.render_dir/'width-profile.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
