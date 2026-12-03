"""Bounded shoe color correction. Never changes positions, topology or weights.
Run Blender --python correct.py -- [input.blend|input.glb].
Reusable apply_shoe_surface(body) operates in source-local coordinates.
"""
import bpy, pathlib, math, json, sys, hashlib
from mathutils import Vector
ROOT=pathlib.Path(__file__).resolve().parent

def apply_shoe_surface(body):
    mesh=body.data
    active_color_name=mesh.color_attributes.active_color.name if mesh.color_attributes.active_color else None
    render_color_name=mesh.color_attributes[mesh.color_attributes.render_color_index].name if mesh.color_attributes else None
    original_colors={a.name:[tuple(v.color) for v in a.data] for a in mesh.color_attributes}
    # Explicit original UV source keeps the reference projection stable while
    # a separate non-overlapping atlas is baked for portable glTF materials.
    original=mesh.uv_layers.active.name
    original_mat=body.data.materials[0]
    mat=original_mat.copy();mat.name='Shoe surface correction baked';body.data.materials[0]=mat
    nt=mat.node_tree;bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    source=bsdf.inputs['Base Color'].links[0].from_socket
    for node in list(nt.nodes):
        if node.type=='VERTEX_COLOR' and not node.layer_name and render_color_name:node.layer_name=render_color_name
        if node.type=='TEX_IMAGE':
            uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=original;nt.links.new(uv.outputs['UV'],node.inputs['Vector'])
    # Per-corner mask interpolates across triangles; texture baking preserves
    # a smooth boundary without splitting or displacing the original mesh.
    mask=mesh.color_attributes.new(name='ShoeCorrectionMask',type='FLOAT_COLOR',domain='CORNER')
    color=mesh.color_attributes.new(name='ShoeCorrectionColor',type='FLOAT_COLOR',domain='CORNER')
    affected=0
    def smooth(a,b,x):
        t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
    for loop in mesh.loops:
        x,y,z=mesh.vertices[loop.vertex_index].co
        # Front shoe only. Preserve laces behind y=-0.255, trouser surface,
        # separate platform/stripe objects, and original lower sidewall.
        strength=(1-smooth(-.16,-.12,y))*(1-smooth(.38,.415,z))*smooth(.085,.105,z)
        # Keep only the central lace strip from the original projection.
        lace=smooth(-.28,-.25,y)*(1-smooth(.075,.115,abs(abs(x)-.32)))
        strength*=1-lace
        if abs(x)<.055 or abs(x)>.60:strength=0
        lateral=(abs(x)-.32)/.245
        rear=-.43+.065*max(0,1-lateral*lateral)
        cap=1-smooth(rear-.006,rear+.006,y)
        rgb=tuple(.025*(1-cap)+c*cap for c in (.84,.81,.75))
        mask.data[loop.index].color=(strength,strength,strength,1)
        color.data[loop.index].color=(*rgb,1)
        affected+=strength>0
    am=nt.nodes.new('ShaderNodeVertexColor');am.layer_name=mask.name
    ac=nt.nodes.new('ShaderNodeVertexColor');ac.layer_name=color.name
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';nt.links.new(am.outputs['Color'],mix.inputs[0]);nt.links.new(source,mix.inputs[1]);nt.links.new(ac.outputs['Color'],mix.inputs[2])
    # Evaluate the rounded boundary per texel, avoiding triangle-edge aliasing.
    tc=nt.nodes.new('ShaderNodeTexCoord');xyz=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],xyz.inputs[0])
    def mathnode(op,a,b=0):
        n=nt.nodes.new('ShaderNodeMath');n.operation=op
        if hasattr(a,'node'):nt.links.new(a,n.inputs[0])
        else:n.inputs[0].default_value=a
        if hasattr(b,'node'):nt.links.new(b,n.inputs[1])
        else:n.inputs[1].default_value=b
        return n.outputs[0]
    lateral=mathnode('DIVIDE',mathnode('SUBTRACT',mathnode('ABSOLUTE',xyz.outputs['X']),.32),.245)
    curve=mathnode('MAXIMUM',mathnode('SUBTRACT',1,mathnode('MULTIPLY',lateral,lateral)),0)
    rear=mathnode('ADD',-.43,mathnode('MULTIPLY',.065,curve))
    capmask=mathnode('LESS_THAN',xyz.outputs['Y'],rear)
    capmix=nt.nodes.new('ShaderNodeMixRGB');capmix.inputs[1].default_value=(.025,.025,.025,1);capmix.inputs[2].default_value=(.84,.81,.75,1);nt.links.new(capmask,capmix.inputs[0]);nt.links.new(capmix.outputs[0],mix.inputs[2])
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');emit=nt.nodes.new('ShaderNodeEmission');nt.links.new(mix.outputs[0],emit.inputs[0]);nt.links.new(emit.outputs[0],out.inputs['Surface'])
    bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body
    mesh.uv_layers.new(name='ShoeSurfaceAtlas');mesh.uv_layers.active=mesh.uv_layers['ShoeSurfaceAtlas']
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.004);bpy.ops.object.mode_set(mode='OBJECT')
    img=bpy.data.images.new('Shoe surface atlas',width=2048,height=2048,alpha=False)
    tex=nt.nodes.new('ShaderNodeTexImage');tex.image=img;nt.nodes.active=tex
    bpy.context.scene.render.engine='CYCLES';bpy.context.scene.cycles.samples=1;bpy.context.scene.render.bake.margin=8
    bpy.ops.object.bake(type='EMIT');img.pack()
    nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial');bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled');bsdf.inputs['Roughness'].default_value=.9
    uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='ShoeSurfaceAtlas';tex=nt.nodes.new('ShaderNodeTexImage');tex.image=img
    nt.links.new(uv.outputs[0],tex.inputs['Vector']);nt.links.new(tex.outputs['Color'],bsdf.inputs['Base Color']);nt.links.new(bsdf.outputs[0],out.inputs[0])
    # Restore untouched body material and original active UV; only bounded shoe
    # polygons use the baked correction. Additional geometry-v2 materials stay intact.
    body.data.materials[0]=original_mat;body.data.materials.append(mat);new_index=len(body.data.materials)-1
    selected=0;selected_loops=set()
    mask=mesh.color_attributes['ShoeCorrectionMask']
    for poly in mesh.polygons:
        if poly.material_index==0 and any(mask.data[i].color[0]>0 for i in poly.loop_indices):
            poly.material_index=new_index;selected+=1;selected_loops.update(poly.loop_indices)
            # Atlas includes original vertex colors; exported COLOR_0 must be white.
            for attr in mesh.color_attributes:
                if attr.name not in ['ShoeCorrectionMask','ShoeCorrectionColor'] and attr.domain=='CORNER':
                    for i in poly.loop_indices:attr.data[i].color=(1,1,1,1)
    mesh.uv_layers.active=mesh.uv_layers[original]
    for attrname in ['ShoeCorrectionMask','ShoeCorrectionColor']:
        mesh.color_attributes.remove(mesh.color_attributes[attrname])
    if active_color_name:mesh.color_attributes.active_color_index=list(mesh.color_attributes.keys()).index(active_color_name)
    if render_color_name:mesh.color_attributes.render_color_index=list(mesh.color_attributes.keys()).index(render_color_name)
    assert mesh.color_attributes.active_color.name==active_color_name
    assert mesh.color_attributes[mesh.color_attributes.render_color_index].name==render_color_name
    for name,values in original_colors.items():
        assert all(tuple(mesh.color_attributes[name].data[i].color)==value for i,value in enumerate(values) if i not in selected_loops), 'Non-shoe color changed: '+name
    return {'active_color_preserved':active_color_name,'render_color_preserved':render_color_name,'non_shoe_colors_unchanged':True,'affected_faces':selected,'affected_corners':affected,'cap_rear_center_y':-.365,'cap_rear_edge_y':-.43,'preserved_laces_after_y':-.245,'atlas':2048}

def run():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path=pathlib.Path(args[0]).resolve() if args else ROOT/'published-baseline.glb'
    if path.suffix=='.blend':bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path))
    body=bpy.data.objects['geometry_0'];rig=bpy.data.objects['Kevin_Rig'];sc=bpy.context.scene
    for o in list(sc.objects):
        if o.type in ['LIGHT','CAMERA'] or (o.type=='MESH' and o.name=='Icosphere'):bpy.data.objects.remove(o,do_unlink=True)
    sc.render.engine='CYCLES';sc.cycles.samples=16;sc.render.resolution_x=720;sc.render.resolution_y=820;sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new('Review world');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.18,.18,.18,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.5;sc.view_settings.view_transform='AgX'
    def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
    for name,loc,power,size in [('Key',(-3,-5,7),650,5),('Fill',(4,-3,4),350,4),('Rim',(2,4,6),500,4)]:
        d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=loc;aim(o,(0,0,2))
    d=bpy.data.cameras.new('Review camera');cam=bpy.data.objects.new('Review camera',d);sc.collection.objects.link(cam);sc.camera=cam;d.type='ORTHO';d.ortho_scale=4.65
    rig.animation_data.action=bpy.data.actions['idle_Kevin_Rig'];sc.frame_set(1)
    def render(prefix):
        sc.cycles.samples=16
        for name,loc in [('front',(0,-10,2.15)),('three',(5,-10,3)),('side',(10,-.2,2.4))]:
            cam.location=loc;aim(cam,(0,0,2));sc.render.filepath=str(ROOT/(prefix+'-'+name+'.png'));bpy.ops.render.render(write_still=True)
    render('before')
    before=[tuple(v.co) for v in body.data.vertices];weights=[[(g.group,g.weight) for g in v.groups] for v in body.data.vertices]
    result=apply_shoe_surface(body)
    assert before==[tuple(v.co) for v in body.data.vertices]
    assert weights==[[(g.group,g.weight) for g in v.groups] for v in body.data.vertices]
    result.update({'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'coordinates_unchanged':True,'weights_unchanged':True})
    (ROOT/'changes.json').write_text(json.dumps(result,indent=2));render('after');bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'shoes-candidate.blend'))
if __name__=='__main__':run()
