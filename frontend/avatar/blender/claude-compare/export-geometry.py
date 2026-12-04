"""Export unchanged authored-default evaluated Idle triangles for camera search.
Blender --background --python export-geometry.py -- --model FILE --output FILE.npz
"""
import bpy,argparse,sys
import numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--model',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(a.model.resolve()))
meshes=[o for o in bpy.data.objects if o.type=='MESH'];hidden=set()
for o in meshes:
 if o.get('mk_default') or o.get('mk_always'):hidden.update(filter(None,o.get('mk_hides','').split(',')))
visible=[o for o in meshes if (o.get('mk_default') or o.get('mk_always')) and not(o.get('mk_slot')=='body' and o.get('mk_variant') in hidden)]
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action=bpy.data.actions['Idle_MK_Rig'];bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get();vertices=[];triangles=[];offset=0
for o in visible:
 ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles();vertices.extend([list(ev.matrix_world@v.co) for v in me.vertices]);triangles.extend([[offset+i for i in t.vertices] for t in me.loop_triangles]);offset+=len(me.vertices);ev.to_mesh_clear()
# Normalize only for predictable camera-search numerical precision.
v=np.asarray(vertices);v-=v.min(0);v*=3.997/(v[:,2].max()-v[:,2].min());np.savez(a.output,vertices=v,triangles=np.asarray(triangles))
