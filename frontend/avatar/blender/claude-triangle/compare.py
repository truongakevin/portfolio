"""Build fixed-camera before/after garment evidence for the accepted GLB."""
from pathlib import Path
import argparse,json,shutil,hashlib
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--glb',type=Path,required=True);p.add_argument('--guides',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--before-label',default='Claude baseline');p.add_argument('--after-label',default='Codex garment revision');p.add_argument('--revision-id',default='codex-triangle-v1');p.add_argument('--revision-note',default='Codex garment silhouette revision, based on Claude Pass 4');p.add_argument('--prefix',default='shape');a=p.parse_args();assets=a.out/'assets';assets.mkdir(exist_ok=True,parents=True);base=json.load(open(a.baseline/'data.json'));guides=json.load(open(a.guides));d={'views':{},'revision':{'id':'codex-triangle-v1','sha256':hashlib.sha256(a.glb.read_bytes()).hexdigest(),'note':'Codex garment silhouette revision, based on Claude Pass 4'},'method':{'outer':'Pink reference is unchanged. Blue is the actual visible model silhouette. Claude baseline and Codex revision use exactly the same frozen camera, scale and registration. No candidate refitting.','inner':'Manual inner garment guides have approximately 10 px uncertainty. Candidate sleeve/torso guides were checked against the changed mesh. T-pose has no invented inner guides.','authority':'Front and three-quarter are primary references; back and T-pose are generated design interpretations.','measurements':'Pixel widths are projected spans, not physical dimensions or complete likeness scores.'}};font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20)
d['labels']={'before':a.before_label,'after':a.after_label};d['revision'].update(id=a.revision_id,note=a.revision_note);d['method']['outer']='Pink reference is unchanged. Blue is the selected model silhouette. Both revisions use exactly the same frozen camera, scale and registration. No candidate refitting.'
def mask(pts,size):
 m=np.zeros((size[1],size[0]),np.uint8);cv2.fillPoly(m,[np.asarray(pts,np.int32)],1);return m
def metric(r,m):
 re=r-cv2.erode(r,np.ones((3,3),np.uint8));me=m-cv2.erode(m,np.ones((3,3),np.uint8));dr=cv2.distanceTransform(1-re,cv2.DIST_L2,5);dm=cv2.distanceTransform(1-me,cv2.DIST_L2,5);ds=np.r_[dr[me>0],dm[re>0]];return {'outer_mean_distance_px':round(float(ds.mean()),2),'silhouette_iou':round(float((r&m).sum()/(r|m).sum()),4)}
for view,b in base['views'].items():
 size=b['size'];im=Image.open(a.candidate/f'model-{view}.png').convert('RGBA');m=(np.asarray(im)[:,:,3]>=128).astype(np.uint8);cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);points=cv2.approxPolyDP(max(cs,key=cv2.contourArea),.6,True).reshape(-1,2).tolist();r=mask(b['contours']['reference'],size)
 shutil.copy2(a.baseline/f'model-{view}.png',assets/f'model-before-{view}.png');shutil.copy2(a.candidate/f'model-{view}.png',assets/f'model-{view}.png')
 q={k:b[k]for k in ['size','reference']};q['model']=f'assets/model-{view}.png';q['contours']={'reference':b['contours']['reference'],'model':points};q['internal']={}
 for name,g in b['internal'].items():q['internal'][name]={'reference':g['reference'],'model':guides[view][name],'uncertainty_px':10}
 q['metrics']=metric(r,m);q['note']=a.after_label+' · '+('Primary reference'if view in ['front','three']else'Generated secondary reference')+' · Frozen camera';q['before']={k:b[k]for k in ['contours','internal','width_samples','metrics']};q['before'].update(model=f'assets/model-before-{view}.png',note=a.before_label+' · Same camera')
 top=min(x[1]for x in b['contours']['reference']);bot=max(x[1]for x in b['contours']['reference']);q['width_samples']=[]
 for fraction in [.42,.46,.50,.56,.62,.68,.76,.82,.88,.92]:
  y=int(top+(bot-top)*fraction);spans={};widths={}
  for key,ma in [('reference',r),('model',m)]:
   xs=np.flatnonzero(ma[y]);spans[key]=[int(xs[0]),int(xs[-1])];widths[key]=int(xs[-1]-xs[0])
  q['width_samples'].append({'row':y,'height_fraction':fraction,'spans':spans,'width_px':widths,'signed_error_px':widths['model']-widths['reference']})
 d['views'][view]=q
 # Before/after overlay pair, both with fixed pink reference and true blue contours.
 pair=Image.new('RGB',(size[0]*2,size[1]+40),'#e5dfda')
 ref=Image.open(a.out/q['reference']).convert('RGBA')
 for i,state in enumerate([q['before'],q]):
  model=Image.open(a.out/state['model']).convert('RGBA');bg=Image.new('RGBA',tuple(size),'#e5dfda');bg.alpha_composite(model);ov=Image.blend(ref,bg,.5).convert('RGB');dr=ImageDraw.Draw(ov)
  for kind,col in [('reference','#e3287b'),('model','#0096db')]:
   pts=state['contours'][kind];dr.line([tuple(x)for x in pts+[pts[0]]],fill=col,width=3)
   for g in state['internal'].values():dr.line([tuple(x)for x in g[kind]],fill=col,width=3)
  pair.paste(ov,(size[0]*i,40));ImageDraw.Draw(pair).text((size[0]*i+15,8),a.before_label if i==0 else a.after_label,fill='#222',font=font)
 pair.save(assets/f'{a.prefix}-before-after-{view}.jpg',quality=94)
(a.out/'data.json').write_text(json.dumps(d,separators=(',',':')));(assets/f'{a.prefix}-metrics.json').write_text(json.dumps({v:{'before':q['before']['metrics'],'after':q['metrics']}for v,q in d['views'].items()},indent=2));print(json.dumps({v:q['metrics']for v,q in d['views'].items()},indent=2))
