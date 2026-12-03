import bpy,sys,math,json,hashlib
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;sys.path.insert(0,str(P.parent/'hoodie-v5'));from prototype import load_glb,pose
bpy.ops.wm.open_mainfile(filepath=str(P.parent/'surface-v4/exported-review.blend'))
for name in ['before','candidate']:
 load_glb(P/f'{name}.glb');pose('idle',1);m=bpy.data.materials.new('Diagnostic uniform clay');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.4,.4,.4,1);bs.inputs['Roughness'].default_value=.85
 for obj in bpy.context.scene.objects:
  if obj.type=='MESH':
   for slot in obj.material_slots:slot.material=m
 s=bpy.context.scene;cam=s.camera;s.render.resolution_x=768;s.render.resolution_y=768;s.render.resolution_percentage=100;s.cycles.samples=24;s.render.film_transparent=True;cam.data.type='ORTHO';cam.data.ortho_scale=1.75;theta=math.radians(-30);phi=math.radians(6);target=Vector((0,0,1.65));cam.location=target+Vector((12*math.sin(theta)*math.cos(phi),-12*math.cos(theta)*math.cos(phi),12*math.sin(phi)));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=str(P/f'clay-{name}.png');bpy.ops.render.render(write_still=True)
