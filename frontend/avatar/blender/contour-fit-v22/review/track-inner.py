"""Track existing approximate shaded-boundary seeds on unchanged triangle topology."""
import bpy,json,sys,os,math,argparse
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).parent
ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--snapshot',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);F=Path(os.environ['AVATAR_FIXTURE_ROOT']);sys.path.insert(0,str(F/'hoodie-v5'));from prototype import load_glb,pose
D=json.loads((a.snapshot/'data.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(F/'surface-v4/exported-review.blend'));s=bpy.context.scene;cam=s.camera;cam.data.type='ORTHO';cam.data.ortho_scale=4.48415;s.render.resolution_x=768;s.render.resolution_y=1152;s.render.resolution_percentage=100
tracks={};result={}
def camera(view):
 yaw,pitch={'front':(0,0),'three':(-30,6),'back':(180,0)}[view];rad=math.radians(yaw);el=math.radians(pitch);target=Vector((-.038925*math.cos(rad),-.038925*math.sin(rad),1.94235));cam.location=target+Vector((12*math.sin(rad)*math.cos(el),-12*math.cos(rad)*math.cos(el),12*math.sin(el)));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.view_layer.update()
def uv(p,q):
 p=world_to_camera_view(s,cam,p);al=q['alignment_rule'];sc=al['uniform_scale'];tx,ty=al['translate'];return [p.x*768*sc+tx,(1-p.y)*1152*sc+ty]
load_glb(P/'before.glb');pose('idle',1)
for view in ['front','three','back']:
 camera(view);q=D[view];al=q['alignment_rule'];sc=al['uniform_scale'];tx,ty=al['translate'];dep=bpy.context.evaluated_depsgraph_get();tracks[view]={};result[view]={}
 right=cam.matrix_world.to_quaternion()@Vector((1,0,0));up=cam.matrix_world.to_quaternion()@Vector((0,1,0));direction=cam.matrix_world.to_quaternion()@Vector((0,0,-1));unit=1152/cam.data.ortho_scale
 for name,g in q['internal'].items():
  rows=[];old=[];refs=[]
  for index,pt in enumerate(g['after']):
   x,y=(pt[0]-tx)/sc,(pt[1]-ty)/sc;origin=cam.location+right*((x-384)/unit)+up*((576-y)/unit);hit,loc,norm,face,ob,matrix=s.ray_cast(dep,origin,direction)
   if not hit or ob.type!='MESH':continue
   ev=ob.evaluated_get(dep);poly=ev.data.polygons[face];ids=list(poly.vertices)
   if len(ids)!=3:continue
   pts=[ev.matrix_world@ev.data.vertices[i].co for i in ids];v0,v1,v2=pts[1]-pts[0],pts[2]-pts[0],loc-pts[0];d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);d20=v2.dot(v0);d21=v2.dot(v1);den=d00*d11-d01*d01
   if abs(den)<1e-15:continue
   v=(d11*d20-d01*d21)/den;w=(d00*d21-d01*d20)/den;bc=[1-v-w,v,w]
   rows.append({'vertex_count':len(ob.data.vertices),'vertices':ids,'barycentric':bc,'index':index});old.append(uv(loc,q));refs.append(g['reference'][index] if len(g['reference'])==len(g['after']) else None)
  # Rear curve has unequal seed counts: keep the original full reference curve.
  tracks[view][name]=rows;result[view][name]={'reference':refs if all(p is not None for p in refs) else g['reference'],'before':old,'uncertainty':10,'note':'Approximate shaded-boundary seeds raycast onto the baseline mesh and tracked by triangle barycentric coordinates. This follows surface points, not an automatic detection of the new shading edge.'}
load_glb(a.candidate);pose('idle',1);dep=bpy.context.evaluated_depsgraph_get()
for view in tracks:
 camera(view);q=D[view]
 for name,rows in tracks[view].items():
  new=[]
  for row in rows:
   obs=[o for o in s.objects if o.type=='MESH' and len(o.data.vertices)==row['vertex_count']];assert len(obs)==1,(row['vertex_count'],len(obs));ev=obs[0].evaluated_get(dep);p=sum((ev.matrix_world@ev.data.vertices[i].co*w for i,w in zip(row['vertices'],row['barycentric'])),Vector());new.append(uv(p,q))
  result[view][name]['after']=new
result['tpose']={};a.output.write_text(json.dumps({'guides':result,'tracking':tracks},indent=2));print('Tracked',sum(len(x) for v in tracks.values() for x in v.values()),'surface landmarks')
