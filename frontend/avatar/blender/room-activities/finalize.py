"""Add deterministic sleepy eyelids, then metadata is measured by measure.py."""
import json,struct,hashlib
from pathlib import Path
P=Path('/tmp/room-avatar-activities/room-avatar.glb');raw=P.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);eye=next(i for i,q in enumerate(d['nodes'])if q.get('name')=='eyes_sleepy');m=d['meshes'][d['nodes'][eye]['mesh']];names=m['extras']['targetNames'];count=len(names)
def acc(vals):
 b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(struct.pack('<'+'f'*len(vals),*vals));vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(vals)*4});ai=len(d['accessors']);d['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(vals),'type':'SCALAR','min':[min(vals)],'max':[max(vals)]});return ai
for a in d['animations']:
 duration={'Sleep':10,'DeskWork':8,'LoungePhone':8,'ToiletSit':12,'CouchTV':8,'BrushTeeth':8,'Shower':8}[a['name']];weights=[0.]*count
 bi=names.index('Blink')
 if a['name'] in ('Sleep','Shower'):
  weights[bi]=1;times=[0,duration];frames=weights*2
 elif a['name']=='ToiletSit':
  times=[];frames=[]
  for at,v in [(0,0),(1.9,0),(1.96,1),(2.05,0),(3.7,0),(3.9,1),(7.6,1),(7.9,0),(10.2,0),(10.26,1),(10.35,0),(12,0)]:
   w=[0.]*count;w[bi]=v;times.append(float(at));frames+=w
 else:
  # Occasional quick blinks (about 0.15 s each), at loop-safe times.
  times=[0.];frames=list(weights)
  for c in {'DeskWork':[1.4,4.9,5.3],'LoungePhone':[2.2,6.1],'CouchTV':[1.8,4.4,7.0],'BrushTeeth':[1.3,3.9,5.6]}[a['name']]:
   for dt,v in [(-.06,0),(0,1),(.09,0)]:
    w=[0.]*count;w[bi]=v;times.append(c+dt);frames+=w
  times.append(float(duration));frames+=list(weights)
 sampler=len(a['samplers']);a['samplers'].append({'input':acc(times),'output':acc(frames),'interpolation':'LINEAR'});a['channels'].append({'sampler':sampler,'target':{'node':eye,'path':'weights'}})
d['extras']={'roomAvatar':{'up':'+Y','forward':'+Z','sleepClipContainsLyingRotation':True,'standingHeight':.98,'contactAnchors':{'Sleep':[.038,-.247,-.396],'DeskWork':[0,.235,0],'LoungePhone':[0,.235,.085],'ToiletSit':[0,.235,0],'CouchTV':[0,.235,.036],'BrushTeeth':[0,0,0],'Shower':[0,0,0]}}}
d['buffers'][0]['byteLength']=len(b);js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);b.extend(b'\0'*(-len(b)%4));ch=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;P.write_bytes(struct.pack('<4sII',b'glTF',2,len(ch)+12)+ch);print(hashlib.sha256(P.read_bytes()).hexdigest())
