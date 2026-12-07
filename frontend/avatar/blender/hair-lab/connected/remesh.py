"""Actual Blender solidify and voxel union on extracted Codex hair.
Outputs only a replacement hair mesh; target rig/other meshes are never imported.
"""
import bpy,json,struct,sys,argparse
import numpy as np
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--voxel',type=float,default=.0024);ap.add_argument('--smooth',type=float,default=.25);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=Path('/tmp/hair-lab-connected');out.mkdir(exist_ok=True)
raw=Path('/tmp/hair-lab-codex-v22/candidate.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:]
def arr(i):
 ac=d['accessors'][i];v=d['bufferViews'][ac['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[ac['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[ac['componentType']];return np.frombuffer(b,dtype=dt,count=ac['count']*k,offset=v.get('byteOffset',0)+ac.get('byteOffset',0)).reshape(-1,k)
node=next(x for x in d['nodes'] if x.get('name')=='hair_messy');pr=d['meshes'][node['mesh']]['primitives'];ps=[];fs=[]
for p in pr:
 q=arr(p['attributes']['POSITION']);f=arr(p['indices']).reshape(-1,3);fs.extend((f+len(ps)).tolist());ps.extend(q[:,[0,2,1]]*np.array([1,-1,1]))
bpy.ops.wm.read_factory_settings(use_empty=True);me=bpy.data.meshes.new('Source broad locks');me.from_pydata(ps,[],fs);me.update();o=bpy.data.objects.new('Connected broad locks',me);bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
# Merge coincident source triangle corners before thickening the open scalp.
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.000015);bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
solid=o.modifiers.new('Inner scalp support thickness','SOLIDIFY');solid.thickness=.004;solid.offset=-1;solid.use_even_offset=False;bpy.ops.object.modifier_apply(modifier=solid.name)
o.data.remesh_voxel_size=a.voxel;o.data.remesh_voxel_adaptivity=0; bpy.ops.object.voxel_remesh()
sm=o.modifiers.new('Gentle connected sculpt relaxation','SMOOTH');sm.factor=a.smooth;sm.iterations=3;bpy.ops.object.modifier_apply(modifier=sm.name)
# Retain broad faceted changes rather than minute marching-grid facets.
dec=o.modifiers.new('Surface topology cleanup','DECIMATE');dec.ratio=.5;bpy.ops.object.modifier_apply(modifier=dec.name)
tri=o.modifiers.new('Export triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
o.data.update();p=np.array([v.co[:] for v in o.data.vertices]);f=np.array([t.vertices[:] for t in o.data.polygons],dtype=np.uint32);p=p[:,[0,2,1]]*np.array([1,1,-1])
np.savez(out/'mesh.npz',positions=p.astype('<f4'),triangles=f)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'connected-sculpt.blend'))
(out/'remesh.json').write_text(json.dumps({'voxel_size':a.voxel,'solidify_inside':.004,'smooth_factor':a.smooth,'smooth_iterations':3,'decimate_ratio':.5,'vertices':len(p),'triangles':len(f),'method':'Blender solidify, actual voxel remesh union, gentle smoothing and decimation. Source broad-lock volume retained; local surface topology rebuilt.'},indent=2))
