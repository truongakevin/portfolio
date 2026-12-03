from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import cv2,numpy as np,json,hashlib
P=Path(__file__).parent
D=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/compare/live-v12')
mask=np.array(Image.open(P/'reference-mask.png'))>127
refc=json.loads((P/'reference-contour.json').read_text())['contour']
refs={'three':Image.open(P/'reference-768.png').convert('RGBA'),'front':Image.open(D/'reference-front.png').convert('RGBA')}
data={'model_sha256':hashlib.sha256((P/'candidate.glb' if (P/'candidate.glb').exists() else P/'before.glb').read_bytes()).hexdigest(),'before_sha256':hashlib.sha256((P/'before.glb').read_bytes()).hexdigest(),'alignment':{},'method':'Generated 3/4 arms-down reference; calibrated approximate yaw -25 pitch6; identical frozen camera and uniform crown-to-sole alignment for before/after. No horizontal stretching. Outer segmentation 3-6px uncertainty, internal guides about10px.'}
profiles=[]
for view in ['front','three']:
 before=Image.open(P/f'before-{view}.png').convert('RGBA');a=np.array(before);ys,xs=np.where(a[:,:,3]>127);top,bottom=ys.min(),ys.max();foot=np.where((a[:,:,3]>127)&(np.indices(a.shape[:2])[0]>bottom-15))[1];cx=(foot.min()+foot.max())/2;sc=(1028 if view=='three' else 1027)/(bottom-top);tx=395-sc*cx;ty=48-sc*top;data['alignment'][view]={'uniform_scale':float(sc),'translate':[float(tx),float(ty)]}
 cs={'reference':refc if view=='three' else json.loads((D/'data.json').read_text())['front']['contours']['reference']};images={'reference':refs[view]};masks={'reference':mask if view=='three' else None}
 for name in ['before','after']:
  src=P/f'{"candidate" if name=="after" else "before"}-{view}.png'
  if not src.exists():src=P/f'before-{view}.png'
  im=Image.open(src).convert('RGBA').transform((768,1152),Image.Transform.AFFINE,(1/sc,0,-tx/sc,0,1/sc,-ty/sc),Image.Resampling.BICUBIC);images[name]=im;im.save(P/f'aligned-{name}-{view}.png');ma=np.array(im)[:,:,3]>127;masks[name]=ma;cs[name]=max(cv2.findContours(ma.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea)[:,0,:].tolist()
 data[view]={'contours':cs,'internal':{}}
 if view=='three':
  for y in range(50,1076,5):
   row={'y':y}
   for name,ma in masks.items():
    xs=np.where(ma[y])[0];row[name]={'left':int(xs.min()),'right':int(xs.max())} if len(xs) else None
   profiles.append(row)
 for version in ['before','after']:
  base=Image.new('RGBA',(768,1152),'#e5dfda');base.alpha_composite(refs[view]);base=Image.blend(base,Image.alpha_composite(Image.new('RGBA',(768,1152),'#e5dfda'),images[version]),.5);dr=ImageDraw.Draw(base)
  for name,col in [('reference','#db2365'),(version,'#008ca8')]:dr.line([tuple(p)for p in cs[name]]+[tuple(cs[name][0])],fill=col,width=3)
  base.convert('RGB').save(P/f'overlay-{version}-{view}.jpg',quality=93)
 if view=='three':
  sheet=Image.new('RGB',(2304,1200),'#e5dfda');dr=ImageDraw.Draw(sheet)
  for i,name in enumerate(['reference','before','after']):sheet.paste(images[name],(768*i,48),images[name]);dr.text((768*i+20,10),name,fill='black')
  sheet.save(P/'before-after.jpg',quality=93)
data['three']['profiles']=profiles;metrics=[]
for name,lo,hi in [('hood',465,550),('sleeves',550,725),('lower pants',875,995)]:
 r=[x for x in profiles if lo<=x['y']<=hi and all(x[q]for q in ['reference','before','after'])];entry={'region':name,'rows':[lo,hi]}
 for ver in ['before','after']:entry[ver+'_mean_edge_gap_px']=round(float(np.mean([abs(x[ver][edge]-x['reference'][edge])for x in r for edge in ['left','right']])),2)
 metrics.append(entry)
data['metrics']=metrics
(P/'data.json').write_text(json.dumps(data));print('metrics',metrics)
