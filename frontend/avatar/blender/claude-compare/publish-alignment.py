"""Assemble the reviewed before/after comparison without changing its GLB."""
from pathlib import Path
import json,shutil,subprocess,sys,argparse
ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--aligned',type=Path,required=True);ap.add_argument('--guides',type=Path,required=True);a=ap.parse_args()
root=Path(__file__).resolve().parents[2];out=root/'public/claude-compare';assets=out/'assets';before=json.load(open(a.baseline/'data.json'))
shutil.copy2(a.baseline/'data.json',assets/'before-data.json')
for v in before['views']:
 shutil.copy2(a.baseline/f'model-{v}.png',assets/f'model-before-{v}.png');shutil.copy2(a.aligned/f'model-{v}.png',assets/f'model-{v}.png')
shutil.copy2(a.guides,Path(__file__).parent/'inner-guides.json');subprocess.run([sys.executable,str(Path(__file__).parent/'contours.py')],check=True)
d=json.load(open(out/'data.json'));report=json.load(open(a.aligned/'alignment.json'));shutil.copy2(a.aligned/'alignment.json',assets/'alignment.json')
for v,q in d['views'].items():
 b=before['views'][v];q['before']={k:b[k] for k in ['contours','internal','width_samples','metrics']};q['before']['model']=f'assets/model-before-{v}.png';q['before']['note']='Before alignment · '+b['note'];q['note']='Aligned · '+q['note'];q['alignment']=report[v]
d['method']['outer']='Pink: unchanged reference silhouette. Blue: actual rendered model alpha. Whole-figure uniform scale, translation and small camera roll are fitted together; three-quarter also has a reviewed camera-angle adjustment. No width stretching or local body-part warps.'
d['method']['inner']='Blue inner guides follow the same alignment as the model; a changed camera view is independently retraced. Manual shaded-edge guides have approximately 10 px uncertainty. T-pose has no invented inner guides.'
d['alignment_report']='assets/alignment.json';(out/'data.json').write_text(json.dumps(d,separators=(',',':')))
