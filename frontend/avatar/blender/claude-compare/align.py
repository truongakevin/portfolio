"""Fit a whole rendered figure with one scale, translation and small roll.
No independent widths, mesh edits or part-specific image warps.
"""
from pathlib import Path
import argparse,json
import cv2,numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from PIL import Image

def points(mask):
 cs,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
 return np.concatenate(cs).reshape(-1,2).astype(float)[::3]

def fit(source,reference):
 center=source.mean(0); a=source-center; tree=cKDTree(reference)
 def transform(p):
  scale,dx,dy,ang=p;r=np.deg2rad(ang);rot=np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]])
  return scale*(a@rot.T)+center+[dx,dy]
 def loss(p):
  b=transform(p);ds=tree.query(b)[0];rev=cKDTree(b).query(reference)[0]
  return (np.minimum(ds,45).mean()+np.minimum(rev,45).mean())/2
 result=minimize(loss,[1,0,0,0],method='Powell',bounds=[(.96,1.04),(-35,35),(-25,25),(-2,2)],options={'xtol':.0001,'ftol':.00001,'maxiter':100})
 scale,dx,dy,ang=result.x;r=np.deg2rad(ang);rot=np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]])*scale
 matrix=np.column_stack([rot,center+np.array([dx,dy])-rot@center])
 return {'parameters':{'scale':float(scale),'translate':[float(dx),float(dy)],'roll_degrees':float(ang),'center':center.tolist()},'matrix':matrix.tolist(),'before_chamfer_px':loss([1,0,0,0]),'after_chamfer_px':loss(result.x)}
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 d=json.load(open(args.input/'data.json'));report={}
 for view,q in d['views'].items():
  im=Image.open(args.input/q['model']).convert('RGBA');m=np.array(im);fit_report=fit(points(m[:,:,3]>127),np.asarray(q['contours']['reference'])[::3]);matrix=np.array(fit_report['matrix']);out=cv2.warpAffine(m,matrix,tuple(q['size']),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
  Image.fromarray(out).save(args.output/f'model-{view}.png');report[view]=fit_report
 (args.output/'alignment.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
