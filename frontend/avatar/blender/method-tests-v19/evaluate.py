"""Score and package experimental GLB renders against frozen v18 references."""
from pathlib import Path
import argparse,json,hashlib,shutil
import numpy as np,cv2
from PIL import Image,ImageDraw
P=Path(__file__).parent
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--method',required=True);ap.add_argument('--model',type=Path,required=True);ap.add_argument('--prefix',required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--snapshot',type=Path,default=Path('/Users/kevintruong/programming/experiments/mini-kevin-avatar-deploy/frontend/avatar/public/compare/live-v18'));args=ap.parse_args()
source=args.snapshot;d=json.loads((source/'data.json').read_text());out=args.output;out.mkdir(parents=True,exist_ok=True);q={}
def contour(mask):return max(cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea)[:,0,:]
def mask(points,size):
 m=np.zeros((size[1],size[0]),np.uint8);cv2.fillPoly(m,[np.asarray(points,np.int32)],1);return m
for view in ['front','three','back','tpose']:
 old=d[view];size=tuple(old['size']);ref=Image.open(source/f'reference-{view}.png').convert('RGBA');base=Image.open(source/f'model-after-{view}.png').convert('RGBA');im=Image.open(P/f'{args.prefix}-{view}.png').convert('RGBA');assert im.size==size
 a=old['alignment_rule'];sc=a['uniform_scale'];tx,ty=a['translate'];candidate=im.transform(size,Image.Transform.AFFINE,(1/sc,0,-tx/sc,0,1/sc,-ty/sc),Image.Resampling.BICUBIC);co=contour(np.asarray(candidate)[:,:,3]>127).tolist()
 refs=old['contours']['reference'];before=old['contours']['after'];contours={'reference':refs,'baseline':before,'candidate':co};ms={k:mask(v,size) for k,v in contours.items()}
 ys=np.asarray(refs)[:,1];rows=range(int(ys.min()),int(ys.max())+1);metrics={}
 for name in ['baseline','candidate']:
  errors=[]
  for y in rows:
   a=np.flatnonzero(ms['reference'][y]);b=np.flatnonzero(ms[name][y])
   if len(a)and len(b):errors.extend([abs(int(a[0])-int(b[0])),abs(int(a[-1])-int(b[-1]))])
  metrics[name]=round(float(np.mean(errors)),3)
 for name,image in [('reference',ref),('baseline',base),('candidate',candidate)]:image.save(out/f'{name}-{view}.png')
 sheet=Image.new('RGB',(size[0]*3,size[1]+38),'#e5dfda');dr=ImageDraw.Draw(sheet)
 for i,(name,image)in enumerate([('Reference',ref),('Current v18',base),('Experiment',candidate)]):
  bg=Image.new('RGBA',size,'#e5dfda');bg.alpha_composite(image);sheet.paste(bg.convert('RGB'),(i*size[0],38));dr.text((i*size[0]+12,10),name,fill='#222')
 sheet.save(out/f'test-sheet-{view}.jpg',quality=94)
 q[view]={'size':list(size),'contours':contours,'metrics':metrics,'images':{k:f'assets/{args.method}/{k}-{view}.png' for k in ['reference','baseline','candidate']}}
(out/'data.json').write_text(json.dumps({'baseline_sha':d['after_sha256'],'candidate_sha':hashlib.sha256(args.model.read_bytes()).hexdigest(),'views':q}));print({v:x['metrics']for v,x in q.items()})
