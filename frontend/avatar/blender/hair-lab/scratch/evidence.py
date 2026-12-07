"""Plot manually traced and actually projected constructed clump boundaries.
These are construction boundaries, including occluded edges, not visible contours.
"""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
r=Path('/tmp/hair-lab-scratch');report=json.load(open(r/'candidate.json'));refs=Path(__file__).resolve().parents[3]/'public/claude-compare/assets';font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',18);roi=(90,20,680,550);w,h=590,530
for view in ['front','three']:
 ref=Image.open(refs/f'reference-{view}.png').convert('RGBA');mo=Image.open(r/f'aligned/model-{view}.png').convert('RGBA');bg=Image.new('RGBA',mo.size,'#e5dfda');bg.alpha_composite(mo);model=bg.convert('RGB');reference=ref.convert('RGB');overlay=Image.blend(reference,model,.5);panels=[reference,model,overlay]
 for panel,kind in [(panels[0],'reference_boundaries'),(panels[1],'projected_boundaries')]:
  dr=ImageDraw.Draw(panel)
  for q in report['trace_fit']:
   if q['name']not in ['main_sweep','left_lower_fringe','right_crown_lower_edge']:continue
   pts=[tuple(x)for x in q[kind][view]];dr.line(pts+[pts[0]],fill='#e3287b'if kind=='reference_boundaries'else'#0096db',width=2)
 dr=ImageDraw.Draw(panels[2])
 for q in report['trace_fit']:
  if q['name']!='main_sweep':continue
  for kind,col in [('reference_boundaries','#e3287b'),('projected_boundaries','#0096db')]:
   pts=[tuple(x)for x in q[kind][view]];dr.line(pts+[pts[0]],fill=col,width=2)
 out=Image.new('RGB',(w*3,h+80),'#e5dfda');draw=ImageDraw.Draw(out)
 for i,label in enumerate(['Reference, manual traces','Scratch, projected boundaries','50% image overlay']):out.paste(panels[i].crop(roi),(i*w,40));draw.text((i*w+10,10),label,font=font,fill='#222')
 draw.text((10,h+48),'Pink: manual guides (+/-12px). Blue: constructed edges, including occluded portions. Same frozen cameras.',font=font,fill='#333');out.save(r/f'trace-evidence-{view}.jpg',quality=95)
