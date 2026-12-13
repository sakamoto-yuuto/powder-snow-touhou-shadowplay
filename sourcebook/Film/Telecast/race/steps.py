"""Blocking and shoe tracks for the pair at the top of the hill (centimetres)."""
from dataclasses import dataclass
from bisect import bisect_right
from math import pi, sin, cos, sqrt, radians
from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator, CubicHermiteSpline, CubicSpline
from core import V, Rz, Rx, clamp, step, gate, mix, unit, ax, rot, Pose


def curve(keys):
    k = np.asarray(keys, dtype=float)
    return PchipInterpolator(k[:, 0], k[:, 1:])


# XY blocking, followed by orientation of the pelvis, speed of the running action
# and quiet height. The longitudinal axis (negative Y) faces the downhill camera.
G = curve((
    (430.45, 10, 198, 2, 1, -.8),
    (431.412, 16, 0, 1, 1, -.8),
    (432.63, 19, -248, 4, 1, -.8),
    (433.5, 32, -434, 0, 1, -.8),
    (434.22, 22, -593, -7, 1, -.8),
    (434.91, 1, -736, -11, 1, -.8),
    (435.17, -12, -782, -6, .91, -1),
    (435.37, -20, -805, 9, .52, -3.1),
    (435.57, -21.5, -814, 39, 0, -4),
    (435.79, -22.5, -820, 95, 0, -1.8),
    (436.03, -25, -821, 141, 0, -3.1),
    (436.25, -27, -819.4, 153, 0, -1.05),
    (436.58, -28, -817, 147, 0, -.9),
    (437.25, -26.6, -818, 155, 0, -1),
    (437.55, -25, -820, 143, 0, -1.35),
    (437.74, -22, -820.5, 115, 0, -3.25),
    (437.91, -22, -824.6, 66, 0, -2),
    (438.09, -26, -841, 13, .35, -3.6),
    (438.30, -33, -875, -9, .85, -1.7),
    (438.65, -48, -946, -12, 1, -.8),
    (439.02, -58, -1028, -3, 1, -.8),
    (439.27, -58.5, -1068, 14, .65, -3),
    (439.51, -56.7, -1087, 48, .14, -3.6),
    (439.78, -55.5, -1094, 99, 0, -1.3),
    (440.03, -54, -1096, 133, 0, -3.1),
    (440.23, -53.5, -1094, 142, 0, -1.2),
    (441.07, -52, -1092, 133, 0, -1),
    (441.82, -54.3, -1095.5, 143, 0, -1.4),
    (442.16, -55, -1096, 151, 0, -1.05),
    (442.87, -52.8, -1092.8, 145, 0, -1.25),
    (443.42, -53, -1092.4, 139, 0, -.98),
    (444.08, -55.5, -1094, 134, 0, -1.5),
    (444.46, -56, -1094.3, 138, 0, -2.4),
    (444.63, -54.5, -1093, 125, 0, -4.5),
    (444.81, -45.5, -1083.6, 117, 0, -4),
    (445.04, -36, -1073.3, 120, 0, -6.3),
    (445.21, -34.5, -1072.2, 124, 0, -5.3),
    (445.38, -37, -1075, 134, 0, -5.7),
    (445.62, -48.5, -1086.7, 144, 0, -2.8),
    (445.87, -56.5, -1094.7, 151, 0, -4.2),
    (446.15, -54.2, -1093.5, 143, 0, -1.5),
    (446.52, -53.4, -1094, 138, 0, -1.3),
    (447, -52, -1092, 132, 0, -1.2),
))
B = curve((
    (430.4, 34, 484, 5, 1, -.8),
    (431.412, 45, 350, 2, 1, -.8),
    (432.76, 44, 165, -2, 1, -.8),
    (434.35, 36, -64, 1, 1, -.8),
    (436.03, 44, -310, 3, 1, -.8),
    (437.16, 51, -479, -3, 1, -.8),
    (438.29, 40, -641, -5, 1, -.8),
    (439.43, 35, -791, 1, 1, -.8),
    (440.43, 42, -907, 3, .9, -.8),
    (440.87, 43, -949, -4, .67, -1.5),
    (441.27, 40.4, -978, -5, .26, -1.6),
    (441.55, 39, -991, -4, 0, -3.5),
    (441.81, 39.6, -998.5, -6, 0, -2.1),
    (442.12, 41, -997.8, -10, 0, -4.1),
    (442.56, 41.8, -996.3, -11, 0, -3.7),
    (443.30, 40, -995.2, -9, 0, -3.1),
    (444.15, 38, -996.0, -11, 0, -3.65),
    (444.87, 39, -995.3, -12, 0, -3.9),
    (445.18, 40.8, -996.2, -15, 0, -4.3),
    (445.41, 41.5, -993.2, -12, 0, -5.2),
    (445.63, 49, -988.9, -7, 0, -3.3),
    (445.94, 56, -990, -6, 0, -4.3),
    (446.22, 55, -992, -12, 0, -2.8),
    (446.53, 53, -993, -17, 0, -2.5),
    (447, 52, -991, -18, 0, -2.65),
))

# Sagittal support hull extracted from the two actual shoe meshes (identical).
# The integral gives the translation of a rolling ankle over a stationary floor.
_HULL = np.array((
    (-14.07310,-5.58451),(-14.07190,-5.58739),(-12.38124,-6.64260),
    (-12.33609,-6.66320),(-12.28390,-6.67775),(-11.77415,-6.76100),
    (-11.70875,-6.76967),(-11.19300,-6.79429),(-10.67357,-6.81097),
    (-10.56493,-6.81385),(-10.04083,-6.82000),(3.89463,-6.82000),
    (3.96995,-6.81783),(4.03278,-6.81495),(4.10346,-6.80901),
    (4.17283,-6.80016),(4.24119,-6.78924),(4.30881,-6.77712),
    (4.34149,-6.76809),(4.36227,-6.75942),(4.37263,-6.75472),(4.45950,-6.71000),
))
_angles = np.radians(np.arange(-1200, 3601) / 40.)
_heights = -(_HULL @ np.stack((np.sin(_angles), np.cos(_angles)))).min(axis=0)
_roll = np.concatenate(([0], -np.cumsum(_heights[1:]+_heights[:-1])*pi/14400))
_roll -= _roll[1200]


def rocker(pitch):
    a = radians(pitch)
    return float(np.interp(a, _angles, _roll)), float(np.interp(a, _angles, _heights))


@dataclass
class Contact:
    t: float
    until: float
    side: int
    x: float
    y: float
    yaw: float
    strike: float = -6.
    push: float = 37.
    run: float = 1.

    @property
    def span(self):
        return self.until-self.t

    def pitch(self,t):
        land = self.strike * (1.-step(self.t,self.t+min(.062,self.span*.32),t))
        lift = self.push * step(self.until-min(.125,self.span*.58),self.until,t)
        # The supporting left heel peels off the floor as she darts forward.
        if self.t==440.031:
            lift+=31.*gate(t,444.72,445.04,445.31,445.62)
        return lift+land

    def heel(self,a):
        return V(self.x,self.y) + Rz(self.yaw)[:2,1]*rocker(a)[0]

    def plant(self,t):
        a=self.pitch(t)
        return self.heel(a), self.yaw, a, 0.


def bounce(q):
    return 4*q*(1.-q)


class Swing:
    """Each swing uses its two own footfalls, not a treadmill with sliding feet."""
    def __init__(self,old,new,path):
        self.start=old.until
        self.end=new.t
        self.a,self.b=old,new
        self.dt=self.end-self.start
        if self.dt <= 0: raise ValueError((old,new))
        self.power=min(old.run,new.run)
        # Transfer a trailing heel into the recovery arc, then reach past the
        # next footprint and draw back just enough to arrive with zero speed.
        launch=old.heel(old.push)
        land=new.heel(new.strike)
        t=np.array([0.,.21,.39,.67,.855,1.])
        stamps=self.start+self.dt*t
        roots=path(stamps)
        A=launch-roots[0,:2]
        D=land-roots[-1,:2]
        s=old.side
        side=1.4*s
        stride=np.linalg.norm(roots[-1,:2]-roots[0,:2])
        pace=clamp((stride-40)/40)
        back=19.+9.*pace
        fore=10.8+3.1*pace
        prog=t*t*t*(10.-15.*t+6.*t*t)
        loop=launch+prog[:,None]*(land-launch)
        loop[:,0] += np.sin(pi*t)**2*side*cos(radians((old.yaw+new.yaw)*.5))
        loop[:,1] += np.sin(pi*t)**2*side*sin(radians((old.yaw+new.yaw)*.5))
        run_xy=roots[:,:2]+np.stack((A,(s*6.,back),(s*6.8,back*.73),
                                      (s*5.45,-3.-pace*1.25), (s*4.8,-fore),D))
        xy=mix(loop,run_xy,self.power)
        self.xy=CubicSpline(t,xy,bc_type='clamped')
        peak=6.+4.7*self.power + .035*min(35.,np.linalg.norm(land-launch))
        if stride<20: peak-=3.24
        # In the long skirt the girl's heel recovers lower and earlier than his.
        # Keeping the ankle out of the hem lets the foot pull under the hip.
        reduced=self.power if path is G else 0.
        # The ankle clears the inside of the turned hem at the two hardest
        # left-foot recoveries, including the restart on the rise.
        if path is G and old.side==1 and (old.until<432.06<new.t or old.until<438.333<new.t):
            peak-=2.55
        self.clear=PchipInterpolator([0,.105,.34,.54,.78,.938,1.],
                      [0,(.157-.031*reduced)*peak,(1.-.526*reduced)*peak,
                       (.82-.294*reduced)*peak,(.485-.046*reduced)*peak,.093*peak,0])
        self.pitch=PchipInterpolator([0,.24,.48,.72,.883,1.],
                      [old.push,old.push*.7+9.+27.*self.power,13.+21.*self.power,
                       3.8*self.power,new.strike-2.3*self.power,new.strike])

    def airborne(self,t):
        q=clamp((t-self.start)/self.dt)
        return self.xy(q),mix(self.a.yaw,self.b.yaw,step(.06,.94,q)),float(self.pitch(q)),float(self.clear(q))


def add_footfalls(contacts,path,stamps,durations):
    for i,(t,s) in enumerate(stamps):
        x,y,yaw,pace,_=path(t)
        h=durations[i]
        u=path(t+h*.254)
        aim=yaw + s*(-1.7 + 1.9*sin(t*3.32))
        drift=s*(4.15+.36*cos(5.18*t))
        x,y=u[:2]+Rz(yaw)[:2,0]*drift
        contacts.append(Contact(t,t+h,s,x,y,aim,-5.3+sin(t*4.9)*1.7,31+7.5*pace+2.7*cos(t*4.4),pace))


def run_in(contacts,path,end,n,last,period,stance):
    stamps=[]
    durations=[]
    for i in range(n):
        t=end-period*i + .015*(sin(2.08*i)-.44*sin(3.45*i))
        stamps.append((t,last*(-1)**i))
        durations.append(stance+.007*sin(4.49*t)+.003*cos(i*3.05))
    add_footfalls(contacts,path,stamps[::-1],durations[::-1])


def girl_steps():
    c=[]
    run_in(c,G,435.095,19,1,.281,.184)
    # Separate left-foot preparation, crossing of the right, settle and re-launch.
    c.extend([
        Contact(435.345,435.612,-1,-25,-810,14,-7,19,.67),
        Contact(435.565,435.831, 1,-15,-811,57,-3,17,.05),
        Contact(435.78,437.626,-1,-20,-827,126,-4,12,0),
        Contact(436.031,437.801,1,-32,-813,159,-4,17,0),
        Contact(437.795,438.073,-1,-20.5,-831,65,-4,23,0),
        Contact(438.030,438.232,1,-20,-844,9,-3,35,.45),
    ])
    add_footfalls(c,G,[(438.269,-1),(438.55,1),(438.839,-1),(439.112,1)],
                 [.185,.185,.183,.202])
    c.extend([
        Contact(439.356,439.604,-1,-63,-1087,28,-6,19,.52),
        Contact(439.56,439.839,1,-48.6,-1086.5,69,-4,18,0),
        Contact(439.786,444.684,-1,-51,-1103,124,-5,18,0),
        Contact(440.031,445.70,1,-59,-1088,141,-4,10,0),
        Contact(444.897,445.49,-1,-26,-1069,111,-9,14,0),
        Contact(445.755,447.4,-1,-49,-1102,127,-5,0,0),
        Contact(445.901,447.4,1,-63,-1089,150,-2,0,0),
    ])
    return c


def boy_steps():
    c=[]
    run_in(c,B,440.692,32,1,.315,.222)
    c.extend([
        Contact(441.017,441.326,-1,35,-971,-7,-7,25,.45),
        Contact(441.343,441.656,1,47,-991,1,-8,16,.16),
        Contact(441.601,447.4,-1,30,-1002,-18,-8,0,0),
        Contact(441.838,445.479,1,49,-1001,-4,-6,10,0),
        Contact(445.789,447.4,1,68,-997,11,-7,0,0),
    ])
    return c


class Feet:
    def __init__(self,c,path):
        self.c=c
        self.dates=[a.t for a in c]
        self.flies=[Swing(a,b,path) for a,b in zip(c[:-1],c[1:])]

    def at(self,t):
        k=max(0,bisect_right(self.dates,t)-1)
        a=self.c[k]
        if t<=a.until or k==len(self.c)-1: return a.plant(t)
        return self.flies[k].airborne(t)


class Track:
    def __init__(self,who):
        self.who=who
        self.path=G if who=='G' else B
        self.c=girl_steps() if who=='G' else boy_steps()
        assert all((a.side==-b.side or a.t>440.) and a.t<b.t for a,b in zip(self.c[:-1],self.c[1:]))
        self.feet=[Feet([c for c in self.c if c.side==s],self.path) for s in (1,-1)]
        self.phase=PchipInterpolator([c.t for c in self.c],
                    np.arange(len(self.c))+(0 if self.c[0].side==1 else 1))

    def legs(self,t):
        x,y,yaw,pace,rest=self.path(t)
        phase=float(self.phase(t))
        s=pi*phase
        beat=cos(s+.30)
        lead=sin(s+.34)
        wave=sin(2*s-.57)
        sway=pace*(1.24*lead+.18*beat)
        x+=cos(radians(yaw))*sway
        y+=sin(radians(yaw))*sway + .38*pace*sin(2*s)
        roll=pace*(-2.2*lead+1.7*beat)
        hip=yaw-pace*(6.7*beat+1.65*lead)
        bob=-3.12-2.66*wave-.22*cos(4*s-1.12)
        z=mix(rest,bob,pace)
        if self.who=='B':
            z+=.32*pace - .32*sin((t-442)*5.6)*gate(t,441.7,442.1,445,445.45)
        tilt=pace*(1.8-.8*wave)
        if self.who=='B':
            tilt+=22.*gate(t,441.53,442.17,445.20,445.74)+12.*step(445.3,445.73,t)
        r=rot(tilt,roll,hip)
        p=Pose(self.who)
        h=p.r.h
        legs=[]
        for foot,fem,sig in zip(self.feet,(10,17),(1,-1)):
            xy,az,pitch,height=foot.at(t)
            target=V(*xy,rocker(pitch)[1]+height)
            foot_r=Rz(az) @ Rx(pitch)
            a=h[fem+1]-h[fem]
            b=h[fem+2]-h[fem+1]
            da,db=np.linalg.norm(a),np.linalg.norm(b)
            offset=h[1]+r@(h[fem]-h[1])
            base=V(x,y,0.)+offset
            dx,dy=(target-base)[:2]
            highest=sqrt(max(.01,(da+db-.49)**2-dx**2-dy**2))-base[2]+target[2]
            # Smoothly limit the hips at extension to preserve a soft knee.
            z=.5*(z+highest-sqrt((z-highest)**2+.72))
            legs.append((fem,target,base,a,b,da,db,az,foot_r,sig))
        p.l[:]=x,y,z
        p.refresh()
        p.skinrot(1,r)
        for fem,target,base,a,b,da,db,az,foot_r,sig in legs:
            origin=base+V(0,0,z)
            d=target-origin
            length=np.linalg.norm(d)
            direction=unit(d)
            reach=(length*length+da*da-db*db)/(2*length)
            angle=mix(az,hip,.49)+sig*2
            local=Rz(angle)
            front=-local[:,1]
            out=unit(front-direction*(front@direction))
            knee=origin+direction*reach+out*sqrt(max(.001,da*da-reach*reach))
            p.skinrot(fem,ax(local@a,knee-origin)@local)
            p.skinrot(fem+1,ax(local@b,target-knee)@local)
            p.skinrot(fem+2,foot_r)
        return p,yaw,pace,s,beat,lead,wave


@lru_cache(None)
def track(who):
    return Track(who)
