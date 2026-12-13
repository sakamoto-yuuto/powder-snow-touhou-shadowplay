"""Constrained paper-side ribbon while the girl carries it behind her back."""
from stride import *

def ribbon(b,p,R):
    cord,verts,tris=cords(b,p,R)
    mounts=read('props/medal.npz')['loop_mounts']
    centre=np.mean(mounts,0)
    original=mv(tr(R),cord[:,32]-p)-centre
    # She gathers the loop onto the hidden face, keeping the tails of the bow
    # clear. As her arm sweeps out the free loop drops behind the rotating disc.
    drift=curve(406,.12,409.35,-.28,414.71,.24,418.2,-.13,420.1,.17,425.97,-.45,426.64,-1.6,427.09,.34,427.45,.91,428.09,-.23)
    dy=curve(406,.67,410,.86,417,.72,425.82,.74,426.48,1.49,426.86,3.7,427.27,7.1,427.86,13.4,428.18,15.)
    held=xyz(drift+.26*swing(1.21),dy+.11*swing(1.51),-np.sqrt(np.maximum(.01,17.45**2-dy*dy)))
    letgo=ease(427.58,428.07)
    delta=mix(held,original,letgo)
    delta*=((17.45+(16.72-17.45)*letgo)/norm(delta))[:,None]
    midpoint=p+mv(R,centre+delta)
    u=np.linspace(0,1,33)[None,:,None]
    pieces=[]
    for s,mount in zip([-1.,1.],mounts):
        begin=p+mv(R,mount)
        hand=midpoint-begin
        # Preserve passage.cords tangent and phase at the end of the unwind.
        wind=.4*swing(2.15+s*.11)+.81*swing(.84+s*.08)
        free=mv(R,xyz(s*(2.6+.3*wind),1.35+.4*wind,0.))+xyz(s*1.58,.35,0.)
        held=mv(R,xyz(s*(2.8+.18*wind),.57+.16*wind,.1))
        direction=mix(held,free,letgo)
        axis=unit(hand)
        bow=unit(direction-axis*dot(direction,axis)[:,None])
        lo=np.zeros(N);hi=np.full(N,24.)
        for _ in range(14):
            span=.5*(lo+hi)
            control=.5*(midpoint+begin)+bow*span[:,None]
            part=(1-u)**2*begin[:,None]+2*(1-u)*u*control[:,None]+u**2*midpoint[:,None]
            short=norm(np.diff(part,axis=1)).sum(1)<18.34
            lo=np.where(short,span,lo);hi=np.where(short,hi,span)
        pieces.append(part)
    loose=np.concatenate((pieces[0],pieces[1][:,-2::-1]),axis=1)
    use=T<428.07
    cord[use]=loose[use]
    tangent=unit(np.gradient(cord,axis=1))
    normal=unit(np.cross(tangent,xyz(.068,1,.02)))
    # Keep the broad face tangent to the paper when lying flat.
    normal0=unit(np.cross(tangent,R[:,None,:,1]))
    normal0*=np.where(dot(normal0,normal)<0,-1.,1.)[:,:,None]
    normal=unit(normal0+(normal-normal0)*letgo[:,None,None])
    row=cord[:,:,None,:]+normal[:,:,None,:]*np.array([-.46,.46])[None,None,:,None]
    verts[use]=row[use].reshape(use.sum(),-1,3)
    return cord,verts,tris
