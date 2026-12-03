import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createGLBAvatar} from '../src/model-loader.js';

// Export smoke test for the actual asset. Visual likeness, foot sliding and
// clothing intersections require rendered review in addition to these checks.
const bytes=await readFile(process.argv[2]||'public/models/kevin.glb');
const data=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
// This Node test evaluates skinning only. Texture rendering is checked in-browser.
const loader=new GLTFLoader();
loader.register(()=>({name:'NumericalTestMaterials',loadMaterial:async()=>new THREE.MeshStandardMaterial()}));
const gltf=await loader.parseAsync(data,'');
assert(gltf.animations.length===4,'Expected four clips');
const meshes=[];
gltf.scene.traverse(o=>{if(o.isSkinnedMesh)meshes.push(o);});
assert(meshes.length,'Expected skinned geometry');
const results=[];
for(const clip of gltf.animations){
  assert(clip.duration>0,'Clip has no duration');
  const mixer=new THREE.AnimationMixer(gltf.scene);
  mixer.clipAction(clip).play();
  let start=null,maxMovement=0;
  const bounds=new THREE.Box3();
  for(let step=0;step<=8;step++){
    mixer.setTime(clip.duration*step/8);
    gltf.scene.updateMatrixWorld(true);
    const samples=[];
    for(const mesh of meshes){
      mesh.skeleton.update();
      const count=mesh.geometry.attributes.position.count;
      for(let i=0;i<count;i+=Math.max(1,Math.floor(count/40))){
        const p=mesh.getVertexPosition(i,new THREE.Vector3()).applyMatrix4(mesh.matrixWorld);
        assert([p.x,p.y,p.z].every(Number.isFinite),'Nonfinite skinned vertex');
        bounds.expandByPoint(p);samples.push(p);
      }
    }
    if(!start)start=samples;
    else for(let i=0;i<samples.length;i++)maxMovement=Math.max(maxMovement,samples[i].distanceTo(start[i]));
  }
  assert(maxMovement>1e-5,`${clip.name} has no visible skinned motion`);
  const size=bounds.getSize(new THREE.Vector3());
  assert(Math.max(size.x,size.y,size.z)<100,'Exploding model bounds');
  results.push({clip:clip.name,duration:clip.duration,sampledMaxMovement:maxMovement,bounds:size.toArray()});
  mixer.stopAllAction();mixer.uncacheRoot(gltf.scene);
}
// Exercise the viewer's actual clip transitions. The wave-only sleeve
// correction must disappear after crossfading to any other motion.
const avatar=createGLBAvatar(gltf);
const morphMeshes=meshes.filter(m=>m.morphTargetInfluences?.length);
assert(morphMeshes.length,'Expected the localized sleeve correction');
const largestMorph=()=>Math.max(...morphMeshes.flatMap(m=>m.morphTargetInfluences.map(Math.abs)));
let clock=0;
avatar.update(clock);
for(const next of ['idle','walk','dance']){
  avatar.setPose('wave');avatar.update(clock+=1);
  assert(largestMorph()>.5,'Wave sleeve correction did not activate');
  avatar.setPose(next);avatar.update(clock+=1);
  assert(largestMorph()<1e-5,`Sleeve correction leaked into ${next}`);
}
console.log(JSON.stringify({skinnedMeshes:meshes.length,results,
  sleeveTransitions:'wave correction activates and resets for idle, walk, dance',
  scope:'sampled numerical deformation and transition checks, visual review required'},null,2));
