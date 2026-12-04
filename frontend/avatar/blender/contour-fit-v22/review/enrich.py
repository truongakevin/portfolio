"""Add tracked inner guides, width samples and four-view before/after sheets."""
from pathlib import Path
import json,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent;O=P/'compare';d=json.loads((O/'data.json').read_text());inner=json.loads((P/'inner.json').read_text())['guides'];font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',18)
def mask(pts,size):
 m=np.zeros((size[1],size[0]),np.uint8);cv2.fillPoly(m,[np.array(pts,np.int32)],1);return m

def distance(points,polyline):
 p=np.asarray(points,float);a=np.asarray(polyline[:-1],float);b=np.asarray(polyline[1:],float);v=b-a;t=np.clip(((p[:,None,:]-a)*v).sum(2)/np.maximum((v*v).sum(1),1e-8),0,1);e=np.linalg.norm(p[:,None,:]-(a+t[:,:,None]*v),axis=2);return float(e.min(1).mean())
summary=Image.new('RGB',(1800,2080),'#e5dfda');sd=ImageDraw.Draw(summary)
for vi,view in enumerate(['front','three','back','tpose']):
 q=d[view];size=tuple(q['size']);q['internal']=inner[view];q['note']='Pink: approved reference. Blue: actual model. Before is v18; After is v22. Camera, reference and scale are fixed.'+(' Back/T-pose target is an inferred design.' if view in ['back','tpose'] else '')
 for name,g in q['internal'].items():
  g['mean_point_to_reference_px']={v:round(distance(g[v],g['reference']),3) for v in ['before','after']} if len(g['reference'])>1 and g['before'] else {}
 ms={k:mask(pts,size)for k,pts in q['contours'].items()};refpts=np.asarray(q['contours']['reference']);top,bottom=refpts[:,1].min(),refpts[:,1].max();height=bottom-top
 q['width_samples']=[]
 for frac in [.42,.46,.50,.56,.62,.68,.76,.82,.88,.92]:
  y=int(top+height*frac);spans={}
  for k,m in ms.items():
   # Median over five neighboring rows to reduce single-pixel aliasing.
   widths=[]
   for yy in range(max(0,y-2),min(size[1],y+3)):
    xx=np.flatnonzero(m[yy]);widths.append(float(xx[-1]-xx[0]) if len(xx) else 0)
   spans[k]=round(float(np.median(widths)),1)
  q['width_samples'].append({'height_fraction':frac,'row':y,'width_px':spans,'before_signed_error_px':round(spans['before']-spans['reference'],1),'after_signed_error_px':round(spans['after']-spans['reference'],1)})
 for ver in ['before','after']:
  ref=Image.open(O/f'reference-{view}.png').convert('RGBA');im=Image.open(O/f'model-{ver}-{view}.png').convert('RGBA');bg=Image.new('RGBA',size,'#e5dfda');bg.alpha_composite(im);ov=Image.blend(ref,bg,.50).convert('RGB');dr=ImageDraw.Draw(ov)
  for key,col in [('reference','#db2365'),(ver,'#008ca8')]:
   pts=q['contours'][key];dr.line([tuple(p)for p in pts+[pts[0]]],fill=col,width=3)
   for g in q['internal'].values():
    ps=g[key]
    if len(ps)>1:dr.line([tuple(p)for p in ps],fill=col,width=3)
  ov.save(O/f'overlay-{ver}-{view}.jpg',quality=94)
  # Full-size side-by-side evidence, every line belongs to this exact version.
  if ver=='before':sheet=Image.new('RGB',(size[0]*2,size[1]+42),'#e5dfda')
  sheet.paste(ov,((ver=='after')*size[0],42));ImageDraw.Draw(sheet).text(((ver=='after')*size[0]+12,10),f'{ver.title()} | pink reference, blue model',font=font,fill='#222')
  thumb=ov.copy();thumb.thumbnail((880,455));x=0 if ver=='before' else 900;y=vi*520+45;summary.paste(thumb,(x+(900-thumb.width)//2,y));sd.text((x+16,vi*520+12),view.title()+' / '+ver.title(),font=font,fill='#222')
 sheet.save(O/f'before-after-{view}.jpg',quality=94)
 # Width view uses the After overlay and five height levels, preserves the actual contour.
 widths=Image.open(O/f'overlay-after-{view}.jpg');draw=ImageDraw.Draw(widths)
 for row in q['width_samples'][::2]:
  y=row['row'];label=f"{int(row['height_fraction']*100)}%: {row['width_px']['reference']:.0f} / {row['width_px']['after']:.0f} px";draw.line([(0,y),(size[0],y)],fill='#796e65',width=1);draw.text((8,y-21),label,font=font,fill='#333')
 widths.save(O/f'widths-{view}.jpg',quality=94)
summary.save(O/'all-four-before-after.jpg',quality=94)
(O/'data.json').write_text(json.dumps(d));(O/'inner-tracking.json').write_text((P/'inner.json').read_text())
(O/'width-measurements.json').write_text(json.dumps({v:d[v]['width_samples']for v in ['front','three','back','tpose']},indent=2))
print({v:{k:d[v]['metrics'][k]['whole']['mean_outer_edge_error_px']for k in ['before','after']}for v in ['front','three','back','tpose']})
