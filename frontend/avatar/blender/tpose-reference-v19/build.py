"""Reference-only T-pose audit. Keep all v18 model renders and geometry unchanged."""
from pathlib import Path
import copy, hashlib, json, shutil
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
P=Path(__file__).parent;A=P.parents[1];OLD=A/'public/compare/live-v18';OUT=A/'public/compare/live-v19'
SOURCE=Path('/Users/kevintruong/.codex/generated_images/01a23b69-57eb-7fd2-a0de-d76c91be5b41/exec-713787bb-109c-4350-b312-6c10c38b083a.png')
OUT.mkdir(parents=True,exist_ok=True)
original=OUT/'reference-tpose-original.png'
if not original.exists():shutil.copyfile(SOURCE,original)
size=(1152,768);ref=np.array(Image.open(original).convert('RGB').resize(size,Image.Resampling.LANCZOS))
poly=np.array([(576,22),(636,25),(683,53),(721,99),(742,146),(755,150),(754,169),(740,185),(740,208),(721,229),(716,247),(691,269),(662,287),(657,303),(684,309),(732,306),(765,309),(781,324),(805,326),(806,334),(829,330),(855,333),(880,341),(881,348),(876,352),(855,355),(854,359),(831,365),(806,363),(805,370),(783,374),(759,385),(726,389),(697,386),(665,385),(657,395),(657,437),(670,486),(667,504),(681,543),(687,586),(710,627),(712,648),(702,674),(679,692),(676,718),(669,731),(600,733),(590,721),(589,693),(578,686),(566,695),(563,721),(559,733),(487,731),(476,718),(477,693),(453,675),(434,650),(433,628),(448,584),(453,549),(465,520),(474,503),(472,477),(475,438),(479,397),(487,385),(453,385),(422,388),(394,387),(373,381),(355,371),(343,370),(342,363),(319,365),(299,360),(295,356),(277,355),(267,351),(266,344),(275,337),(301,330),(321,328),(342,332),(344,323),(359,320),(368,309),(389,305),(427,306),(457,308),(489,300),(492,285),(466,269),(438,249),(427,225),(414,214),(404,197),(404,178),(392,170),(384,158),(395,154),(410,130),(426,96),(462,57),(510,30)],np.int32)
m=np.zeros(ref.shape[:2],np.uint8);cv2.fillPoly(m,[poly],3)
m[cv2.erode((m>0).astype('uint8'),np.ones((13,13),np.uint8))>0]=1
exp=cv2.dilate((m>0).astype('uint8'),np.ones((15,15),np.uint8));m[(exp>0)&(m==0)]=2
m[:19]=0;m[737:]=0
cv2.setRNGSeed(19);cv2.grabCut(ref,m,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),5,cv2.GC_INIT_WITH_MASK)
mask=np.isin(m,[1,3])
def contour(ma):return max(cv2.findContours(ma.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea)[:,0,:].tolist()
cs=contour(mask);check=ref.copy();cv2.polylines(check,[np.array(cs,np.int32)],True,(219,35,101),2)
Image.fromarray(check).save(OUT/'segmentation-tpose.jpg',quality=94);Image.fromarray(mask.astype('uint8')*255).save(OUT/'reference-tpose-mask-raw.png')
y,x=np.where(mask);top,bottom=y.min(),y.max();feet=np.where(mask&(np.indices(mask.shape)[0]>bottom-15))[1];cx=(feet.min()+feet.max())/2
sc=(734-24)/(bottom-top);tx=576-sc*cx;ty=24-sc*top
transform=lambda im:im.transform(size,Image.Transform.AFFINE,(1/sc,0,-tx/sc,0,1/sc,-ty/sc),Image.Resampling.BICUBIC)
full=transform(Image.fromarray(ref).convert('RGBA'));full.save(OUT/'reference-tpose.png')
alignedmask=np.asarray(transform(Image.fromarray(mask.astype('uint8')*255)))>127
points=contour(alignedmask)
data=json.loads((OLD/'data.json').read_text())
for view in ['front','three','back','tpose']:
 for k,v in data[view]['images'].items():data[view]['images'][k]='../live-v18/'+v
q=data['tpose'];q['contours']['reference']=points;q['images']['reference']='reference-tpose.png'
q['alignment']['reference']={'uniform_scale':float(sc),'translate':[float(tx),float(ty)],'source_bounds':[int(x.min()),int(top),int(x.max()),int(bottom)],'foot_center':float(cx)}
q['note']='Reference regenerated to retain compact arms-down proportions. This inferred T-pose changes no model geometry, arm length, rig or animation. Both model versions retain their v18 camera and alignment.'
q['reference_revision']='v19';q['reference_sha256']=hashlib.sha256(original.read_bytes()).hexdigest()
def metrics(a,b,rows):
 y0,y1=rows;union=np.count_nonzero((a|b)[y0:y1]);inter=np.count_nonzero((a&b)[y0:y1]);edges=[];signed=[]
 for yy in range(y0,y1):
  ra=np.flatnonzero(a[yy]);rb=np.flatnonzero(b[yy])
  if len(ra) and len(rb):edges.extend([abs(int(ra[0])-int(rb[0])),abs(int(ra[-1])-int(rb[-1]))]);signed.append(int(rb[-1])-int(rb[0])-int(ra[-1])+int(ra[0]))
 return {'rows':list(rows),'silhouette_iou':round(inter/union,5) if union else None,'mean_outer_edge_error_px':round(float(np.mean(edges)),3) if edges else None,'p95_outer_edge_error_px':round(float(np.percentile(edges,95)),3) if edges else None,'mean_signed_width_error_px':round(float(np.mean(signed)),3) if signed else None}
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20);sheet=Image.new('RGB',(2304,812),'#e5dfda');dr=ImageDraw.Draw(sheet)
rp=np.array(points);ta,tb=rp[:,1].min(),rp[:,1].max();height=tb-ta
regions={'whole':(0,1),'hood_upper_sleeves':(.39,.52),'lower_sleeve_torso':(.52,.66),'pants_below_hands':(.74,.92)}
for i,version in enumerate(['before','after']):
 im=Image.open(OLD/f'model-{version}-tpose.png').convert('RGBA');mm=np.asarray(im)[:,:,3]>127
 q['metrics'][version]={name:metrics(alignedmask,mm,(int(ta+lo*height),int(ta+hi*height)+1)) for name,(lo,hi) in regions.items()}
 bg=Image.new('RGBA',size,'#e5dfda');bg.alpha_composite(im);overlay=Image.blend(full,bg,.5).convert('RGB');draw=ImageDraw.Draw(overlay)
 for key,col in [('reference','#db2365'),(version,'#008ca8')]:draw.line([tuple(pt)for pt in q['contours'][key]+[q['contours'][key][0]]],fill=col,width=2)
 overlay.save(OUT/f'overlay-{version}-tpose.jpg',quality=94);sheet.paste(overlay,(i*1152,44));dr.text((i*1152+12,10),version.title()+' | regenerated reference, unchanged model',font=font,fill='#222')
sheet.save(OUT/'before-after-tpose.jpg',quality=94)
data['reference_revision']='v19: T-pose reference only. Models and all other reference views unchanged from v18.'
(OUT/'data.json').write_text(json.dumps(data))
(OUT/'metrics.json').write_text(json.dumps({v:{k:data[v]['metrics'][k]for k in ['before','after']}for v in ['front','three','back','tpose']},indent=2))
provenance={'tool':'built-in image_gen','transparent_background':False,'inputs':['public/concept.png','public/compare/live-v17/reference-tpose-original.png'],'source_generated_path':str(SOURCE),'source_sha256':q['reference_sha256'],'prompt_file':'blender/tpose-reference-v19/prompt.txt','derived_from_model_comparison':'live-v18','model_unchanged_sha256':hashlib.sha256((A/'public/models/kevin.glb').read_bytes()).hexdigest(),'method':'New manually seeded GrabCut reference segmentation, uniform crown-to-sole alignment to y24..734 and feet center x576. Original v18 model renders, model contours, camera and model alignment reused byte-for-byte. New reference contours, overlays and metrics. No independent width stretching. This is a generated design interpretation, not anatomical or hidden-surface evidence.','raw_mask_seed':poly.tolist()}
(OUT/'reference-generation.json').write_text(json.dumps(provenance,indent=2));(P/'reference-generation.json').write_text(json.dumps(provenance,indent=2))
print(json.dumps({'alignment':q['alignment']['reference'],'metrics':q['metrics']},indent=2))
