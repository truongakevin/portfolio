"""Transform manually annotated blue guides with the exact image registration.

This preserves the prior annotations and never changes pink reference points.
A new three-quarter camera must be independently retraced using --three-guides.
"""
from pathlib import Path
import argparse,json
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path(__file__).with_name('inner-guides.json'));p.add_argument('--alignment',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--three-guides',type=Path);a=p.parse_args()
guides=json.loads(a.input.read_text());align=json.loads(a.alignment.read_text());result={}
for view,lines in guides.items():
    matrix=np.asarray(align[view]['matrix'],float)
    result[view]={name:np.column_stack([points,np.ones(len(points))]).dot(matrix.T).round(3).tolist() for name,points in lines.items()}
if a.three_guides:
    result['three']=json.loads(a.three_guides.read_text())
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
print(a.output)
