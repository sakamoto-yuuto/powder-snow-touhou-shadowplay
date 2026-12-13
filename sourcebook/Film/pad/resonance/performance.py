"""Ward variation. Hand motion is constrained in pad, marker or throat space as appropriate."""
from ward import *
def palmframe(aim,normal,s):
    return basis(aim,normal)@basis([0,1,0],[-.855*s,0,.519]).T

def write_track(page_before,pen_before,right_before):
    # Tilt the page toward her. Keep every written point, in page coordinates, frame exact.
    yaw=curve((55.16,24),(56.4,20),(57.35,16),(58.86,15),(60.1,17),(60.86,28),(61.32,17),
              (61.79,2),(62.3,0),(66.16,0),(66.73,23),(67.35,19),(68.33,14),(69.7,17),
              (70.24,18),(70.49,23),(70.82,4),(71.19,0),(72.35,0),(72.85,14),(73.45,26))
    lift=euler(0,0,yaw)@rot(page_before)
    lift=mix(lift,euler(11,0,64)@euler(0,0,180),seg(72.80,73.43))
    ctr=points(page_before).copy()
    ctr[:,1]-=1.7*window(55.18,55.68,60.22,60.64)+1.26*window(67.22,67.74,70.25,70.64)
    ctr[:,2]+=6.5*window(72.75,73.37,73.63,74.25)
    settle=seg(55.98,56.45)
    lift=mix(lift[at(55.7)],lift,settle)
    ctr=blend(ctr[at(55.7)],ctr,settle)
    page=tx(lift,ctr)
    turn=curve((55.0,-18),(56.6,-16),(58.2,-13),(59.62,-14),(60.93,-12),
               (61.54,-11),(62.24,-10),(65.55,-12),(67.34,-18),(68.75,-15),
               (70.56,-13),(71.22,-11),(72.25,-12),(73.45,-12))
    orient=lift@euler(0,turn,0)@grip_to_paper.T
    left=tx(orient,xform(page,pinch)-mul(orient,edge))
    # Rotate the grip about the writing point, so the nib remains coincident with the source stroke.
    ref=rot(right_before)
    stroke=window(56.4,56.91,60.18,60.61)+window(67.24,67.66,70.21,70.53)
    prop=lift@rot(page_before).swapaxes(1,2)
    tip=points(pen_before)
    out=ctr+mul(prop,tip-points(page_before))
    lean=curve((56.6,-20),(57.24,-23),(58.2,-19),(59.6,-24),(60.3,-21),(67.65,-21),(68.4,-18),(69.8,-24),(70.26,-22))
    steer=euler(-7.+1.9*wave(.87),13.+4*wave(.52),lean)
    brush=curve((56.84,1.),(57.43,9.5),(58.3,-2.),(59.1,-4.2),(60.1,1.),(67.6,2.),(68.3,11.),(69.28,4.6),(70.25,-3.6))
    write=lift@euler(0,brush,0)@steer@rot(page_before).swapaxes(1,2)@ref
    pick=1-seg(56.13,56.68)+seg(72.42,73.24)
    idle=window(60.51,61.34,66.45,67.09)+window(70.58,71.23,72.31,72.57)
    rotate=euler(-4*idle,3*idle,-29*pick-18*idle)
    free=rotate@ref
    roll=-13.3*window(72.56,72.98,73.09,73.29)
    free=free@rot(pen_local)@euler(0,0,roll)@rot(pen_local).T
    middle=points(right_before)+mul(ref-free,pen_base)*pick[:,None]
    middle+=vec(-1.82*idle,-1.82*idle,2.4*idle+.64*idle*wave(.74))
    middle+=vec(-2.78,-3.81,1.36)*window(72.64,73.17,73.31,73.81)[:,None]
    rhs=tx(mix(free,write,stroke),blend(middle,out-mul(write,nib_local),stroke))
    # The pen rests across the outer corner of the sheet. Its end cap meets the paper before she lifts it.
    rest0=at(55.77)
    held=rhs[rest0]@pen_local
    ph=np.linalg.inv(page[rest0])@held
    d=axis(ph,2)*[1.,0.,1.]
    turn_pen=Rot.align_vectors([unit(d)],[axis(ph,2)])[0].as_matrix()
    angle=turn_pen@rot(ph)@euler(0,0,-12.5)
    clip_height=max((angle@np.array([.495,.11*s,13.13]))[1] for s in (-1.,1.))
    laid=tx(angle,[18.83,-.164-clip_height,-.45])
    onpad=page@laid@np.linalg.inv(pen_local)
    loose=seg(56.03,56.47)
    rhs=tx(mix(rot(onpad),rot(rhs),loose),blend(points(onpad),points(rhs),loose))
    return page,left,rhs,turn

def finger_action(R,s):
    base=27 if s>0 else 43
    # A hand that is already carrying an object can still change pressure, with the three support points locked.
    hesitation=window(46.59,47.44,47.98,49.57)
    rising=window(51.27,52.11,52.37,53.52)
    pageup=window(60.3,61.2,65.8,66.89)+window(70.2,71.,72.28,72.8)
    # She grips the sheet before the other hand closes on the pen. Release the pen first.
    approach=window(54.51,55.21,55.74,56.17)
    penrest=window(61.05,62.15,65.56,66.74)+window(70.87,71.18,72.32,72.91)
    resettle=window(73.32,73.84,74.02,74.69)
    grasp=curve((73.47,0),(74.15,.18),(74.64,.46),(75.13,.28),(75.92,.69),(76.24,.88),
           (77.18,.62),(78.75,.84),(79.76,.9),(81.44,.97),(82.24,.66),(83.28,.81),(84.86,.39),(85.69,.13),(86.79,0))
    tremor=window(74.46,75.82,83.78,85.73)
    w=seg(85.73,87.22) if s>0 else np.zeros_like(t)
    close=seg(87.41,88.12)
    for k in range(5):
        wait=(4-k)*.064+(.13 if s<0 else 0.)
        squeeze=np.interp(t-wait,t,grasp)
        if s<0:squeeze=np.clip(.93*squeeze+.11*window(74.1,74.64,74.96,75.65),0,1)
        elastic=wave(.42,k*.51+s)+.41*wave(.79,k*.32)
        alpha=np.broadcast_to(GRIPS["soft"][k],(N,3)).copy()
        alpha+=vec(1.3,.92,.56)*(elastic-.7*rising)[:,None]
        alpha+=vec(3,6,1)*(hesitation*(.52 if s>0 else -.56))[:,None]
        loose=np.array([(6,12,7),(34,49,19),(40,57,22),(44,61,25),(43,55,25)])[k]
        alpha=blend(alpha,np.broadcast_to(loose,(N,3)),squeeze)
        alpha+=vec(1.5,1.1,.5)*(tremor*(wave(4.13+.04*k,.5*k+s)+.49*wave(6.7,k)))[:,None]
        alpha=blend(alpha,np.broadcast_to(GRIPS['reach'][k],(N,3)),np.maximum(approach,resettle))
        spread=[7,3,.3,-.6,-2][k]*(1.-.63*squeeze)+[2,1,.4,-.2,-1.2][k]*resettle
        if k==0:
            guard=window(74.37,75.94,84.39,85.81)
            alpha[:,0]-=(9.+3.4*squeeze)*guard
            spread+=guard*(4.3+2.*squeeze)
        if s>0:
            pinch=GRIPS['pinch'][k]
            grip=np.broadcast_to(pinch,(N,3)).copy()
            if k==0:grip+=vec(-.51+.15*pageup,0,1.6*wave(.49))
            elif k==1:grip+=vec(-.15-.32*pageup,.48*pageup,.27*pageup)
            else:
                push=window(56.08+.11*k,56.98+.09*k,60.11,60.51)+window(67.45+.07*k,67.93+.07*k,70.17,70.56)
                shake=.28*wave(2.72,.45*k)*pageup
                m=[0,0,2.85,5.06,6.33][k]
                grip+=vec(m*(.45+.43*push)+shake,m*(.42+.21*push)+shake,.55*push)
                grip-=vec(2.65,4.,1.52)*pageup[:,None]*((k-1.)*.4)
            lock=window(54.55+.03*k,55.01+.03*k,73.66+.011*k,73.89+.015*k)
            alpha=blend(alpha,grip,lock)
            angle0=[0.,0.,-.1,-.36,-.81][k]*(1.+.34*pageup)
            spread=(1.-lock)*spread+lock*angle0
            neck=np.broadcast_to(np.array([[-12.,5,4],[-2,1,0],[-4,-2,-1],[-1,3,1],[4,3,2]])[k],(N,3)).copy()
            if k==0:neck+=vec(2,2,1)*close[:,None]
            if k>2:neck+=vec(2,3,1)*(seg(88.81+.03*k,89.57+.02*k))[:,None]
            if k>1:neck+=vec(1.8,2.,.7)*seg(87.49+.11*k,87.94+.13*k)[:,None]
            alpha=blend(alpha,neck,w)
            spread=spread*(1-w)+w*[9,3,.25,-1,-2.7][k]
        else:
            grip=np.broadcast_to(GRIPS['write'][k],(N,3)).copy()
            pressure=window(57.,57.15,60.04,60.22)+window(67.73,67.87,70.17,70.31)
            if k==0:grip+=vec(-.63+.16*pressure-15*seg(56.02,55.48)-18*window(73.14,73.34,73.46,73.67),0,.3*wave(.78))
            if k==1:grip+=vec(-4.24+.92*pressure,-3.85+3.21*pressure,-1+wave(1.25)*.8)
            if k==2:grip+=vec(.15,-.3,.25*wave(.95))
            if k>=3:
                m=window(55.78+.02*(k-3),56.12,56.25,56.87)+window(72.24,72.76,73.14,73.54)
                force=(11.8+3.5*(k-3))+3.2*m-3.1*penrest+1.87*wave(.72,.36*k)
                grip+=vec(.73,1.,.42)*force[:,None]
                grip+=vec(3,1.45,1)*(wave(.57,.53*k)+.34*wave(2.07,k))[:,None]
            lock=window(55.44+.056*k,55.91+.058*k,73.29-.009*k,73.61-.017*k)
            alpha=blend(alpha,grip,lock)
            spread=(1-lock)*spread+lock*([0,0,0,-.6,-1.56][k])
        j=base+3*k
        R[:,j]=euler(alpha[:,0],0,s*spread)
        R[:,j+1]=euler(alpha[:,1],0,0)
        R[:,j+2]=euler(alpha[:,2],0,0)


def throat(R,G,loc):
    # Two pads rise toward the bandage. Keep the palm slightly forward of the chest.
    press=seg(87.48,88.08)
    lift=window(87.61,88.43,88.53,89.91)
    drag=seg(88.53,90.25)
    aimed=vec(-.175+.018*lift-.006*drag,.963+.028*wave(.65),.9+.024*press)
    turn=vec(-.393+.073*lift-.023*drag,1.,.04-.02*press)
    r=palmframe(aimed,turn,1)
    # G[:,9] is still the reference scene. Undo its rotation before evaluating the fingers.
    local=xform(np.linalg.inv(coord(G,9))@G[:,32],T[32])
    tgt=vec(1.003-.084*press+.12*lift+.073*drag,-1.49-.022*lift,136.76+.87*press-.42*drag+.045*wave(2.61)*press)
    wrist=tgt-mul(r,local)
    from pressure import fit
    wrist=fit(wrist,r,G)
    return G[:,4]@tx(r,wrist)

def arms(R,G,right,left,neck):
    goals=[]
    for j,s,prop in [(9,1,left),(16,-1,right)]:
        hesitate=window(46.48,47.51,48.06,49.51)
        resist=window(51.41,52.23,52.57,54.22)
        shake=window(74.35,75.54,84.82,85.65)
        pre=window(74.10,74.8,75.24,76.05)
        sigh=window(81.3,82.14,83.87,85.51)
        if s>0:
            old=coord(G,j).copy()
            rest=vector((37.2,8.62,-20.02,99.17),(46.5,8.17,-19.87,99.32),(47.65,9.52,-21.38,101.12),
                   (50.88,8.32,-20.32,98.61),(52.34,8.83,-22.56,100.79),(54.56,10.,-19.63,100.46),
                   (55.71,12.92,-20.01,104.16),(73.22,13.66,-23.2,105.8),(73.92,12.23,-21.59,103.74),
                   (74.49,7.21,-21.25,99.56),(75.03,6.43,-20.99,102.48),(75.87,8.38,-22.84,99.03),
                   (76.64,7.12,-22.98,98.15),(77.32,9.76,-25.09,100.74),(79.44,8.02,-22.65,98.5),
                   (81.73,8.14,-23.94,97.35),(82.33,9.07,-24.53,101.6),(84.71,8.85,-23.79,99.96),
                   (85.89,11.32,-20.44,100.32),(86.39,13.62,-24.34,108.52),(86.79,9.32,-24.12,118.41),
                   (87.17,1.12,-21.42,122.45),(87.54,1.4,-14.01,124.12))
            lock=window(54.27,55.14,73.65,74.34)
            touch=seg(86.39,87.49)
            rest+=vec(.19*wave(.34),.15*wave(.29),.16*wave(.54)+.128*shake*wave(4.6))
            base=rot(old).copy()
            # Use the same free hand basis before and after the page; the old pickup twisted through 180 degrees.
            t0=vec(-.64+.18*pre,-.83+.15*hesitate,-.18-.24*pre+.29*hesitate)
            base=basis(t0,np.cross(np.array([0.,.07,1.]),t0))
            base=euler(3*wave(.4),-8*hesitate+14*pre,8*wave(.31)+6*resist)@base@euler(0,-68+curve((73.69,0),(74.38,-18),(74.96,-31),(75.35,-42),(75.93,-32),(76.41,-25),(77.65,-14),(79.68,8),(81.2,-14),(83.86,-16),(85.33,0)),0)
            target=blend(rest,points(prop),lock)
            target+=vec(1.4,1.1,2.8)*window(54.33,54.65,54.77,55.14)[:,None]
            nudge=window(73.45,73.65,73.69,74.11)
            target+=mul(rot(prop)@grip_to_paper,vec(-4.38*nudge,0.*nudge,-1.42*nudge))
            target=blend(target,points(neck),touch)
            target[:,0]-=.42*window(86.86,87.10,87.16,87.38)
            hr=mix(base,rot(prop),lock)
            arc=palmframe(vec(-.51,-.61,.71),vec(.07,1,.51),1)
            hr=mix(hr,arc,seg(85.83,86.68))
            hr=mix(hr,rot(neck),seg(86.67,87.42))
        else:
            rest=vector((37.2,-8.9,-21.6,98.6),(46.45,-8.4,-20.5,98.6),(47.56,-11.87,-28.8,106.45),
                        (48.18,-12.01,-27.97,104.31),(49.87,-9.38,-22.63,99.96),(52.17,-9.85,-22.35,102.53),
                        (54.36,-9.21,-21.53,99.05),(55.46,-19.46,-19.74,107.86),
                        (73.26,-19.7,-22.1,104.96),(73.97,-12.52,-23.78,106.78),(74.44,-8.,-22.76,98.94),
                        (74.95,-7.1,-23.69,98.55),(75.36,-9.73,-24.25,100.8),(76.22,-8.12,-22.81,97.61),
                        (77.88,-8.02,-22.44,99.74),(79.62,-9.24,-24.53,96.7),(81.71,-8.46,-24.36,96.42),
                        (82.48,-9.56,-24.75,99.96),(84.76,-10.2,-23.88,98.72),(85.84,-10.8,-22.46,98.15),
                        (87.33,-10.55,-21.68,99.18),(90.63,-8.8,-20.48,98.76))
            rest+=vec(.19*wave(.27),.14*wave(.36),.16*wave(.45)+.114*shake*wave(4.19,.781))
            t0=vec(.52-.13*pre,-.88-.11*hesitate,-.22+.28*hesitate-.08*pre)
            base=basis(t0,np.cross(np.array([0.,.07,-1.]),t0))
            base=euler(-4*wave(.47),5*hesitate-8*pre,-6*wave(.29))@base
            base=base@euler(0,curve((73.4,0),(74.37,25),(74.97,24),(75.3,5),(76.14,-38),(76.5,-43),(78.44,-14),(80.1,-28),(82.15,13),(85.63,-8),(87.06,6)),0)
            lock=window(54.2,55.12,73.28,74.16)
            hr=mix(base,rot(prop),lock)
            target=blend(rest,points(prop),lock)
            target+=mul(rot(prop)@rot(pen_local),vec(-3.72*seg(55.82,55.16)-.22,6.42,0))*window(54.35,55.18,55.30,56.01)[:,None]
            target-=mul(rot(prop)@rot(pen_local),[.044,0.,0])*window(55.65,55.76,55.86,55.96)[:,None]
            target+=vec(1.5,1.1,3.1)*window(73.28,73.59,73.66,74.05)[:,None]
        target+=vec(2.53*s,2.72*s,1.32*s)*window(73.63,74.34,76.49,77.38)[:,None]
        target+=vec(1.6*s,-.34*s,.29*s)*(1.-window(54.25,55.11,73.52,74.19)-seg(85.66,86.29))[:,None]
        goals.append((target,hr))
    return goals

def solve(R,G,goals):
    # The elbow stays on its exact geometric circle. Bias it toward the rear projection of the palm.
    stats=[]
    for (j,s),(target,hr) in zip([(9,1),(16,-1)],goals):
        U=j-2;F=j-1
        shoulder=points(coord(G,U))
        a=norm(T[U]-M[U,:3,3]);b=norm(T[F]-M[F,:3,3])
        vec0=target-shoulder;d=unit(vec0);length=norm(vec0)
        h=np.clip(length,abs(a-b)+.1,a+b-.15)
        goal=shoulder+h[:,None]*d
        reach=(a*a-b*b+h*h)/(2*h)
        pole=vec(s*(1.-.53*window(61.31,62.17,65.72,66.44)),.05,-.92+0*t)
        if s>0:pole=blend(pole,np.array([.82,-1.04,-.9]),seg(85.8,86.94))
        neutral=unit(off(pole,d))
        ideal=off(-axis(hr),d)
        w=window(54.74,55.49,73.54,74.01)+seg(85.92,86.87)*(s==1)
        turn=unit(ideal+neutral*(.42-.25*w)[:,None])
        perpendicular=np.cross(d,neutral)
        theta=np.arctan2(np.sum(turn*perpendicular,axis=1),np.sum(turn*neutral,axis=1))
        theta=smooth(np.clip(theta,-.92,.92),4.45)
        if s==1:
            theta+=np.radians(curve((86.25,0),(86.78,18),(87.04,26),(87.35,14),(88.45,13),(90.6,12)))
        main=neutral*np.cos(theta)[:,None]+perpendicular*np.sin(theta)[:,None]
        E=shoulder+d*reach[:,None]+main*np.sqrt(np.maximum(0,a*a-reach**2))[:,None]
        u=unit(E-shoulder);v=unit(goal-E)
        x=unit(np.cross(v,u))
        ur=np.stack([x,u,np.cross(x,u)],-1)
        fore=np.stack([x,v,np.cross(x,v)],-1)
        # Swing and twist are separated in the actual V18 wrist rest basis.
        local=fore@Mi[F,:3,:3]@M[j,:3,:3]
        q=Rot.from_matrix(local.swapaxes(-1,-2)@hr).as_quat()
        twist=np.unwrap(2*np.arctan2(q[:,1],q[:,3]))
        twist-=np.round(np.median(twist)/(2*np.pi))*2*np.pi
        fore=fore@euler(0,np.degrees(twist)*.94,0)
        parent=G[:,U-1,:3,:3]
        for bone,A in [(U,ur),(F,fore),(j,hr)]:
            R[:,bone]=np.swapaxes(parent@M[bone,:3,:3],1,2)@A
            parent=A@Mi[bone,:3,:3]
        stats.append(np.stack([length,norm(goal-target),angle(axis(hr),v),np.degrees(twist)],-1))
    return np.array(stats)

def compose():
    R,G=one(source)
    loc=source['loc'][start:end+1].astype(float)
    page0=source['paper'][start:end+1].astype(float)
    pen0=source['pen'][start:end+1].astype(float)
    hR=pen0@np.linalg.inv(pen_local)
    page,left,right,turn=write_track(page0,pen0,hR)
    for s in (1,-1):finger_action(R,s)
    reach=window(86.23,87.12,90.61,91.4)
    R[:,6]=R[:,6]@euler(6.*reach,0,-21.9*reach)
    G=fk(R,loc)
    neck=throat(R,G,loc)
    goals=arms(R,G,right,left,neck)
    stats=solve(R,G,goals)
    G=fk(R,loc)
    pen=right@pen_local
    release=4397-start
    flight=(fr>4397)&(fr<4445)
    dt=t[flight]-4397/60
    mass=np.array([0.,0.,7.1])
    orient=rot(pen[release])@euler(205*dt,-175*dt,45*dt)
    center=xform(pen[release],mass)+vec(17*dt,-19*dt,1.5*dt-490*dt**2)
    pen[flight]=tx(orient,center-mul(orient,mass))
    fall=(fr>4407)&(fr<4496)
    dt=t[fall]-4407/60
    rest=page[4407-start]
    after=np.maximum(0.,dt-.17)**2/(dt+.001)
    offset=vec(23*dt+3*np.sin(4*after),-8*after,-10*dt-277*dt**2)
    page[fall]=tx(euler(-56*after,87*after,-52*after)@rot(rest),xform(rest,offset))
    view=page@np.linalg.inv(page0)@source['paper_view'][start:end+1]
    q=rots(R)
    out=dict(source)
    out['show_pen']=source['show_pen'].copy()
    out['show_pen'][4398:4445]=True
    out['show_paper']=source['show_paper'].copy()
    out['show_paper'][4408:4496]=True
    for name in ('ink_first','ink_end','sheet'):
        out[name]=source[name].copy()
        out[name][4408:4496]=out[name][4407]
    ind=np.rint(source["source_time"]*60).astype(int)-start
    focus=source['focus'][start:end+1].copy()
    focus[:,2]=points(page);focus[:,3]=points(pen)
    for j,k in ((9,4),(16,5)):focus[:,k]=xform(G[:,j],T[j])
    for k,v in dict(q=q,paper=page,paper_view=view,pen=pen,focus=focus).items():
        out[k]=v[ind].astype(source[k].dtype)
    out['q'][:,:6]=source['q'][:,:6]
    out['q'][ind<at(86.23),6]=source['q'][ind<at(86.23),6]
    for j in list(range(10,14))+list(range(17,27))+[42]:out['q'][:,j]=source['q'][:,j]
    return out,stats
if __name__=='__main__':
    startlog()
    out,stats=compose()
    for n,j in enumerate((9,16)):
        for a,b in [(37.2,54.7),(54.7,56.91),(56.91,60.15),(60.15,61.79),(61.79,66.43),(66.43,67.7),
                    (67.7,70.22),(70.22,72.6),(72.6,74.11),(74.11,85.80),(85.8,87.23),(87.23,90.62)]:
            v=(t>=a)&(t<=b);u=stats[n,v]
            print(j,a,'max',u.max(0).round(2),'at',t[v][u.argmax(0)].round(3),'min roll',round(u[:,3].min()))
    np.savez_compressed(here/'build.npz',**out)
    (here/'build.npz').replace(here/'Q.npz')
    log('Q.npz 动作包导出，已保留口型/身体/笔画时序和回忆索引。下一步运行检查。')
