import * as THREE from 'three';

const normalized=name=>name.toLowerCase().replace(/[^a-z0-9]/g,'');

export function captureRestBoneRotations(scene) {
  scene.updateMatrixWorld(true);
  const rotations=new Map();
  scene.traverse(node=>{if(node.isBone)rotations.set(node,node.getWorldQuaternion(new THREE.Quaternion()));});
  return rotations;
}

export function capturePose(scene) {
  const state=[];
  scene.traverse(node=>state.push({node,position:node.position.clone(),quaternion:node.quaternion.clone(),scale:node.scale.clone(),morphs:node.morphTargetInfluences?.slice()}));
  return ()=>{
    for(const s of state){s.node.position.copy(s.position);s.node.quaternion.copy(s.quaternion);s.node.scale.copy(s.scale);s.morphs?.forEach((value,i)=>{s.node.morphTargetInfluences[i]=value;});}
    scene.updateMatrixWorld(true);
  };
}

// Match the comparison pose: horizontal arms and actual distal hands, without
// scaling limbs. Build a static clip so ordinary mixer crossfades still apply.
export function createTposeClip(scene,restRotations) {
  const bones=new Map(),meshes=[];
  scene.traverse(node=>{if(node.isBone)bones.set(normalized(node.name),node);if(node.isSkinnedMesh)meshes.push(node);});
  const chains=['l','r'].map(side=>['upperarm','forearm','hand'].map(name=>bones.get(name+side)));
  if(chains.some(chain=>chain.some(bone=>!bone||!restRotations.has(bone))))return null;
  const restore=capturePose(scene);
  const setWorldRotation=(bone,world)=>{
    const parent=bone.parent?.getWorldQuaternion(new THREE.Quaternion())||new THREE.Quaternion();
    bone.quaternion.copy(parent.invert().multiply(world));
    scene.updateMatrixWorld(true);
  };
  try {
    for(let side=0;side<2;side++){
      const direction=new THREE.Vector3(side===0?-1:1,0,0);
      for(const bone of chains[side]){
        const rest=restRotations.get(bone),axis=new THREE.Vector3(0,1,0).applyQuaternion(rest).normalize();
        const align=new THREE.Quaternion().setFromUnitVectors(axis,direction);
        setWorldRotation(bone,align.multiply(rest));
      }
    }
    for(let side=0;side<2;side++){
      const hand=chains[side][2],wrist=hand.getWorldPosition(new THREE.Vector3()),points=[];
      for(const mesh of meshes){
        const joint=mesh.skeleton.bones.indexOf(hand);if(joint<0)continue;
        const indices=mesh.geometry.attributes.skinIndex,weights=mesh.geometry.attributes.skinWeight;
        if(!indices||!weights)continue;
        mesh.skeleton.update();
        for(let i=0;i<indices.count;i++){
          const ids=[indices.getX(i),indices.getY(i),indices.getZ(i),indices.getW(i)],ws=[weights.getX(i),weights.getY(i),weights.getZ(i),weights.getW(i)];
          let weight=0;for(let k=0;k<4;k++)if(ids[k]===joint)weight+=ws[k];
          if(weight>.8)points.push(mesh.getVertexPosition(i,new THREE.Vector3()).applyMatrix4(mesh.matrixWorld));
        }
      }
      if(!points.length)return null;
      const distances=points.map(p=>p.distanceTo(wrist)).sort((a,b)=>a-b),cut=distances[Math.floor(distances.length*.7)];
      const distal=points.filter(p=>p.distanceTo(wrist)>=cut),axis=distal.reduce((sum,p)=>sum.add(p),new THREE.Vector3()).divideScalar(distal.length).sub(wrist).normalize();
      const align=new THREE.Quaternion().setFromUnitVectors(axis,new THREE.Vector3(side===0?-1:1,0,0));
      setWorldRotation(hand,align.multiply(hand.getWorldQuaternion(new THREE.Quaternion())));
    }
    const tracks=[],times=[0,1];
    scene.traverse(node=>{
      const target=node.name||node.uuid;
      for(const [property,Track]of [['position',THREE.VectorKeyframeTrack],['quaternion',THREE.QuaternionKeyframeTrack],['scale',THREE.VectorKeyframeTrack]]){
        const value=node[property].toArray();tracks.push(new Track(`${target}.${property}`,times,[...value,...value]));
      }
      if(node.morphTargetInfluences?.length){const zeros=node.morphTargetInfluences.map(()=>0);tracks.push(new THREE.NumberKeyframeTrack(`${target}.morphTargetInfluences`,times,[...zeros,...zeros]));}
    });
    return new THREE.AnimationClip('tpose',1,tracks);
  } finally {restore();}
}
