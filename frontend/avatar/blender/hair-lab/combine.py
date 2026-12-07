"""Combine isolated default-hair experiments into one rigged customizer GLB.
Each --style is variant:label:GLB. The base is retained byte-exact in the binary
prefix, including its default v9 hair, body, skin and animation arrays.
"""
from pathlib import Path
import argparse,copy,json,struct,hashlib
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--style',action='append',default=[]);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
def read(path):
 raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),bytearray(raw[28+n:])
d,b=read(a.base);prefix=bytes(b);base_node=next(i for i,n in enumerate(d['nodes'])if n.get('name')=='hair_messy');original_node=copy.deepcopy(d['nodes'][base_node]);parent=next(n for n in d['nodes']if base_node in n.get('children',[]));d['nodes'][base_node]['extras']['mk_label']='V9 original';d['nodes'][base_node]['extras']['mk_default']=1
styles=[]
for spec in a.style:
 variant,label,path=spec.split(':',2);sd,sb=read(Path(path));sn=next(n for n in sd['nodes']if n.get('name')=='hair_messy')
 for field in ['skin','translation','rotation','scale','matrix']:assert sn.get(field)==original_node.get(field),(variant,field)
 for key in ['skins','animations']:assert sd.get(key)==d.get(key),(variant,key)
 sm=copy.deepcopy(sd['meshes'][sn['mesh']]);vmap={};amap={};mmap={};tmap={};imap={};smap={}
 def view(i):
  if i in vmap:return vmap[i]
  v=copy.deepcopy(sd['bufferViews'][i]);assert v.get('buffer',0)==0;st=v.get('byteOffset',0);raw=sb[st:st+v['byteLength']];b.extend(b'\0'*(-len(b)%4));v['byteOffset']=len(b);b.extend(raw);v['buffer']=0;ni=len(d['bufferViews']);d['bufferViews'].append(v);vmap[i]=ni;return ni
 def accessor(i):
  if i in amap:return amap[i]
  ac=copy.deepcopy(sd['accessors'][i])
  if 'bufferView'in ac:ac['bufferView']=view(ac['bufferView'])
  if 'sparse'in ac:
   for key in ['indices','values']:ac['sparse'][key]['bufferView']=view(ac['sparse'][key]['bufferView'])
  ni=len(d['accessors']);d['accessors'].append(ac);amap[i]=ni;return ni
 def image(i):
  if i in imap:return imap[i]
  im=copy.deepcopy(sd['images'][i])
  if 'bufferView'in im:im['bufferView']=view(im['bufferView'])
  else:assert im.get('uri','').startswith('data:'),'Only embedded hair images are allowed'
  ni=len(d.setdefault('images',[]));d['images'].append(im);imap[i]=ni;return ni
 def texture(i):
  if i in tmap:return tmap[i]
  tx=copy.deepcopy(sd['textures'][i]);assert not tx.get('extensions'),'Unsupported texture extension'
  if 'source'in tx:tx['source']=image(tx['source'])
  if 'sampler'in tx:
   si=tx['sampler']
   if si not in smap:smap[si]=len(d.setdefault('samplers',[]));d['samplers'].append(copy.deepcopy(sd['samplers'][si]))
   tx['sampler']=smap[si]
  ni=len(d.setdefault('textures',[]));d['textures'].append(tx);tmap[i]=ni;return ni
 def material(i):
  if i in mmap:return mmap[i]
  mat=copy.deepcopy(sd['materials'][i])
  if i<len(d['materials']) and mat==d['materials'][i]:mmap[i]=i;return i
  def remap(obj):
   if isinstance(obj,dict):
    for k,v in obj.items():
     if k.endswith('Texture') and isinstance(v,dict) and 'index'in v:v['index']=texture(v['index'])
     else:remap(v)
   elif isinstance(obj,list):
    for v in obj:remap(v)
  remap(mat)
  for ext in mat.get('extensions',{}):
   assert ext in ['KHR_materials_unlit'],'Unsupported extracted hair material extension'
   if ext not in d.setdefault('extensionsUsed',[]):d['extensionsUsed'].append(ext)
  ni=len(d['materials']);d['materials'].append(mat);mmap[i]=ni;return ni
 for pr in sm['primitives']:
  if 'material'in pr:pr['material']=material(pr['material'])
  pr['attributes']={k:accessor(i)for k,i in pr['attributes'].items()}
  if 'indices'in pr:pr['indices']=accessor(pr['indices'])
  for target in pr.get('targets',[]):
   for k,i in list(target.items()):target[k]=accessor(i)
 sm['name']='Hair '+label;mesh_id=len(d['meshes']);d['meshes'].append(sm);node=copy.deepcopy(sn);node['mesh']=mesh_id;node['name']='hair_'+variant;node['extras'].update(mk_slot='hair',mk_variant=variant,mk_label=label,mk_default=0)
 if not sm['primitives'][0].get('targets'):
  node.pop('weights',None);node['extras']['mk_hat_fallback']='messy'
 ni=len(d['nodes']);d['nodes'].append(node);parent['children'].append(ni);styles.append({'variant':variant,'label':label,'source_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest()})
assert bytes(b[:len(prefix)])==prefix;d['buffers'][0]['byteLength']=len(b);js=json.dumps(d,separators=(',',':')).encode();js+=b' '*(-len(js)%4);chunks=struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b;raw=struct.pack('<4sII',b'glTF',2,len(chunks)+12)+chunks;a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(raw);report={'base_sha256':hashlib.sha256(a.base.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(raw).hexdigest(),'base_binary_prefix_exact':True,'default_hair':'V9 original','styles':styles};a.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
