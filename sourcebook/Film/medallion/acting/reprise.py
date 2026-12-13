"""Second performance pass. Keep the approved steps, shot timing, transfer and release."""
from contact import *
from clearance import log,scene
from grip import diskdist
from scipy.spatial import cKDTree
import os
source=read('medallion/acting/Q.npz')

def boy(out):
    a=poseq(source,'B')
    p=source['medal'][:,:3,3].astype(float)
    M=source['medal'][:,:3,:3].astype(float)
    F=read('medallion/grips.npz')
    for s,t in sides:
        reach=pulse(432.67-.07*s,433.29-.035*s,433.80-.046*s)
        a['clav'+t]=pose(2.6*reach,0,s*4.2*reach)@a['clav'+t]
    a.solve()
    for s,t in sides:
        H='hand'+t; A='upper_arm'+t; E='forearm'+t
        target=a.p(H).copy(); axis=a.w(H).copy()
        ref=np.diag([s,1.,1.])
        fitted=read('medallion/acting/receive.npz')
        fitted=dict(fitted,Bp=ry(4.4)@fitted['Bp'],Br=ry(4.4)@fitted['Br'])
        angular=axis@ref@F['Br'].T
        regrip=gate(433.35,433.73,434.41,435.28)*(1. if s>0 else 0.)
        target+=mv(angular,fitted['Bp']-F['Bp'])*regrip[:,None]
        axis=blend(axis,angular@fitted['Br']@ref,regrip)
        start=432.78-.07*s; end=433.91-.046*s
        # From the shoulder through the elbow. Bring the curled fingers up
        # before the palm turns, then snuggle the pads into the paper edge.
        rest=[np.broadcast_to(a[n][round((start-406)*60)].copy(),(N,3,3)) for n in [A,E,H]]
        atgrip=round((end-406)*60)
        ready=[a[n][atgrip].copy() for n in [A,E,H]]
        early=curve(start-.17,0,start,1,end-.125,1,end,0)
        u=curve(start,0,start+.33,.27,end-.27,.8,end,1.)
        v=curve(start,0,start+.31,.19,end-.18,.90,end,1.)
        w=curve(start+.09,0,start+.49,.17,end-.23,.63,end,1.)
        a[A]=blend(a[A],blend(rest[0],ready[0],u)@pose(-3.9*reach,0,s*2.8*reach),early)
        a[E]=blend(a[E],blend(rest[1],ready[1],v),early)
        a[H]=blend(a[H],blend(rest[2],ready[2],w),early)
        # A smaller elbow orbit around the reach axis keeps the wrist neutral
        # at the exact original paper contact position.
        a.solve(20)
        new=gate(end-.19,end+.074,434.38,434.88)
        late=ease(end-.195,end-.047)
        goal=mix(a.p(H),target,late)
        axis=blend(a.w(H),axis,late)
        h=a.p(A)
        ray=unit(goal-h)
        def planar(x):
            return unit(x-ray*dot(x,ray)[:,None])
        pole=mix(planar(a.p(E)-h),planar(-axis[:,:,1]),new*.42)
        margin=curve(433.27,0,433.67,.39,433.84,.94,434.08,1.,434.43,.9,434.72,.29,434.93,0.)
        pole+=xyz(0.,s*(.45 if s>0 else .18)*margin,0.)
        clear=curve(end-.54,0,end-.265,1.95,end-.118,1.32,end-.059,.95,end+.007,0)
        goal+=mv(M,xyz(-s*clear,-.28*clear,-.78*clear))
        a.ik(s,goal,pole,axis,gate(end-.62,end-.50,435.31,435.49))
        a.solve(20)
        j=a.index['thumb.01'+t]
        curl=a.q[:,j:j+15]
        closed=round((432.42-406)*60)
        close=round((433.63-.037*s-406)*60)
        for digit in range(5):
            seg=slice(digit*3,digit*3+3)
            t0=433.12-.05*s+.017*digit
            t1=end-.080-.015*digit
            closed_q=curl[closed,seg].copy()
            if digit>0:
                closed_q=matrix(rotvec(closed_q)*(.50+.036*digit))
                closed_q[0]=closed_q[0]@rx(1.2+digit*.68)
            ahead=blend(np.broadcast_to(closed_q,(N,3,3,3)),curl[close,seg],ease(t0,t1-.04))
            curled=blend(curl[:,seg],ahead,gate(start-.24,start+.08,t1-.09,t1))
            curl[:,seg]=curled
        curl[:]=blend(curl,curl@tr(F['B'+t[1]])@fitted['B'+t[1]],regrip)
        a.solve()
    out['b']=source['b'].copy()
    q=quat(a.q)
    sub=(T>=432.25)&(T<=435.5)
    ix=np.ix_(sub,np.r_[6:10,13:17,27:42,43:58])
    out['b'][ix]=q[ix]

def girl(out):
    a=poseq(source,'G')
    F=read('medallion/acting/hidden.npz')
    p=source['medal'][:,:3,3].astype(float)
    M=source['medal'][:,:3,:3].astype(float)
    # Let the bowed paper rest almost vertically, close to the backs of
    # the fingers. Splayed elbows carry the paper clear of the ribbon at the waist.
    hidden=1.-ease(421.14,425.39)
    tilt=curve(406,9,407.27,14,409.48,8,410.72,13,413.5,9,415.9,14,416.93,10,418.71,16,420.53,10,422,11)
    tilt+=lag(a.loc[:,2],.097)*1.85+1.1*swing(.77)
    d=curve(406,19.4,408.4,19.8,410.61,19.1,412.3,19.6,415.9,19.3,417.8,19.5,419.29,19.1,420.39,17.8,421.45,19.3)
    z=curve(406,55.5,407.6,53.7,409.75,55.7,410.53,54.3,412.47,53.7,414.28,55.1,415.67,53.86,416.42,54.6,417.58,55.5,419.57,53.6,420.4,58.4,421.28,54.7)
    carried=a.loc+xyz(d+.55*swing(.41),.42*swing(.9)+.55*swing(.4),z+.54*swing(.77))
    old=1-hidden
    R=blend(rz(-90+2.8*swing(.53))@rx(tilt)@ry(2.6*swing(.41)),M,old)
    pos=mix(carried,p,old)
    pos[:,0]+=1.3*pulse(421.11,423.07,425.39)
    change=T<425.4
    for key in ['cord','cord_verts']:
        v=source[key].astype(float)
        out[key][change]=(((v-p[:,None])@M)@tr(R)+pos[:,None])[change]
    out['medal'][change]=M4(pos,R)[change]
    for s,t in sides:
        ref=np.diag([s,1.,1.])
        rel=curve(406,-13,407.6,-17,408.84,-11,410.8,-15,413,-18,414.41,-14,416.06,-17,418.22,-12,419.5,-16,420.41,-11,421.43,-16)
        rel+=s*(1.3*swing(.57)+1.4*swing(.93))
        angle=ry(-s*rel)
        A='upper_arm'+t;E='forearm'+t;H='hand'+t
        hand=mv(angle,ref@F['Gp'])
        wrist=angle@ref@F['Gr']@ref
        # Shift the hands separately behind her, leaving the opposite hand
        # supported, before bringing the paper around the waist.
        when=423.23+s*.61
        flip=ease(when-.48,when+.47)
        clearance=1.78*pulse(when-.52,when,when+.46)
        kept=mv(tr(M),a.p(H)-p)
        goal=pos+mv(R,mix(hand,kept,flip)+xyz(s*clearance,0.,.9*clearance))
        axis=R@blend(wrist,tr(M)@a.w(H),flip)
        j=a.index['thumb.01'+t]
        fingers=a.q[:,j:j+15]
        free=np.broadcast_to(F['G'+t[1]],fingers.shape).copy()
        soft=4.2*swing(.66,.25*s)+3.88*swing(.37)+4.
        for c in [9,12,13,14]:
            free[:,c]=free[:,c]@rx(lag(soft,.012*(c-10))*(.24 if c==9 else .72))
        fingers[:]=blend(free,fingers,flip)
        forward=unit(goal-a.p(A))
        bend=curve(406,16,408.3,12,410,20,411.71,18,413.27,11,415,20,416.3,14,418.67,19,419.5,9,420.42,14,422,18)
        bend+=s*(3.5*swing(.78)+3.3*swing(.41))
        pole=mv(matrix(-s*bend[:,None]*forward),np.array([0.,-s,0.]))
        h=a.p(A);e=a.p(E)
        pole=mix(pole,unit((e-h)-forward*dot(e-h,forward)[:,None]),old)
        a.ik(s,goal,pole,axis,1.-ease(425.39,425.73))
        a.solve()
        sub=T<420.71
        elbow=a.p(E)-a.loc
        print('G',t,'wrist deg, elbow z, elbow x, wrist x, reach',*[np.percentile(z[sub],[0,50,100]).round(1) for z in (norm(rotvec(a[H])),elbow[:,2],elbow[:,0],(a.p(H)-a.loc)[:,0],norm(goal-h))])
    q=quat(a.q)
    ix=np.ix_(T<425.75,np.r_[7:10,14:17,27:42,43:58])
    out['g'][ix]=q[ix]

def brief(out):
    layer,a=scene(out,'B')
    p=out['medal'][:,:3,3];R=out['medal'][:,:3,:3]
    for s,t in sides:
        hand=layer(('Hand'+t+'.Skin',),3)
        w=norm(rotvec(a['hand'+t]))
        e=a.p('forearm'+t)
        v=norm(rotvec(a['forearm'+t]))
        speed=norm(rotvec(tr(a.q[:-1])@a.q[1:]))
        print('B',t,'s / wrist / forearm / elbow xyz / disk / cord')
        for i in np.arange(round((433.52-406)*60),round((434.00-406)*60),1):
            h=hand(i)
            print(round(T[i],3),round(w[i],1),round(v[i],1),e[i].round(1),diskdist((h-p[i])@R[i]).min().round(3),cKDTree(h).query(out['cord'][i])[0].min().round(3))
    peak=np.max(speed[(T[:-1]>=432.3)&(T[:-1]<434.9)],axis=1)
    print('peak',peak.max(),T[round((432.3-406)*60)+np.argmax(peak)])

def generate2(name):
    assert name not in ('Q.npz','try2.npz','try4.npz')
    log(f'CPU PID {os.getpid()} {sys.executable} {" ".join(sys.argv)}，检验肩腕，勿停。')
    out={k:v.copy() for k,v in source.items()}
    boy(out)
    girl(out)
    brief(out)
    np.savez(here/name,**out)
    log(f'PID {os.getpid()} 写出 {here/name}，下一步核实接触。')
if __name__=='__main__':generate2(sys.argv[1])
