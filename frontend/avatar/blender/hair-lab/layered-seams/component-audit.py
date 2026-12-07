import json,struct
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
raw=Path('/tmp/hair-lab-layered/candidate.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:]
def arr(i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];return np.frombuffer(b,dtype=dt,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
p=d['meshes'][next(n for n in d['nodes']if n.get('name')=='hair_messy')['mesh']]['primitives'][0];q=arr(p['attributes']['POSITION']);f=arr(p['indices']).reshape(-1,3);groups=json.load(open('/tmp/hair-lab-layered/report.json'))['groups'];off=0
for g in groups[:2]:
 v=q[off:off+g['vertices']];t=f[(f>=off).all(1)&(f<off+g['vertices']).all(1)]-off
 uq,wi=np.unique(np.round(v,5),axis=0,return_inverse=True);tt=wi[t];e=np.vstack([tt[:,[0,1]],tt[:,[1,2]],tt[:,[2,0]]]);_,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(uq),)*2),directed=False)
 print(g['name'],len(uq),'welded',max(lab)+1,'components')
 for i in sorted(set(lab),key=lambda i:sum(lab==i),reverse=True):
  a=uq[lab==i];print(i,len(a),np.round(a.min(0),4),np.round(a.max(0),4))
 off+=g['vertices']
