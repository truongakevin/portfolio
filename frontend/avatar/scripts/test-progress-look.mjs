import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveRevisionLook,updateColorOverrides,savedLookWithModelColors} from '../src/progress-look.js';

const v6={slots:{hair:'messy',outer:'hoodie'},accessories:[],colors:{MK_Hair:'#110c0a',MK_Skin:'#f7b787'},morphs:{Smile:0},expression:'neutral'};
const v7={...v6,colors:{MK_Hair:'#2c2928',MK_Skin:'#f6ad8b'}};

test('untouched palette follows automatic revision update and cached return',()=>{
  let state=resolveRevisionLook(null,v6,{});
  assert.deepEqual(state.colors,v6.colors);
  state=resolveRevisionLook(state,v7,{});
  assert.deepEqual(state.colors,v7.colors);
  state=resolveRevisionLook(state,v6,{});
  assert.deepEqual(state.colors,v6.colors);
});

test('one custom color survives revision changes while untouched colors follow the model',()=>{
  const previous=resolveRevisionLook(null,v6,{});
  const changed={...previous,colors:{...previous.colors,MK_Skin:'#aa7788'},slots:{hair:'crop',outer:'hoodie'},morphs:{Smile:.8},expression:'custom'};
  const overrides=updateColorOverrides({},previous,changed,v6);
  assert.deepEqual(overrides,{MK_Skin:'#aa7788'});
  const next=resolveRevisionLook(changed,v7,overrides);
  assert.equal(next.colors.MK_Hair,v7.colors.MK_Hair);
  assert.equal(next.colors.MK_Skin,'#aa7788');
  assert.equal(next.slots.hair,'crop');
  assert.equal(next.morphs.Smile,.8);
  const cached=resolveRevisionLook(next,v6,overrides);
  assert.equal(cached.colors.MK_Hair,v6.colors.MK_Hair);
  assert.equal(cached.colors.MK_Skin,'#aa7788');
});

test('saved explicit palette remains deliberate even when it equals an older export',()=>{
  const saved=structuredClone(v6),overrides={...saved.colors};
  const next=resolveRevisionLook(saved,v7,overrides);
  assert.deepEqual(next.colors,v6.colors);
  // Passive UI rendering must not turn saved explicit colors into inferred defaults.
  assert.deepEqual(updateColorOverrides(overrides,next,next,v7),overrides);
});

test('Model colors keeps outfit/expression, persists a sparse saved palette and follows later revisions',()=>{
  const saved={...structuredClone(v6),slots:{hair:'crop',outer:null},accessories:['glasses'],morphs:{Smile:.7},expression:'happy'};
  const persisted=savedLookWithModelColors(saved);
  assert.deepEqual(persisted.colors,{});
  assert.deepEqual(persisted.slots,saved.slots);
  assert.deepEqual(persisted.accessories,['glasses']);
  assert.deepEqual(persisted.morphs,{Smile:.7});
  assert.equal(persisted.expression,'happy');
  assert.deepEqual(saved.colors,v6.colors,'the existing saved object is not mutated');
  const reloaded=resolveRevisionLook(persisted,v7,persisted.colors);
  assert.deepEqual(reloaded.colors,v7.colors);
  assert.deepEqual(reloaded.slots,saved.slots);
  assert.equal(savedLookWithModelColors(null),null);
});

test('returning a changed color to the current export removes its override',()=>{
  const previous={...v7,colors:{...v7.colors,MK_Skin:'#aa7788'}};
  assert.deepEqual(updateColorOverrides({MK_Skin:'#aa7788'},previous,v7,v7),{});
});
