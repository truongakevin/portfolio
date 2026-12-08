"""Contact sheets: each clip sampled across its loop from a fixed camera (workbench, fast).
Usage: blender --background --python render-motion.py -- MODEL.glb OUTDIR"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
model, out = sys.argv[sys.argv.index('--') + 1:][:2]
out = Path(out); out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model)
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for tr in rig.animation_data.nla_tracks:
    tr.mute = True
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'; scene.display.shading.light = 'STUDIO'; scene.display.shading.color_type = 'MATERIAL'
scene.render.resolution_x = 420; scene.render.resolution_y = 420; scene.render.fps = 24
scene.render.image_settings.file_format = 'PNG'
cam_data = bpy.data.cameras.new('C'); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('C', cam_data); scene.collection.objects.link(cam); scene.camera = cam
DUR = {'Sleep': 10, 'DeskWork': 8, 'LoungePhone': 8, 'ToiletSit': 12, 'CouchTV': 8, 'BrushTeeth': 8, 'Shower': 8}
PHASES = {'DeskWork': [0, .1, .3, .62, .8, .86], 'LoungePhone': [0, .15, .28, .55, .57, .8],
          'ToiletSit': [0, .22, .3, .45, .58, .7], 'Sleep': [0, .25, .35, .6, .78, .9],
          'CouchTV': [0, .12, .3, .4, .7, .88],
          'BrushTeeth': [0, .015, .25, .6, .84, .92],
          'Shower': [0, .2, .4, .6, .8, .92]}
VIEWS = {'Sleep': (0, 70), 'DeskWork': (-30, 10), 'LoungePhone': (-30, 10), 'ToiletSit': (-30, 10), 'CouchTV': (-30, 10), 'BrushTeeth': (-30, 10), 'Shower': (-20, 10)}
for name, dur in DUR.items():
    action = next(a for a in bpy.data.actions if a.name.startswith(name + '_MK_Rig'))
    rig.animation_data.action = action
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.shape_keys and o.data.shape_keys.animation_data:
            sk = o.data.shape_keys.animation_data
            for tr in sk.nla_tracks:
                tr.mute = tr.name != name
    yaw, pitch = VIEWS[name]
    scene.frame_set(0); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ps = []
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); ps.extend(ev.matrix_world @ v.co for v in me.vertices); ev.to_mesh_clear()
    lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
    target = rig.matrix_world @ rig.pose.bones['chest'].head; cam_data.ortho_scale = 0.75
    r, e = math.radians(yaw), math.radians(pitch)
    cam.location = target + Vector((3 * math.sin(r) * math.cos(e), -3 * math.cos(r) * math.cos(e), 3 * math.sin(e)))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for i, ph in enumerate(PHASES[name]):
        scene.frame_set(round(ph * dur * 24))
        scene.render.filepath = str(out / f'{name}-{i}-{ph:.2f}.png')
        bpy.ops.render.render(write_still=True)
