// What is being worn right now, remembered so minime's "Pull from Avatar" can
// copy it. Only outfit, face and color choices; nothing else is shared.
export const WORN_KEY='kevin-avatar-worn-look-v1';
export const MINIME='https://personal.kevinatruong.com';

export function rememberWorn(state,colors,storage=globalThis.localStorage){
  try{
    const {slots,accessories,morphs}=state;
    storage.setItem(WORN_KEY,JSON.stringify({slots,accessories,morphs,colors}));
  }catch{}
}

// Opened by minime as /avatar/#share-look: hand the look to that window only.
export function shareWorn({fallbackKey,page=globalThis,storage}={}){
  if(page.location?.hash!=='#share-look'||!page.opener)return false;
  let look=null;
  try{
    const saved=storage||page.localStorage;
    const found=JSON.parse(saved.getItem(WORN_KEY)||saved.getItem(fallbackKey));
    if(found?.slots)look={slots:found.slots,accessories:found.accessories||[],colors:found.colors||{},morphs:found.morphs||{}};
  }catch{}
  page.opener.postMessage({type:'minime-look',look},MINIME);
  page.close();
  return true;
}
