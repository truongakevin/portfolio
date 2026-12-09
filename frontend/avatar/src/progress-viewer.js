import * as THREE from 'three';
import {createCustomizer} from './progress-customizer.js';
import {resolveRevisionLook,updateColorOverrides,savedLookWithModelColors} from './progress-look.js';
import {rememberWorn,shareWorn} from './share-look.js';
shareWorn({fallbackKey:'kevin-claude-codex-avatar-default-v1'});
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {DRACOLoader} from 'three/addons/loaders/DRACOLoader.js';
import {KTX2Loader} from 'three/addons/loaders/KTX2Loader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';

const $=selector=>document.querySelector(selector);
const provider=document.body.dataset.provider||'Claude';
const consolidated=document.body.dataset.consolidated==='true';
const sources={current:{base:'/avatar/',label:'Current',lookKey:'kevin-claude-codex-avatar-default-v1'},claude:{base:'/avatar/history/claude/',label:'Claude uploads',lookKey:'kevin-claude-avatar-default-v1'},codex:{base:'/avatar/history/codex/',label:'Original Codex',lookKey:'kevin-original-codex-avatar-default-v1'}};
let selectedSource='current',manifestBase=consolidated?sources.current.base:location.pathname,workspace='avatar',refreshGeneration=0;
const sourceLooks=new Map();let pendingSourceView=null;
const sourceMatches=()=>!consolidated||active?.item.sourceKey===selectedSource;

const customizationEnabled=provider==='Claude'||document.body.dataset.customizer==='true';
const canvas=$('#canvas'),stage=canvas.parentElement;
const ui={revision:$('#revision'),animation:$('#animation'),play:$('#play'),speed:$('#speed'),speedValue:$('#speedValue'),rotate:$('#rotate'),skeleton:$('#skeleton'),status:$('#status'),pose:$('#poseLabel'),empty:$('#empty'),emptyTitle:$('#emptyTitle'),emptyText:$('#emptyText'),retry:$('#retry')};
let renderer,controls,scene,camera,active=null,manifest=null,selectedRevision='latest',desiredAnimation=document.body.dataset.defaultAnimation||'rest',loadingId=null,requestSerial=0,paused=false,contextLost=false,framePreset='three',pendingSwap=null,requestController=null;
const DEFAULT_LOOK_KEY=document.body.dataset.defaultLookKey||(provider==='Claude'?'kevin-claude-avatar-default-v1':'kevin-claude-codex-avatar-default-v1');
function defaultLookKey(){return consolidated?sources[selectedSource].lookKey:DEFAULT_LOOK_KEY;}
function readDefaultLook(){
  try{const state=JSON.parse(localStorage.getItem(defaultLookKey()));return state&&!Array.isArray(state)&&typeof state==='object'&&state.slots&&typeof state.slots==='object'?state:null;}catch{return null;}
}
let customizationState=customizationEnabled?readDefaultLook():null;
let colorOverrides={...(customizationState?.colors||{})};
function revisionLook(customizer){
  const next=resolveRevisionLook(customizationState,customizer.defaults,colorOverrides);
  const preferred=document.body.dataset.defaultHair||'lab_volume';
  if(consolidated&&selectedSource==='current'&&!customizationState&&customizer.slots.get('hair')?.has(preferred))next.slots.hair=preferred;
  return next;
}
function applyExplicitLook(state){
  colorOverrides={...(state?.colors||{})};
  const next=state||JSON.parse(JSON.stringify(active.customizer.defaults));
  if(!state&&consolidated&&selectedSource==='current'&&active.customizer.slots.get('hair')?.has(document.body.dataset.defaultHair||'lab_volume'))next.slots.hair=document.body.dataset.defaultHair||'lab_volume';
  customizationState=active.customizer.apply(next);
  if(selectedSource==='current')rememberWorn(customizationState,colorOverrides);
}
const cache=new Map(),clock=new THREE.Clock();
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const uploadHash=new URLSearchParams(location.hash.slice(1));
if(uploadHash.has('upload')){
  $('#uploadToken').value=uploadHash.get('upload')||'';
  history.replaceState(null,'',location.pathname+location.search);
  $('#uploadPanel').showModal();
}
const draco=new DRACOLoader().setDecoderPath('/agent-board/viewer/draco/');
const ktx=new KTX2Loader().setTranscoderPath('/agent-board/viewer/basis/');
const loader=new GLTFLoader().setDRACOLoader(draco).setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(ktx);

function status(text,error=false){ui.status.textContent=text;ui.status.classList.toggle('error',error);}
function empty(title,text,retry=false){ui.empty.classList.remove('hidden');ui.emptyTitle.textContent=title;ui.emptyText.textContent=text;ui.retry.hidden=!retry;}
function errorMessage(error){return error?.message||'The model could not be loaded.';}
function formatTime(value){const date=new Date(typeof value==='number'?value*1000:value);return Number.isFinite(date.getTime())?date.toLocaleString([],{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}):'Unknown';}
function formatBytes(value){return Number.isFinite(Number(value))?`${(Number(value)/1048576).toFixed(1)} MB`:'—';}
function revisionLabel(item){return item.note?.split('\n')[0]?.slice(0,100)||formatTime(item.created_at);}
function revisionStatus(item){
  if(!consolidated)return revisionLabel(item);
  const index=manifest?.revisions.findIndex(revision=>revision.id===item.id)??-1;
  const version=index>=0?`Version ${manifest.revisions.length-index}`:'Model';
  return `${sources[selectedSource].label} · ${version}`;
}
function safeAsset(value,base=manifestBase){
  if(typeof value!=='string')throw Error('The revision has no model URL.');
  if(consolidated&&!Object.values(sources).some(source=>source.base===base))throw Error('Unknown model source.');
  const url=new URL(value,new URL(base,location.origin));
  if(url.origin!==location.origin||!url.pathname.startsWith(base+'assets/')||url.search||url.hash)throw Error('The revision model URL is invalid.');
  return url.href;
}
function dispose(root){
  if(!root)return;
  const geometries=new Set(),materials=new Set(),textures=new Set();
  root.traverse(n=>{
    if(n.geometry)geometries.add(n.geometry);
    for(const material of(Array.isArray(n.material)?n.material:[n.material]))if(material){
      materials.add(material);
      for(const value of Object.values(material))if(value?.isTexture)textures.add(value);
    }
  });
  geometries.forEach(x=>x.dispose());materials.forEach(x=>x.dispose());textures.forEach(x=>x.dispose());
}
function disposeEntry(entry){entry.mixer.stopAllAction();entry.mixer.uncacheRoot(entry.model);entry.wrapper.removeFromParent();entry.skeleton.removeFromParent();entry.skeleton.dispose();dispose(entry.wrapper);}
function remember(entry){
  cache.delete(entry.item.id);cache.set(entry.item.id,entry);
  while(cache.size>3){
    const id=[...cache.keys()].find(id=>id!==active?.item.id&&id!==entry.item.id);
    if(!id)break;
    const old=cache.get(id);cache.delete(id);disposeEntry(old);
  }
  stage.dataset.cacheCount=String(cache.size);
}
function restore(entry){
  entry.mixer.stopAllAction();entry.action=null;entry.clip=null;
  for(const r of entry.rest){r.node.position.copy(r.position);r.node.quaternion.copy(r.quaternion);r.node.scale.copy(r.scale);if(r.morph&&r.node.morphTargetInfluences)r.node.morphTargetInfluences.splice(0,r.morph.length,...r.morph);}
  if(entry.customizer?.supported)entry.customizer.apply(revisionLook(entry.customizer));
  entry.model.updateMatrixWorld(true);
}
function useAnimation(entry,name,phase=0){
  restore(entry);
  if(name==='rest')return true;
  const clip=entry.clips.find(c=>c.name===name);
  if(!clip)return false;
  entry.clip=clip;entry.action=entry.mixer.clipAction(clip);entry.action.reset().play();
  entry.action.time=Math.max(0,Math.min(phase,.999999))*clip.duration;
  entry.mixer.update(0);entry.model.updateMatrixWorld(true);return true;
}
function button(text,value,attribute,action){
  const element=document.createElement('button');element.type='button';element.textContent=text;element.setAttribute(attribute,value);element.addEventListener('click',action);return element;
}
function renderRevisionButtons(){
  if(!manifest)return;
  const focused=document.activeElement?.dataset.revision;
  const children=[button('Latest','latest','data-revision',()=>chooseRevision('latest'))];
  for(const [index,item] of manifest.revisions.entries()){
    const label=revisionLabel(item),match=label.match(/^v[0-9]+(?:\.[0-9]+)?(?: follow-up)?/i);
    const compact=match?match[0].replace(' follow-up','+'):label==='Initial procedural prototype'?'Proto':`#${manifest.revisions.length-index}`;
    const element=button(compact,item.id,'data-revision',()=>chooseRevision(item.id));
    element.title=label;element.setAttribute('aria-label',label);children.push(element);
  }
  ui.revision.replaceChildren(...children);updateRevisionButtons();
  if(focused)ui.revision.querySelector(`[data-revision="${CSS.escape(focused)}"]`)?.focus({preventScroll:true});
}
function updateRevisionButtons(){
  const requested=selectedItem()?.id;
  for(const element of ui.revision.querySelectorAll('button')){
    const id=element.dataset.revision;
    const displayed=id==='latest'?selectedRevision==='latest'&&active?.item.id===manifest?.current_revision:id===active?.item.id;
    element.setAttribute('aria-pressed',String(Boolean(displayed)));
    const pending=Boolean(loadingId&&requested===loadingId&&(id===loadingId||(id==='latest'&&selectedRevision==='latest')));
    element.classList.toggle('pending',pending);element.setAttribute('aria-busy',String(pending));
  }
}
function renderAnimationButtons(){
  const children=[button('Rest pose','rest','data-animation',()=>setAnimation('rest'))];
  for(const [i,clip]of(active?.clips||[]).entries())children.push(button(clip.name||`Clip ${i+1}`,clip.name,'data-animation',()=>setAnimation(clip.name)));
  ui.animation.replaceChildren(...children);
  for(const element of ui.animation.querySelectorAll('button')){element.disabled=!active;element.setAttribute('aria-pressed',String(element.dataset.animation===(active?.clip?.name||'rest')));}
  const animated=Boolean(active?.action);
  ui.play.disabled=ui.speed.disabled=!animated;
  ui.play.textContent=paused?'Play':'Pause';ui.pose.textContent=active?(active.clip?.name||'Rest pose'):'No model loaded';
  stage.dataset.animation=active?.clip?.name||'rest';stage.dataset.paused=String(paused);
}
function setAnimation(name){
  desiredAnimation=name;paused=false;
  if(active)useAnimation(active,name);
  renderAnimationButtons();
}
function frame(preset=framePreset){
  if(!active)return;
  active.wrapper.updateMatrixWorld(true);
  const bounds=active.customizer?.supported?visibleBounds(active.wrapper):new THREE.Box3().setFromObject(active.wrapper,true);if(bounds.isEmpty())return;
  const size=bounds.getSize(new THREE.Vector3()),center=bounds.getCenter(new THREE.Vector3()),frameSize=Math.max(size.x,size.y,size.z,.01),radius=size.length()/2;
  const vFov=THREE.MathUtils.degToRad(camera.fov),hFov=2*Math.atan(Math.tan(vFov/2)*camera.aspect);
  const distance=radius/Math.sin(Math.min(vFov,hFov)/2)*1.15;
  let threeDirection=new THREE.Vector3(.68,.13,1);
  const yaw=Number(document.body.dataset.threeYaw),pitch=Number(document.body.dataset.threePitch);
  if(Number.isFinite(yaw)&&Number.isFinite(pitch)){
    const azimuth=THREE.MathUtils.degToRad(yaw),elevation=THREE.MathUtils.degToRad(Math.max(-85,Math.min(85,pitch)));
    threeDirection.set(Math.sin(azimuth)*Math.cos(elevation),Math.sin(elevation),Math.cos(azimuth)*Math.cos(elevation));
  }
  const direction=preset==='front'?new THREE.Vector3(0,.025,1):preset==='back'?new THREE.Vector3(0,.025,-1):threeDirection;
  camera.position.copy(center).add(direction.normalize().multiplyScalar(distance));camera.near=Math.max(.001,frameSize/1000);camera.far=Math.max(100,frameSize*100);camera.updateProjectionMatrix();
  controls.target.copy(center);controls.minDistance=radius*.55;controls.maxDistance=distance*4;controls.update();framePreset=preset;
  document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===preset)));
}
function visibleBounds(root){
  root.updateMatrixWorld(true);const result=new THREE.Box3();
  root.traverseVisible(node=>{if(node.isMesh)result.union(new THREE.Box3().setFromObject(node,true));});
  return result;
}
function customizerChanged(state,userChange=false){
  if(!sourceMatches())return;
  if(userChange&&active?.customizer?.supported)colorOverrides=updateColorOverrides(colorOverrides,customizationState,state,active.customizer.defaults);
  customizationState=state;
  if(userChange&&selectedSource==='current')rememberWorn(state,colorOverrides);
  if(active?.customizer?.supported){
    stage.dataset.customization=JSON.stringify(active.customizer.snapshot());
    const visible=[];active.model.traverseVisible(node=>{if(node.userData.mk_slot)visible.push(node.userData.mk_slot+':'+node.userData.mk_variant);});
    stage.dataset.visibleVariants=JSON.stringify(visible);
    renderHairComparison();
  }
}
function renderHairComparison(){
  const card=$('#hairComparison'),choices=$('#hairChoices');if(!card||!choices)return;
  const c=active?.customizer,variants=c?.slots?.get('hair');
  card.hidden=!sourceMatches()||!variants?.has('lab_volume');if(card.hidden){choices.replaceChildren();return;}
  const options=[[null,'Bald'],['lab_volume','Volume locks'],['lab_curves','Curve clumps'],['messy','V9 original']].filter(([key])=>key===null||variants.has(key));choices.classList.remove('many');
  const note=$('#hairComparisonNote');if(note)note.hidden=!(variants.get(c.state.slots.hair)?.records.some(r=>r.hatFallback)&&c.state.accessories.some(x=>['beanie','buckethat'].includes(x)));
  choices.replaceChildren(...options.map(([key,label])=>{
    const el=button(label,key??'bald','data-hairstyle',()=>{
      const next=c.snapshot();next.slots.hair=key;c.apply(next);customizerChanged(c.snapshot(),true);renderCustomizer();
    });el.setAttribute('aria-pressed',String(c.state.slots.hair===key));return el;
  }));
}
function renderCustomizer(){
  const enabled=customizationEnabled&&sourceMatches()&&Boolean(active?.customizer?.supported);
  $('#showCustomize').hidden=!enabled;
  if(enabled){active.customizer.render($('#customizerContent'),state=>customizerChanged(state,true));customizerChanged(active.customizer.snapshot());}
  else if($('#customizerPanel').open)$('#customizerPanel').close();
}
function addLights(target){
  target.add(new THREE.HemisphereLight('#fffaf0','#c4c6b9',2.3));
  const key=new THREE.DirectionalLight('#fff6eb',3.1);key.position.set(4,6,5);target.add(key);
  const fill=new THREE.DirectionalLight('#e5eeff',1.1);fill.position.set(-4,3,-3);target.add(fill);
}
function initialise(){
  try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});}catch{empty('3D preview is unavailable','WebGL could not start in this browser. Try another browser or enable hardware acceleration.',true);status('WebGL could not start.',true);return false;}
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;renderer.setClearColor('#e7e6df');
  scene=new THREE.Scene();addLights(scene);camera=new THREE.PerspectiveCamera(32,1,.01,100);camera.position.set(4,2,6);
  controls=new OrbitControls(camera,canvas);controls.enableDamping=true;controls.enablePan=true;controls.autoRotateSpeed=.8;controls.target.set(0,1.7,0);ktx.detectSupport(renderer);
  const resize=()=>{const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();};new ResizeObserver(resize).observe(stage);resize();
  renderer.setAnimationLoop(()=>{
    if(contextLost)return;
    // Replacement happens here, before drawing. The old model remains attached
    // throughout network, decoding, texture upload and shader compilation.
    if(pendingSwap){const swap=pendingSwap;pendingSwap=null;if(swap.serial===requestSerial)commitEntry(swap.entry);swap.resolve();}
    const delta=Math.min(clock.getDelta(),.1);if(active&&!paused)active.mixer.update(delta*Number(ui.speed.value));
    controls.autoRotate=ui.rotate.checked&&!reduced;controls.update();renderer.render(scene,camera);
    stage.dataset.camera=JSON.stringify(camera.position.toArray());stage.dataset.target=JSON.stringify(controls.target.toArray());
    stage.dataset.animationPhase=String(active?.action&&active.clip?active.action.time/active.clip.duration:0);
  });return true;
}
async function prepareEntry(item,serial,signal){
  const url=safeAsset(item.url||`assets/${item.id}.glb`,item.manifestBase||manifestBase),response=await fetch(url,{cache:'force-cache',signal});
  if(!response.ok)throw Error(`Model request failed (HTTP ${response.status}).`);
  const gltf=await loader.parseAsync(await response.arrayBuffer(),new URL('.',url).href);
  if(!gltf.scene)throw Error('The GLB contains no scene.');
  const model=gltf.scene;
  const customizer=customizationEnabled?createCustomizer(model,{hairVariants:['lab_volume','lab_curves','messy']}):null;
  model.updateMatrixWorld(true);
  const bounds=customizer?.supported?visibleBounds(model):new THREE.Box3().setFromObject(model,true),size=bounds.getSize(new THREE.Vector3());
  if(bounds.isEmpty()||![size.x,size.y,size.z].every(Number.isFinite)||Math.max(size.x,size.y,size.z)<=.00001){dispose(model);throw Error('The model has no usable visible bounds.');}
  const wrapper=new THREE.Group(),offset=new THREE.Group();
  offset.position.set(-(bounds.min.x+bounds.max.x)/2,-bounds.min.y,-(bounds.min.z+bounds.max.z)/2);offset.add(model);wrapper.add(offset);wrapper.scale.setScalar(3.4/Math.max(size.y,.1));
  if(customizer?.supported)customizer.apply(revisionLook(customizer));
  const rest=[];let bones=0;model.traverse(node=>{rest.push({node,position:node.position.clone(),quaternion:node.quaternion.clone(),scale:node.scale.clone(),morph:node.morphTargetInfluences?[...node.morphTargetInfluences]:null});if(node.isBone)bones++;if(node.isMesh)node.frustumCulled=false;});
  const entry={item,url,model,wrapper,rest,bones,customizer,mixer:new THREE.AnimationMixer(model),clips:(gltf.animations||[]).filter(c=>c.tracks?.length&&c.duration>0),action:null,clip:null,skeleton:new THREE.SkeletonHelper(model)};
  entry.skeleton.visible=false;
  try{
    if(serial!==requestSerial){disposeEntry(entry);return null;}
    const staging=new THREE.Scene();addLights(staging);staging.add(wrapper);wrapper.updateMatrixWorld(true);
    // GLTFLoader waits for image decoding; upload the material textures now.
    const textures=new Set();model.traverse(n=>{for(const material of(Array.isArray(n.material)?n.material:[n.material]))if(material)for(const value of Object.values(material))if(value?.isTexture)textures.add(value);});
    for(const texture of textures)renderer.initTexture(texture);
    await renderer.compileAsync(staging,camera);
    if(serial!==requestSerial){disposeEntry(entry);return null;}
    // Warm geometry buffers offscreen as well, without clearing the visible canvas.
    const target=new THREE.WebGLRenderTarget(2,2),previous=renderer.getRenderTarget();
    try{renderer.setRenderTarget(target);renderer.render(staging,camera);}finally{renderer.setRenderTarget(previous);target.dispose();}
    wrapper.removeFromParent();return entry;
  }catch(error){disposeEntry(entry);throw error;}
}
function commitEntry(entry){
  const hadModel=Boolean(active),previous=active,phase=active?.action&&active.clip?active.action.time/active.clip.duration:0;
  if(consolidated&&!entry.clips.some(clip=>clip.name===desiredAnimation)&&desiredAnimation!=='rest'){const compatible=entry.clips.find(clip=>clip.name.toLowerCase()===desiredAnimation.toLowerCase());if(compatible)desiredAnimation=compatible.name;}
  const matched=useAnimation(entry,desiredAnimation,pendingSourceView?.phase??phase);
  entry.skeleton.visible=ui.skeleton.checked&&entry.bones>0;
  if(previous){scene.remove(previous.wrapper);scene.remove(previous.skeleton);}
  scene.add(entry.wrapper);scene.add(entry.skeleton);active=entry;remember(entry);
  if(previous&&previous!==entry&&![...cache.values()].includes(previous))disposeEntry(previous);
  stage.dataset.displayedRevision=entry.item.id;stage.dataset.displayedSource=entry.item.sourceKey||provider;stage.dataset.loadingRevision='';loadingId=null;
  ui.skeleton.disabled=entry.bones===0;
  if(pendingSourceView?.camera){camera.position.fromArray(pendingSourceView.camera);controls.target.fromArray(pendingSourceView.target);framePreset=pendingSourceView.preset;camera.updateProjectionMatrix();controls.update();document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===framePreset)));}
  else if(!hadModel)frame();
  pendingSourceView=null;
  renderAnimationButtons();updateRevisionButtons();renderCustomizer();
  const item=entry.item;$('#uploaded').textContent=formatTime(item.created_at);$('#bytes').textContent=formatBytes(item.bytes);$('#clipCount').textContent=String(entry.clips.length);$('#revisionId').textContent=String(item.id).slice(0,12);$('#note').textContent=item.note||'';
  $('#download').href=entry.url;$('#download').hidden=false;ui.empty.classList.add('hidden');
  status(`${revisionStatus(item)}${matched?'':` · ${desiredAnimation} is unavailable; showing rest pose`}`);
}
function selectedItem(){if(!manifest)return null;const id=selectedRevision==='latest'?manifest.current_revision:selectedRevision;return manifest.revisions.find(x=>x.id===id)||null;}
function cancelPending(){
  requestController?.abort();requestController=null;
  if(pendingSwap){pendingSwap.resolve();pendingSwap=null;}
}
async function loadRevision(item,force=false){
  if(!renderer||contextLost||!item)return;
  if(!force&&loadingId===item.id)return;
  const serial=++requestSerial;cancelPending();
  if(!force&&active?.item.id===item.id){
    loadingId=null;stage.dataset.loadingRevision='';
    if(pendingSourceView){
      useAnimation(active,desiredAnimation,pendingSourceView.phase??0);
      if(pendingSourceView.camera){camera.position.fromArray(pendingSourceView.camera);controls.target.fromArray(pendingSourceView.target);framePreset=pendingSourceView.preset;camera.updateProjectionMatrix();controls.update();document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===framePreset)));}
      pendingSourceView=null;renderAnimationButtons();renderCustomizer();
    }
    updateRevisionButtons();status(revisionStatus(item));return;
  }
  loadingId=item.id;stage.dataset.loadingRevision=item.id;updateRevisionButtons();
  if(!active)empty('Loading this revision','Reading the uploaded GLB and its materials.');
  status(`${consolidated?'Loading '+sources[selectedSource].label.toLowerCase():'Preparing '+revisionLabel(item)}${active?' · current model stays visible':''}`);
  try{
    let entry=force?null:cache.get(item.id);
    if(!entry){requestController=new AbortController();entry=await prepareEntry(item,serial,requestController.signal);}
    if(!entry||serial!==requestSerial)return;
    remember(entry);
    await new Promise(resolve=>{pendingSwap={entry,serial,resolve};});
  }catch(error){
    if(serial!==requestSerial||error.name==='AbortError')return;
    if(!active)empty('This revision could not load',errorMessage(error),true);
    status(`${errorMessage(error)}${active?' · previous model kept on screen':''}`,true);
  }finally{if(serial===requestSerial){loadingId=null;stage.dataset.loadingRevision='';updateRevisionButtons();}}
}
function chooseRevision(value){selectedRevision=value;loadRevision(selectedItem());}
async function refresh(){
  const base=manifestBase,generation=refreshGeneration,sourceKey=selectedSource;
  try{
    const response=await fetch(new URL('manifest.json',new URL(base,location.origin)),{cache:'no-store'});
    if(!response.ok)throw Error(response.status===404?'This progress link was not found.':`Progress request failed (HTTP ${response.status}).`);
    const data=await response.json();if(generation!==refreshGeneration||base!==manifestBase)return;if(!Array.isArray(data.revisions))throw Error('The progress manifest is invalid.');
    data.revisions=data.revisions.map(item=>({...item,manifestBase:base,sourceKey}));
    const changed=JSON.stringify(manifest?.revisions)!==JSON.stringify(data.revisions)||manifest?.current_revision!==data.current_revision;
    manifest=data;
    if(selectedRevision!=='latest'&&!data.revisions.some(r=>r.id===selectedRevision))selectedRevision='latest';
    if(changed)renderRevisionButtons();
    if(!data.revisions.length){if(!active&&!loadingId){empty('Waiting for first upload',`${provider} has not published a model to this progress page yet.`);status('No model uploaded yet.');}return;}
    const item=selectedItem();if(!item)throw Error('The current revision was not found.');
    if((item.id!==active?.item.id||pendingSourceView)&&item.id!==loadingId)await loadRevision(item);
  }catch(error){if(generation!==refreshGeneration)return;status(errorMessage(error),true);if(!active&&!loadingId)empty('Could not check progress',errorMessage(error),true);}
}
ui.play.addEventListener('click',()=>{paused=!paused;ui.play.textContent=paused?'Play':'Pause';stage.dataset.paused=String(paused);});
ui.speed.addEventListener('input',()=>{ui.speedValue.textContent=`${Number(ui.speed.value)}×`;});
ui.skeleton.addEventListener('change',()=>{if(active)active.skeleton.visible=ui.skeleton.checked;});
$('#fit').addEventListener('click',()=>frame());document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>frame(b.dataset.view)));
ui.retry.addEventListener('click',()=>{if(contextLost||!renderer){location.reload();return;}const item=selectedItem();if(item)loadRevision(item,true);else refresh();});
canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();contextLost=true;empty('3D preview was interrupted','The browser released its graphics context. Reload the viewer to continue.',true);status('Graphics context lost. Reload to retry.',true);});
canvas.addEventListener('webglcontextrestored',()=>location.reload());
const studies={hair:{url:'/avatar/compare/hair-lab/',label:'Hair comparison'},body:{url:'/avatar/compare/body/',label:'Earlier body study'},bald:{url:'/avatar/compare/bald/compare/',label:'Bald comparison'},original:{url:'/avatar/compare/original/',label:'Original model comparison'},experiments:{url:'/avatar/experiments/',label:'Earlier experiments'},checkpoint:{url:'/avatar/rebuild-v24/',label:'Blender checkpoint'}};
const studyFrames=new Map();
function embeddedNavigation(frame){
  frame.addEventListener('load',()=>{
    try{
      const doc=frame.contentDocument;if(!doc)return;
      doc.addEventListener('click',event=>{
        const anchor=event.target.closest?.('a[href]');if(!anchor||anchor.hasAttribute('download'))return;
        const url=new URL(anchor.href,frame.src);
        if(url.origin===location.origin){
          if(['/avatar/','/avatar/claude/codex/','/avatar/claude/','/avatar/codex/'].includes(url.pathname)){event.preventDefault();setWorkspace('avatar');return;}
          const match=Object.entries(studies).find(([,study])=>new URL(study.url,location.origin).pathname===url.pathname);
          const old=url.pathname.replace('/avatar/claude/codex/compare/','/avatar/compare/');
          const known=match?.[0]||(old==='/avatar/compare/'?'body':old==='/avatar/compare/hair-lab/'?'hair':old==='/avatar/compare/bald/compare/'?'bald':null);
          if(known){event.preventDefault();setWorkspace('compare');setStudy(known);return;}
        }
        // Evidence and source files open separately rather than replacing the
        // embedded comparison with another full app or a raw image.
        anchor.target='_blank';anchor.rel='noopener';
      });
    }catch{}
  });
}
function setStudy(key){
  if(!consolidated||!studies[key])return;
  if(!studyFrames.has(key)){
    const frame=document.createElement('iframe');frame.className='workspace-frame';frame.title=studies[key].label;frame.src=studies[key].url;embeddedNavigation(frame);$('#studyFrames').append(frame);studyFrames.set(key,frame);
  }
  for(const [name,frame]of studyFrames)frame.hidden=name!==key;
  for(const b of document.querySelectorAll('[data-study]'))b.setAttribute('aria-pressed',String(b.dataset.study===key));
  $('#compareWorkspace').dataset.study=key;
}
function setWorkspace(next){
  if(!consolidated||!['avatar','compare','references','history'].includes(next))return;
  workspace=next;document.body.dataset.workspace=next;
  const modelVisible=next==='avatar'||next==='history';$('#modelWorkspace').hidden=!modelVisible;$('#compareWorkspace').hidden=next!=='compare';$('#referencesWorkspace').hidden=next!=='references';$('#historySources').hidden=next!=='history';
  for(const b of document.querySelectorAll('[data-workspace-tab]'))b.setAttribute('aria-pressed',String(b.dataset.workspaceTab===next));
  if(next==='avatar'&&selectedSource!=='current')chooseSource('current');
  if(next==='compare'&&!studyFrames.size)setStudy('hair');
  if(next==='references'&&!$('#referencesWorkspace').firstElementChild){const frame=document.createElement('iframe');frame.className='workspace-frame';frame.title='Character references';frame.src='/avatar/references/';embeddedNavigation(frame);$('#referencesWorkspace').append(frame);}
  if(!modelVisible&&$('#customizerPanel').open)$('#customizerPanel').close();
}
function chooseSource(key){
  if(!consolidated||!sources[key]||key===selectedSource)return;
  sourceLooks.set(selectedSource,{state:customizationState,colors:colorOverrides,...(sourceMatches()?{animation:desiredAnimation,paused,speed:ui.speed.value,camera:camera?.position.toArray(),target:controls?.target.toArray(),preset:framePreset,phase:active?.action&&active.clip?active.action.time/active.clip.duration:0}:{})});
  selectedSource=key;manifestBase=sources[key].base;refreshGeneration++;requestSerial++;cancelPending();loadingId=null;manifest=null;selectedRevision='latest';ui.revision.replaceChildren();
  const look=sourceLooks.get(key);customizationState=look?.state??readDefaultLook();colorOverrides=look?.colors??{...(customizationState?.colors||{})};pendingSourceView=look||null;desiredAnimation=look?.animation||document.body.dataset.defaultAnimation||'rest';paused=look?.paused??false;ui.speed.value=look?.speed||'1';ui.speedValue.textContent=`${Number(ui.speed.value)}×`;
  document.body.dataset.modelSource=key;
  for(const b of document.querySelectorAll('[data-source]'))b.setAttribute('aria-pressed',String(b.dataset.source===key));
  renderCustomizer();renderHairComparison();status(`Loading ${sources[key].label.toLowerCase()}. Current model stays visible.`);refresh();
}
if(consolidated){
  $('#workspaceNav').hidden=false;document.body.dataset.modelSource='current';ui.emptyTitle.textContent='Loading avatar';ui.emptyText.textContent='Preparing the latest model.';
  for(const b of document.querySelectorAll('[data-workspace-tab]'))b.addEventListener('click',()=>setWorkspace(b.dataset.workspaceTab));
  for(const b of document.querySelectorAll('[data-study]'))b.addEventListener('click',()=>setStudy(b.dataset.study));
  for(const b of document.querySelectorAll('[data-source]'))b.addEventListener('click',()=>chooseSource(b.dataset.source));
  for(const b of document.querySelectorAll('[data-archive]'))b.addEventListener('click',()=>{setWorkspace('compare');setStudy(b.dataset.archive);});
  $('#hairComparison a').addEventListener('click',event=>{event.preventDefault();setWorkspace('compare');setStudy('hair');});
  document.querySelector('.source-link')?.addEventListener('click',event=>{event.preventDefault();setWorkspace('compare');setStudy('body');});
  setWorkspace('avatar');
}
renderAnimationButtons();
if(initialise()){refresh();setInterval(()=>{if(!document.hidden)refresh();},10000);document.addEventListener('visibilitychange',()=>{clock.getDelta();if(!document.hidden)refresh();});}

// Upload access is scoped to a progress project. Keep its token only in this tab.
$('#uploadForm').addEventListener('submit',async event=>{
  event.preventDefault();
  const button=$('#uploadButton'),result=$('#uploadStatus'),file=$('#uploadFile').files[0];
  const token=$('#uploadToken').value.trim(),note=$('#uploadNote').value.trim();
  const report=(text,error=false)=>{result.textContent=text;result.classList.toggle('upload-error',error);};
  if(!token){report('Enter the progress upload token.',true);return;}
  if(!file||!file.name.toLowerCase().endsWith('.glb')){report('Choose a GLB model file.',true);return;}
  if(file.size>32*1024*1024){report('The model exceeds the 32 MB upload limit.',true);return;}
  const noteBytes=new TextEncoder().encode(note);
  if(noteBytes.length>1000){report('Keep the progress note within 1,000 UTF-8 bytes.',true);return;}
  button.disabled=true;button.textContent='Uploading…';report('Uploading model. The displayed version stays available until publication succeeds.');
  try{
    // Stable content ID makes a delivery retry idempotent for the same file and note.
    const bytes=await new Blob([file,noteBytes]).arrayBuffer();
    const hash=await crypto.subtle.digest('SHA-256',bytes);
    const clientId=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
    const endpoint=consolidated?manifestBase+'upload':/^\/avatar\/(?:claude(?:\/codex)?|codex)\/$/.test(location.pathname)?location.pathname.replace(/\/$/,'')+'/upload':'/agent-board/api/progress/upload';
    const response=await fetch(endpoint,{method:'POST',redirect:'error',headers:{'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream','X-Progress-Note':encodeURIComponent(note),'X-Upload-ID':clientId},body:file});
    let payload={};try{payload=await response.json();}catch{}
    if(!response.ok)throw Error(typeof payload.error==='string'?payload.error.slice(0,350):`Upload failed (HTTP ${response.status}).`);
    selectedRevision='latest';
    report('Model published. Loading the latest revision…');
    await refresh();
    report('Upload complete. This page is following the latest revision.');
  }catch(error){report(errorMessage(error),true);}
  finally{button.disabled=false;button.textContent='Upload model';}
});

$('#showUpload').addEventListener('click',()=>$('#uploadPanel').showModal());
$('#showDetails').addEventListener('click',()=>$('#detailsPanel').showModal());
for(const button of document.querySelectorAll('[data-close]'))button.addEventListener('click',()=>document.getElementById(button.dataset.close).close());

$('#showCustomize').addEventListener('click',()=>{if(!$('#customizerPanel').open)$('#customizerPanel').show();});
$('#resetLook').addEventListener('click',()=>{
  if(!active?.customizer?.supported)return;
  const saved=readDefaultLook();applyExplicitLook(saved);renderCustomizer();$('#lookStatus').textContent=saved?'Your default look restored.':'Exported default look restored.';
});
$('#modelColors')?.addEventListener('click',()=>{
  if(!active?.customizer?.supported)return;
  colorOverrides={};
  customizationState=active.customizer.apply(revisionLook(active.customizer));
  if(selectedSource==='current')rememberWorn(customizationState,colorOverrides);
  const saved=savedLookWithModelColors(readDefaultLook());
  let persisted=true;
  if(saved)try{localStorage.setItem(defaultLookKey(),JSON.stringify(saved));}catch{persisted=false;}
  renderCustomizer();$('#lookStatus').textContent=persisted?'Model colors restored. Outfit and expression kept.':'Model colors restored for this visit. This browser could not save the preference.';
});
$('#setDefaultLook').addEventListener('click',()=>{
  if(!active?.customizer?.supported)return;
  try{localStorage.setItem(defaultLookKey(),JSON.stringify(active.customizer.snapshot()));colorOverrides={...active.customizer.snapshot().colors};$('#lookStatus').textContent='Default set. This look will open automatically in this browser.';}catch{$('#lookStatus').textContent='This browser could not save the default.';}
});
$('#saveLook').addEventListener('click',()=>{
  if(!active?.customizer?.supported)return;
  try{localStorage.setItem(consolidated?defaultLookKey()+'-saved':'kevin-claude-avatar-look',JSON.stringify(active.customizer.snapshot()));$('#lookStatus').textContent='Look saved on this device.';}catch{$('#lookStatus').textContent='This browser could not save the look.';}
});
$('#loadLook').addEventListener('click',()=>{
  if(!active?.customizer?.supported)return;
  try{const raw=localStorage.getItem(consolidated?defaultLookKey()+'-saved':'kevin-claude-avatar-look')||(consolidated&&selectedSource!=='codex'?localStorage.getItem('kevin-claude-avatar-look'):null);if(!raw)throw Error();applyExplicitLook(JSON.parse(raw));renderCustomizer();$('#lookStatus').textContent='Saved look applied.';}catch{$('#lookStatus').textContent='No compatible saved look was found.';}
});
$('#exportLook').addEventListener('click',()=>{
  if(!active?.customizer?.supported)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(active.customizer.snapshot(),null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='mini-kevin-look.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
$('#importLook').addEventListener('change',async event=>{
  const file=event.target.files[0];if(!file||!active?.customizer?.supported)return;
  try{if(file.size>32768)throw Error();const state=JSON.parse(await file.text());if(!state||Array.isArray(state)||typeof state!=='object'||!state.slots||typeof state.slots!=='object')throw Error();applyExplicitLook(state);renderCustomizer();$('#lookStatus').textContent='Look imported.';}catch{$('#lookStatus').textContent='That file is not a compatible look.';}
  event.target.value='';
});
