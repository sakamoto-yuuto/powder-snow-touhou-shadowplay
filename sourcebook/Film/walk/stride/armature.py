"""Choreography and arm retarget. Coat contact is measured on T's real pocket openings."""
from common import *

def line(x,*knots):
    return PchipInterpolator(*np.asarray(knots).T)(np.clip(x,knots[0][0],knots[-1][0]))
def lag(x,d):return np.interp(np.arange(len(x))-d,np.arange(len(x)),x)
def phase_lift(k,*xy):return line(k,*xy)
def pose_hand(g,m,s,axis,normal):
    sign=1 if s=='.L' else -1
    ray=unit(g.d['hand'+s]);across=unit(g.h['little.01'+s]-g.h['index.01'+s])
    palm=-sign*unit(np.cross(ray,across))
    return frame(normal,axis)@frame(palm,ray).T
def fingers(g,m,s,grip,opening,wrapped):
    """Separation, opposition and sequential curl. Rest mesh is curved through the PIP joints."""
    sign=1 if s=='.L' else -1
    ray=unit(g.d['hand'+s]);across=unit(g.h['little.01'+s]-g.h['index.01'+s])
    palm=-sign*unit(np.cross(ray,across))
    for i,name in enumerate(('thumb','index','middle','ring','little')):
        delay=0 if wrapped else (-.3,0,.8,1.4,2.2)[i]
        strength=lag(grip,delay)*(1. if wrapped else (.84,.74,1.,1.12,1.18)[i])
        open_=lag(opening,delay)
        flex,fan,opp=[
            ((14,24,15),-21.,17.),((38,38,17),-10.,0),((43,43,21),-3.,0),
            ((48,48,23),3.,0),((52,49,21),10.,0)][i]
        for j in range(3):
            b=name+'.0'+str(j+1)+s
            amount=strength*flex[j]-open_*(2.,12.,8.)[j]
            axis=sign*across
            if i==0:
                amount*=.71;axis=unit(-sign*ray+sign*.24*across)
            r=Rot.from_rotvec(np.deg2rad(amount)[:,None]*axis).as_matrix()
            if j==0:
                spread=open_*fan+strength*opp
                r=Rot.from_rotvec(np.deg2rad(-sign*spread)[:,None]*palm).as_matrix()@r
            m[b]=m[g.parent[b]]@r

def pocket(g,a,m,s,side):
    T=m['chest'];C=blendrot(m['pelvis'],m['spine'],.73)
    sl=a.slug;k=np.arange(len(a.t));t=a.t
    up,fore,hand,clav=[n+s for n in ('upper_arm','forearm','hand','clav')]
    torsion=yaw(tr(C)@T);delay=lag(torsion,4)
    puff=np.sin(t*1.48+side*.78)
    collar=cliprot(tr(a.r['chest'])@a.r[clav],6,.31)
    intent=0*k
    if sl=='intro':
        intent=line(k,(0,.15),(114,.33),(234,.11),(310,.17),(341,.72),(404,.39),(455,.51),(477,.81),(502,.59),(537,1.),(581,.65),(610,.68),(648,.19),(680,.27))
    if sl=='shadowt':
        intent=line(k,(0,.2),(31,.45),(78,.91),(113,.84),(169,.33),(194,.18))
    if sl=='lane':
        intent=line(k,(0,.21),(119,.49),(210,.73),(244,.58),(291,.75),(312,.47),(354,.15))
    if sl=='idle':
        puff=np.cos(.4*np.pi*t+.5*side)
        intent=.42+.24*np.sin(t*.4*np.pi+side*.33)
        delay=periodic(delay)
        collar=matclean(periodic(collar),0)
    # A raised shoulder gathers the cloth over the same pocket. The elbow follows with delay.
    m[clav]=T@rz(side*(4.-.73*puff)-.13*delay)@ry(side*(3.6-4.3*intent+.64*puff))@collar
    h=fk(g,m)
    anchor=mouth(g,m,h,s)
    start=h[up]
    delta=np.column_stack((side*(3.18+.16*puff+.29*intent),4.14-.17*intent+.10*side*puff,-2.29+.87*intent-.17*puff-.24*side))
    wrist=anchor+mv(C,delta)
    axis=unit(wrist-start);length=norm(wrist-start)
    lu,lf=norm(g.d[up]),norm(g.d[fore])
    dist=(lu**2-lf**2+length**2)/(2*length)
    depth=np.sqrt(lu**2-dist**2)
    off=side*(.25+.05*puff+.13*intent)+.0043*delay
    pole=mv(C,np.column_stack((off,.94+0*k,-.06+0*k)))
    pole=unit(pole-axis*dot(pole,axis)[:,None])
    elbow=start+dist[:,None]*axis+depth[:,None]*pole
    du,df=unit(elbow-start),unit(wrist-elbow)
    hinge=unit(np.cross(g.d[up],g.d[fore]))
    normal=unit(np.cross(du,df))
    m[up]=frame(normal,du)@frame(hinge,g.d[up]).T
    fb=frame(normal,df)@frame(hinge,g.d[fore]).T
    # Let the forearm continue a little further past the welt. Fold the fingers inside the coat.
    direction=mv(C,unit(np.column_stack((-side*(.58+.05*intent),-.322-.021*puff,-.74+.04*intent))))
    toward=C@unit(np.array([-side*.45,.9,.01]))
    m[hand]=pose_hand(g,m,s,direction,toward)
    aligned=orient(m[hand]@unit(g.d[fore]),df)@m[hand]
    m[fore]=blendrot(fb,aligned,.91)
    fingers(g,m,s,.205+.145*intent+.024*puff,0.*t,True)
def sweep(g,a,m,s,side):
    up,fore,hand,clav=[n+s for n in ('upper_arm','forearm','hand','clav')]
    k=np.arange(len(a.t));n=len(k);sl=a.slug
    T=m['chest'];swing=0*k
    if sl=='lane':
        # The hand nearest the camera is free. Drive it with the same male actor's measured
        # approach to rest, aligning foot strikes with the long 100STYLE step.
        src=capture('intro')
        clock=line(k,(0,210),(21,226),(79,271),(136,315),(196,366),(252,414),(272,439),(315,503),(354,569))
        R=support.upper(g,src)
        du=CubicSpline(np.arange(len(src.t)),R[up]@g.d[up],axis=0)(clock)
        df=CubicSpline(np.arange(len(src.t)),R[fore]@g.d[fore],axis=0)(clock)
        scale=.86-.10*ramp(k,97,233)
    elif sl=='snow':
        R=support.upper(g,a)
        du=R[up]@g.d[up];df=R[fore]@g.d[fore];scale=.94+.10*ramp(k,15,188)
    elif sl=='shadowt':
        # First part of the motion-captured right-hand reach, interrupted midway.
        src=normalize('touch');R=support.upper(g,src)
        clock=line(k,(0,0),(24,.010),(38,.046),(60,.23),(76,.402),(95,.53),(114,.548),(139,.379),(165,.134),(183,.039),(194,.035))
        du=CubicSpline(src.t,R[up]@g.d[up],axis=0)(clock)
        df=CubicSpline(src.t,R[fore]@g.d[fore],axis=0)(clock)
        scale=1.
    def pitch(v):return np.rad2deg(np.arctan2(v[:,1],-v[:,2]))
    mu,md=pitch(du),pitch(df)
    shoulder=mu*scale+1.6
    excess=np.maximum(0,10.-(mu-md))
    elbow=(mu-md)+.79*excess
    if sl=='shadowt':
        reach=ramp(k,16,78)*ramp(k,181,118)
        withdraw=ramp(k,108,137)*ramp(k,185,140)
        shoulder+=3.3*reach+8.3*withdraw
        elbow+=8.1*reach+13.5*withdraw
    else:
        shoulder-=.17*lag(yaw(T),1)*side
        elbow+=2.6
    bend=shoulder-elbow
    gesture=np.clip(-bend/85,0.,1.)
    # Relax the abducted A-pose, but clear the hips and preserve the diagonal trace of the hand.
    x=.18+.07*gesture+.017*(abs(du[:,0])-5.)
    u=unit(np.column_stack([side*x,np.sin(np.deg2rad(shoulder)),-np.cos(np.deg2rad(shoulder))]))
    f=unit(np.column_stack([side*(.062-.08*gesture+.012*(abs(df[:,0])-2.)),np.sin(np.deg2rad(bend)),-np.cos(np.deg2rad(bend))]))
    if sl=='shadowt':
        f=unit(f+X*np.expand_dims(.15*reach,-1))
    turn=yaw(T)
    u=mv(rz(turn*.65),u);f=mv(rz(turn*.75),f)
    m[clav]=T@rz(side*(.24*shoulder-1.8-3.5*gesture))@ry(side*(2.65-6.1*gesture))
    # Almost fully extended elbows are prone to unstable plane flips. Use the actor's flexion.
    m[up]=orient(m[clav]@g.d[up],u)@m[clav]
    fe=orient(m[up]@g.d[fore],f)@m[up]
    motion=lag(bend,2.75)-bend
    if sl=='shadowt':
        motion+=2.6-18.*reach+21.*withdraw
        normal=np.column_stack([np.ones(n),.16-.51*reach,.12+.49*reach])
        opening=line(k,(0,.02),(44,.14),(70,.46),(87,.53),(105,.41),(122,.33),(139,.04),(174,.01),(194,.04))
        grip=line(k,(0,.19),(39,.15),(68,.07),(92,-.022),(113,.02),(138,.29),(161,.41),(181,.28),(194,.24))
    else:
        motion=motion*.65+5.1+1.37*np.cos(a.t*2.35+side)
        normal=np.column_stack([-side*np.ones(n),.19+.0015*shoulder,.06-.24*gesture])
        opening=.058+.08*gesture
        grip=.227+.043*np.sin(a.t*1.92+side)+.058*gesture
        if sl=='lane':
            grip+=.15*ramp(k,206,241)*ramp(k,300,244)
            motion+=3.45*ramp(k,218,258)
    direction=mv(rx(motion),f)
    normal=mv(rz(turn*.68),normal)
    m[hand]=pose_hand(g,m,s,direction,normal)
    aligned=orient(m[hand]@unit(g.d[fore]),f)@m[hand]
    m[fore]=blendrot(fe,aligned,.69)
    fingers(g,m,s,grip,opening,False)
def choreograph(g,a,m):
    free={'intro':[],'idle':[],'lane':['.L'],'shadowt':['.R'],'snow':['.L','.R']}[a.slug]
    for s,side in [('.L',1.),('.R',-1.)]:
        (sweep if s in free else pocket)(g,a,m,s,side)
