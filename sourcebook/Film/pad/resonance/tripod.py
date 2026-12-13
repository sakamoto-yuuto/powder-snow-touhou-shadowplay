"""Fit a dynamic tripod in the palm frame of the original V18 right hand."""
from ward import *
from scipy.optimize import least_squares
from scipy.spatial.distance import cdist
from selfcheck import test
# +u radial (thumb), +v distal, +w palmar; basis reads the model's rolled local axes.
U=Rot.from_euler('y',-52.4,degrees=True).as_matrix()
UV=tx(U)
rest=UV@Mi[16]
# Variables in order MCP/IP/IP/spread for each of the three contact fingers.
seed=np.array([8.,12.,8.,-18., 20.,43.,13.,.3, 31.,52.,20.,-1., 1.72,9.28,4.47, .43,-.68, 0.,0.,0.])
scale=np.array([13.,16.,12.,12., 13.,15.,12.,8., 12.,15.,12.,7., .77,.94,.89,.24,.31, 27.,12.,10.])
def articulation(par):
    a=np.array([*par[:12].reshape(3,4),[46.,62.,25.,2.],[53.,58.,28.,4.]])
    flexion=np.zeros((58,3,3))
    flexion[:]=np.eye(3)
    for k,row in enumerate(a):
        j=43+3*k
        flexion[j]=euler(row[0],par[17+k] if k<3 else 0.,row[3])
        flexion[j+1]=euler(row[1],0.,0.)
        flexion[j+2]=euler(row[2],0.,0.)
    return flexion
def spread(par):
    C=par[12:15];D=unit(np.array([par[15],-1.,par[16]]))
    return C,D

def line(par,protrusion=3.08):
    C,D=spread(par)
    return U.T@(C-protrusion*D),U.T@D

@lru_cache(None)
def make_mesh(stride):
    A,bi,j=cache('W.Hand.R')
    ix=np.where((j>=16)&(j<52))[0][::stride]
    return np.ascontiguousarray(A[ix]),bi,j[ix]
def surfaces(a,stride=15):
    A,bi,bone=make_mesh(stride)
    return A@a[bi,:3,:].swapaxes(1,2).reshape(-1,3),bone

def get(par,stride=15):
    r=articulation(par);a=rest@fk(r)
    b=a@M
    H=points(b)[43:52];E=xform(a[43:52],T[43:52])
    C,D=spread(par)
    h,j=surfaces(a,stride)
    rel=h-C
    axial=rel@D
    gap=norm(rel-axial[:,None]*D)-.372
    return b,H,E,C,D,h,j,gap,axial

def objective(par,stride=25,seed=seed,extra=False):
    b,H,E,C,D,h,j,gap,axial=get(par,stride)
    p=H.reshape((3,3,3))[:,2]
    v=E.reshape((3,3,3))[:,2]-p
    # Centers slightly toward the tips. Index and thumb oppose one another. Middle finger supports the underside.
    err=list((par-seed)/scale*.31)
    intended=p+v*np.array([[.69],[.69],[.45]])
    along=(intended-C)@D
    to_pen=unit(C+along[:,None]*D-intended)
    aim=np.vstack((axis(b[45],2),axis(b[48],2),axis(b[51],0)))
    err.extend(((to_pen-aim)*np.array([[.62],[.88],[1.14]])).flatten())
    err.extend((along-[.53,-.06,-.18])*1.31)
    err.extend([(to_pen[0]@to_pen[1]+.74)*1.08,(to_pen[0]@to_pen[2]+.29)*1.2,(to_pen[1]@to_pen[2]+.34)*1.05])
    dis=norm(intended-C-along[:,None]*D)
    err.extend((dis-[.97,.94,.96])*2.7)
    # The rear shaft passes through the web, not down the palm.
    back=C+D*4.9
    err.extend((back-[3.18,5.91,1.26])*.51)
    # Require actual skin contacts on all three distal phalanges.
    for k in range(3):
        last=(j==45+3*k)
        g=gap[last];w=axial[last]
        closest=np.exp(-25*(g-g.min()))
        pos=(closest@w)/closest.sum()
        err.extend(((g.min()-.016)*26.,(pos-[.52,.04,-.36][k])*1.84))
    # Keep the thumb web clear of the rear shaft.
    for k in [16,43,44,46,47,49,50]:
        g=gap[j==k].min()
        err.append(min(g-.045,0.)*19.)
    web=gap[(j==16)|(j==43)|(j==46)].min()
    err.append((web-.08)*1.66)
    # Capsule clearance for the three fingers.
    lengths=np.array([[.76,.73,.70,.68,.65,.64,.635,.60,.48],[.63,.63,.63,.615,.605,.59,.595,.55,.44],[.64,.64,.64,.61,.61,.60,.59,.57,.48]])
    rods=(H[:,None]+(E-H)[:,None]*np.array([.14,.52,.85])[None,:,None]).reshape(3,9,3)
    for u,v in [(0,1),(0,2),(1,2)]:
        g=cdist(rods[u],rods[v])-lengths[u,:,None]-lengths[v,None,:]
        err.extend(np.minimum(g,0.).flatten()*6.)
    return err

def diagnose(par):
    b,H,E,C,D,h,j,gap,axial=get(par,1)
    print('angles',par.round(3))
    print('barrel C, D',C.round(3),D.round(3),'nib, tail',(C-3.08*D).round(3),(C+10.95*D).round(3))
    for k in [16,*range(43,52)]:
        p=h[j==k];a=gap[j==k];w=axial[j==k];i=a.argmin()
        print(k,'dist',round(a.min(),4),'barrel',round(w[i]+3.08,3),'point',p[i].round(3),'radial',unit(p[i]-C-w[i]*D).round(2))
    for a,b in [(45,48),(45,47),(45,51),(45,50),(48,51),(48,50),(48,49),(47,50),(47,51)]:
        v=test(h[j==a],h[j==b])
        print(a,b,round(v,4),end='; ')
    print()
def fit(par,steps=60):
    y=par.copy()
    for stride,rounds in [(29,steps),(6,20),(2,10)]:
        res=least_squares(objective,y,args=(stride,),diff_step=3e-5,max_nfev=rounds)
        y=res.x
        print(stride,round(res.cost,3),res.nfev,flush=True)
    return y
if __name__=='__main__':
    startlog()
    y=fit(seed)
    diagnose(y)
    np.save(here/'grip.npy',y)
    log('tripod.py 第一轮杆线与右手三指拟合结果见 grip.npy。下一步检查三点接触和虎口。')
