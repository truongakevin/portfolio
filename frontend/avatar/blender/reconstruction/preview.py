import bpy,json,pathlib,math
from mathutils import Vector
root=pathlib.Path(__file__).parent
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
p=str(root/'source.glb')
bpy.ops.import_scene.gltf(filepath=p)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
points=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)));ctr=(lo+hi)/2;scale=4/(hi.z-lo.z)
mat=bpy.data.materials.new('clay');mat.diffuse_color=(.56,.56,.56,1)
for o in meshes:
 o.location=(o.location-Vector((ctr.x,ctr.y,lo.z)))*scale;o.scale*=scale;o.data.materials.clear();o.data.materials.append(mat)
 for f in o.data.polygons:f.use_smooth=True
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24
sc.world.color=(.35,.35,.35)
for loc,power,size in [((-4,-6,7),900,5),((4,-2,5),600,4),((0,4,7),900,4)]:
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=5.5;sc.camera=cam
sc.render.resolution_x=960;sc.render.resolution_y=960;sc.render.resolution_percentage=100
for name,loc in [('front',(0,-10,2.1)),('three',(6,-10,3)),('back',(0,10,2.1))]:
 cam.location=loc;cam.rotation_euler=(Vector((0,0,2))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(root/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'review.blend'))
