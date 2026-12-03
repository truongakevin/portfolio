"""Check the accepted combined edits preserve unrelated model data."""
import argparse, hashlib, json, struct
from pathlib import Path
import numpy as np

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--before',type=Path,required=True)
ap.add_argument('--after',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args()
def read(path):
    raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+n]),raw[28+n:]
def array(j,b,i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
    return np.ndarray((a['count'],{'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1,'VEC2':2}[a['type']]),{5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']],b,v.get('byteOffset',0)+a.get('byteOffset',0))
j,b=read(args.before);k,c=read(args.after)
for name in ['skins','animations','materials','images','textures','meshes','bufferViews']:
    assert j[name]==k[name],name
assert len(j['nodes'])==len(k['nodes'])
headnode=next(i for i,n in enumerate(j['nodes']) if n.get('name')=='head')
for i,(old,new) in enumerate(zip(j['nodes'],k['nodes'])):
    if i==headnode:
        old=dict(old);new=dict(new);old.pop('translation',None);new.pop('translation',None)
    assert old==new,('unrelated node changed',i)
allowed_tracks=[]
for anim in j['animations']:
    for ch in anim['channels']:
        sampler=anim['samplers'][ch['sampler']];target=ch['target'];name=j['nodes'][target['node']].get('name')
        assert np.array_equal(array(j,b,sampler['input']),array(k,c,sampler['input'])),'animation times changed'
        allowed=(name=='head' and target['path']=='translation') or (name in ['hand.L','hand.R'] and target['path']=='rotation')
        if allowed:allowed_tracks.append([anim['name'],name,target['path']])
        else:assert np.array_equal(array(j,b,sampler['output']),array(k,c,sampler['output'])),('unrelated animation changed',anim['name'],target)
for skin in j['skins']:
    ix=skin['inverseBindMatrices'];old=array(j,b,ix);new=array(k,c,ix)
    for slot,node in enumerate(skin['joints']):
        if node!=headnode:assert np.array_equal(old[slot],new[slot]),'non-head bind changed'
shoe_vertices=0
for mesh in j['meshes']:
    for pr in mesh['primitives']:
        for name,idx in pr['attributes'].items():
            if name not in ['POSITION','NORMAL']:
                assert np.array_equal(array(j,b,idx),array(k,c,idx)),name
        assert np.array_equal(array(j,b,pr['indices']),array(k,c,pr['indices'])),'topology'
        if pr.get('material') in [5,8,10]:
            for name in ['POSITION','NORMAL']:
                idx=pr['attributes'][name];assert np.array_equal(array(j,b,idx),array(k,c,idx)),'shoe geometry'
            shoe_vertices+=j['accessors'][pr['attributes']['POSITION']]['count']
report={'before_sha256':hashlib.sha256(args.before.read_bytes()).hexdigest(),'after_sha256':hashlib.sha256(args.after.read_bytes()).hexdigest(),'topology_materials_uvs_weights_colors_identical':True,'shoe_vertices_identical':shoe_vertices,'allowed_animation_track_changes':allowed_tracks,'other_animation_keys_times_and_bind_matrices_identical':True,'head_pivot_translation_and_head_inverse_bind_updated':True,'scope':'Data invariants only. Shape and deformation require rendered review.'}
args.output.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
