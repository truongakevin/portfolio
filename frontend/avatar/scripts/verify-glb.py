"""Structural export gate. Does not establish visual likeness or deformation quality."""
import json
import pathlib
import struct
import sys

path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'public/models/kevin.glb')
data = path.read_bytes()
magic, version, total = struct.unpack_from('<4sII', data)
assert magic == b'glTF' and version == 2 and total == len(data), 'Invalid GLB header'
length, kind = struct.unpack_from('<II', data, 12)
assert kind == 0x4e4f534a, 'Missing JSON chunk'
doc = json.loads(data[20:20+length])
names = {a.get('name') for a in doc.get('animations', [])}
assert {'idle', 'wave', 'walk', 'dance', 'sleepy'} <= names, f'Missing required clips: {names}'
assert doc.get('skins'), 'No exported skin'
skinned = [n for n in doc.get('nodes', []) if 'skin' in n and 'mesh' in n]
assert skinned, 'No mesh bound to skeleton'
for skin in doc['skins']:
    assert len(skin.get('joints', [])) >= 8, 'Insufficient articulation'
for animation in doc['animations']:
    assert animation.get('channels'), f'Empty clip: {animation.get("name")}'
    for channel in animation['channels']:
        sampler = animation['samplers'][channel['sampler']]
        assert doc['accessors'][sampler['input']]['count'] >= 2, 'Static one-key animation'
for image in doc.get('images', []):
    assert 'bufferView' in image or image.get('uri', '').startswith('data:'), 'External texture dependency'
print(json.dumps({'file': str(path), 'bytes': len(data), 'meshes': len(doc.get('meshes', [])),
                  'skins': len(doc['skins']), 'skinned_mesh_nodes': len(skinned),
                  'clips': sorted(names), 'scope': 'structure only, visual review required'}, indent=2))
