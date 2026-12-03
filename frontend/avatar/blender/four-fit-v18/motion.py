import os
import bpy,sys,math,json,hashlib
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;FIXTURE=Path(os.environ.get('AVATAR_FIXTURE_ROOT',str(P.parent)));sys.path.insert(0,str(FIXTURE/'hoodie-v5'));from prototype import load_glb,pose
bpy.ops.wm.open_mainfile(filepath=str(FIXTURE/'surface-v4/exported-review.blend'));load_glb(P/'candidate.glb');s=bpy.context.scene;cam=s.camera;s.render.resolution_x=768;s.render.resolution_y=1152;s.render.resolution_percentage=100;s.cycles.samples=16;s.render.film_transparent=True;cam.data.type='ORTHO';cam.data.ortho_scale=4.48415;theta=math.radians(-30);phi=math.radians(6);target=Vector((-.038925*math.cos(theta),-.038925*math.sin(theta),1.94235));cam.location=target+Vector((12*math.sin(theta)*math.cos(phi),-12*math.cos(theta)*math.cos(phi),12*math.sin(phi)));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
for action,frame in [('wave',25),('walk',18),('dance',30)]:
 pose(action,frame);s.render.filepath=str(P/f'motion-{action}.png');bpy.ops.render.render(write_still=True)
(P/'motion-provenance.json').write_text(json.dumps({'sha256':hashlib.sha256((P/'candidate.glb').read_bytes()).hexdigest(),'frames':{'wave':25,'walk':18,'dance':30}},indent=2))
