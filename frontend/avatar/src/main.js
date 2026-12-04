import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {loadGLBAvatar,MOTION_NAMES} from './model-loader.js';
function reference(open){document.querySelector('#reference').hidden=!open;document.querySelector('#reference-toggle').setAttribute('aria-expanded',String(open));if(!open)document.querySelector('#reference-toggle').focus();}document.querySelector('#reference-toggle').onclick=()=>reference(document.querySelector('#reference').hidden);document.querySelector('#close-reference').onclick=()=>reference(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape')reference(false);});
const viewport=document.querySelector('#viewport');
const scene=new THREE.Scene();scene.background=new THREE.Color('#edf0eb');
const camera=new THREE.PerspectiveCamera(31,1,.1,100);
let renderer;
try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});}catch(error){document.querySelector('#loading').textContent='This 3D preview needs WebGL. Try opening it in Chrome or Safari.';document.querySelectorAll('[data-pose],[data-view],#spin,#pause,#speed,#reset').forEach(e=>e.disabled=true);throw error;}
renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;viewport.appendChild(renderer.domElement);renderer.domElement.setAttribute('aria-label','Rotatable 3D Mini Kevin character');renderer.domElement.tabIndex=0;
const controls=new OrbitControls(camera,renderer.domElement);controls.target.set(0,1.9,0);controls.enableDamping=true;controls.enablePan=false;controls.minDistance=4.8;controls.maxDistance=15;controls.minPolarAngle=.15;controls.maxPolarAngle=Math.PI*.54;controls.autoRotateSpeed=1.3;
let avatar={root:new THREE.Group(),animations:[],update(){},setPose(){return false;}};scene.add(avatar.root);
const modelStatus=document.createElement('p');modelStatus.id='model-status';modelStatus.setAttribute('role','status');modelStatus.style.cssText='margin:0 0 1rem;line-height:1.5;font-size:.9rem;color:#4c5b50';modelStatus.textContent='Loading your avatar…';document.querySelector('.motion-heading').after(modelStatus);
scene.add(new THREE.HemisphereLight('#ffffff','#b8b0aa',2.3));
const key=new THREE.DirectionalLight('#fff6ed',2.2);key.position.set(-3,10,5);key.castShadow=true;key.shadow.mapSize.set(1024,1024);Object.assign(key.shadow.camera,{left:-3,right:3,top:5,bottom:-2,near:.1,far:20});key.shadow.normalBias=.025;key.shadow.bias=-.0001;key.shadow.radius=5;scene.add(key);
const fill=new THREE.DirectionalLight('#dee9ff',1.1);fill.position.set(4,3,-4);scene.add(fill);
const faceFill=new THREE.DirectionalLight('#fff4ec',1.1);faceFill.position.set(0,3,7);scene.add(faceFill);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(200,200),new THREE.ShadowMaterial({color:'#657267',opacity:.16}));floor.rotation.x=-Math.PI/2;floor.position.y=-.035;floor.receiveShadow=true;scene.add(floor);
let targetY=1.9;
const views={front:[0,2.9,9.6],side:[9.6,2.9,0],back:[0,2.9,-9.6],three:[4.5,3.1,8.6]};
function setView(name){controls.autoRotate=false;document.querySelector('#spin').setAttribute('aria-pressed','false');camera.position.set(views[name][0],views[name][1]-1.9+targetY,views[name][2]);controls.target.set(0,targetY,0);controls.update();document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===name)));}setView('three');
document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>setView(b.dataset.view)));
const motionTitles={idle:'Just hanging out',wave:'Oh, hey there',walk:'On my way',dance:'A little groove',tpose:'T-pose'};
let pose='idle',paused=matchMedia('(prefers-reduced-motion: reduce)').matches,speed=1,time=0,last=0;
function syncPause(){document.querySelector('#pause').textContent=paused?'Play animation':'Pause animation';document.querySelector('#pause').setAttribute('aria-pressed',String(paused));}syncPause();
function syncMotions(){const available=avatar.animations||[];document.querySelectorAll('[data-pose]').forEach(b=>{const ready=available.includes(b.dataset.pose);b.disabled=!ready;b.title=ready?'':b.dataset.pose==='tpose'?'This model cannot make the T-pose.':'This GLB does not contain a matching animation clip.';b.setAttribute('aria-pressed',String(ready&&b.dataset.pose===pose));});document.querySelector('#pause').disabled=!available.length;document.querySelector('#speed').disabled=!available.length;}
document.querySelectorAll('[data-pose]').forEach(b=>b.addEventListener('click',()=>{if(avatar.setPose(b.dataset.pose)===false)return;pose=b.dataset.pose;document.querySelectorAll('[data-pose]').forEach(p=>p.setAttribute('aria-pressed',String(p===b)));document.querySelector('#motion-title').textContent=motionTitles[pose];paused=false;syncPause();}));
document.querySelector('#pause').onclick=()=>{paused=!paused;syncPause();};
document.querySelector('#speed').oninput=e=>{speed=Number(e.target.value);document.querySelector('#speed-value').textContent=`${speed}×`;};
document.querySelector('#spin').onclick=e=>{controls.autoRotate=!controls.autoRotate;e.target.setAttribute('aria-pressed',String(controls.autoRotate));if(controls.autoRotate)document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed','false'));};
document.querySelector('#reset').onclick=()=>{controls.autoRotate=false;document.querySelector('#spin').setAttribute('aria-pressed','false');setView('three');};
controls.addEventListener('start',()=>document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed','false')));

renderer.domElement.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){const offset=camera.position.clone().sub(controls.target);offset.applyAxisAngle(new THREE.Vector3(0,1,0),e.key==='ArrowLeft'?.12:-.12);camera.position.copy(controls.target).add(offset);controls.update();e.preventDefault();}});
function resize(){const w=viewport.clientWidth,h=viewport.clientHeight;renderer.setSize(w,h);camera.aspect=w/h;camera.fov=window.innerWidth<=720?28:(w/h<.75?44:31);camera.updateProjectionMatrix();}new ResizeObserver(resize).observe(viewport);resize();
syncMotions();
renderer.setAnimationLoop(ms=>{const delta=last?Math.min((ms-last)/1000,.05):0;last=ms;if(!paused)time+=delta*speed;avatar.update(time,{reducedMotion:false});controls.update(delta);renderer.render(scene,camera);});

// Display only the current model; loading and errors never substitute older art.
loadGLBAvatar('models/kevin.glb').then(loaded=>{
  scene.remove(avatar.root);avatar.dispose?.();avatar=loaded;scene.add(avatar.root);document.querySelector('#loading')?.remove();
  pose=avatar.pose;targetY=avatar.height/2;time=0;paused=matchMedia('(prefers-reduced-motion: reduce)').matches||!avatar.animations.length;
  document.querySelector('#motion-title').textContent=pose?motionTitles[pose]:'Model preview';
  const missing=Object.keys(motionTitles).filter(name=>!avatar.animations.includes(name)).map(name=>name==='sleep'?'sleepy':name);
  modelStatus.textContent=avatar.animations.length
    ? `3D model loaded. Available animations: ${avatar.animations.map(n=>n==='sleep'?'sleepy':n).join(', ')}.${missing.length?` Missing clips: ${missing.join(', ')}.`:''}`
    : `3D model loaded. ${avatar.clipNames.length?'Its clips have no recognized motion names.':'It contains no animation clips.'} Rotation and zoom are available; animation controls are disabled.`;
  modelStatus.title=avatar.clipNames.length?`Embedded clips: ${avatar.clipNames.join(', ')}`:'No embedded animation clips.';
  modelStatus.hidden=!missing.length&&avatar.animations.length===MOTION_NAMES.length;syncMotions();syncPause();setView('three');
  window.dispatchEvent(new CustomEvent('avatar-model-status',{detail:{source:'glb',animations:avatar.animations,clipNames:avatar.clipNames}}));
}).catch(error=>{
  modelStatus.textContent=error.code==='MODEL_MISSING'
    ? 'Your avatar is not available yet. Please try again shortly.'
    : 'Your avatar could not load. Refresh to try again.';
  document.querySelector('#loading').textContent=modelStatus.textContent;modelStatus.title=error.message;syncMotions();
  window.dispatchEvent(new CustomEvent('avatar-model-status',{detail:{source:'error',reason:error.code||'MODEL_INVALID',message:error.message}}));
});
