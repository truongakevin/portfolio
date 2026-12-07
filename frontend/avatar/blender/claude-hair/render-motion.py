"""Render with version4 normalization frozen, even when hair bounds change."""
from pathlib import Path
fixture=Path(__file__).resolve().parents[1]/'claude-compare/render.py'
text=fixture.read_text()
text=text.replace("lo,hi=bounds();sc=3.997/(hi[2]-lo[2]);", "measured_lo,measured_hi=bounds();lo=[-0.24845729768276215,-0.20985595881938934,-0.0006091700633987784];hi=[0.2585475444793701,0.22681249678134918,0.9853580594062805];sc=4.0538872698130755;")
text=text.replace("[('front',0,0,(768,1152),'Idle'),('three',a.three_yaw,a.three_pitch,(768,1152),'Idle'),('back',180,0,(768,1152),'Idle'),('tpose',0,0,(1152,768),'TPose')]", "[('walk',-25,0,(768,1152),'Walk'),('wave',-25,0,(768,1152),'Wave'),('dance',-25,0,(768,1152),'Dance')]")
text=text.replace(" if view not in a.views.split(','):continue",'')
text=text.replace("rig.animation_data.action=bpy.data.actions[act+'_MK_Rig'];s.frame_set(0);","rig.animation_data.action=bpy.data.actions[act+'_MK_Rig'];s.frame_set(12);")
exec(compile(text,str(fixture),'exec'))
