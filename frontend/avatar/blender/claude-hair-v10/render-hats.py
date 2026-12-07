"""Render a selected hat against the frozen haired-model camera fixture.
Set AVATAR_REVIEW_HAT to beanie or buckethat; no model bytes are changed.
"""
from pathlib import Path
import os
hat=os.environ['AVATAR_REVIEW_HAT'];assert hat in ['beanie','buckethat']
p=Path(__file__).resolve().parents[1]/'claude-compare/render.py';text=p.read_text()
text=text.replace("lo,hi=bounds();sc=3.997/(hi[2]-lo[2]);", "measured_lo,measured_hi=bounds();lo=[-0.24845729768276215,-0.20985595881938934,-0.0006091700633987784];hi=[0.2585475444793701,0.22681249678134918,0.9853580594062805];sc=4.0538872698130755;")
insert="""for ob in mesh:
 if ob.get('mk_slot')=='acc' and ob.get('mk_variant')==HAT:ob.hide_render=False
 if ob.data.shape_keys:
  for key in ob.data.shape_keys.key_blocks:
   if key.name in ['HatBeanie','HatBucket']:key.value=int(key.name==('HatBeanie'if HAT=='beanie'else'HatBucket'))
""".replace('HAT',repr(hat))
text=text.replace("rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')",insert+"rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')")
exec(compile(text,str(p),'exec'))
