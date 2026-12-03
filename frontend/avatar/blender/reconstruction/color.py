import bpy,bmesh,pathlib,math,numpy as np
from mathutils import Vector
root=pathlib.Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(root/'review.blend'))
img=bpy.data.images.load(str(root/'reference.png'));img.pack();pixels=np.array(img.pixels[:]).reshape(img.size[1],img.size[0],4)

# Front projection retains raster detail; a white atlas gutter supports uniform
# side/back colors in a standard glTF texture multiplied by COLOR_0 material.
atlas=bpy.data.images.new('Kevin reference atlas',width=img.size[0]+16,height=img.size[1],alpha=True)
atlaspixels=np.ones((img.size[1],img.size[0]+16,4));atlaspixels[:,:img.size[0],:]=pixels
# Rebase broad neutral cloth/hair to the same palette as the unprojected back.
rr,gg,bb=pixels[:,:,0],pixels[:,:,1],pixels[:,:,2];yy=np.arange(img.size[1])[:,None]
hairmask=(yy>620)&(rr<.43)&(abs(rr-gg)<.06)&(abs(gg-bb)<.06)
clothmask=(yy>340)&(yy<625)&(rr>.12)&(rr<.70)&(abs(rr-gg)<.055)&(abs(gg-bb)<.055)
for channel in range(3):
 atlaspixels[:,:,channel][:,:img.size[0]][hairmask]=.172
 atlaspixels[:,:,channel][:,:img.size[0]][clothmask]=.468
atlas.pixels.foreach_set(atlaspixels.astype(np.float32).ravel());atlas.filepath_raw=str(root/'projection-atlas.png');atlas.file_format='PNG';atlas.save();atlas.pack()

for ob in [o for o in bpy.context.scene.objects if o.type=='MESH']:
 bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 bm=bmesh.new();bm.from_mesh(ob.data)
 slab=[v.co.z for v in bm.verts if v.co.z<.5 and (abs(v.co.x)>1 or abs(v.co.y)>.9)]
 cut=max(slab)+.012;print('FLOOR_CUT',cut)
 geom=list(bm.verts)+list(bm.edges)+list(bm.faces)
 bmesh.ops.bisect_plane(bm,geom=geom,dist=.00001,plane_co=(0,0,cut),plane_no=(0,0,1),clear_inner=True,clear_outer=False)
 boundaries=[e for e in bm.edges if e.is_boundary and all(abs(v.co.z-cut)<.001 for v in e.verts)]
 bmesh.ops.holes_fill(bm,edges=boundaries,sides=0)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
 # Fit the surrounding cheek curvature and flatten the full mouth neighborhood,
 # including the generated lip ring, while preserving the reference O texture.
 samples=[];values=[]
 for v in ob.data.vertices:
  x,y,z=v.co;r=math.sqrt((x/.24)**2+((z-2.66)/.22)**2)
  if 1.05<r<1.55 and y<-.15:
   dz=z-2.66;samples.append([1,dz,dz*dz,x*x]);values.append(y)
 coeff=np.linalg.lstsq(np.asarray(samples),np.asarray(values),rcond=None)[0]
 for v in ob.data.vertices:
  x,y,z=v.co;r=math.sqrt((x/.24)**2+((z-2.66)/.22)**2)
  if r<1 and y<-.10:
   t=max(0,min(1,(1-r)/.25));t=t*t*(3-2*t);dz=z-2.66;target=float(np.dot(coeff,[1,dz,dz*dz,x*x]))
   v.co.y=y+(target-y)*(.997*t)
 ob.data.update()
 dec=ob.modifiers.new('Mobile mesh reduction','DECIMATE');dec.ratio=.18;bpy.ops.object.modifier_apply(modifier=dec.name)
 for poly in ob.data.polygons:poly.use_smooth=True
 attr=ob.data.color_attributes.new(name='CharacterColor',type='FLOAT_COLOR',domain='POINT')
 for v in ob.data.vertices:
  x,y,z=v.co;ax=abs(x)
  c=np.array([.025,.023,.022])
  if z>2.44:
   if z<3.12 and y<.20 and ax<.94:c=np.array([.95,.48,.24])
  elif z>1.20:c=np.array([.19,.18,.18])
  elif z>.34:c=np.array([.027,.025,.024])
  elif z<.22:c=np.array([.78,.75,.69])
  if ax>1.60 and 2.05<z<2.46:c=np.array([.95,.48,.24])
  if ax<.20 and 2.06<z<2.46 and y<0:c=np.array([.86,.83,.77])
  u=int(round(480+x*213));vv=int(round(80+z*222.5));u=max(0,min(img.size[0]-1,u));vv=max(0,min(img.size[1]-1,vv));sample=pixels[vv,u,:3]
  # Image buffer values are display RGB. Convert sampled reference to linear color.
  sample=np.where(sample<=.04045,sample/12.92,((sample+.055)/1.055)**2.4)
  f=max(0,min(1,(-y-.015)/.18))
  if y>.10:f=0
  if z>3.10 and ax>.92:f*=.45
  attr.data[v.index].color=(*tuple(c*(1-f)+sample*f),1)
  v.co.z-=cut
 uv=ob.data.uv_layers.new(name='ReferenceProjection')
 corners=ob.data.color_attributes.new(name='TextureTint',type='FLOAT_COLOR',domain='CORNER')
 uv=ob.data.uv_layers['ReferenceProjection'];corners=ob.data.color_attributes['TextureTint'];attr=ob.data.color_attributes['CharacterColor']
 for poly in ob.data.polygons:
  center=poly.center
  projected=center.y<.02 and abs(center.x)<1.60
  zz=center.z+cut
  if .52<zz<1.44:projected=False
  white_tee=2.10<zz<2.42 and abs(center.x)<.60*(zz-2.02) and center.y<.10
  skin_neck=2.42<zz<2.59 and abs(center.x)<.25 and center.y<.15
  if white_tee or skin_neck:projected=False
  if zz<.52:projected=(.32<zz<.52 and abs(abs(center.x)-.34)<.13 and -.35<center.y<-.12)
  for li in poly.loop_indices:
   vi=ob.data.loops[li].vertex_index;v=ob.data.vertices[vi];x,y,z=v.co;z+=cut
   if projected:
    uv.data[li].uv=((480+x*213)/(img.size[0]+16),(80+z*222.5)/img.size[1]);corners.data[li].color=(1,1,1,1)
   else:
    uv.data[li].uv=((img.size[0]+8)/(img.size[0]+16),.5)
    c=[.025,.023,.022,1]
    if 1.29<z<2.44:c=[.19,.18,.18,1]
    elif z<.22:c=[.78,.75,.69,1]
    if z<.36 and y<-.34:c=[.78,.75,.69,1]
    if 2.10<z<2.43 and abs(x)<.60*(z-2.02) and y<.10:c=[.86,.83,.77,1]
    if 2.40<z<2.52 and abs(x)<.19 and y<.15:c=[.95,.48,.24,1]
    if abs(x)>1.6 and 2.05<z<2.46:c=[.95,.48,.24,1]
    if 2.52<z<3.12 and y<(.12+.25*(3.12-z)/.68) and abs(x)<.77:c=[.95,.48,.24,1]
    if 2.44<z<2.52 and abs(x)>.3 and y<.4:c=[.19,.18,.18,1]
    if ((abs(x)-.77)/.145)**2+((z-2.73)/.19)**2<1 and y<.40:c=[.95,.48,.24,1]
    if white_tee:c=[.86,.83,.77,1]
    if skin_neck:c=[.95,.48,.24,1]
    corners.data[li].color=c
 mat=bpy.data.materials.new('Projected front with uniform sides');mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.9
 vc=nt.nodes.new('ShaderNodeVertexColor');vc.layer_name='TextureTint';tex=nt.nodes.new('ShaderNodeTexImage');tex.image=atlas
 uvnode=nt.nodes.new('ShaderNodeUVMap');uvnode.uv_map='ReferenceProjection';nt.links.new(uvnode.outputs['UV'],tex.inputs['Vector'])
 mul=nt.nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;nt.links.new(tex.outputs['Color'],mul.inputs[1]);nt.links.new(vc.outputs['Color'],mul.inputs[2]);nt.links.new(mul.outputs[0],bs.inputs['Base Color'])
 ob.data.materials.clear();ob.data.materials.append(mat);ob.data.color_attributes.active_color_index=1;ob.data.color_attributes.render_color_index=1;ob.select_set(False)
 print('CLEAN_MESH',len(ob.data.vertices),len(ob.data.polygons))
sc=bpy.context.scene;cam=sc.camera
for name,loc in [('color-front',(0,-10,2.1)),('color-three',(6,-10,3)),('color-back',(0,10,2.1))]:
 cam.location=loc;cam.rotation_euler=(Vector((0,0,1.93))-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(root/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'colored-review.blend'))
