// Mini Kevin options are read from the uploaded GLB's authored extras.
const SLOT_LABELS={hair:'Hair',eyes:'Eyes',brows:'Brows',nose:'Nose',cheeks:'Cheeks',shirt:'Top',outer:'Jacket',pants:'Pants',shoes:'Shoes'};
const OPTIONAL=new Set(['hair','brows','nose','cheeks','outer']);
const KNOWN=new Set([...Object.keys(SLOT_LABELS),'body','mouth','acc']);
const HATS=new Set(['beanie','buckethat']);
const SAFE=/^[a-z0-9_-]{1,64}$/i,HEX=/^#[0-9a-f]{6}$/i;
const truth=x=>x===true||x===1||x==='1';
const clone=x=>JSON.parse(JSON.stringify(x));
export const EXPRESSION_PRESETS=Object.freeze({
  neutral:{},tired:{Blink:.28,Flat:.15},happy:{Happy:.9,Smile:.85},grin:{Happy:.65,Grin:1},sad:{Sad:.9,Frown:.8},angry:{Angry:.9,Frown:.55},surprised:{Wide:1,Open:.9,Raised:.75},wink:{BlinkL:1,Smile:.7},blink:{Blink:1}
});
const EXPRESSION_LABELS={neutral:'Neutral',tired:'Tired',happy:'Happy',grin:'Grin',sad:'Sad',angry:'Angry',surprised:'Surprised',wink:'Wink',blink:'Blink'};

export function createCustomizer(model,{hairVariants=null}={}){
  const tagged=[],groups=new Map(),materials=new Map(),morphs=new Map();
  model.traverse(object=>{
    const meta=object.userData||{},slot=meta.mk_slot,variant=meta.mk_variant;
    if(KNOWN.has(slot)&&typeof variant==='string'&&SAFE.test(variant)&&!object.isBone){
      const record={object,slot,variant,hatFallback:typeof meta.mk_hat_fallback==='string'&&SAFE.test(meta.mk_hat_fallback)?meta.mk_hat_fallback:null,label:typeof meta.mk_label==='string'?meta.mk_label.slice(0,100):variant,default:truth(meta.mk_default),always:truth(meta.mk_always),hides:typeof meta.mk_hides==='string'?meta.mk_hides.split(',').map(x=>x.trim()).filter(x=>SAFE.test(x)):[]};
      tagged.push(record);
      if(!groups.has(slot))groups.set(slot,new Map());
      if(!groups.get(slot).has(variant))groups.get(slot).set(variant,{variant,label:record.label,records:[]});
      groups.get(slot).get(variant).records.push(record);
    }
    for(const material of(Array.isArray(object.material)?object.material:[object.material])){
      if(!material?.color||typeof material.userData?.mk_label!=='string'||typeof material.name!=='string'||!material.name)continue;
      if(!materials.has(material.name))materials.set(material.name,{name:material.name,label:material.userData.mk_label.slice(0,100),default:'#'+material.color.getHexString(),items:new Set()});
      materials.get(material.name).items.add(material);
    }
    for(const [name,index] of Object.entries(object.morphTargetDictionary||{})){
      if(!object.morphTargetInfluences||!Number.isInteger(index)||index<0||index>=object.morphTargetInfluences.length)continue;
      if(!morphs.has(name))morphs.set(name,[]);
      morphs.get(name).push({object,index});
    }
  });
  if(hairVariants&&groups.has('hair')){
    const available=groups.get('hair');groups.set('hair',new Map(hairVariants.filter(key=>available.has(key)).map(key=>[key,available.get(key)])));
  }
  const supported=tagged.some(x=>Object.hasOwn(SLOT_LABELS,x.slot));
  const defaults={slots:{},accessories:[],colors:{},morphs:{},expression:'neutral'};
  for(const slot of Object.keys(SLOT_LABELS)){
    const variants=groups.get(slot);if(!variants)continue;
    const selected=[...variants.values()].find(v=>v.records.some(r=>r.default));
    defaults.slots[slot]=selected?.variant??(OPTIONAL.has(slot)?null:variants.keys().next().value);
  }
  for(const variant of groups.get('acc')?.values()||[])if(variant.records.some(x=>x.default))defaults.accessories.push(variant.variant);
  for(const material of materials.values())defaults.colors[material.name]=material.default;
  for(const name of morphs.keys())if(!['HatBeanie','HatBucket'].includes(name))defaults.morphs[name]=0;
  let state=clone(defaults);
  function normalize(input){
    const next=clone(defaults),source=input&&typeof input==='object'?input:{};
    for(const slot of Object.keys(next.slots)){
      const choice=source.slots?.[slot];
      if(choice===null&&OPTIONAL.has(slot))next.slots[slot]=null;
      else if(typeof choice==='string'&&groups.get(slot)?.has(choice))next.slots[slot]=choice;
    }
    if(Array.isArray(source.accessories)){
      const available=groups.get('acc');next.accessories=[...new Set(source.accessories.filter(x=>typeof x==='string'&&available?.has(x)))];
      // Importing conflicting hats resolves deterministically to the last choice.
      const hats=next.accessories.filter(x=>HATS.has(x));
      if(hats.length>1)next.accessories=next.accessories.filter(x=>!HATS.has(x)||x===hats.at(-1));
    }
    for(const name of Object.keys(next.colors))if(typeof source.colors?.[name]==='string'&&HEX.test(source.colors[name]))next.colors[name]=source.colors[name].toLowerCase();
    for(const name of Object.keys(next.morphs)){
      const value=source.morphs?.[name];if(typeof value==='number'&&Number.isFinite(value))next.morphs[name]=Math.max(0,Math.min(1,value));
    }
    if(Object.hasOwn(EXPRESSION_PRESETS,source.expression))next.expression=source.expression;
    else if(source.expression==='custom')next.expression='custom';
    return next;
  }
  function apply(input){
    state=normalize(input);
    const hatSelected=state.accessories.some(x=>HATS.has(x));
    const fallback=groups.get('hair')?.get(state.slots.hair)?.records.find(r=>r.hatFallback)?.hatFallback;
    const visibleHair=hatSelected&&groups.get('hair')?.has(fallback)?fallback:state.slots.hair;
    const selected=tagged.filter(r=>r.always||r.slot==='body'||r.slot==='mouth'||(r.slot==='acc'?state.accessories.includes(r.variant):(r.slot==='hair'?visibleHair:state.slots[r.slot])===r.variant));
    const hiddenBody=new Set(selected.flatMap(r=>r.hides));
    for(const r of tagged)r.object.visible=selected.includes(r)&&!(r.slot==='body'&&hiddenBody.has(r.variant));
    for(const [name,material] of materials)for(const item of material.items)item.color.set(state.colors[name]);
    for(const [name,targets] of morphs){
      const value=name==='HatBeanie'?(state.accessories.includes('beanie')?1:0):name==='HatBucket'?(state.accessories.includes('buckethat')?1:0):state.morphs[name]??0;
      for(const target of targets)target.object.morphTargetInfluences[target.index]=value;
    }
    model.updateMatrixWorld(true);return snapshot();
  }
  function snapshot(){return clone(state);}
  function reset(){return apply(defaults);}
  function expression(name){
    if(!Object.hasOwn(EXPRESSION_PRESETS,name))return snapshot();
    const next=snapshot();next.expression=name;
    for(const key of Object.keys(next.morphs))next.morphs[key]=EXPRESSION_PRESETS[name][key]||0;
    return apply(next);
  }
  function render(container,onChange=()=>{}){
    const doc=container.ownerDocument||document;
    function element(tag,text,className){const e=doc.createElement(tag);if(text)e.textContent=text;if(className)e.className=className;return e;}
    function notify(){onChange(snapshot());}
    function choice(label,pressed,fn){const e=element('button',label);e.type='button';e.setAttribute('aria-pressed',String(pressed));e.addEventListener('click',()=>{fn();draw();notify();});return e;}
    function section(label){const e=element('section',null,'mk-section');e.append(element('h3',label));container.append(e);return e;}
    function draw(){
      const scroll=[];for(let parent=container;parent;parent=parent.parentElement)scroll.push([parent,parent.scrollTop,parent.scrollLeft]);
      container.replaceChildren();
      if(!supported){container.append(element('p','This upload does not include editable character options.'));return;}
      for(const [slot,label] of Object.entries(SLOT_LABELS)){
        const variants=groups.get(slot);if(!variants)continue;
        const row=section(label),buttons=element('div',null,'mk-options');row.append(buttons);
        if(OPTIONAL.has(slot))buttons.append(choice(slot==='hair'?'Bald':'None',state.slots[slot]===null,()=>{const next=snapshot();next.slots[slot]=null;apply(next);}));
        for(const variant of variants.values())buttons.append(choice(variant.label,state.slots[slot]===variant.variant,()=>{const next=snapshot();next.slots[slot]=variant.variant;apply(next);}));
        if(slot==='hair'&&variants.get(state.slots.hair)?.records.some(r=>r.hatFallback)&&state.accessories.some(x=>HATS.has(x)))row.append(element('p','V9 hair is used under hats for this experiment.'));
      }
      if(groups.has('acc')){
        const row=section('Accessories'),buttons=element('div',null,'mk-options');row.append(buttons);
        buttons.append(choice('None',state.accessories.length===0,()=>{const next=snapshot();next.accessories=[];apply(next);}));
        for(const variant of groups.get('acc').values())buttons.append(choice(variant.label,state.accessories.includes(variant.variant),()=>{
          const next=snapshot(),selected=next.accessories.includes(variant.variant);
          next.accessories=next.accessories.filter(x=>x!==variant.variant&&!(HATS.has(variant.variant)&&HATS.has(x)));
          if(!selected)next.accessories.push(variant.variant);apply(next);
        }));
      }
      if(morphs.size){
        const row=section('Expression'),buttons=element('div',null,'mk-options');row.append(buttons);
        for(const name of Object.keys(EXPRESSION_PRESETS)){const option=choice(EXPRESSION_LABELS[name],state.expression===name,()=>expression(name));option.dataset.expression=name;buttons.append(option);}
      }
      if(materials.size){
        const row=section('Colours'),grid=element('div',null,'mk-colors');row.append(grid);
        for(const material of materials.values()){
          const label=element('label',material.label,'mk-color'),input=element('input');input.type='color';input.value=state.colors[material.name];input.setAttribute('aria-label',material.label+' colour');
          input.addEventListener('input',()=>{const next=snapshot();next.colors[material.name]=input.value;apply(next);notify();});label.append(input);grid.append(label);
        }
      }
      const faceNames=[...morphs.keys()].filter(name=>!['HatBeanie','HatBucket'].includes(name));
      if(faceNames.length){
        const details=element('details',null,'mk-fine'),summary=element('summary','Fine-tune expression');details.append(summary);container.append(details);
        for(const name of faceNames){
          const label=element('label',name+' ','mk-morph'),input=element('input'),value=element('output',String(Math.round((state.morphs[name]||0)*100))+'%');input.type='range';input.min='0';input.max='1';input.step='.05';input.value=String(state.morphs[name]||0);input.setAttribute('aria-label',name);
          input.addEventListener('input',()=>{const next=snapshot();next.expression='custom';next.morphs[name]=Number(input.value);apply(next);value.textContent=Math.round(Number(input.value)*100)+'%';for(const b of container.querySelectorAll('[data-expression]'))b.setAttribute('aria-pressed','false');notify();});
          label.append(input,value);details.append(label);
        }
      }
      const resetButton=choice('Reset to exported defaults',false,()=>reset());resetButton.className='mk-reset';container.append(resetButton);
      for(const [parent,top,left]of scroll){parent.scrollTop=top;parent.scrollLeft=left;}
    }
    draw();return ()=>container.replaceChildren();
  }
  apply(defaults);
  return {supported,get state(){return snapshot();},slots:groups,defaults:clone(defaults),apply,reset,snapshot,expression,render};
}
