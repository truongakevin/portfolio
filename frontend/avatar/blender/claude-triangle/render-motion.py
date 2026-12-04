"""Render unchanged exported clips on a reshaped candidate for visual review.
Blender --background --python render-motion.py -- --model FILE --output DIRECTORY
"""
import sys
from pathlib import Path
# Reuse the fixture to load defaults, hide variants, set lights and frozen camera.
fixture=Path(__file__).resolve().parents[1]/'claude-compare/render.py'
text=fixture.read_text()
text=text.replace("[('front',0,0,(768,1152),'Idle'),('three',a.three_yaw,a.three_pitch,(768,1152),'Idle'),('back',180,0,(768,1152),'Idle'),('tpose',0,0,(1152,768),'TPose')]", "[('walk',-25,0,(768,1152),'Walk'),('wave',-25,0,(768,1152),'Wave'),('dance',-25,0,(768,1152),'Dance')]")
text=text.replace(" if view not in a.views.split(','):continue", "")
text=text.replace("rig.animation_data.action=bpy.data.actions[act+'_MK_Rig'];s.frame_set(0);", "rig.animation_data.action=bpy.data.actions[act+'_MK_Rig'];s.frame_set(12);")
exec(compile(text,str(fixture),'exec'))
