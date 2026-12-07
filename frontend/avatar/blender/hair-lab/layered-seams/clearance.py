import json,struct
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
raw=Path('/tmp/hair-lab-layered-seams/candidate.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:]
def arr(i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];return np.frombuffer(b,dtype=dt,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
head=d['meshes'][next(n for n in d['nodes']if n.get('name')=='body_head')['mesh']]['primitives'][0];hp=arr(head['attributes']['POSITION']);hf=arr(head['indices']).reshape(-1,3);tree=BVHTree.FromPolygons([Vector(p)for p in hp],hf.tolist(),all_triangles=True)
hair=d['meshes'][next(n for n in d['nodes']if n.get('name')=='hair_messy')['mesh']]['primitives'][0];p=arr(hair['attributes']['POSITION']);norm=arr(hair['attributes']['NORMAL']);counts=json.load(open('/tmp/hair-lab-layered-seams/report.json'))['groups'];st=0;report=[]
for group in counts:
 q=p[st:st+group['vertices']];nn=norm[st:st+group['vertices']];st+=len(q)
 if not group['name'].startswith('retained'):continue
 near=[]
 for pos,no in zip(q,nn):
  co,normal,_,dist=tree.find_nearest(Vector(pos));
  if pos[2]>.025 and dist<.001:near.append({'position':pos.tolist(),'distance':dist,'normal_alignment':float(Vector(no).dot(normal))})
 report.append({'group':group['name'],'near_skin_vertex_count_1mm_front_z_gt_25mm':len(near),'near_skin_samples':near[:12]})
Path('/tmp/hair-lab-layered-seams/clearance.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
