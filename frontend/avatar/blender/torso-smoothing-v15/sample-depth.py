import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;sys.path.insert(0,str(P.parent/'hoodie-v5'));from prototype import load_glb,pose
bpy.ops.wm.open_mainfile(filepath=str(P.parent/'surface-v4/exported-review.blend'));load_glb(P/'before.glb');pose('idle',1);dep=bpy.context.evaluated_depsgraph_get();xx=np.linspace(-.9,.9,181);yy=np.linspace(1.28,1.98,71);z=np.full((len(yy),len(xx)),np.nan)
for iy,y in enumerate(yy):
 for ix,x in enumerate(xx):
  hit,p,n,f,o,m=bpy.context.scene.ray_cast(dep,Vector((x,-4,y)),Vector((0,1,0)))
  if hit:z[iy,ix]=-p.y
np.savez(P/'front-depth.npz',x=xx,y=yy,z=z)
for y in [1.45,1.6,1.75,1.9]:
 iy=np.argmin(abs(yy-y));print('y',round(yy[iy],2),[(round(x,2),round(float(z[iy,ix]),3))for ix,x in enumerate(xx)if-.8<=x<=-.2 and ix%5==0])
