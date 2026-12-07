"""Test only retained source component cleanup on the unchanged layered mesh."""
from pathlib import Path
import sys
src=Path(__file__).resolve().parents[1]/'layered/build.py'
sys.path.insert(0,str(Path(__file__).parent))
s=src.read_text().replace("Path('/tmp/hair-lab-layered')","Path('/tmp/hair-lab-layered-seams')")
s=s.replace("import numpy as np","import numpy as np\nfrom cleanup import clean_retained\nseam_reports=[]")
s=s.replace("t=t[keep];ids=np.unique(t)","t=t[keep];t,sr=clean_retained(q,t,pi);seam_reports.append(sr);ids=np.unique(t)")
s+="\n(OUT/'seam-report.json').write_text(json.dumps(seam_reports,indent=2))\n"
exec(compile(s,str(src),'exec'),{'__file__':str(src)})
