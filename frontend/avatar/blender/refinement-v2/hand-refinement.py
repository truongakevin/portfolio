"""Bounded stylized hand refinement in source T-pose coordinates."""
import bpy,pathlib,math,json,sys,hashlib
from mathutils import Vector
ROOT=pathlib.Path(__file__).resolve().parent

def apply_hands(body):
    mesh=body.data
    before=[v.co.copy() for v in mesh.vertices]
    weights=[[(g.group,g.weight) for g in v.groups] for v in mesh.vertices]
    def smooth(a,b,x):
        t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
    changed=[]
    for v in mesh.vertices:
        x,y,z=v.co;ax=abs(x)
        # Explicit source rest region. Wrist/cuff x <= 1.64 stays anchored.
        if not (ax>1.64 and -.04<y<.40 and 1.96<z<2.24):continue
        w=smooth(1.64,1.72,ax)
        shortened=ax-.18*(ax-1.64)*w
        # Slight rounded mitten outline across the finger fan. Thumb remains
        # separate, with no bridging, deletion, or newly detailed fingers.
        distal=smooth(1.86,2.04,ax)
        lateral=max(-1,min(1,(y-.215)/.16))
        rounded=.025*lateral*lateral*distal
        v.co.x=math.copysign(shortened-rounded,x)
        changed.append(v.index)
    mesh.update()
    assert weights==[[(g.group,g.weight) for g in v.groups] for v in mesh.vertices]
    changed_set=set(changed)
    assert all(v.co==before[v.index] for v in mesh.vertices if v.index not in changed_set)
    return {'changed_vertices':len(changed),'max_displacement':max((v.co-before[v.index]).length for v in mesh.vertices),'distal_length_reduction':.18,'wrist_anchor_abs_x':1.64,'rounding_max':.025,'weights_unchanged':True,'non_hand_coordinates_unchanged':True,'vertex_order_unchanged':True}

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
        for name,loc,action,frame in [('front',(0,-10,2.15),'idle_Kevin_Rig',1),('side',(10,-.2,2.4),'idle_Kevin_Rig',1),('wave',(5,-10,3),'wave_Kevin_Rig',30)]:
            rig.animation_data.action=bpy.data.actions[action];sc.frame_set(frame)
            cam.location=loc;aim(cam,(0,0,2));sc.render.filepath=str(ROOT/(prefix+'-'+name+'.png'));bpy.ops.render.render(write_still=True)
    render('before')
    before=[tuple(v.co) for v in body.data.vertices];weights=[[(g.group,g.weight) for g in v.groups] for v in body.data.vertices]
    rig.animation_data.action=bpy.data.actions['idle_Kevin_Rig'];sc.frame_set(1)
    result=apply_hands(body)
    assert weights==[[(g.group,g.weight) for g in v.groups] for v in body.data.vertices]
    result.update({'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'weights_unchanged':True})
    (ROOT/'changes.json').write_text(json.dumps(result,indent=2));render('after');rig.animation_data.action=bpy.data.actions['idle_Kevin_Rig'];sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'hands-candidate.blend'))
if __name__=='__main__':run()
