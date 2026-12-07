import fs from 'node:fs';
import assert from 'node:assert/strict';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createCustomizer} from '../src/progress-customizer.js';
const file=process.argv[2];if(!file)throw Error('Pass a combined hair-lab GLB path');
const bytes=fs.readFileSync(file);
const jsonLength=bytes.readUInt32LE(12),document=JSON.parse(bytes.subarray(20,20+jsonLength));
if(document.images?.length){
 // Decode actual embedded pixels in Node for loader/customizer checks. GPU
 // appearance is checked separately in the live browser, not by this shim.
 const {default:sharp}=await import('sharp');
 globalThis.self=globalThis;
 globalThis.createImageBitmap=async blob=>{
  const {data,info}=await sharp(Buffer.from(await blob.arrayBuffer())).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  return {data,width:info.width,height:info.height,close(){}};
 };
}
const data=await new Promise((resolve,reject)=>new GLTFLoader().parse(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'',resolve,reject));
const c=createCustomizer(data.scene);assert.equal(c.defaults.slots.hair,'messy');
function visibleHair(){const hair=[];data.scene.traverseVisible(o=>{if(o.userData.mk_slot==='hair')hair.push(o.userData.mk_variant);});return [...new Set(hair)];}
for(const [name,variant]of c.slots.get('hair')){
 const state=c.snapshot();state.slots.hair=name;state.accessories=[];c.apply(state);assert.deepEqual(visibleHair(),[name]);
 state.accessories=['beanie'];c.apply(state);const fallback=variant.records.find(r=>r.hatFallback)?.hatFallback;assert.deepEqual(visibleHair(),[fallback||name]);assert.equal(c.state.slots.hair,name);
 state.accessories=[];c.apply(state);assert.deepEqual(visibleHair(),[name]);console.log(name,'isolates and restores after hats');
}
c.reset();assert.equal(c.state.slots.hair,'messy');assert.deepEqual(data.animations.map(a=>a.name).sort(),['Dance','Idle','TPose','Walk','Wave']);console.log('V9 default and all five clips retained');
