"""Freeze and render Claude's authored defaults, uniform image registration only.
Run Blender --background --python render.py -- --model ... --output ...
"""
import bpy,sys,argparse,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
ap=argparse.ArgumentParser();ap.add_argument('--model',required=True);ap.add_argument('--output',required=True);ap.add_argument('--three-yaw',type=float,default=-30);ap.add_argument('--three-pitch',type=float,default=6);ap.add_argument('--views',default='front,three,back,tpose');a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(Path(a.model).resolve()))
mesh=[o for o in bpy.data.objects if o.type=='MESH'];hides=set()
for o in mesh:
 if o.get('mk_default') or o.get('mk_always'):hides.update(filter(None,o.get('mk_hides','').split(',')))
for o in mesh:o.hide_render=not bool(o.get('mk_default') or o.get('mk_always')) or(o.get('mk_slot')=='body' and o.get('mk_variant') in hides)
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action=bpy.data.actions['Idle_MK_Rig'];s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
visible=[o for o in mesh if not o.hide_render]
def bounds():
 dg=bpy.context.evaluated_depsgraph_get();ps=[]
 for o in visible:
  ev=o.evaluated_get(dg);me=ev.to_mesh();ps += [ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear()
 return [min(v[i] for v in ps) for i in range(3)],[max(v[i] for v in ps) for i in range(3)]
lo,hi=bounds();sc=3.997/(hi[2]-lo[2]);root=bpy.data.objects.new('Review uniform normalization',None);s.collection.objects.link(root)
for o in list(bpy.data.objects):
 if o!=root and not o.parent:o.parent=root
root.scale=(sc,)*3;root.location=(-(lo[0]+hi[0])/2*sc,0,-lo[2]*sc);bpy.context.view_layer.update()
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.resolution_percentage=100;s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.view_settings.view_transform='Standard';s.view_settings.look='Medium High Contrast';s.view_settings.exposure=0;s.view_settings.gamma=1
world=bpy.data.worlds.new('Review world');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.75,.75,1);world.node_tree.nodes['Background'].inputs[1].default_value=.65;s.world=world
for name,loc,power,size in [('Key',(-3,-5,7),550,5),('Fill',(4,-2,4),230,4),('Rim',(1,4,6),350,3)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
camd=bpy.data.cameras.new('Review camera');cam=bpy.data.objects.new('Review camera',camd);s.collection.objects.link(cam);s.camera=cam;camd.type='ORTHO';camd.ortho_scale=4.48415
report={'model_sha256':hashlib.sha256(Path(a.model).read_bytes()).hexdigest(),'authored_defaults':[o.name for o in visible],'hidden_body':sorted(hides),'source_bounds':[lo,hi],'uniform_world_scale':sc,'views':{},'render':'Cycles16, transparent, Standard color management'}
for view,yaw,pitch,sz,act in [('front',0,0,(768,1152),'Idle'),('three',a.three_yaw,a.three_pitch,(768,1152),'Idle'),('back',180,0,(768,1152),'Idle'),('tpose',0,0,(1152,768),'TPose')]:
 if view not in a.views.split(','):continue
 camd.ortho_scale=4.48415*(1.5 if view=='tpose' else 1);rig.animation_data.action=bpy.data.actions[act+'_MK_Rig'];s.frame_set(0);bpy.context.view_layer.update();rad=math.radians(yaw);el=math.radians(pitch);target=Vector((0,0,1.9985));cam.location=target+Vector((12*math.sin(rad)*math.cos(el),-12*math.cos(rad)*math.cos(el),12*math.sin(el)));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();s.render.resolution_x,s.render.resolution_y=sz;s.render.filepath=str(out/f'raw-{view}.png');bpy.ops.render.render(write_still=True);report['views'][view]={'yaw':yaw,'pitch':pitch,'size':sz,'action':act,'frame':0,'ortho_scale':camd.ortho_scale}
(out/'render-provenance.json').write_text(json.dumps(report,indent=2))
