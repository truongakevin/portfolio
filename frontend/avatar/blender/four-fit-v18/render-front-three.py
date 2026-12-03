import os
"""Matched orthographic renders of an idle GLB, through Blender's Python."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
FIXTURE=Path(os.environ.get('AVATAR_FIXTURE_ROOT',str(ROOT.parent)))
sys.path.insert(0, str(FIXTURE / 'hoodie-v5'))
from prototype import load_glb, pose

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--prefix', default='candidate')
parser.add_argument('--yaw', type=float, default=-30)
parser.add_argument('--pitch', type=float, default=6)
parser.add_argument('--calibrate', action='store_true')
parser.add_argument('--side', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
source = args.input.resolve()

bpy.ops.wm.open_mainfile(filepath=str(FIXTURE / 'surface-v4/exported-review.blend'))
load_glb(source)
pose('idle', 1)
scene = bpy.context.scene
camera = scene.camera
scene.render.resolution_x = 768
scene.render.resolution_y = 1152
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.cycles.samples = 8 if args.calibrate else 16
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 4.48415

views = [('front', 0, 0), ('three', args.yaw, args.pitch)]
if args.side:
    views.append(('side', 90, 0))
if args.calibrate:
    views = [(f'cal-yaw{yaw:g}-pitch{pitch:g}', yaw, pitch)
             for yaw in [-25, -35] for pitch in [0, 6]]

report = {
    'source': str(source),
    'sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'pose': 'idle frame 1',
    'projection': 'orthographic',
    'ortho_scale': camera.data.ortho_scale,
    'resolution': [768, 1152],
    'samples': scene.cycles.samples,
    'views': {},
}
for name, yaw, pitch in views:
    rad = math.radians(yaw)
    elevation = math.radians(pitch)
    target = Vector((-.038925 * math.cos(rad), -.038925 * math.sin(rad), 1.94235))
    offset = Vector((12 * math.sin(rad) * math.cos(elevation),
                     -12 * math.cos(rad) * math.cos(elevation),
                     12 * math.sin(elevation)))
    camera.location = target + offset
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    output = ROOT / f'{args.prefix}-{name}.png'
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)
    report['views'][name] = {'yaw': yaw, 'pitch': pitch, 'target': list(target),
                             'location': list(camera.location), 'file': str(output)}

provenance = ROOT / f'{args.prefix}-render-provenance.json'
provenance.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'provenance': str(provenance), 'renders': [v['file'] for v in report['views'].values()]}))
