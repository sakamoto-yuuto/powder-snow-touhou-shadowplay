"""Spatial lighting and gallery, on-air circuit, multiview and false perspective."""
from projector import *
from fixtures import *
def mask_of(*parts):
    return sum(1<<int(part) for part in parts)
RIG_ONLY=65535^mask_of(5,6)
INVERTED=16410
def shotcam(p,facing=1,w=95,x=.4,y=.42,az=0.,el=0.,dist=235,roll=0.,point=None):
    # Facing +1 looks to screen right.
    angle=azface(p)-facing*87+az
    return camera(center(p) if point is None else point,angle,el,w,(x,y),dist,roll)
def houseT(d,t=None):
    return watcher(d.t if t is None else t).place(0,-1180,0,180)
def solo_key(d,p,cam,reflect=True,hide=0,boom=True):
    if reflect:
        with extra(d.g):echo=d.keys(p,cam@refl(),hide,boom)
    else:echo=None
    return d.keys(p,cam,hide,boom),echo
def company(d,cam,both=1,noY=False,keys=True,look=0,mirror=0,pool=None,white=False,snow=0.,house=None,spin=None,conductor=False,stool=True,mark=0.,extraTint=0.,fade=1.,manual=False,ghost=None,detail=.42,pan=0.):
    t=d.t
    Y=None if noY else (piano(t) if t<=251.05 else sing(t,'Y'))
    R=sing(t,'R') if both else None
    if Y and Y.who=='S':Y.world=PIANO.copy()
    def bodies(g,c,dy=Y,dr=R):
        if dy is not None and dy.who=='S':
            pianist(g,dy,t,c,instrument=keys,boom=keys)
        else:
            if keys and t<=251.05:grand(g,t,c,PIANO,(0 if stool else 2),False,False)
            if dy:stageperson(g,dy,t,c,.69)
        if dr:stageperson(g,dr,t,c,.68)
    h=d.house(cam,house) if house is not None else None
    if manual:bg=manual
    else:bg=d.sky(arch=h,flip=0.,**pool) if isinstance(pool,dict) and 'flip' not in pool else d.sky(arch=h,**(pool or {}))
    if keys and t>251.05 and d.n not in ('sun','coda','rise','flare'):
        # Upstage the now-empty piano within the three-dimensional set. Its shadow and lid share
        # a projection, so the instrument stays planted throughout a long dolly out.
        far=d.n in ('rise','flare','under','sun','coda')
        rest=tr(-126.,-59.,0.)@PIANO if far else PIANO
        with extra(d.g):
            foot=d.raw(lambda g:grand(g,t,cam@casting(-.67,.98),rest,0 if stool else 2,False,False))
        bg=d.ink(bg,foot,float(white),e=0.,d=0.,o=.25,mode=2)
        prop=d.raw(lambda g:grand(g,t,cam,rest,0 if stool else 2,False,False))
        bg=d.ink(bg,prop,float(white),e=1.82,d=.12,o=.67 if far else .65,mode=0,line=.09)
    if mirror:
        with extra(d.g):echo=d.raw(lambda g:bodies(g,cam@refl()))
        bg=d.ink(bg,echo,float(white),e=0,d=0,o=mirror,mode=2,line=0.)
    if spin is not None:
        with extra(d.g):sh=d.raw(lambda g:bodies(g,cam@casting(*spin)))
        bg=d.ink(bg,sh,float(white),e=0,d=0,o=.65,mode=2)
    if ghost is not None:
        with extra(d.g):
            for delta,slide,q in ghost:
                yp=sing(t-delta,'Y') if Y else None
                rp=sing(t-delta,'R') if R else None
                u=d.raw(lambda g:bodies(g,cam,yp,rp))
                bg=d.ink(bg,u,float(white),e=0.,d=0.,o=q,mode=2,shift=(slide,0.))
    body=d.raw(lambda g:bodies(g,cam))
    ledge=(0.,.656,0.,-.0014) if d.n=='last' and t>=368.958 else (0.,0.,0.,0.)
    bg=d.ink(bg,body,float(white),e=2.29,d=detail,o=fade,rim=.83,line=.13,crop=ledge)
    if isinstance(look,np.ndarray) or look:
        p=houseT(d)
        camt=cam if look is True else look
        bg=d.ink(bg,d.actor(p,camt,.7),float(conductor),e=2.63,d=.53,rim=.78)
    if snow or mark or extraTint:bg=d.fx(bg,snow=snow,powder=mark,vignette=extraTint)
    return bg
def tvstage(d,who='Y',profile=True,az=0):
    t=d.t
    with extra(d.g):
        if who=='B' and t<251.05:
            # The outside broadcast must not show her standing before she has picked up the mic.
            # A third live camera sees the keyboard between the two profile feeds.
            p=piano(t);p.world=PIANO.copy();r=sing(t,'R')
            c=camera((-28.,39.,82.),az*.43-6.,-5.4,358.,(.489,.512),619.,.58*cos(t))
            def full(g):
                pianist(g,p,t,c,instrument=True,boom=True)
                stageperson(g,r,t,c)
            keys=d.raw(full)
        elif who=='B':
            p=sing(t,'Y');r=sing(t,'R')
            c=camera((0.,-80.,104.),az,0,245,(.5,.54),355)
            def record(g):
                stageperson(g,p,t,c);stageperson(g,r,t,c)
            keys=d.raw(record)
        else:
            p=piano(t) if who=='Y' and t<=245.4 else d.single(who)
            if profile:c=shotcam(p,1 if who=='Y' else -1,106,.46 if who=='Y' else .54,.417,az,-1.3,212)
            else:c=camera(center(p)-[0,0,18],az,0,156,(.51,.5),286)
            keys=d.actor(p,c)
    return keys
def monitor(d,mode=0):
    n,t,u,v=d.n,d.t,d.u,d.v
    wall=n in ('wall','relayturn','concertglass')
    dist=208.
    feed1=tvstage(d,'Y',True,-7.+13.*v)
    feed2=tvstage(d,'R',True,3.-12.*v) if mode else feed1
    feed3=tvstage(d,'B',False,-23.+44.*v) if mode==2 else feed1
    if n=='wall':
        cam=camera((0,0,4),-31+27*v,-8+5*u,241-152*v,(.652+.056*u,.43),260-79*v,2.-2.*u)
    elif n=='board':
        cam=camera((-24,0,15),23.-17*u,28-31*v,229-97*v,(.30,.538),251,-7.+10*v)
    elif n=='switch':
        cam=camera((0,0,0),-42+62*v,23-37*v,183+88*u,(.5,.55),217,8.-19*v)
    elif n=='relayturn':
        cam=camera((0,0,37.),-63+116*v,-17-36*v,213+31*v,(.493,.44),176-31*v,-7.-12*v)
    else:
        cam=camera((0,0,2),-26+19*v,-11+7*v,218-62*u,(.53,.5),229,4.-3*v)
    def draw(g):
        for a in range(-2,3):
            for b in [-1,0,1]:
                m=mat(Rz(-a*4),[a*56.8,-abs(a)*1.1,b*47.85])
                tv=feed1
                if mode==1 and t>190.94 and (a+5*b)==0:tv=feed2
                if mode==2:
                    i=(a+2+5*(b+1))%3
                    if n=='switch':i=(i+int(np.searchsorted([231.67,232.3,232.98,233.68],t)))%3
                    tv=[feed1,feed2,feed3][i]
                g.objdraw('crt',cam,t,m,hide=4,src=tv)
    mask=d.raw(draw)
    img=d.ink(d.sky(0,0),mask,e=0,d=0,line=0,rim=0.)
    if n=='wall':
        p=walking(17.7,'intro')
        p.add(5,-6-9*v,1-4*v).refresh()
        c=camera(center(p)-[0,0,20],-99+22*v,0,128-68*v,(.21-.415*v,.54),277)
        img=d.ink(img,d.actor(p,c,.56),e=2.2,d=.54)
    if n=='board':
        img=d.fx(img,style=9,prop=(.34,.154+.73*fract(t*1.8),.05,.71),frame=(.32,0,0,0))
    return d.fx(img,.36 if wall else .02,light=(.86-.8*v,.34+.12*v,.6*d.a,1.))
def fract(a):return a-math.floor(a)
def tally(d):
    t,u,v=d.t,d.u,d.v
    if d.n=='relay':
        cam=camera([0,-11,11],59*(1.-u),-24+21*v,97-84.*d.z,(.5,.5),142-62.*u,-3.+3.*u)
    elif d.n=='hit3':
        cam=camera([0,-12,11],-17+11*v,2,48-8*u,(.5,.5),122)
    else:
        cam=camera([0,-13,10],-61+48*v,-17+12*v,88-43.*v,(.51,.47),141,7.-4*v)
    def equipment(g):
        getprop(g,'studio',studio).hard(cam@tr(0,-2,-19)@mat(sc=1.2),t)
        g.objdraw('tally',cam,t)
    p=d.raw(equipment)
    v0=step(100.42,100.52,t)
    q=project(cam,data('props/tally')['lamp'])
    bg=d.sky(11,at=(.26,.5),args=(.45,.045,0,0),pan=.44*u-.14)
    a=d.ink(bg,p,w=0,d=.18,e=1.8,tint=v0,line=.28)
    flare=step(100.38,100.58,t)*(1.-step(100.53,101.24,t))+.32*step(100.5,100.68,t)
    if d.n=='relay':flare=.37+1.71*v**6
    if d.n=='hit3':flare=.51+.46*step(.49,0.,u)
    return d.fx(a,0,light=(*q,flare,0),fade=(.8*step(.9,1.,u) if d.n=='relay' else 0.))
def greeting(d):
    # The two studio microphones are fixed in space. The other singer is heard before she's shown on stage.
    t,u,v=d.t,d.u,d.v
    if d.n=='session':
        p=isolate(sing(t,'Y')).place(-54,0,0,81)
        r=isolate(sing(t,'R')).place(54,0,0,-83)
        c=camera((-18.+20.*v,0,139),-9.+21*v,-3.+5*u,147.+54*v,(.5,.493),285.-23*u,-1.7+.95*v)
        def artist(g,q):
            q.mic=None
            q.set(13).set(14,-18,1,3).set(15,-38,8,5).set(16,9,0,-4).curl(-1,9,2).refresh()
            g.draw(q,c)
            getprop(g,'headset',monitorphones).hard(c@q.world@q.skin[5],t)
        def equipment(g):
            for h in (-1,1):
                M=c@tr(h*31,-2,148.)@mat(Rz(h*-165 if h>0 else 0)@Ry(-h*8))
                getprop(g,'largecapsule',condenser).hard(M,t)
                getprop(g,'easel',note_stand).hard(c@tr(21*h,-14,111.)@mat(Rz(h*66)@Rx(-13.)),t)
        a=d.sky(15,at=(.49,.45),pan=-.07+.23*v)
        # The partner is a memory in the booth behind the glass. Her chair is empty on the next cut.
        col=d.ink(a,d.raw(lambda g:artist(g,r)),0.,e=1.92,d=.22,o=.71*gate(u,.037,.25,.63,.95))
        col=d.ink(col,d.raw(lambda g:artist(g,p)),0.,e=1.98,d=.28)
        col=d.ink(col,d.raw(equipment),0.,e=1.79,d=.14)
        return d.scene('booth',dict(take=col))
    if d.n=='vacant':
        p=piano(t)
        c=mflip(camera((0,-78,91),106+28*v,-4.+6*v,539.+191*d.z,(.681,.433),889.))
        pos=(.316,.783-.043*u)
        a=d.sky(5,at=pos,args=(.324,.046-.119*u,.811,.103),gel=1.-.91*step(.2,.99,u))
        r=d.keys(p,c,0,True)
        col=d.ink(a,r,0.,e=2.,d=.38)
        return d.fx(col,.294,light=(.78,.749,.55*gate(u,.03,.25,.4,.78),.3))
    raise ValueError(d.n)
def prof(d,p,side,w,x,y=.42,angle=0.,el=0.,dist=212,roll=0.,lit=0.,back=None,snow=.53,trim=.76,glint=.07,detail=.32,boom=False,flame=False):
    cam=shotcam(p,side,w,x,y,angle,el,dist,roll)
    if back is None:back=d.sky(0,1.-lit)
    if not boom:mask=d.actor(p,cam,trim)
    else:
        def close(g):
            g.draw(p,cam,trim);g.objdraw('mic',cam,d.t,p.world@p.mic)
            getprop(g,'boom',swingarm).hard(cam@p.world,d.t)
        mask=d.raw(close)
    img=d.ink(back,mask,lit,e=1.51,d=detail,line=glint)
    if flame and p.mic is not None:
        q=project(cam,at(p.world@p.mic,(0.,0.,9.1)))
        return d.fx(img,snow,light=(*q,.64*d.a,.65))
    return d.fx(img,snow) if snow else img
