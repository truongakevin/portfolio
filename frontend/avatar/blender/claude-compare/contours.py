"""Build an honest, fixed-alignment Claude model/reference contour audit.

Outer blue comes from rendered alpha, never from the reference. Inner blue is
manually traced from the shaded render in inner-guides.json and remains an
approximate visual guide, not a topology or automatic edge measurement.
"""
from pathlib import Path
import json, shutil
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT=Path(__file__).resolve().parents[2]/'public/claude-compare'
SOURCE=OUT.parent/'compare/live-v22'
ASSETS=OUT/'assets'
ASSETS.mkdir(parents=True,exist_ok=True)
source=json.loads((SOURCE/'data.json').read_text())
guides=json.loads((Path(__file__).parent/'inner-guides.json').read_text())
provenance=json.loads((ASSETS/'render-provenance.json').read_text())
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20)
PINK='#ef4385'; BLUE='#159dd7'
def fill(points,size):
    m=np.zeros((size[1],size[0]),np.uint8)
    cv2.fillPoly(m,[np.asarray(points,np.int32)],1)
    return m

def outer(mask):
    cs,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    c=max(cs,key=cv2.contourArea)
    return cv2.approxPolyDP(c,.6,True).reshape(-1,2).tolist()

def edge(mask):
    return mask-cv2.erode(mask,np.ones((3,3),np.uint8))

def metrics(a,b):
    ae=edge(a);be=edge(b)
    da=cv2.distanceTransform(1-ae,cv2.DIST_L2,5);db=cv2.distanceTransform(1-be,cv2.DIST_L2,5)
    ds=np.concatenate([da[be>0],db[ae>0]])
    return {'outer_mean_distance_px':round(float(ds.mean()),2),'outer_p95_distance_px':round(float(np.percentile(ds,95)),2),'silhouette_iou':round(float(np.logical_and(a,b).sum()/np.logical_or(a,b).sum()),4)}

d={'revision':{'id':'be5f9ae190b3455bab151caebc46e96f','sha256':'5a23b7702d93d86cc366044e2bd792650ce055c4ffb906ec33146f76fb4a9141','note':'Claude Pass 4, frozen uploaded snapshot'},'views':{},'method':{'outer':'Pink: existing reference silhouette. Blue: actual transparent render alpha at 50% threshold. Figure scale is uniform, aligned crown to sole and centered at the feet. No independent width fitting.','inner':'Manually traced shaded boundaries, independently annotated on the Claude render. Approximate 10 px uncertainty. These are visual guides, not extracted topology or proof of exact correspondence. T-pose has no manually inferred inner lines.','authority':'Front and three-quarter are approved primary references. Back and T-pose are generated secondary interpretations.','render_provenance':'assets/render-provenance.json','measurements':'Distances are pixels on each aligned canvas. Widths are complete outer spans at fixed percentages of reference height. They include the arm pose, not isolated garment width.'}}
contact=Image.new('RGB',(1536,2400),'#eee9e5'); cd=ImageDraw.Draw(contact)
for index,v in enumerate(['front','three','back','tpose']):
    q=source[v];size=q['size'];shutil.copy2(SOURCE/f'reference-{v}.png',ASSETS/f'reference-{v}.png')
    im=Image.open(ASSETS/f'model-{v}.png').convert('RGBA')
    assert list(im.size)==size,(v,im.size,size)
    alpha=np.asarray(im)[:,:,3];m=(alpha>=128).astype(np.uint8)
    # Reject tiny disconnected noise but retain detached visible hands/accessories.
    count,labels,stats,_=cv2.connectedComponentsWithStats(m,8)
    components=[i for i in range(1,count) if stats[i,cv2.CC_STAT_AREA]>20]
    assert len(components)==1, (v,'Detached components require multipath contour support',components)
    m=np.isin(labels,components).astype(np.uint8)
    rp=q['contours']['reference'];mp=outer(m);r=fill(rp,size)
    a=np.array(rp);top,bottom=a[:,1].min(),a[:,1].max();height=bottom-top
    widths=[]
    for fraction in [.42,.46,.50,.56,.62,.68,.76,.82,.88,.92]:
        y=int(round(top+fraction*height));spans={};endpoints={}
        for k,mask in [('reference',r),('model',m)]:
            vals=[]
            for yy in range(y-2,y+3):
                xs=np.flatnonzero(mask[yy]);vals.append(int(xs[-1]-xs[0]) if len(xs) else 0)
            spans[k]=float(np.median(vals))
            xs=np.flatnonzero(mask[y]);endpoints[k]=[int(xs[0]),int(xs[-1])] if len(xs) else [0,0]
        widths.append({'height_fraction':fraction,'row':y,'width_px':spans,'spans':endpoints,'signed_error_px':spans['model']-spans['reference']})
    internal={}
    for name,g in q['internal'].items():
        if name in guides.get(v,{}):
            internal[name]={'reference':g['reference'],'model':guides[v][name],'uncertainty_px':10}
    d['views'][v]={'size':size,'reference':f'assets/reference-{v}.png','model':f'assets/model-{v}.png','contours':{'reference':rp,'model':mp},'internal':internal,'width_samples':widths,'metrics':metrics(r,m),'note':('Approved reference' if v in ['front','three'] else 'Generated secondary reference')+'; authored default outfit; '+('embedded TPose clip.' if v=='tpose' else 'Idle frame 0, arms down.')}
    bg=Image.new('RGBA',tuple(size),'#e7e1dc');bg.alpha_composite(im)
    ref=Image.open(ASSETS/f'reference-{v}.png').convert('RGBA');blend=Image.blend(ref,bg,.5).convert('RGB');draw=ImageDraw.Draw(blend)
    for key,color in [('reference',PINK),('model',BLUE)]:
        pts=rp if key=='reference' else mp;draw.line([tuple(p) for p in pts+[pts[0]]],fill=color,width=3)
        for g in internal.values():
            pts=g[key]
            if len(pts)>1:draw.line([tuple(p)for p in pts],fill=color,width=3)
    blend.save(ASSETS/f'overlay-{v}.jpg',quality=94)
    thumb=blend.copy();thumb.thumbnail((740,1120));col=index%2;row=index//2
    contact.paste(thumb,(col*768+(768-thumb.width)//2,row*1200+55));cd.text((col*768+18,row*1200+16),v.title()+' | pink reference, blue Claude',font=font,fill='#252525')
contact.save(ASSETS/'contact-sheet.jpg',quality=94)
(OUT/'data.json').write_text(json.dumps(d,separators=(',',':')))
print(json.dumps({v:q['metrics']for v,q in d['views'].items()},indent=2))
