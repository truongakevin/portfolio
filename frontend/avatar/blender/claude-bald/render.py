"""Render with version4 normalization frozen, even when hair bounds change."""
from pathlib import Path
fixture=Path(__file__).resolve().parents[1]/'claude-compare/render.py'
text=fixture.read_text()
text=text.replace("lo,hi=bounds();sc=3.997/(hi[2]-lo[2]);", "measured_lo,measured_hi=bounds();lo=[-0.24845729768276215,-0.20985595881938934,-0.0006091700633987784];hi=[0.2585475444793701,0.22681249678134918,0.9853580594062805];sc=4.0538872698130755;")
text=text.replace("rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')", "for o in mesh:\n if o.get('mk_slot')=='hair':o.hide_render=True\nrig=next(o for o in bpy.data.objects if o.type=='ARMATURE')")
text=text.replace("'render':'Cycles16, transparent, Standard color management'", "'render':'Cycles16, transparent, Standard color management','hair':'All hair-slot meshes hidden. Original GLB geometry and materials untouched. World normalization frozen to the haired model.'")
exec(compile(text,str(fixture),'exec'))
