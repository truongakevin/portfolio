"""Apply the baseline camera registration unchanged to candidate renders."""
from pathlib import Path
import argparse,json
import numpy as np
import cv2
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--fixtures',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
align=json.load(open(a.fixtures/'alignment.json'));base=json.load(open(a.fixtures/('frozen-render-registration.json'if(a.fixtures/'frozen-render-registration.json').exists()else'render-provenance.json')));report={}
for v in ['front','three','back','tpose']:
 if not(a.raw/f'raw-{v}.png').exists():continue
 if v=='three':mat=np.vstack([align[v]['total_raw_to_aligned_matrix'],[0,0,1]])
 else:
  r=base['views'][v]['registration'];s=r['uniform_scale'];tx,ty=r['translate'];b=np.array([[s,0,tx],[0,s,ty],[0,0,1]]);mat=np.vstack([align[v]['matrix'],[0,0,1]])@b
 im=np.array(Image.open(a.raw/f'raw-{v}.png').convert('RGBA'));size=tuple(base['views'][v]['size']);im=cv2.warpAffine(im,mat[:2],size,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT);Image.fromarray(im).save(a.output/f'model-{v}.png');report[v]={'matrix':mat[:2].tolist(),'size':size,'registration':'Frozen baseline, no candidate fit'}
(a.output/'fixed-registration.json').write_text(json.dumps(report,indent=2))
