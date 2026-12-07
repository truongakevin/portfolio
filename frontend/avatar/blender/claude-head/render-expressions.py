"""Check that deformed head skin does not clip the preserved facial morphs."""
from pathlib import Path
fixture=Path(__file__).resolve().parents[1]/'claude-compare/render.py';text=fixture.read_text()
text=text.replace("[('front',0,0,(768,1152),'Idle'),('three',a.three_yaw,a.three_pitch,(768,1152),'Idle'),('back',180,0,(768,1152),'Idle'),('tpose',0,0,(1152,768),'TPose')]", "[('happy',0,0,(768,1152),'Idle'),('surprised',-25,0,(768,1152),'Idle')]")
text=text.replace(" if view not in a.views.split(','):continue", '')
needle="camd.ortho_scale=4.48415*(1.5 if view=='tpose' else 1);"
insert="""settings={'Happy':1,'Smile':.8}if view=='happy'else{'Wide':1,'Open':.65}
 for ob in mesh:
  if ob.data.shape_keys:
   for key in ob.data.shape_keys.key_blocks:
    if key.name!='Basis':key.value=settings.get(key.name,0)
 """
text=text.replace(needle,insert+needle);exec(compile(text,str(fixture),'exec'))
