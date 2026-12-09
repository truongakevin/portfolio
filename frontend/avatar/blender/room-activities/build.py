"""Selected Mini Kevin room rig, seven lively activity loops in actual bone basis."""
import bpy,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
OUT=Path('/tmp/room-avatar-activities');OUT.mkdir(exist_ok=True)
# Kept beside this script, made from a studio export by trim_source.py.
SOURCE=Path(__file__).resolve().with_name('source.glb')
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(SOURCE))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
# Every outfit, face and accessory ships, so minime can wear whatever the studio
# shows. "worn" is the default look, used to drape the blanket and measure poses.
meshes=[o for o in bpy.data.objects if o.type=='MESH']
for o in meshes:
 if o.get('mk_slot')=='hair':o['mk_default']=1 if o.get('mk_variant')=='lab_volume' else 0
hides=set()
for o in meshes:
 if o.get('mk_default') or o.get('mk_always'):hides.update(filter(None,o.get('mk_hides','').split(',')))
worn={o.name for o in meshes if(o.get('mk_default') or o.get('mk_always'))and not(o.get('mk_slot')=='body' and o.get('mk_variant')in hides)}
for o in meshes:
 if not o.get('mk_slot'):bpy.data.objects.remove(o,do_unlink=True)
if not rig.animation_data:rig.animation_data_create()
for tr in list(rig.animation_data.nla_tracks):rig.animation_data.nla_tracks.remove(tr)
rig.animation_data.action=None
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
for o in bpy.data.objects:
 if o.type=='MESH' and o.data.shape_keys:
  if o.data.shape_keys.animation_data:o.data.shape_keys.animation_data_clear()
  for k in o.data.shape_keys.key_blocks:k.value=0
scene=bpy.context.scene;scene.render.fps=24
DURATIONS={'Sleep':10,'DeskWork':8,'LoungePhone':8,'ToiletSit':12,'CouchTV':8,'BrushTeeth':8,'Shower':8}
MOUTH=None
rest={b.name:b.matrix_local.to_quaternion()for b in rig.data.bones}
rest_direction={b.name:(b.tail_local-b.head_local).normalized()for b in rig.data.bones}
def direction(name,v):
 p=rig.pose.bones[name];b=rig.data.bones[name];parent=p.parent
 chain=(parent.matrix.to_quaternion()@parent.bone.matrix_local.to_quaternion().inverted()@rest[name])if parent else rest[name]
 desired=rest_direction[name].rotation_difference(Vector(v).normalized())@rest[name]
 p.rotation_quaternion=chain.inverted()@desired;bpy.context.view_layer.update()
def reset():
 for p in rig.pose.bones:p.rotation_mode='QUATERNION';p.location=(0,0,0);p.scale=(1,1,1);p.rotation_quaternion=(1,0,0,0)
 bpy.context.view_layer.update()
def pose(activity,t):
 reset()
 if activity=='BrushTeeth':return brush_pose(t)
 if activity=='Shower':return shower_pose(t)
 if activity=='ToiletSit':return toilet_pose(t)
 # Big readable beats are driven through world directions (Blender: +Z up, -Y front),
 # so they cannot bend the wrong way. All terms loop seamlessly over t in [0,1].
 S=lambda k,ph=0:math.sin(2*math.pi*(k*t+ph))
 def bump(c,w):
  d=((t-c+.5)%1)-.5;return math.exp(-(d/w)**2)
 def mix(a,b,k):return tuple(x+(y-x)*k for x,y in zip(a,b))
 stretch=bump(.86,.055)if activity=='DeskWork'else 0
 laugh=bump(.55,.06)if activity=='LoungePhone'else 0
 hunch=bump(.30,.12)if activity=='ToiletSit'else 0
 knee=bump(.6,.14)if activity=='Sleep'else 0
 typing=(1-bump(.62,.11))*(1-stretch)if activity=='DeskWork'else 0
 chuckle=bump(.70,.06)if activity=='CouchTV'else 0
 # Upright body directions. Sleep whole-rig orientation is applied last.
 lean=(-.04+.24*stretch if activity=='DeskWork' else .42-laugh*(.12+.05*S(16)) if activity=='LoungePhone' else .36-chuckle*(.14+.05*S(16)) if activity=='CouchTV' else -.22*hunch)
 direction('spine',(0,lean,1));direction('chest',(0,lean,1))
 if activity=='Sleep':direction('spine',(-.05,-.10,1));direction('chest',(-.12,-.16,1));direction('neck',(-.34,-.10,1));direction('head',(-.20,-.06,1))
 elif activity=='LoungePhone':direction('neck',(0,-.04+.16*laugh,1));direction('head',(0,-.22+.30*laugh,1))
 elif activity=='DeskWork':direction('head',(0,-.12+.30*stretch,1))
 if activity=='CouchTV':direction('neck',(0,.02,1));direction('head',(0,-.08+.20*chuckle,1))
 for side,s in [('L',1),('R',-1)]:
  if activity=='Sleep':
   # Side sleeper (left side down, applied by the root rotation): knees drawn up and
   # staggered, bottom (left) forearm up by the face, top (right) arm draped forward.
   if side=='L':
    direction('thigh.L',(.02,-.70,-.71));direction('shin.L',(0,.42,-.91))
    direction('upper_arm.L',(.04,-.88,-.47));direction('forearm.L',(-.05,-.35,.94));direction('hand.L',(-.05,-.2,1))
   else:
    k=knee
    direction('thigh.R',mix((-.02,-.86,-.51),(-.02,-.98,-.18),k));direction('shin.R',mix((0,.30,-.95),(0,.62,-.78),k))
    direction('upper_arm.R',(-.10,-.55,-.83));direction('forearm.R',(.05,-.97,-.22));direction('hand.R',(.05,-.9,-.42))
   direction('foot.'+side,(0,-1,-.25))
  elif activity=='LoungePhone':
   # Lounging: reclined on the backrest, right leg stretched along the seat, left knee up.
   if side=='L':direction('thigh.L',(.16,-.72,.68));direction('shin.L',(-.02,-.58,-.81));direction('foot.L',(.05,-1,-.08))
   else:direction('thigh.R',(-.12,-1,.02));direction('shin.R',(.02,-1,-.07));direction('foot.R',(-.10,-.45,.89))
   direction('upper_arm.'+side,(s*.18,-.66,-.73));direction('forearm.'+side,(-s*.40,-.87,.28));direction('hand.'+side,(-s*.38,-.86,.34))
  elif activity=='CouchTV':
   # Sunk into the couch watching TV: legs out with ankles together, remote in the right hand.
   direction('thigh.'+side,(s*.16,-1,.03));direction('shin.'+side,(-s*.09,-1,-.07));direction('foot.'+side,(s*.12,-.45,.89))
   if side=='L':direction('upper_arm.L',(.42,.02,-.90));direction('forearm.L',(.30,-.62,-.72));direction('hand.L',(.05,-.9,-.42))
   else:direction('upper_arm.R',(-.14,-.36,-.92));direction('forearm.R',(.22,-.94,.24));direction('hand.R',(.12,-.98,.10))
  else:
   spread=.10 if activity=='ToiletSit' else .03
   direction('thigh.'+side,(s*spread,-1,-.015));direction('shin.'+side,(s*.025,.04,-1));direction('foot.'+side,(0,-1,-.20))
   if activity=='DeskWork':
    tap=.43+.17*typing*(S(12)if side=='L'else S(12,.5))
    direction('upper_arm.'+side,mix((s*.16,-.40,-.90),(s*.45,.10,.90),stretch));direction('forearm.'+side,mix((-s*.34,-1,tap),(-s*.85,.15,.35),stretch));direction('hand.'+side,mix((0,-1,-.10),(-s*.6,.2,.2),stretch))
   else:
    direction('upper_arm.'+side,(s*.08,-.35,-.94));direction('forearm.'+side,(-s*.18,-.9,-.6));direction('hand.'+side,(0,-1,-.12))
  direction('fingers.'+side,(-s*.60,-.68,.42)if activity=='LoungePhone'else(0,-1,-.06)if activity=='DeskWork'else(0,-.1,-1))
 motion(activity,t)
 if activity=='Sleep':rig.pose.bones['root'].rotation_quaternion=SLEEP_ROOT
 bpy.context.view_layer.update()
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def mouth_rest():
 o=next(o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('mouth'))
 pts=[o.matrix_world@v.co for v in o.data.vertices]
 return sum(pts,Vector())/len(pts)
def reach(side,wrist,pole,hand_dir,turn=None):
 turn=turn or direction
 # Two-bone IK: place the wrist on a target, elbow bent toward the pole.
 up=rig.pose.bones['upper_arm.'+side];a=up.bone.length;b=rig.pose.bones['forearm.'+side].bone.length
 shoulder=up.head.copy();d=Vector(wrist)-shoulder;n=max(abs(a-b)+1e-4,min(d.length,a+b-1e-4));d.normalize()
 along=(a*a-b*b+n*n)/(2*n);out=math.sqrt(max(0,a*a-along*along))
 p=Vector(pole);p=(p-d*p.dot(d)).normalized();elbow=shoulder+d*along+p*out
 turn('upper_arm.'+side,elbow-shoulder);turn('forearm.'+side,shoulder+d*n-elbow);turn('hand.'+side,hand_dir)
def aim(name,v):
 # Swing from where the parent already carries the bone, so raised arms keep a stable twist.
 p=rig.pose.bones[name];p.rotation_quaternion=(1,0,0,0);bpy.context.view_layer.update()
 carried=p.matrix.to_quaternion();current=(p.tail-p.head).normalized()
 wanted=current.rotation_difference(Vector(v).normalized())@carried
 p.rotation_quaternion=carried.inverted()@wanted;bpy.context.view_layer.update()
def shower_pose(t):
 """Under the shower: lather the hair, tip back to rinse, then wash chest and shoulder."""
 S=lambda k,ph=0:math.sin(2*math.pi*(k*t+ph))
 def window(a,b,e=.17):
  step=lambda v:0 if v<=0 else 1 if v>=1 else v*v*(3-2*v)
  return max(step((x-a)/e+.5)*step((b-x)/e+.5)for x in (t-1,t,t+1))
 lather=window(0,.48);rinse=window(.48,.72);wash=max(0,1-lather-rinse)
 lean=.17*rinse-.04*wash
 sway=.06*S(2)
 direction('spine',(sway*.5,lean*.5,1));direction('chest',(sway,lean,1));direction('neck',(sway*.5,lean*1.2-.02,1))
 direction('head',(.07*S(4)*lather+.05*S(2),lean*1.6-.05*lather,1))
 for side,s in [('L',1),('R',-1)]:
  direction('thigh.'+side,(s*.05,0,-1));direction('shin.'+side,(0,0,-1))
 chest=rig.pose.bones['chest'].head
 for side,s in [('L',1),('R',-1)]:
  ph=0 if side=='L' else .5
  hair=Vector((s*.20,-.085+.015*math.cos(2*math.pi*(7*t+ph)),.655+.015*S(7,ph)))
  front=Vector((s*.105,-.13,.40+.02*S(5,ph)))
  if side=='R':rub=Vector((.02+.035*S(6),-.185,.46+.022*S(6,.25)))
  else:rub=Vector((.15,-.07,.37))
  wrist=hair*lather+front*rinse+rub*wash
  hand=Vector((-s*.25,-.15,1))*lather+Vector((-s*.7,-.3,.4))*rinse+Vector((-s*.8,-.3,.15))*wash
  reach(side,wrist,(s,.25,-.55),hand,aim)
  aim('fingers.'+side,Vector((-s*.5,-.2,.8))*lather+Vector((-s*.8,-.3,0))*(1-lather))
def toilet_pose(t):
 """Scroll a phone and swing the legs, laugh at something, then pull some toilet paper."""
 S=lambda k,ph=0:math.sin(2*math.pi*(k*t+ph))
 def window(a,b,e=.09):
  step=lambda v:0 if v<=0 else 1 if v>=1 else v*v*(3-2*v)
  return max(step((x-a)/e+.5)*step((b-x)/e+.5)for x in (t-1,t,t+1))
 paper=window(.67,.93,.08);laugh=window(.34,.46,.08)
 lean=(-.10+.26*laugh+.02*laugh*S(30))*(1-paper)-.14*paper
 direction('spine',(0,lean*.8,1));direction('chest',(.025*S(5)*(1-paper),lean,1))
 direction('neck',(0,lean*.6-.12*(1-laugh)*(1-paper),1))
 direction('head',(.10*S(2,.1)*(1-paper)+.12*paper,(-.32+.55*laugh+.05*laugh*S(30,.2))*(1-paper)-.30*paper,1))
 for side,s in [('L',1),('R',-1)]:
  # Legs take turns kicking out, wider while laughing, and settle for the paper.
  swing=.5+.5*S(9,0 if side=='L' else .5)
  kick=swing*swing*(1.0+.3*laugh)*(1-.85*paper)
  direction('thigh.'+side,(s*.10,-1,-.015+.07*kick))
  direction('shin.'+side,(s*.025,.12-1.05*kick,-1))
  direction('foot.'+side,(s*.05,-1,-.35+.75*kick))
 arms=[bone+'.'+side for side in 'LR' for bone in ('upper_arm','forearm','hand','fingers')]
 # Phone hold: the same arm directions as the lounge chair, so the phone sits the same way.
 for side,s in [('L',1),('R',-1)]:
  direction('upper_arm.'+side,(s*.18,-.66,-.73));direction('forearm.'+side,(-s*.40,-.87,.28));direction('hand.'+side,(-s*.38,-.86,.34))
  direction('fingers.'+side,(-s*.60,-.68,.42))
 rot('fingertips.R',X,.06+.40*max(0.,S(14))*(1-laugh));rot('fingers.R',X,.05*S(14,.1))
 if paper<1e-6:return
 phone={n:rig.pose.bones[n].rotation_quaternion.copy()for n in arms}
 pull=.5-.5*math.cos(2*math.pi*max(0,min(1,(t-.72)/.18))*2)
 for side,s in [('L',1),('R',-1)]:
  if side=='R':sheet=Vector((-.015-.12*pull,-.185,.43-.05*pull));pole=(-1,.15,-.6)
  else:sheet=Vector((.085,-.17,.43));pole=(1,.2,-.5)
  reach(side,sheet,pole,(-s*.65,-.65,.1),aim)
  aim('fingers.'+side,(-s*.7,-.6,-.1))
 for n in arms:
  q=rig.pose.bones[n].rotation_quaternion.copy();q.make_compatible(phone[n])
  rig.pose.bones[n].rotation_quaternion=phone[n].slerp(q,paper)
 bpy.context.view_layer.update()
def make_blanket():
 """A blanket draped over the sleeping pose: the envelope of the body across the whole loop,
 resting just above the puffy duvet (model y -0.137), open above the shoulders."""
 x0,x1,z0,z1,nx,nz=-.40,.46,-.47,.33,45,43;bed=-.137
 raw=[[bed]*nz for _ in range(nx)]
 skip=('body_head','body_neck','hair','eyes','mouth','pants_shorts','body_torso','body_upperarms','body_thighs','body_shins','body_feet')
 dx,dz=(x1-x0)/(nx-1),(z1-z0)/(nz-1)
 for k in range(20):
  pose('Sleep',k/20);dg=bpy.context.evaluated_depsgraph_get()
  for o in bpy.data.objects:
   if o.type!='MESH' or o.name not in worn or o.name.startswith(skip):continue
   ev=o.evaluated_get(dg);me=ev.to_mesh()
   for v in me.vertices:
    w=ev.matrix_world@v.co;x,y,z=w.x,w.z,-w.y
    i,j=round((x-x0)/dx),round((z-z0)/dz)
    for a in range(i-2,i+3):
     for b in range(j-2,j+3):
      if 0<=a<nx and 0<=b<nz:raw[a][b]=max(raw[a][b],y)
   ev.to_mesh_clear()
 soft=[row[:] for row in raw]
 for _ in range(10):
  soft=[[max(raw[i][j],sum(soft[min(nx-1,max(0,i+a))][min(nz-1,max(0,j+b))]for a in (-1,0,1)for b in (-1,0,1))/9)for j in range(nz)]for i in range(nx)]
 verts=[];faces=[];band=[]
 smooth=lambda v:0 if v<=0 else 1 if v>=1 else v*v*(3-2*v)
 for i in range(nx):
  for j in range(nz):
   x,z=x0+i*dx,z0+j*dz
   edge=smooth(min(x-x0,x1-x)/.09)*smooth(min((z-z0)/.025,(z1-z)/.07))
   fold=.005*math.sin(x*31+z*9)*math.sin(z*23)+(.012 if z-z0<.075 else 0)
   y=bed-.012+(soft[i][j]+.016+fold-bed+.012)*max(edge,.04 if soft[i][j]<=bed+.001 else min(1,edge*3))
   verts.append((x,-z,y))
 for i in range(nx-1):
  for j in range(nz-1):
   a=i*nz+j;faces.append((a,a+1,a+nz+1,a+nz));band.append(1 if j*dz<.075 else 0)
 mesh=bpy.data.meshes.new('sleep_blanket');mesh.from_pydata(verts,[],faces);mesh.update()
 for name,color in [('blanket',(.0976,.1046,.1170,1)),('blanket_fold',(.1590,.1683,.1812,1))]:
  m=bpy.data.materials.new(name);m.use_nodes=True;bsdf=m.node_tree.nodes['Principled BSDF']
  bsdf.inputs['Base Color'].default_value=color;bsdf.inputs['Roughness'].default_value=.95;m.diffuse_color=color;bsdf.inputs['Roughness'].default_value=1;m.use_backface_culling=False
  mesh.materials.append(m)
 for p,k in zip(mesh.polygons,band):p.material_index=k;p.use_smooth=True
 o=bpy.data.objects.new('sleep_blanket',mesh);bpy.context.scene.collection.objects.link(o)
 reset()
def brush_pose(t):
 """Standing on a step stool at the vanity: scrub, glance side to side, lean in to spit."""
 S=lambda k,ph=0:math.sin(2*math.pi*(k*t+ph))
 d=((t-.84+.5)%1)-.5;spit=math.exp(-(d/.055)**2)
 lean=-.05-.30*spit
 direction('spine',(0,lean,1));direction('chest',(0,lean,1));direction('neck',(0,lean-.04*S(2),1))
 direction('head',(.07*S(1)*(1-spit),lean-.05,1))
 for side,s in [('L',1),('R',-1)]:
  direction('thigh.'+side,(s*.03,0,-1));direction('shin.'+side,(0,0,-1))
 head=rig.pose.bones['head'];mouth=head.matrix@head.bone.matrix_local.inverted()@MOUTH
 scrub=.013*S(12)*(1-spit)
 wrist=mouth+Vector((-.085+scrub,-.025,-.075+.012*spit))
 reach('R',wrist,(-1,.1,-.6),(.62,-.15,.55))
 reach('L',(.15,-.14-.03*spit,.455),(1,.35,-.4),(-.1,-1,-.2))
 direction('fingers.R',(.55,-.5,.1));direction('fingers.L',(0,-1,-.35))
 rot('foot.L',X,.16*max(0.,S(8))*math.exp(-(((t-.35+.5)%1-.5)/.12)**2))
def side_root(sign):
 r0=rig.data.bones['root'].matrix_local.to_quaternion();l0=Quaternion((1,0,0),-math.pi/2)
 w0=r0@l0@r0.inverted();long=w0@Vector((0,0,1))
 return r0.inverted()@Quaternion(long,sign*math.pi/2)@w0@r0
def choose_sleep_root():
 # Pick the roll that puts Kevin's left side on the mattress (left hand lower than right).
 global SLEEP_ROOT
 for sign in (1,-1):
  SLEEP_ROOT=side_root(sign);pose('Sleep',0)
  m=rig.matrix_world;l=(m@rig.pose.bones['upper_arm.L'].head).z;r=(m@rig.pose.bones['upper_arm.R'].head).z
  if l<r-.05:print('sleep roll sign',sign,'left shoulder',round(l,3),'right',round(r,3));return
 raise SystemExit('no roll puts the left side down')
SLEEP_ROOT=None
def rot(name,axis,angle):
 # Local-axis offset layered on the base pose; children inherit it.
 if abs(angle)>1e-6:p=rig.pose.bones[name];p.rotation_quaternion=p.rotation_quaternion@Quaternion(axis,angle)
def motion(activity,t):
 """Lively loops. Every term repeats a whole number of times per clip, so loops are seamless.
 Hips and the seat/mattress contact stay fixed; only spine, head, limbs and fingers move."""
 S=lambda k,ph=0:math.sin(2*math.pi*(k*t+ph))
 def bump(c,w):
  d=((t-c+.5)%1)-.5;return math.exp(-(d/w)**2)
 up=lambda v:max(0.,v)
 if activity=='DeskWork':
  look=bump(.62,.11);typing=(1-look)*(1-bump(.86,.055))
  rot('spine',X,.035*S(1));rot('spine',Y,.06*look);rot('chest',X,.02*S(4))
  rot('neck',X,.04*S(2));rot('head',Y,.38*look);rot('head',Z,.05*S(1));rot('head',X,.05*up(S(6))*typing)
  rot('hand.L',X,.18*S(12,.15)*typing);rot('hand.R',X,.18*S(12,.65)*typing)
  rot('forearm.R',Z,.14*S(3)*look);rot('hand.R',Z,.10*S(3,.25)*look)
  for s,ph in [('L',0),('R',.5)]:rot('fingers.'+s,X,.6*up(S(24,ph))*typing)
  rot('foot.L',X,.28*up(S(8))*bump(.22,.13))
 elif activity=='LoungePhone':
  laugh=bump(.55,.05)
  rot('spine',Z,.045*S(1));rot('chest',X,.022*S(4)+.07*S(16)*laugh)
  rot('head',Z,.11*S(1,.1));rot('head',X,.05*S(2)+.09*S(16,.1)*laugh)
  rot('fingertips.R',X,.06+.40*up(S(8)));rot('fingers.R',X,.05*S(8,.1))
  rot('upper_arm.L',X,.18*bump(.28,.07));rot('forearm.L',X,.28*bump(.28,.07))
  rot('thigh.L',Z,.09*S(2,.3));rot('foot.R',X,.22*S(6,.4))
 elif activity=='CouchTV':
  chuckle=bump(.70,.05);click=bump(.30,.035)+bump(.40,.035)
  rot('spine',Z,.03*S(1));rot('chest',X,.025*S(4)+.07*S(16)*chuckle)
  rot('head',Z,.12*S(1,.2));rot('head',Y,.16*bump(.12,.09));rot('head',X,.03*S(2)+.08*S(16,.1)*chuckle)
  rot('forearm.R',X,.16*bump(.35,.09));rot('hand.R',X,.28*click)
  rot('foot.L',X,.20*S(4));rot('foot.R',X,.20*S(4,.5))
  rot('fingers.L',X,.45*max(0.,S(12))*bump(.88,.07))
 elif activity=='Sleep':
  rot('chest',X,.065*S(4));rot('spine',X,.03*S(4,.1))
  rot('head',Z,.06*S(1));rot('head',X,.04*S(4,.2))
  rot('upper_arm.R',Z,.22*bump(.35,.06));rot('forearm.R',X,.25*bump(.35,.06))
  rot('hand.L',X,.25*bump(.78,.04))

MOUTH=mouth_rest()
choose_sleep_root()
metadata={'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'units':'meters in authored GLB; integration scales uniformly to room','axes':{'up':'+Y','standing_front':'+Z','sleep_head_toward':'-Z','sleep_face':'+Y'},'activities':{}}
for name,duration in DURATIONS.items():
 action=bpy.data.actions.new(name);rig.animation_data.action=action
 frames=int(duration*24);previous={}
 for frame in range(0,frames+1,1 if name in ('BrushTeeth','Shower','ToiletSit') else 2):
  rig.animation_data.action=None;scene.frame_set(frame);pose(name,frame/frames)
  # q and -q are the same rotation, but interpolating across a sign flip swings the limb
  # through a wrong orientation for a frame. Keep each key in the previous key's hemisphere.
  turned={}
  for p in rig.pose.bones:
   q=p.rotation_quaternion.copy()
   if p.name in previous:q.make_compatible(previous[p.name])
   turned[p.name]=previous[p.name]=q
  rig.animation_data.action=action
  for p in rig.pose.bones:p.rotation_quaternion=turned[p.name];p.keyframe_insert('rotation_quaternion',frame=frame,group=p.name)
 track=rig.animation_data.nla_tracks.new();track.name=name;strip=track.strips.new(name,0,action);strip.name=name;track.mute=True
 pose(name,0)
 dg=bpy.context.evaluated_depsgraph_get();points=[]
 for o in [o for o in bpy.data.objects if o.type=='MESH' and o.name in worn]:
  ev=o.evaluated_get(dg);me=ev.to_mesh();points.extend(ev.matrix_world@v.co for v in me.vertices);ev.to_mesh_clear()
 def gl(v):return [v.x,v.z,-v.y]
 bounds={'min':[min(gl(v)[i]for v in points)for i in range(3)],'max':[max(gl(v)[i]for v in points)for i in range(3)]}
 seat=[0,0,0]if name in ('BrushTeeth','Shower')else[0,.235,0]if name!='Sleep'else[0,-.080,-.36]
 metadata['activities'][name]={'duration':duration,'contactAnchor':seat,'contact':'seat center under hips'if name!='Sleep'else'mattress body-back contact, longitudinal center','bounds':bounds,'hands':{side:gl(rig.pose.bones['hand.'+side].head)for side in ['L','R']}}
rig.animation_data.action=None
make_blanket()
for tr in rig.animation_data.nla_tracks:tr.mute=False
# Body remains canonical selected appearance, separate phone attachment is integration-owned.
rig['room_activity_rig']=True
scene.frame_start=0;scene.frame_end=240
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'room-avatar.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT/'room-avatar.glb'),export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_force_sampling=True,export_frame_range=False,export_skins=True,export_morph=True,export_extras=True,export_yup=True)
metadata['sha256']=hashlib.sha256((OUT/'room-avatar.glb').read_bytes()).hexdigest();metadata['bytes']=(OUT/'room-avatar.glb').stat().st_size
(OUT/'metadata.json').write_text(json.dumps(metadata,indent=2));print(json.dumps(metadata,indent=2))
