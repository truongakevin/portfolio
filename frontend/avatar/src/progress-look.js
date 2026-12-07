// Exported palettes belong to each revision; only deliberate color changes travel.
const copy=value=>JSON.parse(JSON.stringify(value));
export function resolveRevisionLook(state,defaults,colorOverrides={}){
  return {...copy(state||defaults),colors:{...defaults.colors,...colorOverrides}};
}
export function updateColorOverrides(overrides,previous,next,defaults){
  const result={...overrides};
  for(const [name,color] of Object.entries(next.colors||{})){
    if(color===previous?.colors?.[name])continue;
    if(color===defaults.colors[name])delete result[name];else result[name]=color;
  }
  return result;
}
export function savedLookWithModelColors(saved){
  return saved?{...copy(saved),colors:{}}:null;
}
