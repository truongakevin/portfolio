"""Reduce marching-grid topology to web budget, keeping broad sculpt mass."""
import bpy,numpy as np,json
from pathlib import Path
out=Path('/tmp/hair-lab-connected');bpy.ops.wm.open_mainfile(filepath=str(out/'connected-sculpt.blend'));o=next(x for x in bpy.data.objects if x.type=='MESH');bpy.context.view_layer.objects.active=o;o.select_set(True)
dec=o.modifiers.new('Web budget collapse','DECIMATE');dec.ratio=min(1,24000/len(o.data.vertices));bpy.ops.object.modifier_apply(modifier=dec.name);o.data.update()
p=np.array([v.co[:] for v in o.data.vertices]);f=np.array([t.vertices[:] for t in o.data.polygons],dtype=np.uint32);p=p[:,[0,2,1]]*np.array([1,1,-1]);np.savez(out/'mesh.npz',positions=p.astype('<f4'),triangles=f)
r=json.load(open(out/'remesh.json'));r.update(vertices=len(p),triangles=len(f),web_budget_target_vertices=24000);(out/'remesh.json').write_text(json.dumps(r,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(out/'connected-sculpt-web.blend'))
