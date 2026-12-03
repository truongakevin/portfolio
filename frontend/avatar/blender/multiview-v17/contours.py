from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,cv2,json,hashlib,argparse
P=Path(__file__).parent;pa=argparse.ArgumentParser();pa.add_argument('--before-prefix',default='before');pa.add_argument('--after-prefix',default='before');args=pa.parse_args()
polys={
'back':[(380,25),(449,29),(510,58),(566,108),(600,176),(616,216),(649,234),(644,258),(642,276),(613,300),(592,325),(590,348),(566,385),(547,410),(522,430),(500,445),(512,465),(527,496),(524,523),(548,574),(577,618),(601,656),(601,682),(589,700),(591,724),(581,736),(586,760),(584,793),(568,814),(554,805),(550,817),(566,852),(563,881),(577,922),(572,965),(551,997),(525,1016),(525,1069),(516,1077),(420,1076),(412,1063),(413,1019),(397,1004),(382,1012),(354,1016),(350,1067),(341,1076),(247,1076),(240,1064),(241,1017),(216,1004),(200,981),(190,950),(191,926),(205,881),(201,856),(217,823),(210,804),(199,812),(182,799),(176,765),(180,739),(175,725),(177,701),(165,681),(162,658),(170,635),(190,597),(215,556),(238,529),(237,503),(244,482),(261,457),(278,445),(258,433),(241,418),(234,399),(217,384),(202,366),(183,352),(174,326),(161,313),(142,306),(126,293),(121,280),(142,268),(130,262),(116,246)],
'tpose':[(576,22),(650,36),(704,75),(742,143),(760,169),(750,188),(755,205),(727,220),(716,245),(700,267),(674,283),(658,292),(650,307),(675,305),(691,309),(725,311),(785,309),(817,313),(835,328),(843,329),(843,334),(870,332),(900,340),(922,343),(923,349),(909,353),(890,354),(886,359),(842,360),(839,370),(811,387),(754,388),(702,384),(672,381),(660,380),(657,408),(663,443),(663,478),(670,495),(667,503),(670,531),(686,580),(709,622),(711,650),(699,678),(681,690),(676,719),(670,731),(600,731),(589,720),(588,695),(579,687),(571,693),(566,724),(560,733),(488,730),(475,718),(476,689),(460,675),(444,648),(434,623),(443,594),(454,554),(460,521),(476,502),(475,477),(474,437),(479,398),(481,379),(455,382),(409,386),(362,390),(330,389),(310,378),(305,368),(305,358),(267,361),(257,357),(253,352),(228,350),(226,344),(238,338),(270,330),(304,330),(306,319),(327,313),(372,309),(423,312),(459,311),(479,300),(490,286),(455,268),(435,246),(423,218),(404,209),(395,194),(398,180),(386,172),(389,157),(409,154),(424,127),(442,87),(478,52),(526,29)]}
sizes={'back':(768,1152),'tpose':(1152,768)};targets={'back':(48,1075,395),'tpose':(24,734,576)};data={};font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20)
def contour(mask):return max(cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea)[:,0,:].tolist()
def transform(im,sc,tx,ty,size):return im.transform(size,Image.Transform.AFFINE,(1/sc,0,-tx/sc,0,1/sc,-ty/sc),Image.Resampling.BICUBIC)
def align(im,mask,view,source=None):
 y,x=np.where(mask);top,bottom=y.min(),y.max();feet=np.where(mask&(np.indices(mask.shape)[0]>bottom-15))[1];cx=(feet.min()+feet.max())/2;ta,tb,tc=targets[view];sc=(tb-ta)/(bottom-top);tx=tc-sc*cx;ty=ta-sc*top
 return transform(im,sc,tx,ty,sizes[view]),dict(uniform_scale=float(sc),translate=[float(tx),float(ty)],source_bounds=[int(x.min()),int(top),int(x.max()),int(bottom)],foot_center=float(cx))
for view,size in sizes.items():
 ref=np.array(Image.open(P/f'reference-{view}-original.png').convert('RGB').resize(size));poly=np.array(polys[view],np.int32);m=np.zeros(ref.shape[:2],np.uint8);cv2.fillPoly(m,[poly],3);inside=cv2.erode((m>0).astype('uint8'),np.ones((13,13),np.uint8));m[inside>0]=1;exp=cv2.dilate((m>0).astype('uint8'),np.ones((15,15),np.uint8));m[(exp>0)&(m==0)]=2
 if view=='back':
  yy,xx=np.indices(m.shape);m[(yy<445)&(xx>90)&(xx<680)&(m==0)]=2;m[:23]=0;m[1078:]=0;m[:,:30]=0
 else:m[:19]=0;m[736:]=0
 cv2.grabCut(ref,m,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),5,cv2.GC_INIT_WITH_MASK);mask=np.isin(m,[1,3]);cs=contour(mask);check=ref.copy();cv2.polylines(check,[np.array(cs,np.int32)],True,(219,35,101),2);Image.fromarray(check).save(P/f'segmentation-{view}.jpg',quality=94);Image.fromarray(mask.astype('uint8')*255).save(P/f'reference-{view}-mask-raw.png')
 refim=Image.fromarray(ref).convert('RGBA');refim.putalpha(Image.fromarray(mask.astype('uint8')*255));aligned,ra=align(refim,mask,view);# preserve original background for opacity overlays
 full=transform(Image.fromarray(ref).convert('RGBA'),ra['uniform_scale'],*ra['translate'],size);full.save(P/f'reference-{view}.png');mask=np.array(aligned)[:,:,3]>127
 q={'size':list(size),'contours':{'reference':contour(mask)},'internal':{},'alignment':{'reference':ra},'inferred':True,'note':('Generated rear design is inferred from front/three-quarter references; hidden geometry is not verified.'if view=='back'else'Generated front T-pose is an inferred modeling-pose reference. Model pose is a static audit, original default remains arms down.'),'images':{}}
 ims={'reference':full}
 for version,prefix in [('before',args.before_prefix),('after',args.after_prefix)]:
  path=P/f'{prefix}-{view}.png';im=Image.open(path).convert('RGBA');ma=np.array(im)[:,:,3]>127;im,al=align(im,ma,view);im.save(P/f'model-{version}-{view}.png');q['contours'][version]=contour(np.array(im)[:,:,3]>127);q['alignment'][version]=al;ims[version]=im
  q['images'][version]=str(path)
  bg=Image.new('RGBA',size,'#e5dfda');base=Image.blend(full,Image.alpha_composite(bg,im),.5);dr=ImageDraw.Draw(base)
  for name,col in [('reference','#db2365'),(version,'#008ca8')]:dr.line([tuple(p)for p in q['contours'][name]]+[tuple(q['contours'][name][0])],fill=col,width=2)
  base.convert('RGB').save(P/f'overlay-{version}-{view}.jpg',quality=94)
 if view=='back':
  rawref=[[243,521],[254,541],[278,568],[311,589],[348,600],[383,603],[418,598],[454,584],[488,560],[514,536],[526,515]];rawmodel=[[311,549],[320,568],[345,590],[370,603],[396,611],[423,603],[448,587],[466,568],[475,548]]
  def points(pts,al):return [[x*al['uniform_scale']+al['translate'][0],y*al['uniform_scale']+al['translate'][1]]for x,y in pts]
  q['internal']['back hood lower fold']={'reference':points(rawref,q['alignment']['reference']),'before':points(rawmodel,q['alignment']['before']),'after':points(rawmodel,q['alignment']['after']),'uncertainty':10,'note':'Manually picked visible shaded lower hood fold, not a mesh-topology landmark. Check after each geometry revision.'}
 sheet=Image.new('RGB',(size[0]*2,size[1]+45),'#e5dfda');dr=ImageDraw.Draw(sheet)
 for i,v in enumerate(['before','after']):sheet.paste(Image.open(P/f'overlay-{v}-{view}.jpg'),(size[0]*i,45));dr.text((size[0]*i+12,10),v+' | pink reference, blue model',font=font,fill='#222')
 sheet.save(P/f'before-after-{view}.jpg',quality=94);data[view]=q

for q in data.values():
 q['before_sha']=json.loads((P/f'{args.before_prefix}-extra-provenance.json').read_text())['sha256']
 q['model_sha']=json.loads((P/f'{args.after_prefix}-extra-provenance.json').read_text())['sha256']
(P/'data-extra.json').write_text(json.dumps(data));print(json.dumps({v:q['alignment']for v,q in data.items()},indent=2))
