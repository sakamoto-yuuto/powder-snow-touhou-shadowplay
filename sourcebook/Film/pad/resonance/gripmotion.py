"""Q11 timing, original marker and a three-point hold. Separate columns in the paper frame."""
from gripstage import *
from wardproof import distbox,distance_marker
from checkward import mesh
from scipy.spatial.transform import Rotation
def build():
    q={k:v.copy() for k,v in Q.items()}
    r=r0.copy()
    pick_angle=-17.8
    # The first and last beat are oriented around the real barrel axis.
    pick=rollup(axis(marker,2),axis(baseline),np.full(len(t),pick_angle))
    pickup=np.broadcast_to(pick[at(55.93)],pick.shape)
    late=np.broadcast_to(pick[at(73.26)],pick.shape)
    beta=curve((56.19,36),(56.77,32),(57.14,34),(57.76,39),(58.25,37),(58.89,32.5),(59.47,37.4),(60.16,35.6),
               (67.5,32.),(68.2,36),(68.91,38.4),(69.39,34.5),(69.98,37.2),(70.24,33.1))
    yaw=curve((56.24,8),(57.36,10),(58.32,8),(59.23,12),(60.1,19),(67.77,6),(68.32,9),(69.2,7),(69.85,11),(70.28,14))
    active=Q['drawing'][fr]
    writing=writepen(beta+1.31*wave(1.68),yaw+1.33*wave(1.31))
    idle=rot(baseline)@euler(0,21.5,0)
    w=window(56.1,56.65,60.27,61.01)+window(66.58,67.54,70.20,70.66)
    rest=mix(pickup,idle,seg(56.54,57.1))
    rest=mix(rest,late,seg(72.49,73.15))
    orient=mix(rest,writing,w)
    tilted=rollup(axis(marker,2),axis(baseline),-30.+4.*wave(.85))
    orient=mix(orient,tilted,window(56.18,56.46,56.65,57.05))
    oldpen=rot(marker[at(55.93)])
    prescription=pickup[0].T@oldpen
    P=orient@prescription
    released=window(60.27,60.95,66.57,67.48)+window(70.24,70.68,72.36,73.17)
    path=newpoint()
    path[fr>4397]=path[4397-start]
    wrist=blend(path-mul(orient,local_nib),points(baseline)+vec(-1.2,-1.22,.47),released)
    nib=wrist+mul(orient,local_nib)
    prop=tx(P,nib)
    first=window(54.37,55.17,73.30,74.19)
    hover=window(54.44,55.2,55.26,55.95)
    off0=vec(-.8,2.21,4.05)*hover[:,None]
    retract=window(73.285,73.57,73.63,74.15)
    off1=vec(1.8,2.7,3.2)*retract[:,None]
    wrist=blend(points(baseline),wrist+off0+off1,first)
    hr=mix(rot(baseline),orient,first)
    # The pad of the index finger follows the stroke, the other two fingers spring against the barrel.
    load=window(56.91,57.14,60.07,60.26)+window(67.65,67.85,70.21,70.4)
    tremor=wave(.94)+.42*wave(2.82,.71)
    for n in range(5):
        j=43+n*3
        lag=[.035,0.,.043,.08,.15][n]
        ready=window(54.41,55.18,73.59,74.06)
        close=window(55.37+lag,55.91+lag,73.28-.27*lag,73.56-.08*lag)
        flex=np.array([[8.,1.,2.,-18.],[7.,28.,6.,-5.],[19.,34.,10.,1.],[25.,39.,15.,3.],[33.,45.,18.,5.]])[n]
        before=[euler(flex[0],0.,flex[3]),euler(flex[1],0,0),euler(flex[2],0,0)]
        if n==0:
            move=vec(.13*wave(.89),-.31*wave(.89),.26*wave(1.23))
        elif n==1:
            move=vec(.06*tremor,-.26*tremor,.7*tremor)
        elif n==2:
            move=vec(.12*wave(.95),-.18*wave(.95),.15*wave(1.3))
        else:
            flow=wave(.71,n*.63)
            move=vec(2.38*flow+1.2*load,2.63*flow-.45*load,.78*flow)
        for b in range(3):
            m=hand[j+b]@euler(move[:,b],0,0)
            r[:,j+b]=mix(r[:,j+b],mix(before[b],m,close),ready)
    unthread=window(55.48,55.63,55.72,55.81)
    radial=window(55.5,55.67,55.78,55.94)
    slack=window(73.223,73.31,73.39,73.58)
    r[:,43]=r[:,43]@euler(6.4*unthread,0,-8.8*radial-2.2*slack)
    r[:,46]=r[:,46]@euler(-2.2*slack,0,0)
    al=coord(g0,9)
    s=solve(r,g0,[(points(al),rot(al)),(wrist,hr)])
    delta=rots(r).astype('f4')
    affected=np.where((t>=54.36)&(t<=74.22))[0]
    J=[14,15,16,*range(43,58)]
    active=fr[affected]
    q['q'][np.ix_(active,J)]=delta[np.ix_(affected,J)]
    G=fk(r,Q['loc'][fr])
    q['focus'][active,5]=xform(G[affected,16],T[16])
    moving=(fr>=3312)&(fr<=4397)
    q['pen'][fr[moving]]=prop[moving]
    # Continue the ballistic flight with a continuous shaft orientation, even after wrist detachment.
    rel=4397-start
    diff=rot(marker[rel]).T@rot(prop[rel])
    onair=(fr>4397)&(fr<4445)
    q['pen'][fr[onair],:3,:3]=rot(marker[onair])@diff
    q['focus'][fr[moving],3]=nib[moving]
    return q,s
def evaluate(q,s):
    r,G=one(q)
    a=Rot.from_matrix((r[:-1].swapaxes(-1,-2)@r[1:]).reshape(-1,3,3)).magnitude().reshape(-1,58)*180/np.pi
    print('peak',a.max(),t[a.argmax()//58],a.argmax()%58)
    ii=np.where(q['drawing'])[0]
    delta=points(np.linalg.inv(q['paper'][ii])@q['pen'][ii])-points(np.linalg.inv(Q['paper'][ii])@Q['pen'][ii])
    expected=np.zeros_like(delta);expected[:,0]=np.where(ii<4000,2.65,-2.30)
    print('stroke delta',norm(delta-expected).max(),'pickup nib',np.max(abs(q['pen'][3312]-Q['pen'][3312])))
    for x,y in [(55.2,55.97),(55.98,56.8),(56.8,60.22),(60.22,66.84),(66.84,67.8),(67.8,70.31),(70.31,72.85),(72.85,73.29),(73.29,73.69)]:
        kk=np.where((t>=x)&(t<=y))[0]
        if y-x>1.6:kk=kk[::5]
        p,j=mesh('W.Hand.R',np.linalg.inv(q['pen'][fr[kk]])[:,None]@G[kk],21)
        d=distance_marker(p)
        L=[]
        for b in [45,48,51]:
            z=d[:,j==b].min(1);L.extend([z.min(),z.max()])
        v=xform((np.linalg.inv(q['paper'][fr[kk]])@q['pen'][fr[kk]])[:,None],p)
        gap=distbox(v,[0.,0.,0.],[W/2,.162,H/2]).min(1)
        print(x,'angle',round(s[1,kk,2].max(),2),'hit',round(float(d.min()),3),'at',round(t[kk[d.argmin()//len(j)]],3),j[d.argmin()%len(j)],'contacts',np.round(L,3),'page',round(gap.min(),3),round(t[kk[gap.argmin()]],3))
    for k in np.where(s[1,:,2]>48.)[0][::7]:print(t[k],s[1,k])
    print('sign',np.min((q['q'][1:]*q['q'][:-1]).sum(-1),axis=0)[[14,15,16,43,45,48,51]])
if __name__=='__main__':
    startlog()
    q,s=build();evaluate(q,s)
    np.savez_compressed(here/'candidate.npz',**q)
    log('candidate.npz 动态三指第一轮，下一步试拍和触点核查。')
