"""Build bald v8/v9 evidence while retaining frozen reference registration.

This script never estimates a transform. Both model revisions must already have
been rendered with frozen normalization and registered by register-fixed.py.
"""
from pathlib import Path
import argparse,copy,hashlib,json,shutil
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ap=argparse.ArgumentParser()
ap.add_argument('--before-data',type=Path,default=Path('/tmp/claude-skull/bald-before-data.json'))
ap.add_argument('--before-model',type=Path,default=Path('/tmp/claude-skull/bald-before-model'))
ap.add_argument('--candidate',type=Path,default=Path('/tmp/claude-skull/bald-aligned'))
ap.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[2]/'public/claude-compare/bald/compare')
ap.add_argument('--glb',type=Path,required=True)
ap.add_argument('--revision-id',required=True)
a=ap.parse_args()
assets=a.out/'assets';assets.mkdir(parents=True,exist_ok=True)
frozen=json.loads(a.before_data.read_text());data=copy.deepcopy(frozen)
data.update(labels={'before':'Before (#8)','after':'After (#9)'},before_revision=frozen.get('revision'),revision=a.revision_id,model_sha256=hashlib.sha256(a.glb.read_bytes()).hexdigest())
data['method']='Version8 versus version9, actual model geometry with all hair-slot meshes hidden in both renders. The original haired-model normalization, cameras and model registration remain frozen. Registered generated bald references and their contours are retained byte-exact from the version8 comparison. No camera, head fit, reference refit or nonuniform image scaling is performed. Scalp targets are inferred, not anatomical ground truth; contour extraction and projected image samples have pixel uncertainty.'
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
reference_hashes={};all_samples={};all_metrics={}

def painted(im):
 bg=Image.new('RGBA',im.size,'#e5dfda');bg.alpha_composite(im.convert('RGBA'));return bg.convert('RGB')
def poly_mask(points,size):
 w,h=size;m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.asarray(points,np.int32)],1);return m
def outline(mask):
 contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 assert contours,'Empty model render alpha'
 return cv2.approxPolyDP(max(contours,key=cv2.contourArea),.75,True).reshape(-1,2).tolist()
def metrics(ref,model):
 kernel=np.ones((3,3),np.uint8);re=ref-cv2.erode(ref,kernel);me=model-cv2.erode(model,kernel)
 dr=cv2.distanceTransform(1-re,cv2.DIST_L2,5);dm=cv2.distanceTransform(1-me,cv2.DIST_L2,5)
 distances=np.r_[dr[me>0],dm[re>0]]
 return {'silhouette_iou':round(float((ref&model).sum()/max(int((ref|model).sum()),1)),4),'outer_mean_distance_px':round(float(distances.mean()),2)}
def samples(mask,rows):
 yy,xx=np.where(mask);result={'crown_row':int(yy.min())}
 for row in rows:
  x=np.flatnonzero(mask[row]);result[f'{row}_width']=int(x[-1]-x[0]) if len(x) else 0
 return result
def sheet(images,labels,filename,roi=None):
 ims=[im.crop(roi) if roi else im for im in images];w,h=ims[0].size
 out=Image.new('RGB',(w*len(ims),h+45),'#e5dfda');draw=ImageDraw.Draw(out)
 for i,(im,label) in enumerate(zip(ims,labels)):
  assert im.size==(w,h);out.paste(im,(i*w,45));draw.text((i*w+10,10),label,font=font,fill='#222')
 out.save(assets/filename,quality=95)

for view,old in frozen['views'].items():
 size=tuple(old['size']);w,h=size;ref_path=a.out/old['reference'];ref_bytes=ref_path.read_bytes();ref=Image.open(ref_path).convert('RGB');assert ref.size==size
 reference_hashes[view]=hashlib.sha256(ref_bytes).hexdigest()
 reference_contour=copy.deepcopy(old['contours']['reference']);rm=poly_mask(reference_contour,size)
 before_im=Image.open(a.before_model/f'model-{view}.png').convert('RGBA');after_im=Image.open(a.candidate/f'model-{view}.png').convert('RGBA')
 assert before_im.size==after_im.size==size,(view,before_im.size,after_im.size,size)
 before=np.asarray(before_im)[:,:,3]>=128;after=np.asarray(after_im)[:,:,3]>=128
 before=before.astype(np.uint8);after=after.astype(np.uint8)
 bc=copy.deepcopy(old['contours']['model']);ac=outline(after)
 shutil.copy2(a.before_model/f'model-{view}.png',assets/f'model-before-{view}.png');shutil.copy2(a.candidate/f'model-{view}.png',assets/f'model-{view}.png')
 q={k:copy.deepcopy(value) for k,value in old.items() if k not in ['before','metrics','model','contours','note']}
 q.update(model=f'assets/model-{view}.png',contours={'reference':reference_contour,'model':ac},metrics=metrics(rm,after),note='After (#9) · Hair hidden · Frozen body alignment · Reference scalp inferred')
 q['before']={'model':f'assets/model-before-{view}.png','contours':{'reference':copy.deepcopy(reference_contour),'model':bc},'metrics':metrics(rm,before),'note':'Before (#8) · Hair hidden · Same frozen body alignment'}
 rows=[200,250,280] if view!='tpose' else [140,160,180]
 all_samples[view]={'reference':samples(rm,rows),'before':samples(before,rows),'after':samples(after,rows)}
 all_metrics[view]={'before':q['before']['metrics'],'after':q['metrics']};data['views'][view]=q
 before_rgb=painted(before_im);after_rgb=painted(after_im)
 sheet([ref,before_rgb],['Generated bald reference','Before (#8), hair hidden'],f'comparison-before-{view}.jpg')
 sheet([ref,after_rgb],['Generated bald reference','After (#9), hair hidden'],f'comparison-{view}.jpg')
 roi=(int(w*.13),int(h*.02),int(w*.88),int(h*.47)) if view!='tpose' else (int(w*.31),0,int(w*.70),int(h*.44))
 sheet([ref,before_rgb],['Bald reference','Before (#8), hair hidden'],f'head-before-{view}.jpg',roi)
 sheet([ref,after_rgb],['Bald reference','After (#9), hair hidden'],f'head-{view}.jpg',roi)
 sheet([ref,before_rgb,after_rgb],['Bald reference','Before (#8)','After (#9)'],f'head-before-after-{view}.jpg',roi)
 for version,im,points in [('before',before_rgb,bc),('after',after_rgb,ac)]:
  ov=Image.blend(ref,im,.5);draw=ImageDraw.Draw(ov);clean=Image.new('RGB',size,'white');cd=ImageDraw.Draw(clean)
  for pts,color in [(reference_contour,'#e3287b'),(points,'#0096db')]:
   path=[tuple(p) for p in pts+[pts[0]]];draw.line(path,fill=color,width=3);cd.line(path,fill=color,width=3)
  ov.save(assets/(f'overlay-before-{view}.jpg' if version=='before' else f'overlay-{view}.jpg'),quality=94)
  clean.save(assets/f'contours-{version}-{view}.png')
 assert ref_path.read_bytes()==ref_bytes,'Registered reference image was modified'
 assert q['contours']['reference']==old['contours']['reference'],'Reference contour changed'

(a.out/'data.json').write_text(json.dumps(data,separators=(',',':')))
(assets/'head-samples.json').write_text(json.dumps({'method':'Projected crown and fixed forehead-row spans after frozen body-only registration. These diagnose silhouette differences, not anatomical dimensions or full likeness. Generated bald scalps are inferred.','model_sha256':data['model_sha256'],'views':all_samples},indent=2))
(assets/'skull-metrics.json').write_text(json.dumps(all_metrics,indent=2))
report={'model_sha256':data['model_sha256'],'revision':a.revision_id,'frozen_before_data_sha256':hashlib.sha256(a.before_data.read_bytes()).hexdigest(),'registered_reference_sha256':reference_hashes,'reference_refit':False,'camera_refit':False,'nonuniform_scale':False,'metrics':all_metrics}
(assets/'skull-comparison-verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
