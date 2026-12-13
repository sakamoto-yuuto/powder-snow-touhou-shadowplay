"""Create local synthetic takes for a repeatable round trip. Never writes real poses.npz."""
from tracks import *
def synth():
    out={}
    folder=HERE/'sample';folder.mkdir(exist_ok=True)
    for i,t in enumerate(TAGS):
        m=actor(t)
        f=np.r_[np.arange(280*i,280*i+163),12500+2*i,np.arange(26843+18*i,26895+18*i)]
        if t in 'YR':f=np.r_[np.arange(0,163),12500+2*i,np.arange(27015,27072)]
        if t=='G':f=np.r_[np.arange(280*6,280*6+163),12500+12,np.arange(26951,27003)]
        n=len(f);s=(f-f[0])/60
        q=np.zeros((n,58,4));q[:,:,0]=1.
        l=np.zeros((n,3))
        if t=='S':
            with np.load(m['geo']) as z:q[:]=z['seat_quat_wxyz'];l[:]=z['seat_root']
            seat=np.clip((f[-1]-f)/44.,0.,1.)
            seat=seat*seat*(3-2*seat)
            out['S_seat']=seat.astype('f4')
            identity=np.zeros_like(q);identity[:,:,0]=1.
            q=normalized(seat[:,None,None]*q+(1-seat[:,None,None])*identity)
            l*=seat[:,None]
        if t in 'YR':
            with np.load(ROOT/'grip'/(t+'.npz')) as z:q[:]=z['q'];mic=z['mic']
        l[:,0]+=.86*np.sin(3.38*s)
        l[:,1]+=.196*np.cos(3.11*s)
        l[:,2]+=.38*(1.-np.cos(3.04*s))
        for j,deg,axis in [(0,.11,3),(3,.068,2),(4,.044,1),(5,.269,2),(7,.08,1),(24,.52,1),(28,.25,1),(31,.43,1)]:
            a=deg*np.sin(2.53*s+.96*j)*.5
            q[:,j]=0;q[:,j,0]=np.cos(a);q[:,j,axis]=np.sin(a)
        if t=='T':
            # Exercise all 58 channels, including smoothly varying and noisy data.
            a=np.random.default_rng(222).normal(size=(n,58,3))*.002
            q=normalized(q+np.concatenate((np.zeros((n,58,1)),a),2))
        q[::7,::3]*=-1
        q[::6,5]*=-1
        world=np.tile(np.eye(4),(n,1,1))
        yaw=np.deg2rad(12*np.cos(3.4*s)+(-11 if t=='Y' else 8))
        if t=='T':yaw+=np.pi
        world[:,0,0]=world[:,1,1]=np.cos(yaw)
        world[:,0,1]=-np.sin(yaw);world[:,1,0]=np.sin(yaw)
        world[:,:3,3]=np.c_[np.sin(2*s)+dict(Y=-28,R=28,B=20,G=-20).get(t,0),.21*np.cos(3.11*s),np.zeros(n)]
        world[:,:3,:3]*=(1+.008*np.sin(3.1*s))[:,None,None]
        if t=='T':world[80:87,0,1]+=.06
        if t=='B':world[-29:,:,0]*=-1
        M=np.zeros_like(world)
        if t in 'YR':
            L=np.tile(np.eye(4),(n,58,1,1));L[:,:,:3,:3]=qmat(q);L[:,0,:3,3]=l
            R=m['rest'].astype(float);G=R@L@np.linalg.inv(R)
            for j,parent in enumerate(m['parents']):
                if parent>=0:G[:,j]=G[:,parent]@G[:,j]
            M[:]=G[:,16]@mic
            M[27:44]=0;M[56]=0;M[-6:]=0
        for k,x in zip('f q l world mic'.split(),[f,q,l,world,M]):out[t+'_'+k]=x.astype('i4' if k=='f' else 'f4')
    np.savez(folder/'poses.npz',**out)
    np.savez(folder/'empty.npz',**{k:v[:0] for k,v in out.items()})
    for t in TAGS:
        assert loadtake(folder/'empty.npz',t)['f'].size==0
        d=loadtake(folder/'poses.npz',t);f=d['f'];c=cutmask(f)
        assert np.isin(np.arange(END),f).sum()==len(f)
        _,_,_,_,sv=factor(d['world'])
        cnt=0;worst=0.
        for j in range(58):
            p=continuity(d['q'][:,j])
            k,e=reduce_keys(f,p,c,TOL['bone'],True)
            assert e<=TOL['bone']
            test=np.stack([np.interp(f,f[k],v[k]) for v in p.T],1)
            observed=distance(p,test,True)
            assert np.max(observed)<TOL['bone']+1.e-7
            cnt+=len(k);worst=max(worst,float(observed.max()))
        print(t,'frames',len(f),'rotations',cnt,'/',58*len(f),'max rad',worst,'SVD',sv,'show mic',int(d['show'].sum()))
    return out
if __name__=='__main__':synth()
