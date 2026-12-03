import bpy, math, os, json, numpy as np
from mathutils import Vector,Matrix,Quaternion
from math import sin,cos,pi,sqrt
BASE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'colored-review.blend'))
COL=bpy.data.collections.new('Hunyuan Kevin export');bpy.context.scene.collection.children.link(COL)
# Clean platform rubber encloses the flattened generated sole without modifying
# the inferred upper. The object lift keeps its new bottom at ground level.
def sole_material(name,color):
 m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=.85;return m
rubber=sole_material('Platform ivory rubber',(.78,.75,.69));stripe=sole_material('Platform black foxing',(.018,.017,.016))
def sole(name,side,sections,mat):
 verts=[];faces=[];n=64
 for z,w,d in sections:
  for i in range(n):
   a=2*pi*i/n;xx=math.copysign(abs(sin(a))**.72,sin(a));yy=math.copysign(abs(cos(a))**.72,cos(a))
   verts.append((side*.32+w*xx*(1+.025*cos(a)),-.06-d*yy,z))
 for j in range(len(sections)-1):
  for i in range(n):a=j*n+i;b=j*n+(i+1)%n;faces.append((a,b,b+n,a+n))
 faces.append(tuple(reversed(range(n))));faces.append(tuple((len(sections)-1)*n+i for i in range(n)))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);ob.data.materials.append(mat);ob['rigid_foot']='R' if side>0 else 'L'
 for f in me.polygons:f.use_smooth=True
 return ob
for side in [-1,1]:
 sole('Platform sole '+str(side),side,[(-.12,.222,.505),(-.115,.239,.526),(-.095,.248,.542),(.070,.248,.542),(.095,.239,.528),(.105,.222,.505)],rubber)
 sole('Thin foxing stripe '+str(side),side,[(-.018,.249,.543),(.003,.249,.543)],stripe)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
for ob in meshes:
 for col in list(ob.users_collection):col.objects.unlink(ob)
 COL.objects.link(ob)
armdata=bpy.data.armatures.new('Kevin deform skeleton');rig=bpy.data.objects.new('Kevin_Rig',armdata);COL.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
BONES={}
def bone(name,head,tail,parent=None):
 b=armdata.edit_bones.new(name);b.head=head;b.tail=tail
 if parent:b.parent=armdata.edit_bones[parent]
 BONES[name]=(Vector(head),Vector(tail));return b
bone('root',(0,0,0),(0,0,.2));bone('hips',(0,0,1.12),(0,0,1.4),'root');bone('spine',(0,0,1.4),(0,0,1.8),'hips');bone('chest',(0,0,1.8),(0,0,2.14),'spine');bone('neck',(0,0,2.14),(0,0,2.36),'chest');bone('head',(0,0,2.36),(0,0,3.2),'neck')
for s,label in [(-1,'L'),(1,'R')]:
 bone('upper_arm.'+label,(s*.49,0,2.14),(s*1.12,0,2.14),'chest');bone('forearm.'+label,(s*1.12,0,2.14),(s*1.63,0,2.14),'upper_arm.'+label);bone('hand.'+label,(s*1.63,0,2.14),(s*2.02,-.03,2.14),'forearm.'+label)
 bone('thigh.'+label,(s*.30,0,1.12),(s*.32,0,.67),'hips');bone('shin.'+label,(s*.32,0,.67),(s*.34,-.015,.22),'thigh.'+label);bone('foot.'+label,(s*.34,-.015,.22),(s*.34,-.27,.10),'shin.'+label)
bpy.ops.object.mode_set(mode='OBJECT');rig.show_in_front=True
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def mix(a,b,t):return {a:1-t,b:t}
for ob in meshes:
 groups={n:ob.vertex_groups.new(name=n) for n in BONES}
 for v in ob.data.vertices:
  x,y,z=v.co;ax=abs(x);side='R' if x>=0 else 'L'
  if ob.get('rigid_foot'):w={'foot.'+ob['rigid_foot']:1}
  elif z>2.46:w={'head':1}
  elif z>1.25:
   head=smooth(2.30,2.46,z)*(1-smooth(.90,1.10,ax));arm=smooth(.40,.72,ax)*smooth(1.72,1.95,z)*(1-head)
   body=mix('spine','chest',smooth(1.60,1.95,z));body={k:v*(1-head) for k,v in body.items()};body['head']=head
   fore=smooth(.93,1.32,ax);hand=smooth(1.49,1.77,ax)
   w={k:v*(1-arm) for k,v in body.items()}
   w['upper_arm.'+side]=arm*(1-fore);w['forearm.'+side]=arm*fore*(1-hand);w['hand.'+side]=arm*fore*hand
  else:
   hips=max(smooth(1.03,1.27,z),(1-smooth(.06,.18,ax))*smooth(.40,.55,z));knee=smooth(.54,.82,z);foot=1-smooth(.18,.36,z)
   w={'hips':hips};right=smooth(-.14,.14,x)
   for label,amount in [('L',1-right),('R',right)]:
    w['thigh.'+label]=amount*(1-hips)*knee;w['shin.'+label]=amount*(1-hips)*(1-knee)*(1-foot);w['foot.'+label]=amount*(1-hips)*(1-knee)*foot
  w=dict(sorted(w.items(),key=lambda item:item[1],reverse=True)[:4]);total=sum(w.values())
  for n,value in w.items():
   if value>0:groups[n].add([v.index],value/total,'REPLACE')
 mod=ob.modifiers.new('Continuous weighted deformation','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False;ob.parent=rig
rig.location.z=.12
rest={name:armdata.bones[name].matrix_local.copy() for name in BONES}
lengths={name:(b-a).length for name,(a,b) in BONES.items()}
for pb in rig.pose.bones:pb.rotation_mode='QUATERNION'

def point_matrix(name,a,b):
 old=(BONES[name][1]-BONES[name][0]).normalized();new=(b-a).normalized();q=old.rotation_difference(new)@rest[name].to_quaternion();return Matrix.Translation(a)@q.to_matrix().to_4x4()
def arm_points(s,label,target,pole_override=None):
 a=BONES['upper_arm.'+label][0];vec=target-a;d=min(vec.length,lengths['upper_arm.'+label]+lengths['forearm.'+label]-.002);direction=vec.normalized();l1=lengths['upper_arm.'+label];l2=lengths['forearm.'+label];along=(l1*l1-l2*l2+d*d)/(2*d);h=sqrt(max(0,l1*l1-along*along));pole=Vector(pole_override if pole_override else (s*.75,-.20,.05));perp=(pole-direction*pole.dot(direction)).normalized();elbow=a+direction*along+perp*h;wrist=a+direction*d;return a,elbow,wrist

scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1;scene.frame_end=121
for name in ['idle','wave','walk','dance']:
 action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data_create();rig.animation_data.action=action
 for f in range(1,122,3):
  t=(f-1)/120*2*pi;scene.frame_set(f)
  yaw=.012*sin(t) if name=='idle' else (.12*sin(t) if name=='dance' else 0)
  bounce=.009*(1-cos(t)) if name=='idle' else (.035*(1-cos(t*2)) if name=='dance' else (.025*(1-cos(t*2)) if name=='walk' else 0))
  if name=='walk':
   ankle_heights=[]
   for sign,side in [(-1,'L'),(1,'R')]:
    a=.28*sign*sin(t*2);b=max(0,-sign*sin(t*2))*.24
    ankle_heights.append(1.12-cos(a)*lengths['thigh.'+side]-cos(a+b)*lengths['shin.'+side])
   bounce=.22-min(ankle_heights)
  T=Matrix.Translation((0,0,bounce))@Matrix.Rotation(yaw,4,'Z')
  matrices={n:T@m for n,m in rest.items()}
  nod=.018*sin(t) if name=='idle' else (.08*sin(t*2) if name=='dance' else 0)
  matrices['head']=T@Matrix.Translation(BONES['head'][0])@Matrix.Rotation(nod,4,'X')@rest['head'].to_quaternion().to_matrix().to_4x4()
  for s,label in [(-1,'L'),(1,'R')]:
   target=Vector((s*.87,-.025,1.12))
   if name=='wave' and s==1:target=Vector((1.02+.055*sin(t*4),-.12,2.82+.02*cos(t*4)))
   elif name=='walk':target=Vector((s*.87,-.05+s*.25*sin(t*2),1.13))
   elif name=='dance':target=Vector((s*(1.00+.06*sin(t*2+(0 if s>0 else pi))),-.14,1.48+.16*sin(t*2+(0 if s>0 else pi))))
   a,b,c=arm_points(s,label,target);d=c+Vector((s*.025,-.018,-.17)).normalized()*lengths['hand.'+label]
   if name=='wave' and s==1:d=c+Vector((.065*sin(t*4),-.025,.17)).normalized()*lengths['hand.'+label]
   for bn,ha,ta in [('upper_arm.'+label,a,b),('forearm.'+label,b,c),('hand.'+label,c,d)]:matrices[bn]=T@point_matrix(bn,ha,ta)
   if name=='wave' and s==1:
    bn='hand.'+label;direction=(d-c).normalized();old=(BONES[bn][1]-BONES[bn][0]).normalized();delta=old.rotation_difference(direction)
    normal=delta@Vector((0,-1,0));normal=(normal-direction*normal.dot(direction)).normalized();front=Vector((0,-1,0));front=(front-direction*front.dot(direction)).normalized()
    angle=math.atan2(direction.dot(normal.cross(front)),normal.dot(front));q=Quaternion(direction,angle)@delta@rest[bn].to_quaternion()
    matrices[bn]=T@Matrix.Translation(c)@q.to_matrix().to_4x4()
   hip=BONES['thigh.'+label][0]
   angle=.28*s*sin(t*2) if name=='walk' else (.10*sin(t*2+s) if name=='dance' else 0)
   knee=hip+Vector((s*.02,-sin(angle)*lengths['thigh.'+label],-cos(angle)*lengths['thigh.'+label]))
   bend=max(0,-s*sin(t*2))*.24 if name=='walk' else (.10*(1+sin(t*2+s)) if name=='dance' else 0)
   shinangle=angle+bend
   ankle=knee+Vector((s*.02,-sin(shinangle)*lengths['shin.'+label],-cos(shinangle)*lengths['shin.'+label]))
   toe=ankle+(BONES['foot.'+label][1]-BONES['foot.'+label][0])
   for bn,ha,ta in [('thigh.'+label,hip,knee),('shin.'+label,knee,ankle),('foot.'+label,ankle,toe)]:matrices[bn]=T@point_matrix(bn,ha,ta)
  for bn in BONES:
   pb=rig.pose.bones[bn];pb.matrix=matrices[bn];bpy.context.view_layer.update();pb.keyframe_insert('location',frame=f,group=bn);pb.keyframe_insert('rotation_quaternion',frame=f,group=bn);pb.keyframe_insert('scale',frame=f,group=bn)
 for fc in action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
 action['description']='Original keyed Blender armature action, not procedural web motion.'
rig.animation_data.action=bpy.data.actions['idle'];scene.frame_set(1)
scene['animation_names']='idle, wave, walk, dance';scene['skinning']='Explicit normalized vertex weights on subdivided original clothing surfaces.'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'candidate.blend'))
bpy.ops.object.select_all(action='DESELECT')
for ob in COL.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=rig
options=dict(filepath=os.path.join(BASE,'candidate.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=False,export_anim_single_armature=True,export_skins=True,export_morph=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_apply=False,export_yup=True)
valid={p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
bpy.ops.export_scene.gltf(**{k:v for k,v in options.items() if k in valid})
# Posed renders demonstrate actual mesh deformation before browser inspection.
cam=scene.camera;cam.location=(5,-9,3.2);cam.rotation_euler=(Vector((0,0,2.03))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.cycles.samples=24
for name,frame in [('idle',1),('wave',31),('walk',19),('dance',22)]:
 rig.animation_data.action=bpy.data.actions[name];scene.frame_set(frame);scene.render.filepath=os.path.join(BASE,'pose-'+name+'.png');bpy.ops.render.render(write_still=True)
rig.animation_data.action=bpy.data.actions['idle'];scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'candidate.blend'))
# Inspect rear and side with the relaxed-arm pose as well.
rig.animation_data.action=bpy.data.actions['idle'];scene.frame_set(1)
for view,loc in [('front',(0,-10,2.1)),('side',(10,0,2.8)),('back',(0,10,2.8))]:
 cam.location=loc;cam.rotation_euler=(Vector((0,0,1.93))-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=os.path.join(BASE,'pose-idle-'+view+'.png');bpy.ops.render.render(write_still=True)
# Audit actual evaluated mesh edge strain, not only overall bounds.
audit={}
for ob in meshes:
 restverts=np.array([v.co[:] for v in ob.data.vertices]);edges=np.array([e.vertices[:] for e in ob.data.edges]);lengths0=np.linalg.norm(restverts[edges[:,0]]-restverts[edges[:,1]],axis=1);mask=lengths0>1e-5
 for name in ['idle','walk','wave','dance']:
  rig.animation_data.action=bpy.data.actions[name];highest=0;worst=None
  for frame in range(1,122,6):
   scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get();evaluated=ob.evaluated_get(deps);me=evaluated.to_mesh();verts=np.array([v.co[:] for v in me.vertices]);stretch=np.linalg.norm(verts[edges[:,0]]-verts[edges[:,1]],axis=1)/np.maximum(lengths0,1e-5);stretch[~mask]=0;i=int(stretch.argmax())
   if stretch[i]>highest:highest=float(stretch[i]);worst={'frame':frame,'edge':int(i),'rest_length':float(lengths0[i]),'length_change':float(lengths0[i]*(stretch[i]-1)),'position':restverts[edges[i,0]].tolist()}
   evaluated.to_mesh_clear()
  if highest>audit.get(name,{}).get('max_edge_stretch',0):audit[name]={'max_edge_stretch':highest,'worst':worst,'mesh':ob.name}
with open(os.path.join(BASE,'deformation-audit.json'),'w') as f:json.dump(audit,f,indent=2)
print('RIG_AND_GLB_READY',audit)
