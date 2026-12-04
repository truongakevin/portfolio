"""Uniform crown/sole registration, foot-center translation. No width warping."""
import json,argparse
from pathlib import Path
import numpy as np
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--manifest',type=Path);a=p.parse_args();d=json.load(open(a.reference/'data.json'));a.output.mkdir(parents=True,exist_ok=True);report=json.load(open(a.raw/'render-provenance.json'));report['registration_method']='Per-view crown/sole uniform scale and near-sole center translation. No independent width scaling. Camera angles fixed. Registration is recomputed for this model snapshot, not old Codex transforms.'
if a.manifest:
 m=json.load(open(a.manifest));r=next(r for r in m['revisions'] if r['id']==m['current_revision']);assert r['sha256']==report['model_sha256'];report['revision']=r
for view in ['front','three','back','tpose']:
 im=Image.open(a.raw/f'raw-{view}.png').convert('RGBA');mask=np.array(im)[:,:,3]>127;ys,xs=np.where(mask);ref=np.asarray(d[view]['contours']['reference']);top,bot=int(ys.min()),int(ys.max());ta,tb=int(ref[:,1].min()),int(ref[:,1].max());sc=(tb-ta)/(bot-top);feet=xs[ys>bot-15];dest=ref[ref[:,1]>tb-15,0];tx=float((dest.min()+dest.max())/2-sc*(feet.min()+feet.max())/2);ty=float(ta-sc*top);aligned=im.transform(tuple(d[view]['size']),Image.Transform.AFFINE,(1/sc,0,-tx/sc,0,1/sc,-ty/sc),Image.Resampling.BICUBIC);aligned.save(a.output/f'model-{view}.png');report['views'][view]['registration']={'uniform_scale':sc,'translate':[tx,ty],'raw_bounds':[int(xs.min()),top,int(xs.max()),bot],'reference_top_bottom':[ta,tb]}
(a.output/'render-provenance.json').write_text(json.dumps(report,indent=2))
