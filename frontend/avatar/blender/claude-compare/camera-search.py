"""Search orthographic yaw/pitch using unchanged evaluated mesh triangles.
Geometry NPZ contains world vertices and triangulated faces from authored Idle.
Fitting is uniform crown/sole and whole-figure xy translation, never width warp.
"""
from pathlib import Path
import argparse,json,time
import numpy as np,cv2
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize
p=argparse.ArgumentParser();p.add_argument('--geometry',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
g=np.load(a.geometry);verts=g['vertices'];tris=g['triangles'];d=json.load(open(a.reference));q=d['views']['three'] if 'views' in d else d['three'];ref=np.asarray(q['contours']['reference']);factor=.375;size=(288,432);r=np.zeros(size[::-1],np.uint8);cv2.fillPoly(r,[np.int32(ref*factor)],1);redge=r-cv2.erode(r,np.ones((3,3),np.uint8));rd=distance_transform_edt(1-redge);ry,rx=np.where(redge);refpts=np.column_stack([rx,ry]);top,bottom=ref[:,1].min(),ref[:,1].max();foot=ref[ref[:,1]>bottom-15];fc=(foot[:,0].min()+foot[:,0].max())/2

def evaluate(yaw,pitch,save=False):
 y,p=np.deg2rad([yaw,pitch]);right=np.array([np.cos(y),np.sin(y),0]);up=np.array([-np.sin(y)*np.sin(p),np.cos(y)*np.sin(p),np.cos(p)]);proj=np.column_stack([verts@right,-verts@up]);ptop,pbot=proj[:,1].min(),proj[:,1].max();scale=(bottom-top)/(pbot-ptop);ff=proj[proj[:,1]>pbot-.055,0];tx=(ref[:,0].min()+ref[:,0].max())/2-(proj[:,0].min()+proj[:,0].max())/2*scale;ty=top-ptop*scale;xy=np.int32((proj*scale+[tx,ty])*factor);mask=np.zeros(size[::-1],np.uint8)
 for t in xy[tris]:cv2.fillConvexPoly(mask,t,1)
 edge=mask-cv2.erode(mask,np.ones((3,3),np.uint8));ey,ex=np.where(edge);pts=np.column_stack([ex,ey]);center=np.array(size)/2
 def warp(par):
  sc,dx,dy=par;matrix=np.array([[sc,0,center[0]*(1-sc)+dx],[0,sc,center[1]*(1-sc)+dy]]);return cv2.warpAffine(mask,matrix,size,flags=cv2.INTER_NEAREST)
 def loss(par):
  m=warp(par);e=m-cv2.erode(m,np.ones((3,3),np.uint8));dd=distance_transform_edt(1-e);return (np.minimum(rd[e>0],17).mean()+np.minimum(dd[redge>0],17).mean())/(2*factor)
 opt=minimize(loss,[1,0,0],method='Powell',bounds=[(.97,1.03),(-15,15),(-10,10)],options={'xtol':.0003,'ftol':.0001,'maxiter':20});m=warp(opt.x);iou=float(np.logical_and(m,r).sum()/np.logical_or(m,r).sum());score=float(loss(opt.x));rec={'yaw':yaw,'pitch':pitch,'chamfer_px':score,'iou':iou,'fit_scale':float(opt.x[0]),'translate_px':[float(v/factor) for v in opt.x[1:]],'initial_registration':{'scale':scale,'translate':[tx,ty]}}
 if save:cv2.imwrite(str(a.output/'best-search-mask.png'),m*255)
 return rec
records=[]
for yaw in range(-45,-9,5):
 for pitch in range(0,13,3):
  rr=evaluate(yaw,pitch);records.append(rr);print(json.dumps(rr),flush=True)
best=min(records,key=lambda z:z['chamfer_px']);coarse=best.copy()
for yaw in np.arange(best['yaw']-4,best['yaw']+4.1,2):
 for pitch in np.arange(max(-2,best['pitch']-2),best['pitch']+2.1,2):
  rr=evaluate(float(yaw),float(pitch));records.append(rr)
best=min(records,key=lambda z:z['chamfer_px']);evaluate(best['yaw'],best['pitch'],True);baseline=evaluate(-30,6);report={'baseline':baseline,'best':best,'coarse':coarse,'candidates':records,'method':'Projected unchanged triangles; uniform crown/sole and silhouette-center registration then limited whole figure uniformscale andtranslation. Objective symmetric raster chamfer at37.5percentresolution.'};(a.output/'camera-search.json').write_text(json.dumps(report,indent=2));print('BEST',json.dumps(best),flush=True)
