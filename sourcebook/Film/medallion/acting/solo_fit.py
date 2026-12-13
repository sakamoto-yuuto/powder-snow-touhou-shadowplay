from stride import *
from grip import diskdist
rng=np.random.default_rng(321)
a=Rig('G')
F=read('medallion/grips.npz')
s=-1
ref=np.diag([s,1.,1.])
H=np.array([-3.0,8.5,88.3])
ix=130000
opts=rng.uniform([-86,2,-69,5,14,44,-2],[-6,80,64,19,26,57,85],(ix,7))
yaw,tilt,ang,px,py,pz,swiv=opts.T
R=rz(yaw)@rx(tilt);rot=R@ry(ang)
p=xyz(px,py,pz)
w=p+mv(rot,ref@F['Gp'])
axis=rot@ref@F['Gr']@ref
keep=(norm(w-H)<34.9)&(w[:,1]>=12)&(w[:,1]<20)&(w[:,0]>=5)&(w[:,0]<16.5)&(w[:,2]>56)
R,rot,p,w,axis,opts=[v[keep] for v in (R,rot,p,w,axis,opts)]
swiv=opts[:,-1]
la,lb=a.length[14:16]
d=norm(w-H)
along=(la*la+d*d-lb*lb)/(2*d)
ray=unit(w-H)
side=mv(matrix(ray*swiv[:,None]),np.array([0,1,0]))
side=unit(side-ray*dot(ray,side)[:,None])
elbow=H+ray*along[:,None]+np.sqrt(np.maximum(0,la*la-along*along))[:,None]*side
v=elbow-H;u=w-elbow
hinge=unit(np.cross(u,v));upper=aim(v,hinge);fore=aim(u,hinge)
offset=tr(fore)@axis@tr(a.rel[16])
twist=np.degrees(np.arctan2(offset[:,0,2]-offset[:,2,0],offset[:,0,0]+offset[:,2,2]))
fore=fore@ry(twist*.92)
sw=norm(rotvec(tr(rz(-90)@a.R[14])@upper))
wr=norm(rotvec(tr(fore@a.rel[16])@axis))
ts=np.linspace(0,2*np.pi,33)
pts=xyz(np.sin(ts)*8.4,0.,np.cos(ts)*8.4)@tr(R)+p[:,None]
dist=norm(pts[:,:,:2])-np.clip(16.6-.45*(pts[:,:,2]-54),10.,22.)
gap=dist.min(1)
score=norm(w-[10,17,62])*3+norm(elbow-[11,15,78])*3+norm(p-[10,20,49])*1.2+np.maximum(0,1.5-gap)*28+np.maximum(0,d-32.5)*14
score+=sw*.25+wr*.34+np.maximum(0,wr-25)*1.2+np.maximum(0,sw-68)*1.3+np.maximum(0,abs(twist)-85)*1.4+np.maximum(0,14-elbow[:,1])*9
for i in np.argsort(score)[::17][:12]:
 print(round(score[i],1),opts[i].round(1),'goal',w[i].round(1),'elbow',elbow[i].round(1),'angles',np.round([sw[i],twist[i],wr[i],d[i],gap[i]],1))
