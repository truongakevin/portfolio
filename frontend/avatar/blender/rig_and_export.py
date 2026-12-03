import bpy, math, os
from mathutils import Vector,Matrix,Quaternion
from math import sin,cos,pi,sqrt
BASE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'kevin-static-review.blend'))
COL=bpy.data.collections['Kevin • sculptable character']
# Preserve the sculptable source file. Rigged copy has evaluated cloth surfaces for stable skinning.
for ob in list(COL.objects):
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
 if ob.type=='CURVE':bpy.ops.object.convert(target='MESH')
 else:
  for mod in list(ob.modifiers):
   try:bpy.ops.object.modifier_apply(modifier=mod.name)
   except RuntimeError:pass
armdata=bpy.data.armatures.new('Kevin deform skeleton');rig=bpy.data.objects.new('Kevin_Rig',armdata);COL.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
BONES={}
def bone(name,head,tail,parent=None):
 b=armdata.edit_bones.new(name);b.head=head;b.tail=tail
 if parent:b.parent=armdata.edit_bones[parent]
 BONES[name]=(Vector(head),Vector(tail));return b
bone('root',(0,0,0),(0,0,.25));bone('hips',(0,0,1.26),(0,0,1.55),'root');bone('spine',(0,0,1.55),(0,0,1.95),'hips');bone('chest',(0,0,1.95),(0,0,2.25),'spine');bone('neck',(0,0,2.25),(0,0,2.42),'chest');bone('head',(0,0,2.42),(0,0,3.22),'neck')
for s,label in [(-1,'L'),(1,'R')]:
 bone('eyelid.'+label,(s*.285,-.64,2.93),(s*.285,-.64,3.03),'head')
 bone('upper_arm.'+label,(s*.43,0,2.23),(s*.82,0,1.97),'chest');bone('forearm.'+label,(s*.82,0,1.97),(s*1.14,-.025,1.63),'upper_arm.'+label);bone('hand.'+label,(s*1.14,-.025,1.63),(s*1.24,-.045,1.46),'forearm.'+label)
 bone('thigh.'+label,(s*.37,0,1.26),(s*.38,0,.77),'hips');bone('shin.'+label,(s*.38,0,.77),(s*.40,-.015,.26),'thigh.'+label);bone('foot.'+label,(s*.40,-.015,.26),(s*.40,-.25,.12),'shin.'+label)
bpy.ops.object.mode_set(mode='OBJECT');rig.show_in_front=True

def blend(a,b,t):t=max(0,min(1,t));return {a:1-t,b:t}
for ob in list(COL.objects):
 if ob.type!='MESH':continue
 part=ob.get('part','body')
 groups={name:ob.vertex_groups.new(name=name) for name in BONES}
 for v in ob.data.vertices:
  x,y,z=ob.matrix_world@v.co
  if ob.name.startswith('Sleepy eye '):weights={'eyelid.L' if '-1' in ob.name else 'eyelid.R':1}
  elif part=='head':weights={'head':1}
  elif part=='hips':weights={'hips':1}
  elif part.startswith('foot.'):weights={part:1}
  elif part.startswith('arm.'):
   side=part[-1]
   if ob.name.startswith(('Hand palm','Finger','Thumb')):weights={'hand.'+side:1}
   elif ob.name.startswith('Sleeve cuff'):weights={'forearm.'+side:1}
   else:
    # Closest centerline position avoids a world-height split through a radial sleeve.
    p=Vector((x,y,z));distance=0;best=None
    for bn in ['upper_arm.'+side,'forearm.'+side]:
     a,b=BONES[bn];segment=b-a;length=segment.length;t=max(0,min(1,(p-a).dot(segment)/segment.length_squared));near=a+segment*t;candidate=((p-near).length_squared,distance+t*length)
     if best is None or candidate[0]<best[0]:best=candidate
     distance+=length
    joint=(BONES['upper_arm.'+side][1]-BONES['upper_arm.'+side][0]).length
    weights=blend('upper_arm.'+side,'forearm.'+side,(best[1]-(joint-.14))/.28)
  elif part.startswith('leg.'):
   side=part[-1]
   if z>1.16:weights=blend('thigh.'+side,'hips',(z-1.16)/.20)
   elif z>.64:weights=blend('thigh.'+side,'shin.'+side,(.90-z)/.26)
   else:weights={'shin.'+side:1}
  else:
   if z<1.50:weights=blend('hips','spine',(z-1.31)/.19)
   elif z<2.05:weights=blend('spine','chest',(z-1.75)/.30)
   else:weights={'chest':1}
  total=sum(weights.values())
  for name,w in weights.items():
   if w>0:groups[name].add([v.index],w/total,'REPLACE')
 mod=ob.modifiers.new('Weighted cloth deformation','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
 ob.parent=rig
# Actual keyed bone motion. Analytic two-joint arm targets keep every elbow/wrist connected.
rest={name:armdata.bones[name].matrix_local.copy() for name in BONES}
lengths={name:(b-a).length for name,(a,b) in BONES.items()}
for pb in rig.pose.bones:pb.rotation_mode='QUATERNION'

def point_matrix(name,a,b):
 old=(BONES[name][1]-BONES[name][0]).normalized();new=(b-a).normalized();q=old.rotation_difference(new)@rest[name].to_quaternion();return Matrix.Translation(a)@q.to_matrix().to_4x4()
def arm_points(s,label,target):
 a=BONES['upper_arm.'+label][0];vec=target-a;d=min(vec.length,lengths['upper_arm.'+label]+lengths['forearm.'+label]-.002);direction=vec.normalized();l1=lengths['upper_arm.'+label];l2=lengths['forearm.'+label];along=(l1*l1-l2*l2+d*d)/(2*d);h=sqrt(max(0,l1*l1-along*along));pole=Vector((s*.75,-.20,.05));perp=(pole-direction*pole.dot(direction)).normalized();elbow=a+direction*along+perp*h;wrist=a+direction*d;return a,elbow,wrist

scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1;scene.frame_end=121
for name in ['idle','wave','walk','dance','sleepy']:
 action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data_create();rig.animation_data.action=action
 for f in range(1,122,3):
  t=(f-1)/120*2*pi;scene.frame_set(f)
  yaw=.012*sin(t) if name=='idle' else (.12*sin(t) if name=='dance' else 0)
  bounce=.009*(1-cos(t)) if name=='idle' else (.035*(1-cos(t*2)) if name=='dance' else (.025*(1-cos(t*2)) if name=='walk' else 0))
  if name=='walk':
   ankle_heights=[]
   for sign,side in [(-1,'L'),(1,'R')]:
    a=.36*sign*sin(t*2);b=max(0,-sign*sin(t*2))*.30
    ankle_heights.append(1.26-cos(a)*lengths['thigh.'+side]-cos(a+b)*lengths['shin.'+side])
   bounce=.26-min(ankle_heights)
  T=Matrix.Translation((0,0,bounce))@Matrix.Rotation(yaw,4,'Z')
  matrices={n:T@m for n,m in rest.items()}
  nod=.018*sin(t) if name=='idle' else (.18+.07*sin(t) if name=='sleepy' else (.08*sin(t*2) if name=='dance' else 0))
  matrices['head']=T@Matrix.Translation(BONES['head'][0])@Matrix.Rotation(nod,4,'X')@rest['head'].to_quaternion().to_matrix().to_4x4()
  for label in ['L','R']:
   blink=1 if name=='sleepy' else max(0,1-abs(t-5.6548668)/.22)
   eyename='eyelid.'+label
   matrices[eyename]=matrices['head']@rest['head'].inverted()@rest[eyename]@Matrix.Diagonal((1,1-.95*blink,1,1))
  for s,label in [(-1,'L'),(1,'R')]:
   target=Vector((s*.40,-.265,1.66))
   if name=='wave' and s==1:target=Vector((.90+.10*sin(t*4),-.12,2.97+.025*cos(t*4)))
   elif name=='walk':target=Vector((s*.83,-.05+s*.24*sin(t*2),1.60))
   elif name=='dance':target=Vector((s*(.91+.08*sin(t*2+s)), -.20,1.91+.16*sin(t*2+s)))
   a,b,c=arm_points(s,label,target);d=c+Vector((-s*.045,.075,-.12)).normalized()*lengths['hand.'+label]
   if name=='wave' and s==1:d=c+Vector((.05*sin(t*4),-.02,.16)).normalized()*lengths['hand.'+label]
   for bn,ha,ta in [('upper_arm.'+label,a,b),('forearm.'+label,b,c),('hand.'+label,c,d)]:matrices[bn]=T@point_matrix(bn,ha,ta)
   if name=='wave' and s==1:
    bn='hand.'+label;direction=(d-c).normalized();old=(BONES[bn][1]-BONES[bn][0]).normalized();delta=old.rotation_difference(direction)
    normal=delta@Vector((0,-1,0));normal=(normal-direction*normal.dot(direction)).normalized();front=Vector((0,-1,0));front=(front-direction*front.dot(direction)).normalized()
    angle=math.atan2(direction.dot(normal.cross(front)),normal.dot(front));q=Quaternion(direction,angle)@delta@rest[bn].to_quaternion()
    matrices[bn]=T@Matrix.Translation(c)@q.to_matrix().to_4x4()
   hip=BONES['thigh.'+label][0]
   angle=.36*s*sin(t*2) if name=='walk' else (.10*sin(t*2+s) if name=='dance' else 0)
   knee=hip+Vector((.01,-sin(angle)*lengths['thigh.'+label],-cos(angle)*lengths['thigh.'+label]))
   bend=max(0,-s*sin(t*2))*.30 if name=='walk' else (.10*(1+sin(t*2+s)) if name=='dance' else 0)
   shinangle=angle+bend
   ankle=knee+Vector((.02,-sin(shinangle)*lengths['shin.'+label],-cos(shinangle)*lengths['shin.'+label]))
   toe=ankle+(BONES['foot.'+label][1]-BONES['foot.'+label][0])
   for bn,ha,ta in [('thigh.'+label,hip,knee),('shin.'+label,knee,ankle),('foot.'+label,ankle,toe)]:matrices[bn]=T@point_matrix(bn,ha,ta)
  for bn in BONES:
   pb=rig.pose.bones[bn];pb.matrix=matrices[bn];bpy.context.view_layer.update();pb.keyframe_insert('location',frame=f,group=bn);pb.keyframe_insert('rotation_quaternion',frame=f,group=bn);pb.keyframe_insert('scale',frame=f,group=bn)
 for fc in action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
 action['description']='Original keyed Blender armature action, not procedural web motion.'
rig.animation_data.action=bpy.data.actions['idle'];scene.frame_set(1)
scene['animation_names']='idle, wave, walk, dance, sleepy';scene['skinning']='Explicit normalized vertex weights on subdivided original clothing surfaces.'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'kevin-rigged.blend'))
bpy.ops.object.select_all(action='DESELECT')
for ob in COL.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=rig
options=dict(filepath=os.path.join(BASE,'..','public','models','kevin.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=False,export_anim_single_armature=True,export_skins=True,export_morph=True,export_apply=False,export_yup=True)
valid={p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
bpy.ops.export_scene.gltf(**{k:v for k,v in options.items() if k in valid})
# Posed renders demonstrate actual mesh deformation before browser inspection.
cam=scene.camera;cam.location=(5,-9,3.2);cam.rotation_euler=(Vector((0,0,2.03))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.cycles.samples=24
for name,frame in [('idle',1),('wave',31),('walk',19),('dance',22),('sleepy',31)]:
 rig.animation_data.action=bpy.data.actions[name];scene.frame_set(frame);scene.render.filepath=os.path.join(BASE,'renders','pose-'+name+'.png');bpy.ops.render.render(write_still=True)
rig.animation_data.action=bpy.data.actions['idle'];scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'kevin-rigged.blend'))
print('RIG_AND_GLB_READY')
