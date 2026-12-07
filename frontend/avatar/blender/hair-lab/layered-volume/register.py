"""Use saved fixed baseline matrices verbatim, no candidate fitting."""
from pathlib import Path
import json,cv2,numpy as np
from PIL import Image
root=Path('/tmp/hair-lab-layered-volume');out=root/'aligned';out.mkdir(exist_ok=True);r=json.load(open('/tmp/claude-skull/haired-aligned/fixed-registration.json'))
for v in ['front','three','back']:
 a=np.asarray(Image.open(root/'render2'/f'raw-{v}.png').convert('RGBA'));q=r[v];a=cv2.warpAffine(a,np.array(q['matrix']),tuple(q['size']),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT);Image.fromarray(a).save(out/f'model-{v}.png')
(out/'fixed-registration.json').write_text(json.dumps(r,indent=2))
