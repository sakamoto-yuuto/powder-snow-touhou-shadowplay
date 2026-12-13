"""Search the hidden grip by elbow position and joint limits on the child rig."""
from stride import *
from scipy.spatial.transform import Rotation as Rot
a=poseq(read('medallion/acting/try4.npz'),'G')
F=read('medallion/grips.npz')
s=1;t='.L'
H=np.array([-2.,-8.5,88.7])
opts=np.mgrid[62:119:4,-33:5:4,23.5:26.1:1,56:65:2,-160:181:10].reshape(5,-1).T
tilt,ang,px,pz,swivel=opts.T
M=rz(-90)@rx(tilt)@ry(-ang)
W=M@F['Gr']
P=xyz(px,.1,pz)+mv(M,F['Gp'])
pole=xyz(0,-1,.01)
la,lb=a.length[7:9];dirn=unit(P-H);d=norm(P-H)
along=(d*d+la*la-lb*lb)/(2*d)
side=unit(pole-dirn*dot(dirn,pole)[:,None])
elbow=H+dirn*along[:,None]+mv(matrix(dirn*swivel[:,None]),side)*np.sqrt(np.maximum(0,la**2-along**2))[:,None]
v=elbow-H;w=P-elbow;hinge=unit(np.cross(w,v))
upper=aim(v,hinge);fore=aim(w,hinge)
Q=tr(fore)@W@a.rel[9].T
twist=np.degrees(np.arctan2(Q[:,0,2]-Q[:,2,0],Q[:,0,0]+Q[:,2,2]))
fore=fore@ry(np.clip(twist*.92,-146,146))
u=rotvec(tr(a.w('clav.L')[500]@a.rel[7])@upper)
f=rotvec(tr(upper@a.rel[8])@fore)
wr=rotvec(tr(fore@a.rel[9])@W)
score=np.maximum(0,abs(twist)-82)*.87+norm(wr)*.69+norm(u)*.29+abs(elbow[:,0]-13)*3.+abs(elbow[:,1]+17)*1.6+abs(P[:,0]-19)*2.1+np.maximum(0,d-31.5)*15+np.maximum(0,-elbow[:,1]-18)*2
ix=np.argsort(score)
for j in ix[::22][:14]:
 print(round(score[j],1),opts[j],round(d[j],1),np.round(P[j],1),np.round(elbow[j],1),round(twist[j]),u[j].round(),f[j].round(),wr[j].round())
