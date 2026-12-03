import assert from 'node:assert/strict';
import * as THREE from 'three';
import {createAvatar} from '../src/avatar.js';
const avatar=createAvatar();
assert(avatar.root instanceof THREE.Object3D);
let meshes=0,triangles=0;
avatar.root.traverse(o=>{if(!o.isMesh)return;meshes++;const a=o.geometry.attributes.position;assert(a?.count>0,`${o.name}: missing geometry`);for(const n of a.array)assert(Number.isFinite(n),'non-finite vertex');triangles+=(o.geometry.index?.count??a.count)/3;});
assert(meshes>20);
const report={meshes,triangles:Math.round(triangles),animations:{}};
for(const name of ['idle','wave','walk','dance','sleep']){
 avatar.setPose(name);const samples=[];
 for(let i=0;i<=240;i++){
  avatar.update(i/30,{reducedMotion:false});avatar.root.updateMatrixWorld(true);
  const values=[];
  avatar.root.traverse(o=>{for(const n of o.matrixWorld.elements)assert(Number.isFinite(n),`${name}: invalid transform`);values.push(...o.matrixWorld.elements);});
  if(i===120||i===145||i===180)samples.push(values);
 }
 assert(samples.some(a=>a.some((v,i)=>Math.abs(v-samples[0][i])>1e-5)),`${name} has no motion`);
 const bounds=new THREE.Box3().setFromObject(avatar.root);const size=bounds.getSize(new THREE.Vector3());
 assert(size.y>2&&size.y<6,`${name}: implausible height ${size.y}`);
 report.animations[name]={finite:true,moving:true,bounds:size.toArray().map(v=>+v.toFixed(3))};
}
console.log(JSON.stringify(report,null,2));
