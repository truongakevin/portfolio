import bpy, math, json, hashlib, os, sys
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
P=Path(__file__).parent
sys.path.insert(0,str(P))
from proportion_map import map_point
rad=math.radians
V=lambda x:Vector(x)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
DEFAULT_SOURCE=(P/'source-original.glb') if (P/'source-original.glb').exists() else (P.parent/'refinement-v2/source.glb')
SOURCE=Path(os.environ.get('KEVIN_MOTION_SOURCE',str(DEFAULT_SOURCE))).resolve()
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name!='Icosphere']
for ob in meshes:
 world=ob.matrix_world.copy()
 ob.modifiers.clear();ob.parent=None;ob.matrix_world=Matrix.Identity(4)
 for v in ob.data.vertices:v.co=world@v.co
 ob.vertex_groups.clear()
for ob in list(bpy.context.scene.objects):
 if ob not in meshes:bpy.data.objects.remove(ob,do_unlink=True)
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
ORIGINAL={}
for ob in meshes:
 ORIGINAL[ob.name]=[v.co.copy() for v in ob.data.vertices]
 for v in ob.data.vertices:v.co=map_point(v.co)
 ob.data.update()
# Export unrigged candidate source without touching materials, UVs or active colors.
bpy.ops.object.select_all(action='DESELECT')
for ob in meshes:ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(P/'rest-source-candidate.glb'),export_format='GLB',use_selection=True,export_animations=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False)
arm=bpy.data.armatures.new('MotionV2Skeleton');rig=bpy.data.objects.new('Kevin_Rig',arm);bpy.context.scene.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
B={}
def bone(n,a,b,parent=None):
 a=map_point(a);b=map_point(b)
 e=arm.edit_bones.new(n);e.head=a;e.tail=b
 if parent:e.parent=arm.edit_bones[parent]
 B[n]=(V(a),V(b))
bone('root',(0,0,0),(0,0,.2));bone('hips',(0,.20,1.24),(0,.20,1.52),'root');bone('spine',(0,.20,1.52),(0,.20,1.88),'hips');bone('chest',(0,.20,1.88),(0,.20,2.26),'spine');bone('neck',(0,.20,2.26),(0,.20,2.48),'chest');bone('head',(0,.20,2.48),(0,.20,3.32),'neck')
for s,label in [(-1,'L'),(1,'R')]:
 bone('upper_arm.'+label,(s*.49,.20,2.215),(s*1.10,.20,2.217),'chest');bone('forearm.'+label,(s*1.10,.20,2.217),(s*1.60,.195,2.261),'upper_arm.'+label);bone('hand.'+label,(s*1.60,.195,2.261),(s*2.02,.174,2.214),'forearm.'+label)
 bone('garment_leg.'+label,(s*.30,.20,1.24),(s*.34,-.015,.34),'hips')
 bone('thigh.'+label,(s*.30,.20,1.24),(s*.32,.14,.79),'hips');bone('shin.'+label,(s*.32,.14,.79),(s*.34,-.015,.34),'thigh.'+label);bone('foot.'+label,(s*.34,-.015,.34),(s*.34,-.27,.22),'shin.'+label)
bpy.ops.object.mode_set(mode='OBJECT')
R={n:arm.bones[n].matrix_local.copy() for n in B};length={n:(b-a).length for n,(a,b) in B.items()}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for ob in meshes:
 groups={n:ob.vertex_groups.new(name=n) for n in B}
 for v in ob.data.vertices:
  x,y,z=ORIGINAL[ob.name][v.index];ax=abs(x);side='R' if x>=0 else 'L';zz=z-.12
  if ob.name=='NeckSurface':w={'neck':1}
  elif ob.name=='UpperTeeSurface':w={'chest':1}
  elif ob.name.startswith(('Platform','Thin foxing')):w={'foot.'+side:1}
  elif zz>2.47:w={'head':1}
  elif zz>1.25:
   head=smooth(2.30,2.47,zz)*(1-smooth(.90,1.10,ax));ar=smooth(.43,.78,ax)*smooth(1.72,1.94,zz)*(1-head)
   chest=smooth(1.55,1.97,zz);w={'spine':(1-head)*(1-ar)*(1-chest),'chest':(1-head)*(1-ar)*chest,'head':head}
   fore=smooth(.92,1.28,ax);hand=smooth(1.50,1.72,ax)
   w.update({'upper_arm.'+side:ar*(1-fore),'forearm.'+side:ar*fore*(1-hand),'hand.'+side:ar*fore*hand})
  else:
   hips=smooth(.96,1.27,zz);knee=smooth(.30,1.04,zz);foot=1-smooth(.32,.53,zz);w={'hips':hips};sidewidth=.04+.24*smooth(.40,.75,zz);right=smooth(-sidewidth,sidewidth,x)
   for label,amount in [('L',1-right),('R',right)]:w.update({'garment_leg.'+label:amount*(1-hips)*(1-foot),'foot.'+label:amount*(1-hips)*foot})
  w=dict(sorted(w.items(),key=lambda kv:kv[1],reverse=True)[:4]);total=sum(w.values())
  for n,value in w.items():
   if value>1e-7:groups[n].add([v.index],value/total,'REPLACE')
 mod=ob.modifiers.new('Anatomical centerline skin','ARMATURE');mod.object=rig;ob.parent=rig
for pb in rig.pose.bones:pb.rotation_mode='QUATERNION'
def pose_matrix(n,a,b,normal=None):
 old=(B[n][1]-B[n][0]).normalized();new=(b-a).normalized();q=old.rotation_difference(new)
 if normal is not None:
  # Generated hand palm lies in XY, with thickness along Z. Preserve this calibrated normal.
  original=V((0,0,-1));p=q@original;p=(p-new*p.dot(new)).normalized();wanted=normal-new*normal.dot(new)
  if wanted.length>1e-5:
   wanted.normalize();q=Quaternion(new,math.atan2(new.dot(p.cross(wanted)),p.dot(wanted)))@q
 return Matrix.Translation(a)@(q@R[n].to_quaternion()).to_matrix().to_4x4()
def pivot(n,translation,angles):
 a=B[n][0];q=Quaternion((0,0,1),angles[2])@Quaternion((0,1,0),angles[1])@Quaternion((1,0,0),angles[0]);return Matrix.Translation(a+translation)@q.to_matrix().to_4x4()@Matrix.Translation(-a)
def blend(a,b,t):return a+(b-a)*t
def eased(t):return smooth(0,1,t)
def sample(keys,t):
 for (ta,va),(tb,vb) in zip(keys,keys[1:]):
  if ta<=t<=tb:return blend(va,vb,eased((t-ta)/(tb-ta)))
 return keys[-1][1]
# Two-link legs use a forward knee plane and an authored ankle path, never a moving pole.
def leg_points(a,target,label):
 l1=length['thigh.'+label];l2=length['shin.'+label];dv=target-a;d=min(dv.length,l1+l2-.0001);u=dv.normalized();along=(l1*l1-l2*l2+d*d)/(2*d);h=math.sqrt(max(0,l1*l1-along*along));forward=V((0,-1,0));p=(forward-u*forward.dot(u)).normalized();return a,a+u*along+p*h,a+u*d
sc=bpy.context.scene;sc.render.fps=30;rig.animation_data_create();contacts=[]
for name,N in [('idle',120),('wave',96),('walk',48),('dance',96)]:
 action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data.action=action
 for f in range(N+1):
  t=f/N;phase=2*math.pi*t;sc.frame_set(f+1)
  shift=0;drop=.018;roll=0;yaw=0;pitch=0;headroll=0;headyaw=0;greet=0
  if name=='idle':pitch=rad(.7)*math.sin(phase);headroll=rad(.6)*math.sin(phase);drop=.018+.004*(1-math.cos(phase))
  if name=='wave':
   greet=sample([(0,0),(.16,1),(.70,1),(.94,0),(1,0)],t);roll=-rad(2)*greet;headroll=rad(3)*greet;headyaw=rad(-2)*greet
  if name=='walk':shift=.022*math.cos(phase);drop=.042+.012*(1-math.cos(2*phase));yaw=rad(2)*math.cos(phase);roll=-rad(1.2)*math.cos(phase)
  if name=='dance':
   shift=sample([(0,0),(.125,.045),(.375,-.045),(.625,.045),(.875,-.045),(1,0)],t);drop=.022+.025*math.sin(2*phase)**2;roll=-shift*1.25;headroll=shift*.5;pitch=rad(1.5)*math.sin(2*phase)
  trans=V((shift,0,-drop));hipT=pivot('hips',trans,(0,roll*.3,yaw));chestT=pivot('chest',trans,(pitch,roll,-yaw*.65));headT=pivot('head',trans,(pitch*.3,headroll,headyaw-yaw*.3))
  matrices={n:R[n].copy() for n in B};matrices['hips']=hipT@R['hips'];matrices['spine']=pivot('spine',trans,(pitch*.5,roll*.5,0))@R['spine'];matrices['chest']=chestT@R['chest'];matrices['neck']=chestT@R['neck'];matrices['head']=headT@R['head']
  for s,label in [(-1,'L'),(1,'R')]:
   abd=rad(14);flex=rad(12);swing=0;waveang=0
   if name=='wave' and s==1:
    abd=blend(abd,rad(68),greet);flex=blend(flex,rad(90),greet)
    waveang=rad(16)*math.sin((t-.16)/.54*6*math.pi)*greet if .16<=t<=.70 else 0
   if name=='walk':swing=rad(13)*s*math.cos(phase);flex=rad(15)+rad(3)*s*math.cos(phase)
   if name=='dance':
    abd=rad(19)+rad(5)*s*math.sin(2*phase);flex=rad(32)+rad(10)*s*math.sin(2*phase);swing=rad(5)*s*math.sin(2*phase)
   # FK shoulder and hinge angle: elbows below shoulders by construction except greeting.
   u=V((s*math.sin(abd),-math.sin(swing),-math.cos(abd))).normalized()
   if name=='wave' and s==1 and greet>0:
    bend=V((0,-1,0)).lerp(V((s*.25,-.30,1)),greet);bend=(bend-u*bend.dot(u)).normalized()
   else:
    bend=V((0,-1,0));bend=(bend-u*bend.dot(u)).normalized()
   fore=(u*math.cos(flex)+bend*math.sin(flex)).normalized();a=chestT@B['upper_arm.'+label][0];q=chestT.to_quaternion();u=q@u;fore=q@fore;b=a+u*length['upper_arm.'+label];c=b+fore*length['forearm.'+label]
   # Hands follow forearms; only greeting adds a calibrated local wave.
   handdir=fore.copy();palm=q@V((-s,0,0))
   if name=='wave' and s==1:
    handdir=Quaternion((0,1,0),waveang)@fore;palm=(q@V((-s,0,0))).lerp(V((0,-1,0)),greet).normalized()
   d=c+handdir*length['hand.'+label]
   for bn,aa,bb in [('upper_arm.'+label,a,b),('forearm.'+label,b,c)]:matrices[bn]=pose_matrix(bn,aa,bb)
   matrices['hand.'+label]=pose_matrix('hand.'+label,c,d,palm)
   target=B['foot.'+label][0].copy();support=True
   if name=='walk':
    p=(t+(0 if s==1 else .5))%1
    if p<.6:target.y=blend(-.12,.12,p/.6);support=True
    else:
     u=(p-.6)/.4;target.y=blend(.12,-.12,eased(u));target.z+=.065*math.sin(math.pi*u)**2;support=False
   hip=hipT@B['thigh.'+label][0];a,b,c=leg_points(hip,target,label)
   matrices['thigh.'+label]=pose_matrix('thigh.'+label,a,b);matrices['shin.'+label]=pose_matrix('shin.'+label,b,c)
   cloth=pose_matrix('garment_leg.'+label,a,c);ratio=(c-a).length/length['garment_leg.'+label];matrices['garment_leg.'+label]=cloth@Matrix.Diagonal((1,ratio,1,1))
   # Flat sole contact and no toe penetration. Toe roll deferred until topology passes.
   toe=c+(B['foot.'+label][1]-B['foot.'+label][0]);matrices['foot.'+label]=pose_matrix('foot.'+label,c,toe)
   contacts.append({'action':name,'frame':f+1,'side':label,'support':support,'target':list(target),'actual':list(c),'error':(c-target).length})
  for n in B:
   pb=rig.pose.bones[n];pb.matrix=matrices[n];bpy.context.view_layer.update();pb.keyframe_insert('location',frame=f+1,group=n);pb.keyframe_insert('rotation_quaternion',frame=f+1,group=n);pb.keyframe_insert('scale',frame=f+1,group=n)
 for fc in action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 action['frame_count']=N+1
rig.animation_data.action=bpy.data.actions['idle'];sc.frame_start=1;sc.frame_end=121;sc.frame_set(1)
# Local pose-space wave correction. UV seams share correction via coincident groups.
rig.animation_data.action=bpy.data.actions['wave'];sc.frame_set(31);bpy.context.view_layer.update()
ob=next(o for o in meshes if o.name=='geometry_0');deps=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(deps);em=ev.to_mesh();posed=np.array([v.co[:] for v in em.vertices]);ev.to_mesh_clear();base=np.array([v.co[:] for v in ob.data.vertices]);rounded=np.round(base,5);unique,inv=np.unique(rounded,axis=0,return_inverse=True);counts=np.bincount(inv);gpos=np.zeros((len(unique),3))
for axis in range(3):gpos[:,axis]=np.bincount(inv,weights=posed[:,axis])/counts
edges=np.array([e.vertices[:] for e in ob.data.edges]);ge=np.unique(np.sort(inv[edges],axis=1),axis=0);ge=ge[ge[:,0]!=ge[:,1]];src=np.r_[ge[:,0],ge[:,1]];dst=np.r_[ge[:,1],ge[:,0]];degree=np.maximum(1,np.bincount(src,minlength=len(unique)))
original_groups=np.zeros((len(unique),3))
for axis in range(3):original_groups[:,axis]=np.bincount(inv,weights=np.array(ORIGINAL[ob.name])[:,axis])/counts
mask=np.array([smooth(.80,.96,x)*(1-smooth(1.31,1.49,x)) if 1.90<z<2.55 else 0 for x,y,z in original_groups]);smoothed=gpos.copy()
for iteration in range(14):
 avg=np.column_stack([np.bincount(src,weights=smoothed[dst,axis],minlength=len(unique))/degree for axis in range(3)])
 smoothed+=(avg-smoothed)*(.65*mask[:,None])
delta=smoothed-gpos;norm=np.linalg.norm(delta,axis=1);delta*=np.minimum(1,.075/np.maximum(norm,1e-9))[:,None]
ob.shape_key_add(name='Basis');key=ob.shape_key_add(name='WaveSleeveRelax');bone_skin={n:rig.pose.bones[n].matrix@arm.bones[n].matrix_local.inverted() for n in B}
for v in ob.data.vertices:
 if mask[inv[v.index]]<1e-5:continue
 M=Matrix(((0,0,0,0),)*4)
 for g in v.groups:
  name=ob.vertex_groups[g.group].name
  if name in bone_skin:M+=bone_skin[name]*g.weight
 target=V(posed[v.index]+delta[inv[v.index]]);key.data[v.index].co=M.inverted_safe()@target
key.value=0;rig.animation_data.action=bpy.data.actions['idle'];sc.frame_set(1)
(P/'corrective.json').write_text(json.dumps({'name':'WaveSleeveRelax','region':'right sleeve only, rest x0.80..1.49','max_posed_displacement':float(np.linalg.norm(delta,axis=1).max()),'active_vertices':int(np.count_nonzero(mask[inv])),'weight_other_clips':0,'wave_endpoints':[0,0]},indent=2))

# Presentation scene remains separate from exported character selection.
sc.render.engine='CYCLES';sc.cycles.samples=16;sc.world.color=(.35,.35,.35)
for loc,power,size in [((-4,-6,7),900,5),((4,-2,5),600,4),((0,4,7),900,4)]:
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(V((0,0,2))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(5,-9,3.2));cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=5.4;cam.rotation_euler=(V((0,0,2))-cam.location).to_track_quat('-Z','Y').to_euler();sc.camera=cam;sc.render.resolution_x=720;sc.render.resolution_y=720;sc.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=str(P/'candidate.blend'))
bpy.ops.object.select_all(action='DESELECT')
for ob in meshes+[rig]:ob.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(P/'candidate.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_frame_range=False,export_anim_single_armature=True,export_skins=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_apply=False,export_yup=True)
# Add explicit morph tracks to the four existing clips, zero outside greeting.
import struct
fp=P/'candidate.glb';raw=fp.read_bytes();jn=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jn]);binary=bytearray(raw[28+jn:]);node=next(i for i,n in enumerate(doc['nodes']) if 'mesh' in n and doc['meshes'][n['mesh']].get('name')=='geometry_0')
assert len(doc['meshes'][doc['nodes'][node]['mesh']]['primitives'][0]['targets'])==1
morph_report={}
def accessor_floats(values):
 while len(binary)%4:binary.append(0)
 offset=len(binary);binary.extend(struct.pack('<'+'f'*len(values),*values));view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(values)*4});idx=len(doc['accessors']);doc['accessors'].append({'bufferView':view,'componentType':5126,'count':len(values),'type':'SCALAR','min':[min(values)],'max':[max(values)]});return idx
for anim in doc['animations']:
 name=anim['name'];N={'idle':120,'wave':96,'walk':48,'dance':96}[name];times=[(f+1)/30 for f in range(N+1)];weights=[sample([(0,0),(.16,1),(.70,1),(.94,0),(1,0)],f/N) if name=='wave' else 0 for f in range(N+1)];ia=accessor_floats(times);oa=accessor_floats(weights);sampler=len(anim['samplers']);anim['samplers'].append({'input':ia,'output':oa,'interpolation':'LINEAR'});anim['channels'].append({'sampler':sampler,'target':{'node':node,'path':'weights'}});morph_report[name]={'min':min(weights),'max':max(weights),'first':weights[0],'last':weights[-1]}
doc['buffers'][0]['byteLength']=len(binary);js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*((-len(js))%4);binary+=b'\x00'*((-len(binary))%4);fp.write_bytes(struct.pack('<III',0x46546c67,2,12+8+len(js)+8+len(binary))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary);(P/'morph-track-audit.json').write_text(json.dumps(morph_report,indent=2))

(P/'source-manifest.json').write_text(json.dumps({'source':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'mesh_names':[o.name for o in meshes],'bone_count':len(B),'clips':['idle','wave','walk','dance']},indent=2))
(P/'contact-audit.json').write_text(json.dumps({'max_ankle_target_error':max(r['error'] for r in contacts),'frames':contacts},indent=2))
print('MOTION_V2_READY',max(r['error'] for r in contacts))
