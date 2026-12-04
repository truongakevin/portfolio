import assert from 'node:assert/strict';
import {readFile,stat} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../../public/avatar/',import.meta.url));
const html=await readFile(`${root}index.html`,'utf8');
for(const asset of ['index.html','app.js','style.css','concept.png'])assert((await stat(`${root}${asset}`)).size>0,`${asset} missing or empty`);
assert.deepEqual([...html.matchAll(/data-pose="([^"]+)"/g)].map(m=>m[1]).sort(),['dance','idle','tpose','walk','wave'],'Expected four animations and the T-pose control');
for(const match of html.matchAll(/(?:src|href)="([^"]+)"/g)){
 const path=match[1];
 if(path==='./'||path.startsWith('http')||path.startsWith('#'))continue;
 assert(!path.startsWith('/'),`Avatar asset must be route-relative: ${path}`);
 assert((await stat(`${root}${path}`)).isFile(),`Missing linked asset: ${path}`);
}
if(process.argv.includes('--require-model')){
 const buffer=await readFile(`${root}models/kevin.glb`);
 assert(buffer.readUInt32LE(0)===0x46546c67,'Invalid GLB magic');
 assert(buffer.readUInt32LE(4)===2,'Expected glTF 2');
 assert(buffer.readUInt32LE(8)===buffer.length,'Truncated GLB');
 const jsonLength=buffer.readUInt32LE(12);
 assert(buffer.readUInt32LE(16)===0x4e4f534a,'Missing JSON chunk');
 const gltf=JSON.parse(buffer.subarray(20,20+jsonLength).toString('utf8').trim());
 assert(gltf.meshes?.length,'Model must contain meshes');
 assert(gltf.skins?.length,'Model must contain an articulated skin');
 assert(gltf.nodes?.some(n=>n.skin!==undefined&&n.mesh!==undefined),'No mesh bound to skeleton');
 assert.deepEqual(gltf.animations.map(a=>a.name.toLowerCase()).sort(),['dance','idle','walk','wave'],'Expected exactly the four requested clips');
 for(const name of ['idle','wave','walk','dance'])assert(gltf.animations.some(a=>a.name.toLowerCase()===name&&a.channels?.length),`Missing embedded ${name} animation`);
 console.log(`GLB checked: ${gltf.meshes.length} meshes; all four named animations present.`);
}
console.log('Avatar build assets, route-relative links, four animations and the T-pose control checked.');
