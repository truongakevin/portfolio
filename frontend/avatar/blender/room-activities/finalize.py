"""Add deterministic sleepy eyelids, then metadata is measured by measure.py."""
import json,struct,hashlib
from pathlib import Path
P=Path('/tmp/room-avatar-activities/room-avatar.glb');raw=P.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);eye=next(i for i,q in enumerate(d['nodes'])if q.get('name')=='eyes_sleepy');m=d['meshes'][d['nodes'][eye]['mesh']];names=m['extras']['targetNames'];count=len(names)
def acc(vals):
 b.extend(b'\0'*(-len(b)%4));off=len(b);b.extend(struct.pack('<'+'f'*len(vals),*vals));vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(vals)*4});ai=len(d['accessors']);d['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(vals),'type':'SCALAR','min':[min(vals)],'max':[max(vals)]});return ai
for a in d['animations']:
 duration={'Sleep':6,'DeskWork':3,'LoungePhone':4,'ToiletSit':5}[a['name']];weights=[0.]*count
 if a['name']=='Sleep':weights[names.index('Blink')]=1
 sampler=len(a['samplers']);a['samplers'].append({'input':acc([0,duration]),'output':acc(weights*2),'interpolation':'LINEAR'});a['channels'].append({'sampler':sampler,'target':{'node':eye,'path':'weights'}})
d['extras']={'roomAvatar':{'up':'+Y','forward':'+Z','sleepClipContainsLyingRotation':True,'standingHeight':.98,'contactAnchors':{'Sleep':[0,-.146,-.36],'DeskWork':[0,.235,0],'LoungePhone':[0,.235,0],'ToiletSit':[0,.235,0]}}}
d['buffers'][0]['byteLength']=len(b);js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);b.extend(b'\0'*(-len(b)%4));ch=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;P.write_bytes(struct.pack('<4sII',b'glTF',2,len(ch)+12)+ch);print(hashlib.sha256(P.read_bytes()).hexdigest())
