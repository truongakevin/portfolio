import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {createCustomizer} from '../src/progress-customizer.js';
function fixture(){
 const root=new THREE.Group(),objects={};
 function item(slot,variant,def=0,hides='',always=0){const object=new THREE.Group();object.name=slot+'_'+variant;object.userData={mk_slot:slot,mk_variant:variant,mk_default:def,mk_always:always,mk_hides:hides,mk_label:variant};root.add(object);objects[object.name]=object;return object;}
 for(const name of ['torso','upperarms','thighs','shins','feet','hands','head'])item('body',name,1,'',1);
 item('mouth','default',1,'',1);item('hair','messy',1);item('hair','crop');item('eyes','sleepy',1);item('eyes','round');item('brows','soft');item('nose','button');item('cheeks','blush');
 item('shirt','tee',1,'torso');item('shirt','tank',0,'torso');item('outer','hoodie',1,'torso,upperarms');item('pants','cargo',1,'thighs,shins');item('pants','shorts');item('shoes','platform',1,'feet');
 for(const name of ['beanie','buckethat','glasses','headphones'])item('acc',name);
 const hair=new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshBasicMaterial({color:'#222222'}));hair.material.name='MK_Hair';hair.material.userData={mk_label:'Hair'};hair.morphTargetDictionary={HatBeanie:0,HatBucket:1};hair.morphTargetInfluences=[0,0];objects.hair_messy.add(hair);
 const face=new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshBasicMaterial());face.morphTargetDictionary={Smile:0,Blink:1,Happy:2};face.morphTargetInfluences=[0,0,0];objects.eyes_sleepy.add(face);
 const rig=new THREE.Bone();root.add(rig);
 return {root,objects,hair,face,rig};
}
test('authored defaults select one option, keep bones and mask covered base body',()=>{
 const f=fixture(),c=createCustomizer(f.root);assert.equal(c.supported,true);
 assert.equal(f.objects.hair_messy.visible,true);assert.equal(f.objects.hair_crop.visible,false);assert.equal(f.objects.eyes_round.visible,false);
 assert.equal(f.objects.outer_hoodie.visible,true);assert.equal(f.objects.body_torso.visible,false);assert.equal(f.objects.body_upperarms.visible,false);assert.equal(f.objects.body_hands.visible,true);assert.equal(f.rig.visible,true);
 assert.ok(Object.keys(f.objects).filter(x=>x.startsWith('acc_')).every(x=>!f.objects[x].visible));
 const state=c.snapshot();state.slots.outer=null;state.slots.shirt='tank';state.slots.pants='shorts';c.apply(state);
 assert.equal(f.objects.body_upperarms.visible,true);assert.equal(f.objects.body_shins.visible,true);assert.equal(f.objects.body_torso.visible,false);
});
test('accessory choices enforce one hat, preserve independent accessories, and fit hair morphs',()=>{
 const f=fixture(),c=createCustomizer(f.root),s=c.snapshot();s.accessories=['beanie','glasses','buckethat'];c.apply(s);
 assert.deepEqual(c.state.accessories,['glasses','buckethat']);assert.equal(f.objects.acc_beanie.visible,false);assert.equal(f.objects.acc_buckethat.visible,true);assert.equal(f.objects.acc_glasses.visible,true);assert.deepEqual(f.hair.morphTargetInfluences,[0,1]);
});
test('expressions, material colours and compatible cross-revision presets apply without changing source defaults',()=>{
 const f=fixture(),c=createCustomizer(f.root);c.expression('happy');assert.deepEqual(f.face.morphTargetInfluences,[.85,0,.9]);
 const state=c.snapshot();state.colors.MK_Hair='#aa2244';state.slots.hair='crop';c.apply(state);assert.equal(f.hair.material.color.getHexString(),'aa2244');assert.equal(f.objects.hair_crop.visible,true);
 const second=fixture(),c2=createCustomizer(second.root);c2.apply(c.snapshot());assert.equal(second.objects.hair_crop.visible,true);assert.equal(second.hair.material.color.getHexString(),'aa2244');c.reset();assert.equal(c.state.slots.hair,'messy');assert.equal(f.hair.material.color.getHexString(),'222222');
});
test('preset imports reject unknown variants and malformed fields and clamp valid morph weights',()=>{
 const f=fixture(),c=createCustomizer(f.root);const source={slots:{hair:'../../../x',outer:null,eyes:null},accessories:['headphones','unknown',123],colors:{MK_Hair:'url(evil)'},morphs:{Blink:4,Smile:NaN},expression:'unknown'};
 c.apply(source);assert.equal(c.state.slots.hair,'messy');assert.equal(c.state.slots.eyes,'sleepy');assert.equal(c.state.slots.outer,null);assert.deepEqual(c.state.accessories,['headphones']);assert.equal(c.state.colors.MK_Hair,'#222222');assert.equal(c.state.morphs.Blink,1);assert.equal(c.state.morphs.Smile,0);assert.equal(c.state.expression,'neutral');assert.equal(source.morphs.Blink,4);
 const noTags=createCustomizer(new THREE.Group());assert.equal(noTags.supported,false);
});
test('experimental hair returns after removing a hat while the fitted baseline is used under hats',()=>{
 const f=fixture(),shell=new THREE.Group();shell.userData={mk_slot:'hair',mk_variant:'lab_shell',mk_label:'Sculpted shell',mk_hat_fallback:'messy'};f.root.add(shell);
 const c=createCustomizer(f.root),s=c.snapshot();s.slots.hair='lab_shell';c.apply(s);assert.equal(shell.visible,true);assert.equal(f.objects.hair_messy.visible,false);
 s.accessories=['beanie'];c.apply(s);assert.equal(c.state.slots.hair,'lab_shell');assert.equal(shell.visible,false);assert.equal(f.objects.hair_messy.visible,true);
 s.accessories=[];c.apply(s);assert.equal(shell.visible,true);assert.equal(f.objects.hair_messy.visible,false);
});

test('selected hairstyle menu rejects removed saved styles while retaining bald and fitted hat fallback',()=>{
 const f=fixture();
 for(const name of ['lab_volume','lab_curves']){const o=new THREE.Group();o.userData={mk_slot:'hair',mk_variant:name,mk_hat_fallback:'messy'};f.root.add(o);}
 const c=createCustomizer(f.root,{hairVariants:['lab_volume','lab_curves','messy']});
 assert.deepEqual([...c.slots.get('hair').keys()],['lab_volume','lab_curves','messy']);
 const look=c.snapshot();look.slots.hair='crop';assert.equal(c.apply(look).slots.hair,'messy');assert.equal(f.objects.hair_crop.visible,false);
 look.slots.hair=null;assert.equal(c.apply(look).slots.hair,null);assert.equal(f.objects.hair_messy.visible,false);
 look.slots.hair='lab_volume';look.accessories=['beanie'];assert.equal(c.apply(look).slots.hair,'lab_volume');assert.equal(f.objects.hair_messy.visible,true);
});
