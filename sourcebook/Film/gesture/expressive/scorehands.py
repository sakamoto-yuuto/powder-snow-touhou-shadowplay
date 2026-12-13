"""Alternate performances for the six V18 hand inserts. Retain the original rig, mesh and cue map."""
from pathlib import Path
import os,sys
from datetime import datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import make as old
from make import *
from scipy.spatial import ConvexHull
here=Path(__file__).resolve().parent
def log(s):
    with (here/'HANDOFF.md').open('a',encoding='utf8') as fp:
        print(datetime.now().astimezone().isoformat(),s,file=fp)
def start():
    log(f'本机 PID {os.getpid()} {sys.executable} -B {" ".join(sys.argv)}。最多2 CPU，预演用Intel离屏，端口无。等待完成。')
def S(t,*pts):
    return play(t,*pts)
def cascade(t,a,b,steps):
    return arr([step(a+h,b+h,t) for h in steps])
def shape(p,s,fans,spread,thumb,lead=0):
    # The unposed rigs already contain a relaxed PIP/DIP arc. Values here are deltas.
    j=27 if s==1 else 43
    base,opposition,turn,mp,ip=thumb
    p.set(j,base,s*turn,s*opposition).set(j+1,mp,0,-s*.1*opposition).set(j+2,ip)
    for k,(flex,gap) in enumerate(zip(fans,spread)):
        b=j+3*(k+1)
        if np.ndim(flex)==0:
            # Keep the MCP mobile through contact, stop the distal segments catching up too early.
            lag=(1.-k*.21)*lead
            a=.88*flex+lag
            c=.92*flex-.6*lag
            d=.42*flex-.25*lag
        else:a,c,d=flex
        # Spreading the little and index fingers also rolls their pads very slightly.
        p.set(b,a,-s*gap*.29,s*gap).set(b+1,c).set(b+2,d)
    return p.refresh()

def rigside(who,s,angle,bend,yaw,tilt,height,ext,roll):
    p=Pose(who)
    j=9 if s==1 else 16
    wrist=V(s*(22 if who!='T' else 25),-37-ext,height+(10 if who=='T' else 0))
    p.ik(s,wrist,[40*s,5,81]).add(j-1,0,s*roll).refresh()
    base=p.skin[j,:3,:3]@p.r.axes[j]
    # Roll belongs to the forearm. The hand adds a smaller signed radial or flexion component.
    view=base@sight(s,(angle-bend if s==1 else 180-angle+bend),yaw*s,tilt)
    dest=view@Rz(bend*s)@view.T@base
    p.skinrot(j,dest@p.r.axes[j].T)
    return p.refresh(),view

@lru_cache(None)
def weights(who,s):
    d=data(actors[who])
    ids=d['ids'].astype(int);w=d['weights'];a=27 if s==1 else 43
    major=ids[np.arange(len(ids)),w.argmax(1)]
    take=np.flatnonzero((major>=a)&(major<a+15))
    grid=np.zeros((len(take),58*4),'f4')
    ii=ids[take]
    vv=np.column_stack((d['verts'][take],np.ones(len(take))))
    for k in range(4):
        grid[np.arange(len(take))[:,None],ii[:,k:k+1]*4+np.arange(4)]+=vv*w[take,k:k+1]
    cols=np.where(grid.any(0))[0]
    return np.ascontiguousarray(grid[:,cols]),cols,major[take]-a
def surfaces(p,s,view):
    a,cols,major=weights(p.who,s)
    root=p.pt(9 if s==1 else 16)
    skin=p.skin[:,:3,:].transpose(0,2,1).copy()
    skin[:,3,:]-=root
    xy=a@f32((skin@view[:,:2]).reshape(-1,2)[cols])
    return xy*V(1,-1),major
def fromwrist(p,s,v,w,x,y):
    return framecam(v,p.pt(9 if s==1 else 16),w,(x,y),0,2180.,2220.)
def rina(u,wish=False):
    if not wish:
        # Rina inspects a falling flake. Turn the palm toward it first, then catch with the knuckle.
        arrive=step(.025,.47,u)
        lead=arc((u-.03)/.4)
        miss=arc((u-.47)/.24)**2
        fold=step(.62,.93,u)
        angle=S(u,(0,3),(.19,9),(.42,18),(.58,13),(.82,25),(1,20))
        bend=S(u,(0,-11),(.33,-4),(.53,-8),(.78,6),(1,-2))
        turn=S(u,(0,76),(.16,60),(.48,23),(.62,11),(.82,29),(1,46))
        a=cascade(u,.04,.44,[0,.045,.092,.131])
        b=cascade(u,.55,.81,[.08,.04,.02,0])
        fingers=V(9,11,15,17)*(1-a)+V(-8,-4,-1,3)*a+V(3,5,9,11)*b - V(0,2,3,5)*step(.84,1.05,u)
        fingers[0]+=7*miss-4*arc((u-.67)/.27)
        fingers[2]+=4*arc((u-.28)/.25)
        space=V(3,.4,-1,-3)+V(2,.2,-.25,-.4)*arrive-V(1,.5,0,0)*fold
        thumb=(-11-12*lead+9*fold,8+7*arrive-9*fold,-10+14*arrive,2+13*fold,2+5*miss)
        p,v=rigside('R',1,angle,bend,turn,-.13+.33*lead-.05*fold,111+13*arrive-1.7*miss,3*arrive,5-45*arrive+20*fold)
        shape(p,1,fingers,space,thumb,-3*lead+2*miss)
        c=palm(p,1,[-1.5,6.7,.25])
        anchor=V(.184+.087*arrive+.014*fold,.696-.182*arrive+.032*miss-.035*fold)
        width=40.4-3.1*arrive+1.8*fold
        m=lens(v,c,width,anchor)
        target=mix(palm(p,1,[-1.9,8.05,-1.1]),p.pt(31),.5*step(.59,.98,u))
    else:
        # When wishing, the thumb keeps the flake close as the palm rolls from the little-finger side.
        cradle=arc((u+.012)/.32)
        release=step(.28,.686,u)
        settle=step(.7,1.,u)
        angle=S(u,(0,19),(.17,30),(.29,27),(.55,9),(.727,-3),(.87,-10),(1,-7))
        bend=S(u,(0,-7),(.23,4),(.53,-7),(.81,-15),(1,-6))
        turn=S(u,(0,73),(.17,54),(.32,45),(.53,26),(.683,-2),(.83,-23),(1,-32))
        open_=cascade(u,.24,.58,[.013,0,.079,.129])
        fingers=V(9,15,18,20)*(1-open_)+V(-7,-5,-1,2)*open_+V(6,3,2,1)*cradle
        fingers+=V(1,3,5,7)*cascade(u,.74,.97,[.04,.03,0,-.02])
        space=V(3,.3,-.5,-2)+V(3,.8,-2,-2.6)*release -V(4,1,-2,-2)*settle
        thumb=(-5-18*release+4*settle,6+11*release-4*settle,6-15*release,12+5*cradle-13*release,5-5*release)
        p,v=rigside('R',1,angle,bend,turn,-.25+.36*release+.21*settle,126-9*release,1+2*release,26-75*release)
        shape(p,1,fingers,space,thumb,-3*arc((u-.18)/.42))
        c=palm(p,1,[-1.5,6.6,.3])
        anchor=V(.268+.038*release-.034*settle,.492-.094*cradle+.036*release+.037*settle)
        m=lens(v,c,35.8+1.4*release+2.2*settle,anchor)
        # Roll the flake off the two distal pads before handing over to gravity.
        target=mix(palm(p,1,[-2.28,6.83,.6]),mix(tip(p,1,2),tip(p,1,3),.47),step(.336,.677,u))
    return p,m,project(m,target)


def scoop(u):
    p=Pose('Y')
    # The leading palm rotates up sooner. The second closes the gap by sliding under it.
    rise=step(-.075,.41,u)
    tuck=step(.55,.88,u)
    recoil=arc((u-.493)/.19)**2
    for s in (1,-1):
        j=9 if s==1 else 16
        l=int(s==-1)
        v=u+.033-.085*l
        near=step(-.04,.47,v)
        cup=step(.365,.665,v)
        scoop=arc((v-.09)/.48)
        trailing=step(.67,1.,v)
        x=s*(8.6-4.81*near+.21*trailing)
        delay=l*(1.-step(-.02,.5,v))
        pos=V(x,-37.0-1.16*near+1.1*tuck+1.15*s+4.85*delay,110.7+6.75*rise+(1.61-.78*near-.37*tuck)*s-1.1*recoil+1.72*tuck)
        forward=V(s*(-.3+.34*near+.047*trailing),-1,.034+.18*near-.16*scoop+.13*tuck-(.026+.038*near)*s-.11*delay)
        normal_=V(-s*(.12+.24*cup+.16*tuck+.87*delay),.2,1.)
        orient=handframe(s,forward,normal_)
        p.ik(s,pos,[s*(32.+3.*l),-6,84.+6.*delay],orient@p.r.axes[j].T)
        # Share the pronation with the forearm all the way to the cuff.
        rotq=Rotation.from_matrix(p.B[j,:3,:3]).as_quat()
        spin=(np.degrees(2*np.arctan2(rotq[1],rotq[3]))+180)%360-180
        p.add(j-1,0,.96*spin,0).refresh()
        p.skinrot(j,orient@p.r.axes[j].T)
        op=cascade(v,-.063,.264,[-.015,.017,.045,.082])
        co=cascade(v,.449,.711,[.05,.028,0,-.022])
        fingers=V(5,7,11,14)*(1-op)+V(-8,-7,-5,-5)*op + V(12,15,15,14)*co
        fingers+=V(4,2,0,-1)*arc((v-.55)/.27)-V(5,6,4,2)*trailing
        gap=V(4,.5,0,-1)+V(2,.5,-.8,-2.4)*scoop-V(1,0,0,0)*cup
        thumb=(-12-16*scoop+4*cup+14*delay,6+9*near-8*cup-6*delay,5-12*scoop,5-3*scoop+8*cup+5*delay,1+4*cup)
        shape(p,s,fingers,gap,thumb,-1.5*scoop+2*recoil)
    cent=.5*(palm(p,1,[-1.2,6.8,.4])+palm(p,-1,[1.2,6.8,.4]))
    width=44.8-3.6*rise+1.35*tuck
    m=camera(cent,az=260+2*rise-5*tuck,el=-10-4*rise+5*tuck,roll=2.+5*rise+7*tuck,width=width,
             xy=(.543+.012*tuck,.313-.026*rise+.021*recoil+.019*tuck-.015*arc((u-.069)/.335)),near=2180,far=2219)
    # Put the flake on the higher palm. Its anchor stays bound to the same patch through the recoil.
    target=palm(p,1,[-1.35,6.81,1.04])
    return p,m,project(m,target)

def glass(u):
    result=[]
    seam=.736
    for s,who in [(1,'R'),(-1,'T')]:
        if s==1:
            up=step(.016,.56,u)
            press=step(.437,.617,u)
            trace=step(.67,.95,u)
            angle=S(u,(0,61),(.27,65),(.51,58),(.68,63),(.845,68),(1,61))
            turn=S(u,(0,-59),(.23,-37),(.48,-31),(.73,-14),(1,-48))
            bend=S(u,(0,-20),(.4,-13),(.66,-12),(.86,-8),(1,-18))
            fans=V(1,8,13,16)-V(10,12,14,14)*cascade(u,.02,.48,[0,.084,.137,.174])
            fans+=V(4,7,11,13)*cascade(u,.776,.99,[.03,0,-.055,-.09])
            space=V(4,0,-1,-3)+V(2,0,-1,-3)*press
            thumb=(-12-9*up+5*trace,9+5*up-5*trace,-5,2+5*trace,1)
            lift=.40-.184*up+.063*trace
            approach=.051*(1-step(.046,.56,u))+.03*step(.876,1.04,u)
            p,v=rigside(who,s,angle,bend,turn,.13+.12*press,116+13*up-4*trace,4*up,33-36*up+26*trace)
        else:
            up=step(-.12,.383,u)
            press=step(.57,.81,u)
            trace=step(.79,1.15,u)
            angle=S(u,(0,61),(.29,52),(.57,54),(.73,52),(1,61))
            turn=S(u,(0,-10),(.31,-26),(.57,-38),(.83,-46),(1,-33))
            bend=S(u,(0,-15),(.36,-22),(.68,-19),(1,-8))
            fans=V(-2,4,6,10)-V(8,11,12,11)*cascade(u,-.02,.38,[.03,0,.08,.11])
            fans+=V(1,2,4,5)*press+V(5,5,4,5)*trace
            space=V(5,.3,-2,-4)+V(1,0,-1,-1)*press
            thumb=(-15+7*press,11-6*press,2,5+3*press,1+2*press)
            lift=.269-.083*up+.054*press+.058*trace
            approach=.037*(1-step(-.01,.37,u))+.007*trace
            p,v=rigside(who,s,angle,bend,turn,-.157+.24*up,126+7*up-2.2*press,3*up,14+19*up-7*trace)
        shape(p,s,fans,space,thumb)
        xy,group=surfaces(p,s,v)
        w=62.-5.6*step(.09,1.13,u)+(5 if s==-1 else 0)
        # Touch the glass with the skinned pad. Neither hand may pass the glass plane.
        edge=np.max(s*xy[:,0])
        x=seam-s*(edge/w+.00153+approach)
        y=lift-(xy[group==5,1].mean()*aspect/w)
        m=fromwrist(p,s,v,w,x,y)
        result.append((p,m))
    a,m=result[0];b,t=result[1]
    q=V(seam,.5*(project(m,tip(a,1,4))[1]+project(t,tip(b,-1,4))[1]))
    return a,m,q,b,t


def support(xy,major,sign):
    # A scanline envelope of each phalanx's skinned vertices, in 1080p pixel coordinates.
    yy=np.arange(-1200,3201)*.25
    row=np.full_like(yy,-1e6)
    pos=xy*V(sign,1)
    for j in range(5):
        sl=pos[(major>=3*j)&(major<3*j+3)]
        verts=sl[ConvexHull(sl).vertices]
        verts=np.roll(verts,-np.argmin(verts[:,1]),axis=0)
        a=np.argmax(verts[:,1])
        down=verts[:a+1]
        up=np.vstack((verts[a:],verts[0]))[::-1]
        for edge in [down,up]:
            xx=np.interp(yy,edge[:,1],edge[:,0],left=-1e6,right=-1e6)
            np.maximum(xx,row,out=row)
    return yy,row

def clasp(t):
    # The same performance spans "fingers" and "drop". Times are absolute vocal cues.
    move=step(312.48,314.77,t)
    near=step(314.39,315.47,t)
    grasp=step(315.47,316.18,t)
    pause=arc((t-314.77)/.654)**2
    slide=step(316.19,317.43,t)
    release=step(317.48,319.86,t)
    settle=step(319.02,320.79,t)
    cross=.491-.009*move+.012*grasp-.007*slide+.012*release
    base_y=S(t,(312.45,.238),(313.74,.184),(314.8,.218),(315.29,.204),(316.13,.233),(317.28,.211),(317.59,.228),(319.23,.294),(320.52,.26))
    result=[]
    for s,who in [(1,'Y'),(-1,'T')]:
        if s==1:
            turn=S(t,(312.32,-26),(313.6,-40),(314.74,-67),(315.55,-59),(316.17,-74),(317.53,-56),(318.5,-23),(319.31,-12),(320.7,18))
            angle=S(t,(312.17,14),(313.62,10),(314.7,1),(315.13,6),(315.56,2),(316.33,-3),(317.56,3),(318.61,-6),(319.34,-14),(320.61,-9))
            bend=S(t,(312.45,7),(313.86,4),(314.81,1),(315.97,-8),(317.52,3),(318.94,-9),(320.74,-1))
            p,v=rigside(who,s,angle,bend,turn,.08+.19*move-.25*release,118+6*move-6*release,4*move-3*release,14+33*move-55*release)
            extend=cascade(t,312.6,314.6,[0,.19,.32,.48])
            fans=V(2,6,9,11)*(1-extend)+V(-10,3,7,12)*extend
            fans+=V(6,6,3,1)*cascade(t,315.43,316.14,[.05,0,.1,.16])+V(4,1,0,0)*pause
            fans-=V(7,8,6,5)*slide
            fans-=V(-1,3,7,11)*cascade(t,317.56,318.65,[0,.11,.23,.35])
            fans+=V(6,11,14,15)*cascade(t,318.92,320.43,[.29,.16,0,-.175])
            gap=V(3,.5,-.5,-2)+V(2,0,-1,-1)*move+V(1,.5,-1,-3)*release
            thumb=(-18+11*move-7*release,8-5*near+11*release,-6+12*move,4+8*grasp-9*release,3)
            y=base_y-.046*(1-move)-.011*pause+.068*release-.039*settle-.094*step(317.53,318.52,t)
            width=51.-2*move+9.8*release
        else:
            turn=S(t,(312.3,43),(313.3,59),(314.9,69),(315.5,62),(316.32,39),(317.59,53),(318.7,67),(320.62,36))
            angle=S(t,(312.4,-7),(313.48,-4),(314.87,-12),(315.53,-6),(316.28,1),(317.52,-10),(318.44,-11),(319.72,-3),(320.69,-6))
            bend=S(t,(312.45,-9),(313.1,-1),(314.76,-12),(315.95,-4),(316.49,3),(317.52,-10),(318.84,-6),(320.48,-2))
            p,v=rigside(who,s,angle,bend,turn,-.04-.14*move+.28*release,121+3*move-6*release,4*move-3*release,-3-23*move+28*grasp-19*slide)
            extend=cascade(t,312.76,314.19,[0,.15,.19,.22])
            fans=V(1,3,7,9)*(1-extend)+V(-11,-8,-4,1)*extend
            fans+=V(6,8,6,4)*cascade(t,315.41,316.18,[.02,0,.05,.156])
            fans-=V(7,8,7,6)*slide
            fans+=V(5,10,13,16)*cascade(t,317.67,319.03,[.3,.16,.08,0])
            fans-=V(2,4,5,6)*settle
            gap=V(3,.7,-.7,-2)+V(1,.2,-.4,-1)*move
            thumb=(-16-5*move+14*grasp-8*slide,8+6*move-10*grasp+9*slide,5-10*move,6+9*grasp-8*slide,4)
            y=base_y+.053*(1-move)+.044+.001*pause-.004*grasp+.013*slide-.045*release-.027*settle
            width=56.-1.9*move+8.2*release
        y+=-.031*(1.-move)+.014*gate(t,314.27,314.8,315.12,315.55)-.089*gate(t,315.43,316.,316.37,317.09)
        shape(p,s,fans,gap,thumb,1.1*grasp-1.1*slide)
        xy,major=surfaces(p,s,v)
        xy*=1920/width
        dy=y*1080-xy[major==5,1].mean()
        xy[:,1]+=dy
        yy,profile=support(xy,major,s)
        result.append((p,v,width,dy,profile))
    a,b=result
    cover=a[4]+b[4]
    joint=int(np.argmax(cover))
    hold=step(313.92,314.7,t)*step(318.16,317.4,t)
    # Lock only on the pads during the beat. Off the beat use their relaxed outer edges.
    outer=V(a[4].max(),b[4].max())
    rest_y=base_y*1080+22
    soft=np.exp((cover-cover[joint])*.094)
    touch_y=float(soft@yy/soft.sum())
    touch_dx=float(soft@((a[4]-outer[0])-(b[4]-outer[1]))/(2.*soft.sum()))
    relief=min(128.,max(0.,outer.sum()-cover[joint]))
    gap=S(t,(312.33,327.),(313.19,188.),(314.31,45.),(314.76,2.2),(315.072,15.),(315.51,.0),
             (316.21,.0),(317.25,.0),(317.52,12.),(318.04,74.),(318.84,224.),(319.96,521.),(320.51,633.))
    dist=outer+(gap+(.74-relief)*hold)*.5
    xa=1920*cross-dist[0];xb=1920*cross+dist[1]
    ma=fromwrist(a[0],1,a[1],a[2],xa/1920,a[3]/1080)
    mb=fromwrist(b[0],-1,b[1],b[2],xb/1920,b[3]/1080)
    q=V(cross+hold*touch_dx/1920,(rest_y+hold*(touch_y-rest_y))/1080)
    return a[0],ma,q,b[0],mb

def frame(name,k):
    cue=byname[name];u=k/cue.duration
    if name=='catch':return scoop(u)
    if name in ['wish','rcarry']:return rina(u,name=='wish')
    if name=='shared':return glass(u)
    return clasp((cue.start+k)/60)

if __name__=='__main__':
    start()
    old.frame=frame;old.here=here;old.log=log
    for n in sys.argv[1:] or names:old.make(n)
    log('生成结束，无常驻进程。下一步运行 scenes.py 并核真实合成。')
