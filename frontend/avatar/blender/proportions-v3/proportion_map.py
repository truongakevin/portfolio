import math
import numpy as np
from mathutils import Vector

def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)

def map_point(p):
 x,y,z=p;ax=abs(x);sign=1 if x>0 else (-1 if x<0 else 0)
 # Rest arm-axis shortening and modest sleeve radial reduction, separate from torso.
 arm=smooth(.48,.80,ax)*smooth(1.80,1.98,z)*(1-smooth(2.48,2.62,z))
 x-=sign*(.19*min(max(0,ax-.49),1.11)+.12*max(0,ax-1.60))*arm
 y=.20+(y-.20)*(1-.06*arm)
 z=2.23+(z-2.23)*(1-.06*arm)
 # Taper only upper torso/shoulder mass; lower jacket/hem stays its source width.
 torso=(1-smooth(.52,.76,ax))*smooth(1.55,2.05,z)*(1-smooth(2.30,2.52,z))
 x*=1-.12*torso
 # Shoe width, with fade above the shoe to retain the maximum trouser balloon.
 foot=(1-smooth(.46,.64,z))*(1 if z<.30 else smooth(.02,.12,ax))
 x=sign*.32+(x-sign*.32)*(1-.12*foot)
 y=-.06+(y+.06)*(1-.06*foot)
 # Ground/crown fixed. Head +4%, longer jacket, lower cuff and smaller exposed footwear.
 z=float(np.interp(z,[0,.22,.44,1.28,2.46,4.02],[0,.19,.30,1.18,2.40,4.02]))
 return Vector((x,y,z))
