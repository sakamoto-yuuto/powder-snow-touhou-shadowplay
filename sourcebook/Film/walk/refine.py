from model import *
from scipy.ndimage import maximum_filter1d
from scipy.sparse import diags,eye,vstack,hstack
from scipy.sparse.linalg import spsolve
def contact(g,a,m,loc,foot,f):
    """Use the actor's shoe, flatten short false lift events and roll about the sole."""
    speed=1.17 if a.slug=='snow' else 1.
    for j,s in enumerate(('.L','.R')):
        name='foot'+s
        z=f[:,j].copy()
        hit=z<.46
        # The raised toe is still in contact during the roll into a new step.
        for l,r in np.flatnonzero(np.diff(np.r_[0,~hit,0])).reshape(-1,2):
            if 0<l<r<len(hit) and r-l<=6 and z[l:r].max()<2.:hit[l:r]=True
        z[hit]=0.
        # On the last part of a swing, blend the height into a restrained arc.
        width=2.0/speed
        znew=smooth(z,width)
        idx=np.arange(len(z))
        for l,r in np.flatnonzero(np.diff(np.r_[0,~hit,0])).reshape(-1,2):
            if l>0:znew[l:r]*=ramp(idx[l:r],l-1,l+5)
            if r<len(z):znew[l:r]*=ramp(idx[l:r],r,r-7)
        znew[hit]=0.
        if a.slug=='intro' and j==0:
            # At the sound cue leave the toe up a touch longer; the heel arrives first.
            patch=release.signal(idx,[(297,5.15),(303,4.25),(307,3.1),(310,1.60),
                (314,.24),(316,.0),(321,.0)])[:,0]
            znew+=ramp(idx,294,301)*ramp(idx,324,320)*(patch-znew)
        # Suppress brief re-lifts after heel strike when the source foot is flat.
        for l,r in np.flatnonzero(np.diff(np.r_[0,znew>.02,0])).reshape(-1,2):
            if l>0 and r<len(znew) and r-l<=14 and np.max(znew[l:r])<2.25:znew[l:r]=0.
        m[name]=matclean(m[name],1.32/speed)
        if a.slug=='intro' and j==0:
            m[name]=m[name]@rx(-5.9*ramp(idx,305,313)*ramp(idx,322,313))
        offset=outsole(g,s)@tr(m[name])
        point=foot[:,j]
        point[:,2]=znew-offset[...,2].min(1)
        point[:,:2]=smooth(point[:,:2],1.9/speed)
        rolling=offset+point[:,None,:]
        d,surface,_=support.steps(rolling[:,None,:,:])
        weight=ramp(np.maximum(znew[1:],znew[:-1]),.97,.24)
        # Preserve the moving pressure centre under the actual rubber profile.
        point[:,:2]+=support.minimize_slip(d[:,0,:2],weight*12.,16)
        f[:,j]=znew
def spacetime(g,a,m,loc,foot,f):
    """Coupled height and free-ankle refinement with a soft minimum knee bend."""
    N=len(loc)
    D1=diags([-1.,1.],[0,1],shape=(N-1,N)).tocsr()
    D2=(D1[1:]-D1[:-1]).tocsr()
    h=fk(g,m)
    p0=loc.copy()
    foot0=foot.copy()
    active=ramp(f,.65,3.6)
    # Variables are root height and the two ankle offsets along travel.
    x=np.zeros(3*N)
    leg=norm(g.d['thigh.L'])+norm(g.d['shin.L'])
    a1,b1=norm(g.d['thigh.L']),norm(g.d['shin.L'])
    I=eye(3*N,format='csr')
    # Angle residuals in degrees, offsets in centimetres.
    G=vstack([I*.84,I[:N]*1.55,D2@I[:N]*8,D2@I[N:2*N]*2,D2@I[2*N:]*2]).tocsr()
    for rep in range(7):
        J=[G];y=[G@x]
        for j,s in enumerate(['.L','.R']):
            d=foot0[:,j]-p0-h['thigh'+s]
            d[:,2]-=x[:N]
            chunk=I[(j+1)*N:(j+2)*N]
            d[:,1]+=active[:,j]*x[(j+1)*N:(j+2)*N]
            c=(dot(d,d)-a1*a1-b1*b1)/(2*a1*b1)
            theta=np.rad2deg(np.arccos(np.clip(c,-1,.996)))
            rate=-180/np.pi/(a1*b1*np.maximum(np.sin(np.deg2rad(theta)),.09))
            theta+=rate*(a1*b1)*np.maximum(0,c-.996)
            mat=diags(-d[:,2]*rate)@I[:N]+diags(d[:,1]*active[:,j]*rate)@chunk
            J.extend((D2@mat*1.45,D1@mat*.28,diags(np.clip((11.-theta)/2.,0,1))@mat*2))
            y.extend((D2@theta*1.45,D1@theta*.28,np.minimum(0.,theta-10.)*2))
        system=vstack(J).tocsc()
        step=spsolve((system.T@system).tocsc(),system.T@np.concatenate(y))
        x-=step*.81
    loc[:,2]+=x[:N]
    for j in range(2):
        foot[:,j,1]+=active[:,j]*x[(j+1)*N:(j+2)*N]
    print(a.slug,'height shift',np.round(np.percentile(x[:N],[0,50,100]),3),'foot adj',round(abs(x[N:]).max(),3))
