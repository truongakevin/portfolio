"""Rounded 3D curve-lock hair experiment, preserving the original GLB prefix."""
from pathlib import Path
import argparse,json,struct,hashlib,copy
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();raw=a.input.read_bytes();jl=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+jl]);b=bytearray(raw[28+jl:]);oldb=bytes(b);old=copy.deepcopy(d)
def arr(i):
 ac=d['accessors'][i];v=d['bufferViews'][ac['bufferView']];return np.ndarray((ac['count'],{'SCALAR':1,'VEC3':3,'VEC4':4}[ac['type']]),dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[ac['componentType']],buffer=b,offset=v.get('byteOffset',0)+ac.get('byteOffset',0)).copy()
n=next(n for n in d['nodes']if n.get('name')=='hair_messy');mi=n['mesh'];pr=d['meshes'][mi]['primitives'][0];pos=arr(225);norm=arr(226);tri=arr(229).reshape(-1,3);rw=tri[:,[0,1,1,2,2,0]].ravel();cl=tri[:,[1,0,2,1,0,2]].ravel();cnt,lab=connected_components(coo_matrix((np.ones(len(rw)),(rw,cl)),shape=(len(pos),len(pos))),directed=False)
keep=np.isin(lab,list(range(27))+[35,36,37,38]);ids=np.flatnonzero(keep);remap=np.full(len(pos),-1);remap[ids]=np.arange(len(ids));ps=[pos[ids]];ns=[norm[ids]];ts=[remap[tri[np.all(keep[tri],axis=1)]]];total=len(ids)
def lock(control,width,depth,root=.018):
 global total
 C=np.array(control,float);steps=29;sides=16;t=np.linspace(0,1,steps);u=1-t
 centers=u[:,None]**3*C[0]+3*u[:,None]**2*t[:,None]*C[1]+3*u[:,None]*t[:,None]**2*C[2]+t[:,None]**3*C[3]
 tangent=3*u[:,None]**2*(C[1]-C[0])+6*u[:,None]*t[:,None]*(C[2]-C[1])+3*t[:,None]**2*(C[3]-C[2]);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
 radial=centers-np.array([0,.79,-.01]);radial/=np.linalg.norm(radial,axis=1,keepdims=True);across=np.cross(tangent,radial);across/=np.maximum(np.linalg.norm(across,axis=1,keepdims=True),1e-9);outward=np.cross(across,tangent);outward/=np.linalg.norm(outward,axis=1,keepdims=True)
 profile=np.sin(np.pi*(.12+.88*t))**.72;widths=width*profile*(1-.18*t)+root*(1-t)**6+.0015*t**8;depths=depth*profile+.0015*t**8;theta=np.linspace(0,2*np.pi,sides,endpoint=False)
 P=centers[:,None,:]+across[:,None,:]*widths[:,None,None]*np.cos(theta)[None,:,None]+outward[:,None,:]*depths[:,None,None]*np.sin(theta)[None,:,None]
 N=across[:,None,:]/widths[:,None,None]*np.cos(theta)[None,:,None]+outward[:,None,:]/depths[:,None,None]*np.sin(theta)[None,:,None];N/=np.linalg.norm(N,axis=2,keepdims=True)
 P=np.vstack([P.reshape(-1,3),centers[0],centers[-1]]);N=np.vstack([N.reshape(-1,3),-tangent[0],tangent[-1]]);T=[]
 for k in range(steps-1):
  for j in range(sides):
   x=k*sides+j;y=k*sides+(j+1)%sides;z=(k+1)*sides+j;w=(k+1)*sides+(j+1)%sides;T.extend([[x,y,z],[y,w,z]])
 for j in range(sides):T.extend([[steps*sides,j,(j+1)%sides],[steps*sides+1,(steps-1)*sides+(j+1)%sides,(steps-1)*sides+j]])
 T=np.array(T);face=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);flip=(face*N[T].mean(1)).sum(1)<0;T[flip]=T[flip][:,[0,2,1]];ps.append(P);ns.append(N);ts.append(T+total);total+=len(P)
lock([(.028,.940,.055),(-.040,.949,.150),(-.140,.883,.190),(-.196,.817,.112)],.059,.038)
lock([(.047,.944,.050),(.095,.911,.139),(.080,.847,.199),(.032,.788,.182)],.046,.033)
lock([(-.050,.906,.128),(-.062,.853,.176),(-.091,.776,.193),(-.110,.733,.160)],.045,.029,.022)
lock([(.010,.912,.140),(.000,.851,.189),(.008,.775,.199),(.024,.735,.178)],.038,.027,.020)
lock([(.085,.904,.120),(.111,.844,.167),(.112,.780,.176),(.094,.740,.132)],.043,.028,.020)
lock([(-.110,.920,.035),(-.159,.862,.083),(-.190,.790,.079),(-.171,.694,.065)],.033,.025)
lock([(.114,.923,.030),(.163,.860,.075),(.189,.793,.069),(.174,.697,.054)],.033,.025)
P=np.asarray(np.vstack(ps),dtype='<f4');N=np.asarray(np.vstack(ns),dtype='<f4');T=np.asarray(np.vstack(ts),dtype='<u4');J=np.zeros((len(P),4),dtype='u1');J[:,0]=5;W=np.zeros((len(P),4),dtype='<f4');W[:,0]=1

def append(vals,typ,component,target):
 b.extend(b'\0'*(-len(b)%4));st=len(b);b.extend(vals.tobytes());vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':st,'byteLength':vals.nbytes,'target':target});ai=len(d['accessors']);ac={'bufferView':vi,'componentType':component,'count':len(vals),'type':typ}
 if typ=='VEC3':ac['min']=vals.min(0).tolist();ac['max']=vals.max(0).tolist()
 d['accessors'].append(ac);return ai
attrs={'POSITION':append(P,'VEC3',5126,34962),'NORMAL':append(N,'VEC3',5126,34962),'JOINTS_0':append(J,'VEC4',5121,34962),'WEIGHTS_0':append(W,'VEC4',5126,34962)};ix=append(T.reshape(-1,1),'SCALAR',5125,34963)
d['meshes'][mi]={'name':old['meshes'][mi].get('name','hair_messy'),'primitives':[{'attributes':attrs,'indices':ix,'material':pr['material']}]};d['buffers'][0]['byteLength']=len(b);assert bytes(b[:len(oldb)])==oldb
expected=copy.deepcopy(old);expected['meshes'][mi]=d['meshes'][mi];expected['bufferViews']=d['bufferViews'];expected['accessors']=d['accessors'];expected['buffers'][0]['byteLength']=len(b);assert d==expected
js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;result=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(result)
report={'approach':'Rounded curve clumps','input_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(result).hexdigest(),'vertices':len(P),'triangles':len(T),'mesh':mi,'head_joint_skin_index':5,'preserved':'All original binary bytes, all nodes/skin/rig/animation/nonhair metadata. Only hair primitive replaced and arrays appended.','hats':'No authored hat morphs for this topology. Use V9 hair under hats.'};a.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
