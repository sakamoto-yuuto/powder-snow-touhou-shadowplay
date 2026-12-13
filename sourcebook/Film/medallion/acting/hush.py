"""Find a relaxed rear grip close to the waist bow."""
from stride import *
F=read('medallion/acting/hidden.npz')
a=Rig('G')
ref=np.diag([1.,1.,1.])
orig=read('medallion/acting/Q.npz')
i=round((414.9-406)*60)
a=poseq(orig,'G')
H=a.p('upper_arm.L')[i]-a.loc[i]
opts=np.mgrid[-24:55:3,-23:29:4,17:23:1,52:63:2,-86:91:6].reshape(5,-1).T
tilt,ang,px,pz,swivel=opts.T
keep=(px-np.abs(np.sin(np.radians(tilt)))*9.3)>13.1-.26*(pz-62)
opts=opts[keep];tilt,ang,px,pz,swivel=opts.T
M=rz(-90)@rx(tilt)@ry(-ang)
W=M@F['Gr']
P=xyz(px,.1,pz)+mv(M,F['Gp'])
pole=xyz(0,-1,.01)
la,lb=a.length[7:9];dirn=unit(P-H);d=norm(P-H)
along=(d*d+la*la-lb*lb)/(2*d)
side=unit(pole-dirn*dot(dirn,pole)[:,None])
elbow=H+dirn*along[:,None]+mv(matrix(dirn*swivel[:,None]),side)*np.sqrt(np.maximum(.5,la**2-along**2))[:,None]
v=elbow-H;w=P-elbow;hinge=unit(np.cross(w,v))
upper=aim(v,hinge);fore=aim(w,hinge)
Q=tr(fore)@W@a.rel[9].T
twist=np.degrees(np.arctan2(Q[:,0,2]-Q[:,2,0],Q[:,0,0]+Q[:,2,2]))
fore=fore@ry(np.clip(twist*.92,-146,146))
u=rotvec(tr(a.w('clav.L')[i]@a.rel[7])@upper)
f=rotvec(tr(upper@a.rel[8])@fore)
wr=rotvec(tr(fore@a.rel[9])@W)
score=np.maximum(0,abs(twist)-84)*.87+norm(wr)*.50+norm(u)*.33+abs(elbow[:,0]-12)*1.9+abs(elbow[:,1]+15)*1.6+abs(P[:,0]-15)*2.1+np.maximum(0,d-30.0)*15+np.maximum(0,-elbow[:,1]-18)*2
score+=np.maximum(0,elbow[:,2]-76)*3.0+np.maximum(0,norm(wr)-33)*2+np.maximum(0,norm(u)-85)*3+np.maximum(0,P[:,1]+7.5)*12
for bucket in np.arange(-24,55,6):
 ix=np.argsort(np.where((tilt>=bucket)&(tilt<(bucket+12)),score,1e5))
 for j in ix[:1]:
    print(round(score[j],1),opts[j],round(d[j],1),np.round(P[j],1),np.round(elbow[j],1),round(twist[j]),u[j].round(),f[j].round(),wr[j].round())
