from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,json,hashlib
P=Path(__file__).parent;font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20);data={'before_sha256':hashlib.sha256((P/'before.glb').read_bytes()).hexdigest(),'after_sha256':hashlib.sha256((P/'candidate.glb').read_bytes()).hexdigest(),'camera':'Same front0/0, three-30/6 and side90/0 orthographic4.48415, resolution768x1152, idle1. No image re-alignment.','observed':'One-sided depth fill of the concave torso-side channel; existing natural sleeve crease remains. Hood geometry above posed y2.02 is outside field support.'}
assert json.loads((P/'candidate-render-provenance.json').read_text())['sha256']==data['after_sha256']
for view in ['front','three','side']:
 before=Image.open(P/f'before-{view}.png').convert('RGBA');after=Image.open(P/f'candidate-{view}.png').convert('RGBA');box=(185,520,600,790)if view!='side'else(240,520,580,790);w,h=box[2]-box[0],box[3]-box[1];out=Image.new('RGB',(w*2,h+38),'#e5dfda');dr=ImageDraw.Draw(out)
 for i,(name,im)in enumerate([('Before',before),('After',after)]):
  bg=Image.new('RGBA',im.size,'#e5dfda');bg.alpha_composite(im);out.paste(bg.crop(box).convert('RGB'),(w*i,38));dr.text((w*i+12,9),name,font=font,fill='#222222')
 out.save(P/f'before-after-{view}.jpg',quality=95)
 if view=='front':data['front_silhouette_changed_pixels_alpha127']=int(np.count_nonzero((np.array(before)[:,:,3]>127)!=(np.array(after)[:,:,3]>127)))
w,h=768,768;out=Image.new('RGB',(w*2,h+38),'#e5dfda');dr=ImageDraw.Draw(out)
for i,name in enumerate(['before','candidate']):
 im=Image.open(P/f'clay-{name}.png').convert('RGBA');bg=Image.new('RGBA',im.size,'#e5dfda');bg.alpha_composite(im);out.paste(bg.convert('RGB'),(w*i,38));dr.text((w*i+12,9),'Before clay'if i==0 else'After clay',font=font,fill='#222222')
out.save(P/'before-after-clay.jpg',quality=95);(P/'comparison.json').write_text(json.dumps(data,indent=2));print(data)
