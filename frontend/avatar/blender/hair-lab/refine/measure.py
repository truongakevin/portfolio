"""Measure alpha holes and filled outer head silhouette without fitting either image."""
from pathlib import Path
import argparse,json
import cv2,numpy as np
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();report={'method':'Threshold aligned render alpha at128. Head region is rows0:500. Interior holes are the difference between largest filled external contour and occupied alpha. No new fit.','views':{}}
for v in ['front','three']:
 masks=[]
 for path in [a.before,a.after]:
  m=(np.array(Image.open(path/f'model-{v}.png'))[:500,:,3]>128).astype('uint8');cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);filled=np.zeros_like(m);cv2.drawContours(filled,cs,-1,1,-1);masks.append((m,filled))
 report['views'][v]={'external_head_silhouette_changed_pixels':int(np.count_nonzero(masks[0][1]!=masks[1][1])),'transparent_hole_pixels_before':int((masks[0][1]-masks[0][0]).sum()),'transparent_hole_pixels_after':int((masks[1][1]-masks[1][0]).sum())}
a.output.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
