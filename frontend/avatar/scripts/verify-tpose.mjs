import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createGLBAvatar} from '../src/model-loader.js';

const bytes=await readFile(process.argv[2]||'avatar/public/models/kevin.glb');
const loader=new GLTFLoader();
loader.register(()=>({name:'NumericalTestMaterials',loadMaterial:async()=>new THREE.MeshStandardMaterial()}));
const gltf=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
const sourceClipCount=gltf.animations.length,avatar=createGLBAvatar(gltf),bones=new Map(),meshes=[];
gltf.scene.traverse(n=>{if(n.isBone)bones.set(n.name.toLowerCase().replace(/[^a-z0-9]/g,''),n);if(n.isSkinnedMesh)meshes.push(n);});
assert.equal(avatar.pose,'idle','Arms-down idle must remain the default');
assert(avatar.animations.includes('tpose'),'The named arm rig must offer T-pose');
let time=0;avatar.update(time);
function tick(seconds=1){avatar.update(time+=seconds);gltf.scene.updateMatrixWorld(true);for(const m of meshes)m.skeleton.update();}
const world=bone=>bone.getWorldPosition(new THREE.Vector3());
function pointsFor(bone){
 const points=[];
 for(const mesh of meshes){
  const joint=mesh.skeleton.bones.indexOf(bone);if(joint<0)continue;
  const ids=mesh.geometry.attributes.skinIndex,w=mesh.geometry.attributes.skinWeight;
  for(let i=0;i<ids.count;i++){
   const ix=[ids.getX(i),ids.getY(i),ids.getZ(i),ids.getW(i)],weights=[w.getX(i),w.getY(i),w.getZ(i),w.getW(i)];
   if(ix.reduce((sum,id,k)=>sum+(id===joint?weights[k]:0),0)>.8)points.push(mesh.getVertexPosition(i,new THREE.Vector3()).applyMatrix4(mesh.matrixWorld));
  }
 }
 return points;
}
avatar.setPose('wave');tick();
avatar.setPose('tpose');tick();
const handReport=[];
for(const [side,sign]of [['l',-1],['r',1]]){
 const shoulder=world(bones.get('upperarm'+side)),elbow=world(bones.get('forearm'+side)),hand=bones.get('hand'+side),wrist=world(hand);
 assert(Math.abs(shoulder.y-elbow.y)<.01&&Math.abs(elbow.y-wrist.y)<.01,'Arm joints must be horizontal');
 const points=pointsFor(hand),distances=points.map(p=>p.distanceTo(wrist)).sort((a,b)=>a-b),cut=distances[Math.floor(distances.length*.7)];
 const distal=points.filter(p=>p.distanceTo(wrist)>=cut),axis=distal.reduce((sum,p)=>sum.add(p),new THREE.Vector3()).divideScalar(distal.length).sub(wrist).normalize();
 assert(axis.x*sign>.995&&Math.abs(axis.y)<.02&&Math.abs(axis.z)<.02,'Actual hand geometry must point horizontally');
 handReport.push({side,shoulder:shoulder.toArray(),elbow:elbow.toArray(),wrist:wrist.toArray(),distalAxis:axis.toArray()});
}
const morphs=meshes.flatMap(m=>m.morphTargetInfluences||[]);assert(morphs.every(x=>Math.abs(x)<1e-5),'Wave corrections must reset in T-pose');
const before=pointsFor(bones.get('handl'));tick();const after=pointsFor(bones.get('handl'));
assert(before.every((p,i)=>p.distanceTo(after[i])<1e-6),'T-pose must remain still');
for(const pose of ['idle','walk','wave','dance','idle']){assert(avatar.setPose(pose));tick();assert.equal(avatar.pose,pose);}
for(const side of ['l','r'])assert(world(bones.get('upperarm'+side)).y-world(bones.get('hand'+side)).y>.3,'Returning to idle must lower the arms');
assert.equal(gltf.animations.length,sourceClipCount,'Derived pose must not modify the source clip list');
console.log(JSON.stringify({sourceClipCount,runtimePoses:avatar.animations,handReport,staticPoseAndWaveReset:true,allClipTransitions:true,defaultAndFinalPose:avatar.pose},null,2));
