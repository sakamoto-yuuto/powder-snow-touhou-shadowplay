"""Sweep viable phase and elbow follow-through under the actual string constraint."""
from stride import *
from acting import lag
q=read('medallion/acting/try4.npz')
a=poseq(q,'B')
i0=2118;i1=2198
times=T[i0:i1]
def wristcurve(amount,sigma,delay):
    y=a.w('clav.R')[i0:i1]
    pt=a.p('clav.R')[i0:i1]
    for node,j,blur in [('upper_arm.R',14,sigma),('forearm.R',15,sigma+.16),('hand.R',16,.9*sigma)]:
        m=a[node][i0:i1].copy()
        if j==15:m=rx(amount*curve(441.84,0,442.12,-9,442.29,-14,442.41,-10,442.495,-1,442.55,0,t=times))@m
        filtered=Rot.from_matrix(smooth(m,blur)).as_matrix()
        # The wrist arrives after the shoulder. Give the overhand arc some air.
        delayed=Rot.from_matrix(lag(filtered,delay/60)).as_matrix()
        m=blend(m,blend(filtered,delayed,ease(442.10,442.44,times)),ease(441.72,442.12,times))
        pt=pt+mv(y,a.delta[j])
        y=y@a.rel[j]@m
    return pt+mv(y,np.array([.98,5.84,-.08]))
params=np.mgrid[-.5:1.2:.10,.55:1.61:.17,.0:1.9:.18].reshape(3,-1).T
hands=np.array([wristcurve(*z) for z in params])
centre=a.p('head')+a.w('head')[:,:,1]*7
release=2192-i0
from contact import paper
a.twist=a.weight=np.zeros(N)
p=paper(a,a)[0][i0:i1]
v=np.broadcast_to(np.array([2.,0.,-49.]),(len(params),3)).copy()
history=np.broadcast_to(p,hands.shape).copy()
for j in range(1,len(p)):
    pin=hands[:,j-1]
    now=history[:,j-1].copy()
    for k in range(4):
        pin=hands[:,j-1]+(hands[:,j]-hands[:,j-1])*((k+1)*.25)
        prior=now.copy()
        v[:,2]-=981/240
        now+=v/240
        if j<=release:
            d=now-pin
            now=pin+d*np.minimum(1,23.95/np.maximum(1e-8,norm(d)))[:,None]
        v=(now-prior)*240*(.998 if j<=release else .9996)
    history[:,j]=now
i=release
quiet=slice(i-18,i+1)
length=norm(history[:,quiet]-hands[:,quiet]).min(1)
gap=norm(history[:,i+1]-hands[:,i+1])
height=history[:,i,2]
flight=history[:,i+1]-history[:,i]
clear=norm(history[:,quiet]-centre[i0:i1][None,quiet]).min(1)
loss=np.maximum(0.,21.5-length)*10+np.maximum(0,28.-clear)*5+abs(history[:,i,1])*.32+abs(height-126)*.42+abs(flight[:,2]+4)*1.2+abs(flight[:,0]-19)*.68+abs(flight[:,1]-4)*.3+abs(params[:,0]-.52)*4+abs(params[:,1]-1.24)*2
for j in np.argsort(loss)[:12]:
    print(params[j].round(2),round(loss[j],2),'rope',length[j].round(1),'release',history[j,i].round(1),'1f',flight[j].round(1),'gap',gap[j].round(1),'head',clear[j].round(1))
