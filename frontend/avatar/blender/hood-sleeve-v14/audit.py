from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,cv2,json,hashlib,re
P=Path(__file__).parent;R=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/compare/live-v13');a=json.loads((P/'controls-3d.json').read_text());tracked=json.loads((P/'tracked-landmarks.json').read_text());data={'model_sha256':hashlib.sha256((P/'candidate.glb').read_bytes()).hexdigest(),'before_sha256':hashlib.sha256((P/'before.glb').read_bytes()).hexdigest(),'camera':{'three':{'yaw':-30,'pitch':6},'front':{'yaw':0,'pitch':0}},'metrics':[],'alignment':a['alignment'],'method':'Identical frozen camera and crown-to-sole transform for each before/after pair. Outer contours use model alpha and reference segmentation. Internal guides are manually seeded before mesh surface points, tracked on the same triangles by barycentric coordinates; checked on rendered cloth. Approximate 10px guide uncertainty.'}
assert json.loads((P/'candidate-render-provenance.json').read_text())['sha256']==data['model_sha256']
for view in ['front','three']:
 al=a['alignment'][view];sc=al['uniform_scale'];tx,ty=al['translate'];cs={'reference':json.loads((R/'data.json').read_text())[view]['contours']['reference']};images={'reference':Image.open(R/f'reference-{view}.png').convert('RGBA')};intern={}
 for name,src in [('before','angle30'),('after','candidate')]:
  im=Image.open(P/f'{src}-{view}.png').convert('RGBA').transform((768,1152),Image.Transform.AFFINE,(1/sc,0,-tx/sc,0,1/sc,-ty/sc),Image.Resampling.BICUBIC);images[name]=im;im.save(P/f'aligned-{name}-{view}.png');ma=np.array(im)[:,:,3]>127;cs[name]=max(cv2.findContours(ma.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea)[:,0,:].tolist()
 for c in tracked['before']:
  if c['view']!=view or 'anchor'in c['name']:continue
  group=re.sub(r'\d+$','',c['name']);q=intern.setdefault(group,{'reference':[],'before':[],'after':[],'uncertainty':10});q['reference'].append(c['target']);q['before'].append(c['projected']);q['after'].append(next(d['projected']for d in tracked['candidate']if d['name']==c['name'] and d['view']==view))
 data[view]={'contours':cs,'internal':intern}
 for version in ['before','after']:
  bg=Image.new('RGBA',(768,1152),'#e5dfda');base=Image.alpha_composite(bg,images['reference']);model=Image.alpha_composite(bg,images[version]);base=Image.blend(base,model,.5);dr=ImageDraw.Draw(base)
  for n,col in [('reference','#db2365'),(version,'#008ca8')]:
   dr.line([tuple(p)for p in cs[n]]+[tuple(cs[n][0])],fill=col,width=2)
   for g in intern.values():dr.line([tuple(p)for p in g[n]],fill=col,width=3)
  base.convert('RGB').save(P/f'overlay-{version}-{view}.jpg',quality=94)
 sheet=Image.new('RGB',(1536,1200),'#e5dfda');dr=ImageDraw.Draw(sheet)
 for i,v in enumerate(['before','after']):sheet.paste(Image.open(P/f'overlay-{v}-{view}.jpg'),(i*768,48));dr.text((i*768+15,12),v+' | pink reference, blue model',fill='black')
 sheet.save(P/f'before-after-{view}.jpg',quality=94)
 for name,box in [('hood',(175,440,580,620)),('sleeve',(180,610,585,760))]:
  out=Image.new('RGB',(810,220),'#e5dfda');d=ImageDraw.Draw(out)
  for i,v in enumerate(['before','after']):out.paste(Image.open(P/f'overlay-{v}-{view}.jpg').crop(box),(405*i,30));d.text((405*i+8,8),v,fill='black')
  out.save(P/f'{name}-{view}.jpg',quality=94)
 for typ in ['hood','inner sleeve']:
  groups=[q for n,q in intern.items() if typ in n];metric={'view':view,'region':typ,'uncertainty_px':10}
  for v in ['before','after']:
   errs=[]
   for g in groups:
    for ref,cur in zip(g['reference'],g[v]):errs.append(float(np.linalg.norm(np.array(ref)-cur)))
   metric[v+'_mean_landmark_distance_px']=round(float(np.mean(errs)),2)if errs else None
  data['metrics'].append(metric)
(P/'data.json').write_text(json.dumps(data));print(data['metrics']);print(data['model_sha256'])
