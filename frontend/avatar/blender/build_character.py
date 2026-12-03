import bpy, math, os, sys
from mathutils import Vector
from math import sin,cos,pi,sqrt
BASE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for block in bpy.data.materials: bpy.data.materials.remove(block)
COL=bpy.data.collections.new('Kevin • sculptable character');bpy.context.scene.collection.children.link(COL)
CHAR=[]
def material(name,color,rough=.8):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Specular IOR Level'].default_value=.18;return m
skin=material('Warm peach skin',(.95,.47,.235));earinner=material('Ear inset',(.75,.36,.19));hair=material('Soft charcoal hair',(.012,.011,.013));hood=material('Neutral gray hoodie',(.18,.175,.18));rib=material('Ribbed gray knit',(.19,.185,.19));seam=material('Subtle stitch shadow',(.15,.147,.15));pants=material('Washed black cargo cloth',(.025,.025,.028));pocketmat=material('Cargo flap fabric',(.031,.030,.033));rubber=material('Warm white rubber',(.83,.80,.74));white=material('White cotton tee',(.91,.89,.85));canvas=material('Black canvas',(.018,.019,.023));zipmat=material('Brushed pale metal',(.69,.67,.61),.4);eye=material('Flat dark face',(.025,.016,.012));mouth=material('Mouth cavity',(.18,.04,.015));tongue=material('Mouth interior',(.34,.085,.035))
def mesh(name,verts,faces,mat,sub=0,part='body',smooth=True):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);COL.objects.link(ob);ob.data.materials.append(mat);ob['part']=part
 for p in me.polygons:p.use_smooth=smooth
 if sub:mod=ob.modifiers.new('Sculptable subdivision','SUBSURF');mod.levels=sub;mod.render_levels=sub
 CHAR.append(ob);return ob

def loft(name,sections,mat,n=32,sub=1,part='body',fold=0):
 # sections: z, x radius, y radius, centerX, centerY; quads, rounded custom contours.
 vs=[];fs=[]
 for j,(z,rx,ry,cx,cy) in enumerate(sections):
  for i in range(n):
   a=2*pi*i/n;f=1+fold*sin(a*5+j*1.8);vs.append((cx+rx*sin(a)*f,cy-ry*cos(a)*f,z))
 for j in range(len(sections)-1):
  for i in range(n):a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
 fs.append(tuple(reversed(range(n))));fs.append(tuple((len(sections)-1)*n+i for i in range(n)))
 return mesh(name,vs,fs,mat,sub,part)

def bezier(points,t):
 if len(points)==4:return (Vector(points[0])*(1-t)**3+Vector(points[1])*3*(1-t)**2*t+Vector(points[2])*3*(1-t)*t*t+Vector(points[3])*t**3)
 raise ValueError('Bezier needs four points')
def swept(name,points,widths,depths,mat,part='body',n=16,steps=16,sub=1):
 vs=[];fs=[]
 def value(values,t):
  q=t*(len(values)-1);a=min(len(values)-2,int(q));return values[a]*(1-(q-a))+values[a+1]*(q-a)
 for j in range(steps+1):
  t=j/steps;p=bezier(points,t);tangent=(bezier(points,min(1,t+.001))-bezier(points,max(0,t-.001))).normalized();across=Vector((0,-1,0)).cross(tangent).normalized();normal=tangent.cross(across).normalized()
  if normal.y>0:normal=-normal
  w=value(widths,t);d=value(depths,t)
  for i in range(n):a=2*pi*i/n;v=p+across*w*cos(a)+normal*d*sin(a);vs.append(v)
 for j in range(steps):
  for i in range(n):a=j*n+i;b=j*n+(i+1)%n;fs.append((a,a+n,b+n,b))
 fs.append(tuple(reversed(range(n))));fs.append(tuple(steps*n+i for i in range(n)))
 return mesh(name,vs,fs,mat,sub,part)

def curve(name,coords,r,mat,part='body',cyclic=False):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=10;cu.bevel_depth=r;cu.bevel_resolution=3
 sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(coords)-1)
 for p,c in zip(sp.bezier_points,coords):p.co=c;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 sp.use_cyclic_u=cyclic;ob=bpy.data.objects.new(name,cu);COL.objects.link(ob);cu.materials.append(mat);ob['part']=part;CHAR.append(ob);return ob

def patch(name,outline,y,mat,part='body',thick=.012,bevel=.02):
 # x,z outline on forward surface, shallow dimensional cloth or face detail.
 vs=[(x,y,z) for x,z in outline];ob=mesh(name,vs,[tuple(range(len(vs)))],mat,0,part)
 so=ob.modifiers.new('Fabric thickness','SOLIDIFY');so.thickness=thick
 if bevel:be=ob.modifiers.new('Soft rolled edge','BEVEL');be.width=bevel;be.segments=3
 return ob

def rounded_outline(cx,cz,w,h,r):
 out=[]
 for x,z,ang in [(cx+w/2-r,cz+h/2-r,0),(cx-w/2+r,cz+h/2-r,90),(cx-w/2+r,cz-h/2+r,180),(cx+w/2-r,cz-h/2+r,270)]:
  for k in range(5):a=math.radians(ang+k*90/4);out.append((x+r*cos(a),z+r*sin(a)))
 return out

def rounded(name,cx,y,cz,w,h,depth,mat,part='body',r=.025):return patch(name,rounded_outline(cx,cz,w,h,r),y,mat,part,depth,min(r*.5,.012))

# Broad cheek/jaw contour, deliberately flattened face rather than a sphere primitive.
head_sections=[(2.42,.12,.18,0,0),(2.45,.36,.37,0,0),(2.51,.56,.49,0,0),(2.62,.68,.57,0,0),(2.80,.735,.635,0,0),(3.02,.75,.66,0,0),(3.23,.745,.65,0,0),(3.44,.71,.61,0,0),(3.61,.63,.54,0,0),(3.76,.47,.40,0,0),(3.84,.25,.22,0,0),(3.87,.025,.025,0,0)]
head_sections=[(z,rx*1.06,ry,cx,cy) for z,rx,ry,cx,cy in head_sections]
head=loft('Head • cheek and jaw contour',head_sections,skin,48,2,'head')
loft('Neck',[(2.28,.145,.14,0,0),(2.46,.155,.145,0,0),(2.52,.13,.13,0,0)],skin,24,1,'head')
# Flattened shaped ears, skin folds kept quiet.
for s in [-1,1]:
 loft('Ear '+str(s),[(2.62,.02,.02,s*.72,0),(2.65,.1,.07,s*.735,0),(2.74,.145,.095,s*.755,0),(2.87,.15,.105,s*.76,0),(2.98,.11,.09,s*.74,0),(3.025,.025,.03,s*.71,0)],skin,24,2,'head')
 curve('Ear fold '+str(s),[(s*.765,-.101,2.72),(s*.815,-.105,2.78),(s*.815,-.108,2.9),(s*.76,-.107,2.94)],.017,earinner,'head')
def face_y(x,z):
 for a,b in zip(head_sections,head_sections[1:]):
  if a[0]<=z<=b[0]:
   t=(z-a[0])/(b[0]-a[0]);rx=a[1]*(1-t)+b[1]*t;ry=a[2]*(1-t)+b[2]*t;return -ry*sqrt(max(.01,1-(x/rx)**2))-.013
 return -.64

def face_patch(name,outline,mat):
 # Concentric inset contour rings retain curved projection across the cheek surface.
 cx=sum(p[0] for p in outline)/len(outline);cz=sum(p[1] for p in outline)/len(outline);vs=[(cx,face_y(cx,cz)-.003,cz)];fs=[]
 for x,z in outline:vs.append((x,face_y(x,z)-.003,z))
 for i in range(len(outline)):fs.append((0,i+1,(i+1)%len(outline)+1))
 return mesh(name,vs,fs,mat,0,'head')
for s in [-1,1]:
 x=s*.285;z=2.88;out=[(x-.099,z+.045),(x+.099,z+.045)]
 for i in range(17):a=pi*i/16;out.append((x+.099*cos(a),z+.015-.158*sin(a)))
 face_patch('Sleepy eye '+str(s),out,eye)
 coords=[(x-.12,face_y(x-.12,z+.05)-.009,z+.05),(x,face_y(x,z+.05)-.009,z+.05),(x+.12,face_y(x+.12,z+.05)-.009,z+.05)]
 curve('Upper eyelid '+str(s),coords,.018,eye,'head')
face_patch('Small o mouth',[(.064*cos(a),2.625+.080*sin(a)) for a in [2*pi*i/32 for i in range(32)]],mouth)
face_patch('Mouth lower interior',[(.038*cos(a),2.591+.021*sin(a)) for a in [2*pi*i/24 for i in range(24)]],tongue)

# Fitted hair shell with a shorter front hairline, longer rounded nape.
vs=[];fs=[];n=48;rows=18
for j in range(rows+1):
 for i in range(n):
  a=2*pi*i/n;front=max(0,cos(a));rear=max(0,-cos(a));th=.003+j/rows*(2.30+.16*rear-.91*front**3)
  z=3.22+.72*cos(th);rx=.87*sin(th);ry=.72*sin(th)
  # The rear cap must sit outside the authored skull, including its broad lower
  # cheek/nape contour. An ellipsoid alone cuts into this non-elliptical head.
  if cos(a)<.25:
   for lo,hi in zip(head_sections,head_sections[1:]):
    if lo[0]<=z<=hi[0]:
     t=(z-lo[0])/(hi[0]-lo[0])
     skull_rx=lo[1]*(1-t)+hi[1]*t;skull_ry=lo[2]*(1-t)+hi[2]*t
     mix=min(1,max(0,(.25-cos(a))/.25))
     rx=rx*(1-mix)+max(rx,skull_rx+.055)*mix
     ry=ry*(1-mix)+max(ry,skull_ry+.055)*mix
     break
  vs.append((rx*sin(a),-ry*cos(a)+.035,z))
for j in range(rows):
 for i in range(n):a=j*n+i;b=j*n+(i+1)%n;fs.append((a,a+n,b+n,b))
mesh('Hair • fitted cap and nape',vs,fs,hair,1,'head')
# Seven broad frontal locks: thin curved blades with overlapping roots.
locks=[
 ('Dominant left sweep',[(.08,-.28,4.025),(-.19,-.61,4.01),(-.43,-.79,3.60),(-.77,-.64,3.49)],[.07,.28,.31,.22,.008]),
 ('Central long sweep',[(.04,-.24,4.0),(.18,-.47,3.92),(.19,-.73,3.62),(.02,-.78,3.40)],[.06,.25,.23,.15,.006]),
 ('Left fringe', [(-.40,-.52,3.76),(-.51,-.69,3.57),(-.48,-.75,3.31),(-.50,-.67,3.10)],[.08,.21,.18,.12,.005]),
 ('Mid-left fringe',[(-.22,-.59,3.76),(-.26,-.79,3.55),(-.25,-.78,3.30),(-.34,-.74,3.23)],[.07,.21,.20,.13,.005]),
 ('Mid-right fringe',[(.24,-.57,3.78),(.36,-.75,3.53),(.31,-.76,3.31),(.17,-.76,3.24)],[.07,.22,.20,.12,.005]),
 ('Right curtain',[(.43,-.42,3.79),(.61,-.63,3.52),(.63,-.64,3.31),(.77,-.48,3.28)],[.08,.23,.20,.12,.005]),
 ('Left side flare',[(-.57,-.31,3.70),(-.76,-.49,3.53),(-.80,-.47,3.38),(-1.02,-.22,3.43)],[.07,.21,.17,.11,.005]),
 ('Right side flare',[(.62,-.20,3.67),(.83,-.39,3.48),(.86,-.34,3.32),(1.01,-.12,3.38)],[.06,.20,.17,.10,.005]),
 ('Left lower flare',[(-.68,-.19,3.45),(-.78,-.35,3.29),(-.85,-.24,3.17),(-.98,-.1,3.22)],[.05,.17,.15,.10,.004]),
 ('Right lower flare',[(.68,-.16,3.42),(.82,-.30,3.29),(.85,-.21,3.15),(.97,-.07,3.22)],[.05,.17,.15,.10,.004])]
for name,points,width in locks:
 points=[(x,y+.035,z-.12*max(0,min(1,(z-3.3)/.7))) for x,y,z in points]
 if 'fringe' in name:
  points=[(x,y,z-.15*(i/3)) for i,(x,y,z) in enumerate(points)]
 width=[w*.92 for w in width]
 swept('Hair • '+name,points,width,[.004,.027,.035,.025,.001],hair,'head',16,20,1)
for s in [-1,1]:
 swept('Hair • sideburn '+str(s),[(s*.67,-.38,3.48),(s*.76,-.43,3.21),(s*.72,-.38,3.00),(s*.73,-.27,2.97)],[.04,.15,.12,.06,.003],[.01,.035,.04,.025,.003],hair,'head',12,14,1)
 for j in range(3):
  x=s*(.18+j*.19);swept('Hair • back layer '+str((s,j)),[(x,.37,3.72),(x*1.3,.57,3.43),(x*1.35,.52,2.86),(x*1.25,.32,2.66)],[.04,.20,.18,.12,.003],[.01,.035,.04,.025,.003],hair,'head',12,14,1)

# Jacket is an open front surface, not a white patch on a closed sweatshirt.
sec=[(1.27,.54,.32,0),(1.31,.57,.33,0),(1.43,.58,.35,0),(1.62,.59,.355,0),(1.84,.56,.34,0),(1.96,.53,.32,.04),(2.10,.50,.30,.25),(2.25,.46,.285,.52),(2.39,.33,.24,.80),(2.46,.24,.20,.9)]
vs=[];fs=[];n=48
for z,rx,ry,gap in sec:
 for i in range(n+1):
  a=gap+(2*pi-2*gap)*i/n;f=1+.014*sin(a*5+z*9);vs.append((rx*sin(a)*f,-ry*cos(a)*f,z))
for j in range(len(sec)-1):
 for i in range(n):a=j*(n+1)+i;fs.append((a,a+1,a+n+2,a+n+1))
jacket=mesh('Hoodie • open-front tailored shell',vs,fs,hood,2,'body');so=jacket.modifiers.new('Cloth thickness','SOLIDIFY');so.thickness=.025
loft('Hoodie ribbed hem',[(1.25,.53,.31,0,0),(1.28,.56,.33,0,0),(1.37,.565,.335,0,0),(1.40,.555,.33,0,0)],rib,48,1,'body')
for i in range(56):
 a=2*pi*i/56;curve('Hem rib '+str(i),[(.558*sin(a),-.333*cos(a),1.28),(.563*sin(a),-.336*cos(a),1.37)],.0035,seam)
loft('White cotton shirt',[(1.86,.18,.25,0,0),(2.0,.27,.27,0,0),(2.22,.29,.265,0,0),(2.42,.21,.20,0,0),(2.48,.16,.15,0,0)],white,32,1,'body')
curve('T-shirt collar',[(-.16,-.05,2.48),(-.145,-.13,2.46),(0,-.16,2.43),(.145,-.13,2.46),(.16,-.05,2.48)],.008,rubber)
# Hood hangs as a shaped cloth bowl behind neck, front edges continue to zipper.
loft('Hood • gathered back cloth',[(2.07,.20,.10,0,.26),(2.12,.34,.18,0,.27),(2.28,.42,.23,0,.25),(2.44,.40,.24,0,.15),(2.52,.30,.18,0,.10)],hood,32,2,'body')
curve('Hood thick rim',[(-.30,-.10,2.41),(-.36,.03,2.51),(0,.31,2.52),(.36,.03,2.51),(.30,-.10,2.41)],.065,rib)
for s in [-1,1]:
 swept('Hood front fold '+str(s),[(s*.17,-.15,2.45),(s*.32,-.35,2.46),(s*.48,-.35,2.34),(s*.42,-.34,2.21)],[.055,.11,.11,.06,.005],[.04,.075,.08,.05,.004],hood,'body',20,12,2)
# Zipper teeth follow actual opening and visibly continue all the way to hem.
for s in [-1,1]:
 path=[(s*.008,-.345,1.28),(s*.009,-.365,1.62),(s*.012,-.338,1.94),(s*.16,-.289,2.23),(s*.25,-.17,2.43)]
 curve('Zip tape '+str(s),path,.019,rib)
 for k in range(38):
  t=k/37;z=1.29+t*1.13
  if z<1.95:x=s*.009;y=-.385
  else:q=(z-1.95)/.48;x=s*(.012+.238*q);y=-.365+.168*q
  rounded('Zip tooth '+str((s,k)),x,y-.018,z,.025,.014,.012,zipmat,r=.004)
rounded('Zipper slider',0,-.385,1.96,.067,.106,.032,zipmat,r=.01)
rounded('Zipper pull',0,-.405,1.90,.074,.12,.028,zipmat,r=.008)
rounded('Pull opening',0,-.424,1.871,.039,.03,.002,seam,r=.003)
for s in [-1,1]:
 out=[(s*.055,1.40),(s*.41,1.41),(s*.47,1.47),(s*.42,1.54),(s*.31,1.76),(s*.07,1.76)]
 if s<0:out.reverse()
 patch('Split hoodie pocket '+str(s),out,-.358,hood,'body',.008,.012)
 curve('Pocket hand opening '+str(s),[(s*.40,-.379,1.70),(s*.34,-.388,1.60),(s*.25,-.388,1.47)],.008,seam)

# Continuous puffy sleeves in a relaxed A pose, ready for deforming arm weights.
for s in [-1,1]:
 part='arm.L' if s<0 else 'arm.R'
 swept('Balloon sleeve '+str(s),[(s*.33,0,2.22),(s*.58,-.01,2.18),(s*.86,-.015,1.91),(s*1.09,-.025,1.68)],[.22,.275,.30,.265,.18],[.17,.255,.285,.26,.17],hood,part,24,20,2)
 swept('Sleeve cuff '+str(s),[(s*1.04,-.025,1.73),(s*1.075,-.025,1.70),(s*1.12,-.025,1.65),(s*1.15,-.025,1.61)],[.18,.185,.178,.16],[.17,.174,.165,.15],rib,part,24,8,1)
 # Palm and four softly curved fingers, full sculptable mesh topology.
 swept('Hand palm '+str(s),[(s*1.14,-.025,1.62),(s*1.20,-.035,1.57),(s*1.22,-.04,1.50),(s*1.23,-.04,1.46)],[.095,.113,.105,.07],[.06,.072,.067,.045],skin,part,20,10,2)
 for j in range(4):
  x=s*(1.18+j*.043);z=1.49-abs(j-1.5)*.01
  swept('Finger '+str((s,j)),[(x,-.045,z),(x+s*.025,-.067,z-.05),(x+s*.025,-.08,z-.105),(x+s*.012,-.075,z-.117)],[.027,.029,.026,.018,.003],[.026,.027,.024,.017,.003],skin,part,12,10,1)
 swept('Thumb '+str(s),[(s*1.14,-.04,1.56),(s*1.11,-.09,1.52),(s*1.12,-.11,1.46),(s*1.14,-.1,1.45)],[.04,.042,.035,.02,.003],[.035,.037,.032,.02,.003],skin,part,12,10,1)

# Two balloon cargo silhouettes with subtle asymmetric folds and shallow fabric pockets.
loft('Cargo waistband',[(1.20,.49,.29,0,0),(1.33,.50,.30,0,0)],pants,40,1,'hips')
for s in [-1,1]:
 part='leg.L' if s<0 else 'leg.R';cx=s*.37
 sections=[(.26,.24,.23,cx,-.015),(.32,.33,.29,cx,0),(.43,.42,.32,cx+s*.035,0),(.60,.37,.33,cx-s*.015,0),(.77,.39,.30,cx+s*.02,0),(.95,.34,.31,cx-s*.02,0),(1.15,.33,.29,cx,0),(1.30,.30,.28,cx-s*.035,0)]
 loft('Cargo leg '+str(s),sections,pants,24,1,part,.08)
 for j,(z,w,h) in enumerate([(1.13,.40,.20),(.88,.43,.22),(.65,.35,.22)]):
  x=cx+s*([.04,.08,.035][j]);y=-.317 if j==0 else -.35
  rounded('Cargo pocket '+str((s,j)),x,y,z-.04,w,h,.012,pocketmat,part,r=.035)
  rounded('Cargo flap '+str((s,j)),x,y-.035,z+.045,w+.025,.135,.012,pocketmat,part,r=.028)
  # Subtle seams deliberately omitted to keep pocket lips soft.
 # Back pockets are present for orbit inspection.
 back=rounded('Back cargo pocket '+str(s),cx,.282,1.08,.32,.23,.025,pocketmat,part,r=.03)
 # Shoe shell uses asymmetric toe-to-heel contours, not ellipsoids or boxes.
 foot='foot.L' if s<0 else 'foot.R';cx=s*.40
 def shoe_loft(name,sec,mat,sub=1):
  vs=[];fs=[];n=48
  for z,w,d in sec:
   for i in range(n):
    a=2*pi*i/n;v=cos(a);y=-.075-d*v;xx=w*sin(a)*(1+.06*v);vs.append((cx+xx,y,z))
  for j in range(len(sec)-1):
   for i in range(n):a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
  fs.append(tuple(reversed(range(n))));fs.append(tuple((len(sec)-1)*n+i for i in range(n)));return mesh(name,vs,fs,mat,sub,foot)
 shoe_loft('Platform sole '+str(s),[(.005,.22,.35),(.025,.245,.37),(.14,.245,.37),(.17,.229,.355)],rubber,1)
 shoe_loft('Black foxing stripe '+str(s),[(.073,.247,.372),(.09,.247,.372)],canvas,0)
 shoe_loft('Canvas upper '+str(s),[(.15,.225,.34),(.20,.224,.335),(.28,.20,.285),(.37,.165,.20),(.46,.143,.155)],canvas,2)
 # Large domed white rubber toe cap over the front third of the canvas shoe.
 loft('Rubber toe cap '+str(s),[(.16,.218,.17,cx,-.27),(.19,.22,.18,cx,-.27),(.25,.20,.16,cx,-.27),(.30,.14,.10,cx,-.27),(.315,.035,.025,cx,-.27)],rubber,32,2,foot)
 for j in range(4):
  z=.30+j*.028;y=-.30+j*.044
  curve('Lace cross A '+str((s,j)),[(cx-.11,y,z),(cx,y-.018,z+.019),(cx+.11,y+.033,z+.025)],.012,rubber,foot)
  curve('Lace cross B '+str((s,j)),[(cx+.11,y,z),(cx,y-.018,z+.019),(cx-.11,y+.033,z+.025)],.012,rubber,foot)
  for q in [-1,1]:curve('Eyelet '+str((s,j,q)),[(cx+q*.11+.014*cos(a),y+.009*sin(a),z+.012*sin(a)) for a in [2*pi*k/12 for k in range(12)]],.004,zipmat,foot,True)
 for q in [-1,1]:curve('Canvas stitching '+str((s,q)),[(cx+q*.205,-.25,.20),(cx+q*.19,-.14,.31),(cx+q*.14,0,.43)],.003,rubber,foot)

# Recalculate consistent outward normals for authored surfaces.
for ob in CHAR:
 if ob.type=='MESH':
  bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT');ob.select_set(False)
# Reference setup and studio, kept outside exported character collection.
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32
scene.render.resolution_x=800;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
scene.world.color=(.65,.65,.65);scene.view_settings.view_transform='AgX'
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.72,.70,.69,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.3
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015));floor=bpy.context.object;floor.name='Studio ground (not exported)';floor.data.materials.append(material('Studio gray',(.68,.66,.65)))
def area(name,loc,power,size,color):
 bpy.ops.object.light_add(type='AREA',location=loc);ob=bpy.context.object;ob.name=name;ob.data.energy=power;ob.data.shape='DISK';ob.data.size=size;ob.data.color=color;ob.rotation_euler=(Vector((0,0,2))-ob.location).to_track_quat('-Z','Y').to_euler()
area('Large soft key',(-3,-5,7),650,5,(1,.94,.90));area('Front fill',(4,-4,4),450,4,(.92,.96,1));area('Soft rim',(0,3,5),550,3,(1,1,1))
bpy.ops.object.camera_add(location=(0,-9,2.3));cam=bpy.context.object;cam.name='Review camera';cam.data.type='ORTHO';cam.data.ortho_scale=4.6;scene.camera=cam

def camera(loc):cam.location=loc;cam.rotation_euler=(Vector((0,0,2.03))-cam.location).to_track_quat('-Z','Y').to_euler()
# Source preserves meshes, material names and modifiers for direct sculpting.
scene['construction']='Original reference-calibrated Blender mesh authoring; no Three.js avatar geometry reused.'
scene['reference']='neutral-front-v1.png and approved three-quarter image'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'kevin-static-review.blend'))
for name,loc in [('front',(0,-9,2.03)),('three-quarter',(5,-9,3.2)),('back',(0,9,2.7))]:
 camera(loc);scene.render.filepath=os.path.join(BASE,'renders',name+'.png');bpy.ops.render.render(write_still=True)
print('STATIC_REVIEW_READY',BASE)
