import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {capturePose,captureRestBoneRotations,createTposeClip} from './tpose.js';

export const MOTION_NAMES = ['idle','wave','walk','dance','tpose'];
const aliases = {
  idle:['idle','idling','standingidle','breathing','breath'],
  wave:['wave','waving','handwave','wavinghand'],
  walk:['walk','walking','walkcycle'],
  dance:['dance','dancing','happysway','happy sway'],
  tpose:['tpose','technicaltpose'],
};

// Do not guess what an unnamed provider clip does. Only recognizable names map.
export function mapAnimationClips(clips=[]) {
  const result={};
  for(const clip of clips) {
    if(!clip?.tracks?.length || !(clip.duration>0))continue;
    const name=(clip.name||'').toLowerCase();
    const compact=name.replace(/[^a-z]/g,'');
    const tokens=name.split(/[^a-z]+/).filter(Boolean);
    const ranked=MOTION_NAMES.map(motion=>{
      let score=0;
      for(const alias of aliases[motion]) {
        if(compact===alias)score=Math.max(score,100);
        else if(tokens.includes(alias))score=Math.max(score,80);
        else if(compact.includes(alias))score=Math.max(score,40);
      }
      // A sleep-idle or dance-idle is not the ordinary standing idle.
      if(motion==='idle'&&/sleep|dance|walk|wav/.test(compact))score=0;
      return {motion,score};
    }).sort((a,b)=>b.score-a.score);
    const best=ranked[0];
    if(best.score && (!result[best.motion] || best.score>result[best.motion].score))result[best.motion]={clip,score:best.score};
  }
  return Object.fromEntries(Object.entries(result).map(([key,{clip}])=>[key,clip]));
}

export function createGLBAvatar(gltf,{height=3.7,maxWidth=3.8,maxDepth=3}={}) {
  if(!gltf?.scene)throw new Error('The GLB does not contain a scene.');
  const mixer=new THREE.AnimationMixer(gltf.scene);
  const mapped=mapAnimationClips(gltf.animations||[]);
  const restRotations=captureRestBoneRotations(gltf.scene);
  // Frame the relaxed default pose, not the wider construction T-pose.
  if(mapped.idle){mixer.clipAction(mapped.idle).play();mixer.update(0);}
  gltf.scene.updateMatrixWorld(true);
  const bounds=new THREE.Box3().setFromObject(gltf.scene,true);
  const size=bounds.getSize(new THREE.Vector3());
  if(bounds.isEmpty() || ![size.x,size.y,size.z].every(Number.isFinite) || size.y<=.00001)throw new Error('The GLB has no usable visible model bounds.');
  const root=new THREE.Group();root.name='Kevin GLB preview';
  const scale=Math.min(height/size.y,maxWidth/Math.max(size.x,.00001),maxDepth/Math.max(size.z,.00001));
  const fit=new THREE.Group();fit.scale.setScalar(scale);root.add(fit);
  const center=new THREE.Group();center.position.set(-(bounds.min.x+bounds.max.x)/2,-bounds.min.y,-(bounds.min.z+bounds.max.z)/2);fit.add(center);center.add(gltf.scene);
  gltf.scene.traverse(node=>{if(node.isMesh){node.castShadow=true;node.receiveShadow=true;if(node.isSkinnedMesh)node.frustumCulled=false;}});
  const restoreIdle=capturePose(gltf.scene);
  mixer.stopAllAction();
  restoreIdle();
  if(!mapped.tpose){const clip=createTposeClip(gltf.scene,restRotations);if(clip)mapped.tpose=clip;}
  const animations=MOTION_NAMES.filter(name=>mapped[name]);
  const actions=new Map();let current=null,pose=null,lastTime=null;
  function setPose(name) {
    const key=name;
    if(!mapped[key])return false;
    if(pose===key)return true;
    let action=actions.get(key);
    if(!action){action=mixer.clipAction(mapped[key]);action.setLoop(THREE.LoopRepeat,Infinity);actions.set(key,action);}
    action.reset().setEffectiveTimeScale(1).setEffectiveWeight(1).play();
    if(current)action.crossFadeFrom(current,.25,false);
    current=action;pose=key;return true;
  }
  function update(time=0) {
    if(!Number.isFinite(time))return;
    const delta=lastTime===null?0:Math.max(0,time-lastTime);lastTime=time;
    if(delta>0)mixer.update(delta);
  }
  function dispose() {
    mixer.stopAllAction();mixer.uncacheRoot(gltf.scene);
    const geometries=new Set(),materials=new Set(),textures=new Set();
    gltf.scene.traverse(node=>{if(node.geometry)geometries.add(node.geometry);for(const material of (Array.isArray(node.material)?node.material:[node.material]))if(material){materials.add(material);for(const value of Object.values(material))if(value?.isTexture)textures.add(value);}});
    geometries.forEach(g=>g.dispose());textures.forEach(t=>t.dispose());materials.forEach(m=>m.dispose());
  }
  if(animations.length){setPose(animations.includes('idle')?'idle':animations[0]);mixer.update(0);}
  return {root,setPose,update,dispose,animations,height:size.y*scale,source:'glb',clipNames:(gltf.animations||[]).map(c=>c.name||'(unnamed)'),mappedClipNames:Object.fromEntries(Object.entries(mapped).map(([key,clip])=>[key,clip.name])),get pose(){return pose;}};
}

export async function loadGLBAvatar(url='models/kevin.glb') {
  // Fetch explicitly so an absent asset can be distinguished from invalid data.
  // The model keeps a stable URL across revisions. Revalidate it so returning
  // visitors see the current asset instead of a heuristically cached version.
  const response=await fetch(url,{cache:'no-cache'});
  if(!response.ok){const error=new Error(response.status===404?'No GLB file is installed yet.':`GLB request failed (HTTP ${response.status}).`);error.code=response.status===404?'MODEL_MISSING':'MODEL_FETCH_FAILED';throw error;}
  const data=await response.arrayBuffer();
  const loader=new GLTFLoader();
  const base=new URL('.',new URL(url,globalThis.location?.href||'http://localhost/')).href;
  const gltf=await loader.parseAsync(data,base);
  return createGLBAvatar(gltf);
}
