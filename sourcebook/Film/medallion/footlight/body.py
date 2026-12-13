"""Weight transfer, pole and two-link reconstructions for girl's summer rig."""
from swing import *
from scipy.optimize import lsq_linear

def rounded(k,l,j,a,target,gap,seq):
    # The ankle can change altitude slightly while in the air; once the foot is supporting,
    # not a single vertex may move.  Solve for a minimum-acceleration knee path inside this
    # vertical envelope. The mapping is monotone, so its exact inverse recovers the ankle.
    lengths=a.length[[k,l]];aa,bb=lengths
    hip=a.pos[:,k]
    d2=((target[:,:2]-hip[:,:2])**2).sum(1)
    def bend(h):
        return np.rad2deg(np.arccos(np.clip((d2+(target[:,2]+h-hip[:,2])**2-aa*aa-bb*bb)/(2.*aa*bb),-1.,1.)))
    nominal=bend(0.)
    bounds=np.minimum(.58,gap[:,j]*.68)
    lower=bend(-bounds*.69);upper=bend(bounds)
    out=target.copy()
    for e in seq:
        if e.j!=j:continue
        sl=slice(ind(e.start)-4,ind(e.land)+5)
        u=nominal[sl];active=(upper-lower)[sl]>.02
        if not active.any():continue
        eye=np.eye(len(u));M=np.vstack([eye,np.diff(eye,2,axis=0)*4.7,np.diff(eye,3,axis=0)*3.8])
        b=np.zeros(len(M));b[:len(u)]=u;b-=M[:,~active]@u[~active]
        sol=lsq_linear(M[:,active],b,bounds=(lower[sl][active],upper[sl][active]),method='bvls',tol=1.e-8).x
        dh=hip[sl,2][active]-np.sqrt(np.maximum(0,aa*aa+bb*bb+2*aa*bb*np.cos(np.deg2rad(sol))-d2[sl][active]))
        out[sl,2][active]=dh
    return out
bones=[0,1,10,11,12,17,18,19]
def candidate():
    old=Q();a=calc(old)
    seq=stations();stage=landmarks(seq)
    x,r,gap,pitch=footprints(seq)
    oldpos=a.pos[:,[12,19]].copy()
    wt=window(411.18,412.125,419.277,419.815)
    travel=window(413.315,413.898,417.764,418.334)
    times=[411.0,412.24,412.82,413.31,413.556]+[e.land for e in seq[:-1]]+[418.265,418.466,418.90,419.16,419.47,419.93]
    values=[224.6,224.45,225.78,224.46,222.40]+[.5*(e.B[0]+e.C[0])+.51 for e in seq[:-1]]+[30.45,27.54,26.27,26.62,26.44,27.38]
    px=timecurve(T,times,values,4.1)+.31*stage.velocity*travel
    py=timecurve(T,[411.05,412.21,412.86,413.4,413.65,414.09,415.45,416.37,416.89,417.45,418.11,418.46,418.68,419.05,419.56,419.93],
        [5.46,5.67,7.47,4.57,4.04,7.36,7.89,6.92,5.36,3.64,.87,-1.62,-2.35,-.58,-1.21,-.30],4.75)
    py-=1.09*stage.lateral*travel
    pz=timecurve(T,[411.1,412.32,412.84,413.32,413.67,414.11,415.42,416.96,417.46,418.09,418.52,418.98,419.42,419.92],
        [-1.42,-1.34,-1.22,-1.44,-.78,-.89,-.9,-.83,-.89,-1.14,-.64,-1.02,-.71,-1.53],3.35)
    pz+=.42*stage.vertical*travel
    for e in seq[:-1]:pz-=.13*pulse(T,e.land+.042,.22)
    target=xyz(px,py,pz)
    loc=mix(a.loc,target,wt)
    # Preserve the original entry and exit soft holds, retarget the recorded pelvic oscillation.
    yaw=timecurve(T,[411.18,412.32,413.31,414.14,415.48,416.85,417.66,418.36,419.18,419.74],
        [-5.91,-4.75,-3.82,.10,.75,3.09,4.68,2.75,-1.31,-2.08],4.)
    stride=x[:,0,0]-x[:,1,0]
    activity=window(412.8,414.03,417.89,419.13)
    yaw+=.11*smooth(stride,3.0)*window(412.9,414.,418.28,419.4)+.54*activity*stage.turn[:,2]
    lean=timecurve(T,[411.,412.6,413.41,413.94,416.49,417.92,418.55,419.02,419.4,419.77],
        [3.1,2.56,4.16,2.61,2.43,3.38,2.04,1.65,2.4,3.53],3.5)
    lean+=.44*activity*(stage.turn[:,0]+6.45)
    roll=.54*stage.turn[:,1]*activity-.65*pulse(T,413.50,.56)+.66*pulse(T,418.54,.49)
    a.q[:,1]=blend(a.q[:,1],fk.pose(lean,yaw,-roll),wt)
    a.loc=loc;a.solve(20)
    knees=[];caps=[]
    for j,(k,l,f) in enumerate([(10,11,12),(17,18,19)]):
        aa,bb=a.length[k],a.length[l]
        target=mix(oldpos[:,j],x[:,j],wt)
        hip=a.pos[:,k]
        d=norm((target-hip)[:,:2])
        maxz=np.sqrt(np.maximum(0,(aa+bb-.111)**2-d*d))+target[:,2]-hip[:,2]+loc[:,2]
        caps.append(maxz)
        knees.append((j,k,l,f,aa,bb,target))
    cap=np.minimum(*caps)
    env=window(411.34,411.997,419.285,419.73)
    h=-np.logaddexp(-loc[:,2]*6.,-cap*6.)/6.
    z=smooth(h,3.35)
    z-=1.36*smooth(maximum_filter1d(np.maximum(0.,z-cap),9),3.45)
    loc[:,2]+=env*(np.minimum(z,cap)-loc[:,2])
    a.loc=loc;a.solve(20)
    for j,k,l,f,aa,bb,target in knees:
        hip=a.pos[:,k]
        target=rounded(k,l,j,a,target,gap,seq)
        gap[:,j]+=target[:,2]-x[:,j,2]
        x[:,j,2]=target[:,2]
        dv=target-hip;d=norm(dv)
        along=.5*(aa*aa-bb*bb+d*d)/np.maximum(d,1e-8)
        side=np.sqrt(np.maximum(0,aa*aa-along*along))
        direction=unit(dv)
        sg=1-2*j
        heading=np.rad2deg(np.arctan2(r[:,j,1,0],r[:,j,0,0]))+90.
        poles=rz(.65*heading+.35*yaw+sg*2.92+180.)@X
        before=mat(old['g'][:,k])
        # The original leg and pivot on a hold are followed exactly, even in the transition.
        B0=mat(old['g'][:,0]);B1=B0@a.rel[1]@mat(old['g'][:,1])
        rest=B1@a.rel[k]@before
        natural=rest[:,:,1]
        prior=unit(natural-direction*dot(direction,natural)[:,None])
        front=unit(poles-direction*dot(direction,poles)[:,None])
        bend=unit(mix(prior,front,wt))
        joint=hip+direction*along[:,None]+bend*side[:,None]
        pivot=unit(np.cross(bend,direction))
        initial=B1@a.rel[k]@before@a.rel[l]@mat(old['g'][:,l])@a.rel[f]@mat(old['g'][:,f])
        a.target(a.names[k],fk.aim(joint-hip,pivot))
        a.target(a.names[l],fk.aim(target-joint,pivot))
        a.target(a.names[f],blend(initial,r[:,j]@a.R[f],wt))
    a.solve(20)
    out={k:v.copy() for k,v in old.items()}
    use=wt>0
    for k in bones[1:]:
        q=quat(a.q[:,k])
        q*=np.sign(dot(q,out['g'][:,k]))[:,None]
        out['g'][use,k]=q[use]
    out['g_loc'][use]=loc[use]
    return out,SimpleNamespace(x=x,r=r,gap=gap,pitch=pitch,wt=wt,seq=seq,stage=stage,ceiling=cap)
def report(m,extra):
    a=calc(m);active=extra.wt>.99999
    print('anchors',float(norm(a.pos[:,[12,19]]-extra.x)[active].max()))
    for e in extra.seq:
        sl=(T>=e.start)&(T<e.land+.02);peak=norm(np.diff(a.loc[sl],axis=0)*60).max()
        z=a.loc[sl,2];ids=ind(e.land)
        print('LR'[e.j],e.land,'ank',a.pos[ids,[12,19],0].round(1),'loc',a.loc[ids].round(2),'sag',[round(x,2) for x in (z.min(),z.max())],'speed',peak.round(1))
    q=m['g'].astype(float)
    av=2*np.rad2deg(np.arccos(np.clip(np.abs(dot(q[1:],q[:-1]))/norm(q[1:])/norm(q[:-1]),-1,1)))*60
    for k in bones:
        v=av[:,k]*(extra.wt[:-1]>0)
        print('angular',k,v.max().round(1),T[v.argmax()].round(3))
def save(name='draft'):
    log(f'PID {os.getpid()} python body.py {name}，CPU 单线程，原 Q3 静区无修改。')
    out,extra=candidate();report(out,extra)
    np.savez_compressed(here/(name+'.npz'),**out)
    log(f'{name}.npz 初版已写。下一步核查足压、裙/双腿和实镜。')
if __name__=='__main__':save(sys.argv[1] if len(sys.argv)>1 else 'draft')
