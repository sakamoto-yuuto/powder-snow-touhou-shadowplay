"""Centimetres. Actor faces -Y. Scalar, non-overshooting cubic construction curves."""
from bisect import bisect_right
from math import exp, sqrt
from functools import lru_cache
def blend(u):
    u=max(0.,min(1.,u))
    return u*u*(3.-2.*u)
def soft(z,c,s):
    return exp(-((z-c)/s)**2)

class Guide:
    """Cubic Hermite interpolation. Keep the sign of each profile segment."""
    def __init__(self,records):
        assert len(records)>2
        z=self.z=tuple(float(u[0]) for u in records)
        h=[b-a for a,b in zip(z,z[1:])]
        assert min(h)>0.
        sets=[]
        for r in list(zip(*records))[1:]:
            d=[(b-a)/w for a,b,w in zip(r,r[1:],h)]
            m=[d[0]]
            for a,b,wa,wb in zip(d,d[1:],h,h[1:]):
                if a*b<=0.:m.append(0.)
                else:m.append(3.*(wa+wb)/((wa+2*wb)/a+(2*wa+wb)/b))
            m.append(d[-1])
            sets.append([(a,w*b,3.*(v-a)-w*(2*b+e),2.*(a-v)+w*(b+e)) for a,v,b,e,w in zip(r,r[1:],m,m[1:],h)])
        self.c=tuple(zip(*sets))
    def __call__(self,z):
        z=min(self.z[-1],max(self.z[0],float(z)))
        k=min(len(self.c)-1,bisect_right(self.z,z)-1)
        u=(z-self.z[k])/(self.z[k+1]-self.z[k])
        return tuple(a+u*(b+u*(c+u*d)) for a,b,c,d in self.c[k])

_head=Guide([
 (139,.07,-6.75,-6.6),(139.16,.68,-7.,-5.38),(139.6,1.55,-7.22,-3.72),
 (140.3,2.7,-7.4,-1.49),(141,3.85,-7.55,.43),(142,4.87,-7.91,2.35),
 (143,5.59,-8.22,3.58),(144.06,6.26,-8.55,5.03),(145,6.71,-8.72,6.15),
 (146,7.08,-8.87,7.27),(147,7.38,-8.80,8.09),(148.36,7.64,-8.685,8.77),
 (149,7.71,-8.72,8.98),(150.3,7.804,-9.024,9.27),(151,7.83,-9.15,9.38),
 (152,7.82,-9.115,9.46),(153,7.77,-8.94,9.41),(155,7.37,-8.1,8.99),
 (157,6.64,-6.97,8.03),(159,5.35,-5.14,6.51),(160.7,3.23,-2.89,4.1),
 (161.31,1.758,-1.23,2.49),(161.55,.05,.50,.66)])
_nose=Guide([(143.53,0.),(144.05,.134),(144.71,.862),(145.18,1.402),(145.32,1.484),
             (145.49,1.359),(145.91,.938),(146.65,.514),(147.44,.281),(148.69,.066),(149.68,.0)])
_body=Guide([(88,12.47,-8.69,10.17),(93,11.1,-8.23,9.25),(98,8.99,-6.96,8.01),
        (102,8.22,-6.81,7.39),(106,8.32,-7.31,7.33),(109,8.87,-7.72,7.74),
        (112,9.58,-8.72,8.17),(115,10.03,-10.97,8.64),(117.3,10.28,-11.5,8.73),
        (120,10.48,-10.68,8.68),(123,10.69,-8.75,8.24),(126,11.53,-6.66,7.64),
        (128.3,11.62,-5.66,6.71),(130,9.34,-4.49,5.66),(132,5.11,-3.54,4.69),
        (134,3.58,-3.16,4.03),(137,3.24,-3.4,3.62),(140,3.12,-3.88,2.84),
        (144,3.05,-4.26,2.52)])
_jaw=Guide([(139.,.0,.0,.458),(139.22,.099,.111,.522),(139.61,.235,.289,.544),
            (140.,.356,.472,.495),(141.06,.684,.724,.324),(141.887,.622,.633,.181),
            (142.97,.58,.461,.214),(143.82,.464,.423,.169),(144.72,.313,.278,.095),
            (145.38,.128,.114,.018),(146.12,0.,0.,0.)])
@lru_cache(8192)
def section(role,z):
    x,f,b=_head(z)
    if role=='R':
        x*=1.-.042*soft(z,142.54,2.68)-.008*soft(z,150,4.)
        f+=.137*soft(z,141.3,2.83)-.09*soft(z,151.1,2.6)
        b-=.204*soft(z,151,6.4)
    if z<146.12:
        # Registered at a pupil-to-chin distance of 211 px. Narrow the cross
        # sections at the lips and below without thinning the ocular plate.
        dy,dr,depth=_jaw(z)
        x-=dy if role=='Y' else dr
        f-=depth*(1. if role=='Y' else 1.167)
        b-=depth*blend((141.3-z)/2.)
    return x,f,b

@lru_cache(8192)
def factors(role,z):
    # The width of the anterior plane changes independently of the turn at the jaw.
    rx,f,b=section(role,z)
    mid=(f+b)*.5
    flank=(mid-f)
    cheek=soft(z,146.45,3.07)
    young=1. if role=='Y' else .94
    p=2.0+young*(.294*soft(z,148.5,5.38)+.109*soft(z,144.83,2.3))
    nr=_nose(z)[0]*(1. if role=='Y' else .98)
    nw=.445+.39*soft(z,147.,1.59)+.18*soft(z,144.7,.61)
    lip=.156*soft(z,143.038,.198)+.154*soft(z,142.662,.213)-.04*soft(z,142.23,.28)
    return rx,mid,flank,p,cheek,nr,nw,lip
def front(role,x,z):
    x=abs(float(x))
    r,c,d,p,ch,n,w,l=factors(role,z)
    u=min(1.,x/r)
    arch=sqrt(max(0.,1.-u**p))
    softpart=.165*ch*soft(x,4.55,1.74)+n*soft(x,0,w)+l*soft(x,0,1.32)
    return c-d*arch-softpart*blend((1.-u)*4.)
def back(role,x,z):
    r,f,b=section(role,z)
    return .5*(b+f+(b-f)*sqrt(max(0.,1.-(float(x)/r)**2)))
@lru_cache(4096)
def torso_section(role,z):
    return _body(z)
def torso(role,x,z,rear=False):
    r,f,b=torso_section(role,z)
    u=abs(float(x))/r
    if u>=1.:return (f+b)*.5
    if rear:return .5*(b+f+(b-f)*sqrt(1.-u**2))
    coat=soft(z,117.38,4.04)
    # Two pliant fabric panels meet at a relaxed centre, under a shaped neckline.
    profile=(1-u**(2.099+1.099*coat))**.5
    valley=1.28*soft(u,0,.194)*coat
    ridge=.36*soft(u,.426,.264)*coat
    return .5*(b+f-(b-f)*profile)+(valley-ridge)*blend((1.-u)*4.)
