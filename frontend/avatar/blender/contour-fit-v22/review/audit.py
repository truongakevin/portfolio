"""Four-view model audit. Frozen v18 alignment, no horizontal stretching."""
import argparse, copy, hashlib, json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

P=Path(__file__).parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--baseline',type=Path,required=True)
ap.add_argument('--candidate',type=Path,required=True)
ap.add_argument('--snapshot',type=Path,required=True)
ap.add_argument('--before-prefix',default='before')
ap.add_argument('--after-prefix',default='after')
ap.add_argument('--output',type=Path,default=P/'compare')
args=ap.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
old=json.loads((args.snapshot/'data.json').read_text());data={}
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20)

def contour(mask):
    return max(cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea)[:,0,:]

def frozen_alignment(im,target):
    pts=contour(np.asarray(im)[:,:,3]>127);target=np.asarray(target)
    top,bot=pts[:,1].min(),pts[:,1].max();ta,tb=target[:,1].min(),target[:,1].max()
    feet=pts[pts[:,1]>bot-15,0];dest=target[target[:,1]>tb-15,0]
    sc=float((tb-ta)/(bot-top));tx=float((dest.min()+dest.max())/2-sc*(feet.min()+feet.max())/2)
    return sc,tx,float(ta-sc*top)

def align(im,params,size):
    sc,tx,ty=params
    return im.transform(size,Image.Transform.AFFINE,(1/sc,0,-tx/sc,0,1/sc,-ty/sc),Image.Resampling.BICUBIC)

def mask_from(points,size):
    m=np.zeros((size[1],size[0]),np.uint8);cv2.fillPoly(m,[np.asarray(points,np.int32)],1);return m

def metrics(ref,model,range_y):
    y0,y1=range_y;sl=slice(y0,y1)
    union=np.count_nonzero((ref|model)[sl]);inter=np.count_nonzero((ref&model)[sl])
    edges=[];signed=[]
    for y in range(y0,y1):
        a=np.flatnonzero(ref[y]);b=np.flatnonzero(model[y])
        if len(a) and len(b):
            edges.extend([abs(int(a[0])-int(b[0])),abs(int(a[-1])-int(b[-1]))])
            signed.append(int(b[-1])-int(b[0])-int(a[-1])+int(a[0]))
    return {'rows':[y0,y1],'silhouette_iou':round(inter/union,5) if union else None,
            'mean_outer_edge_error_px':round(float(np.mean(edges)),3) if edges else None,
            'p95_outer_edge_error_px':round(float(np.percentile(edges,95)),3) if edges else None,
            'mean_signed_width_error_px':round(float(np.mean(signed)),3) if signed else None}

for view in ['front','three','back','tpose']:
    q=copy.deepcopy(old[view]);size=tuple(q['size']);ref=Image.open(args.snapshot/f'reference-{view}.png').convert('RGBA')
    before=Image.open(P/f'{args.before_prefix}-{view}.png').convert('RGBA')
    after=Image.open(P/f'{args.after_prefix}-{view}.png').convert('RGBA')
    a=q['alignment_rule'];params=(a['uniform_scale'],*a['translate'])
    images={'before':align(before,params,size),'after':align(after,params,size)}
    q['contours']={'reference':q['contours']['reference']}
    q['alignment_rule']={'frozen_from':'published v18 transform, identical for before and after','uniform_scale':params[0],'translate':list(params[1:])}
    ref.save(out/f'reference-{view}.png');mref=mask_from(q['contours']['reference'],size)
    rp=np.asarray(q['contours']['reference']);top,bot=rp[:,1].min(),rp[:,1].max();height=bot-top
    regions={'whole':(0,1),'hood_upper_sleeves':(.39,.52),'lower_sleeve_torso':(.52,.66),'pants_below_hands':(.74,.92)}
    q['metrics']={}
    sheet=Image.new('RGB',(size[0]*2,size[1]+44),'#e5dfda');dr=ImageDraw.Draw(sheet)
    for i,(version,im) in enumerate(images.items()):
        im.save(out/f'model-{version}-{view}.png');mask=np.asarray(im)[:,:,3]>127
        q['contours'][version]=contour(mask).tolist()
        q['metrics'][version]={name:metrics(mref,mask,(int(top+lo*height),int(top+hi*height)+1)) for name,(lo,hi) in regions.items()}
        hem_rows={'front':(975,1025),'three':(960,1015),'back':(975,1025),'tpose':(667,708)}
        q['metrics'][version]['ankle_hem']=metrics(mref,mask,hem_rows[view])
        # Use the same neutral background under both layers, with alpha for model geometry.
        bg=Image.new('RGBA',size,'#e5dfda');bg.alpha_composite(im)
        overlay=Image.blend(ref,bg,.5).convert('RGB');draw=ImageDraw.Draw(overlay)
        for key,color in [('reference','#db2365'),(version,'#008ca8')]:
            points=q['contours'][key];draw.line([tuple(x) for x in points+[points[0]]],fill=color,width=2)
        overlay.save(out/f'overlay-{version}-{view}.jpg',quality=94)
        sheet.paste(overlay,(i*size[0],44));dr.text((i*size[0]+12,10),f'{version.title()} | pink reference, blue model',font=font,fill='#222')
    # Existing model inner guides refer to v15. Do not mislabel them as candidate geometry.
    q['internal']={}
    q['before_sha']=hashlib.sha256(args.baseline.read_bytes()).hexdigest()
    q['model_sha']=hashlib.sha256(args.candidate.read_bytes()).hexdigest()
    q['images']={key:f'{name}-{view}.png' for key,name in [('reference','reference'),('before','model-before'),('after','model-after')]}
    sheet.save(out/f'before-after-{view}.jpg',quality=94);data[view]=q

data['measurement_method']='Outer-edge residuals in image pixels, frozen per-view uniform baseline alignment. No independent horizontal scaling. Whole IoU and regional row-extrema errors. Pants scores omit upper rows overlapped by hands. Image boundaries have segmentation uncertainty; generated back and T-pose are inferred designs.'
data['before_sha256']=hashlib.sha256(args.baseline.read_bytes()).hexdigest()
data['after_sha256']=hashlib.sha256(args.candidate.read_bytes()).hexdigest()
(out/'data.json').write_text(json.dumps(data))
summary={v:{ver:data[v]['metrics'][ver] for ver in ['before','after']} for v in ['front','three','back','tpose']}
(out/'metrics.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
