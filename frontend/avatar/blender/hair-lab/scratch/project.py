"""Derive frozen-camera affine projections in original GLB coordinates.
Uses original vertices only to calibrate coordinate transforms, never as new hair.
"""
from pathlib import Path
import json
fixture=Path(__file__).resolve().parents[2]/'claude-compare/render.py';text=fixture.read_text()
text=text.replace("lo,hi=bounds();sc=3.997/(hi[2]-lo[2]);", "measured_lo,measured_hi=bounds();lo=[-0.24845729768276215,-0.20985595881938934,-0.0006091700633987784];hi=[0.2585475444793701,0.22681249678134918,0.9853580594062805];sc=4.0538872698130755;")
insert='''import numpy as np,struct
from bpy_extras.object_utils import world_to_camera_view
raw=Path(a.model).read_bytes();jl=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jl]);buf=raw[28+jl:];ac=doc['accessors'][225];bv=doc['bufferViews'][ac['bufferView']];P=np.ndarray((ac['count'],3),dtype='<f4',buffer=buf,offset=bv.get('byteOffset',0)+ac.get('byteOffset',0)).copy();X=np.c_[P,np.ones(len(P))]
obj=next(ob for ob in mesh if ob.name.startswith('hair_messy'));ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();assert len(me.vertices)==len(P)
uv=[]
for vert in me.vertices:
 q=world_to_camera_view(s,cam,ev.matrix_world@vert.co);uv.append([q.x*sz[0],(1-q.y)*sz[1]])
A=np.linalg.lstsq(X,np.array(uv),rcond=None)[0].T;res=float(abs(X@A.T-uv).max());assert res<.01,res
fixture=json.load(open('/tmp/claude-skull/haired-aligned/fixed-registration.json'));R=np.array(fixture[view]['matrix']);AH=np.vstack([A,[0,0,0,1]]);result={'raw_projection':A.tolist(),'aligned_projection':(R@AH).tolist(),'maximum_residual_px':res};(out/f'projection-{view}.json').write_text(json.dumps(result,indent=2));ev.to_mesh_clear()
'''
text=text.replace('bpy.ops.render.render(write_still=True);', 'exec(PROJECTION);')
exec(compile(text,str(fixture),'exec'),dict(globals(),PROJECTION=insert))
