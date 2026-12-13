import numpy as np
from math import pi
X,Y,Z=np.eye(3)
HIP=.90
# rest pivots in metres. world Blender Z up; face -Y
P={'Root':[0,0,HIP],'Waist':[0,0,1.048],'Chest':[0,0,1.234],'Neck':[0,0,1.405],'Head':[0,-.015,1.528],'Hair1':[0,.072,1.51],'Hair2':[0,.086,1.324],'Hair3':[0,.094,1.15]}
for sn,s in [('L',1),('R',-1)]:
 for name,x,y,z in [('Arm',.17,0,1.35),('Fore',.445,0,1.35),('Palm',.696,0,1.35),('Leg',.09,0,.9),('Shin',.09,0,.49),('Foot',.09,0,.083)]:
  P[name+sn]=[x*s,y,z]
P['Grip']=P['PalmR']
for j in range(12):P['Gore%02d'%j]=[0,0,1.015]
P['Jaw']=[0,-.031,1.485]
P={k:np.array(v,float) for k,v in P.items()};order=list(P)
