"""Reversible replacement for medallion/Q.npz, using the same rig and clock."""
from acting import *
from loop import ribbon

def paper(b,g):
    # The far hand brings the prize around the waist. The near hand finds the
    # other edge. Hold low for the handwriting, then raise it towards the boy.
    p=at([(406,18.8,.4,53.4),(407.4,17.9,1.,55.2),(408.59,19.,-1.,53.8),
        (409.84,17.8,1.,56.1),(410.49,18.4,1.,54.4),(411.4,18.8,0.,53.2),
        (412.5,18.2,-.5,54.9),(414.2,18.9,1.,54.4),(416.74,17.7,1.,54.8),
        (418.23,18.7,.7,53.4),(419.27,18.7,0,54.7),(420.39,16.4,.3,59.4),
        (425.65,18.7,.4,54.4),(426.04,17.6,3.,55.6),(426.29,15.4,10.8,55.4),
        (426.56,11.,20.5,54.8),(426.87,-3.5,22.,58.4),
        (427.19,-15.,16.,61.4),(427.58,-18.5,4.3,69.9),(427.98,-20.4,.5,78.6),
        (428.37,-19.8,-.2,79.9),(428.85,-18.6,-.65,78.8),(429.49,-19.15,.24,80.6),
        (429.89,-20.,.4,78.8),(430.36,-22.9,-.2,68.1),(431.21,-25.3,.2,57.3),
        (431.51,-25.53,.1,56.95),(432.33,-25.72,.16,57.5),(432.85,-25.41,-.02,57.2),
        (433.24,-26.45,.12,59.73),(433.74,-28.3,-.29,68.4),
        (434.14,-28.9,-.06,71.3),(434.42,-29.5,.13,72.6),
        (434.89,-32.2,.31,77.5),(435.22,-35.1,.87,80.3),(435.78,-36.2,.5,81.7),
        (436.31,-36.4,-2.,82.3),(437.23,-35.7,-.41,81.2),(437.82,-34.81,.19,80.73),
        (438.39,-32.6,1.6,77.3),(439.22,-32.8,2.4,76.1),(439.83,-34.4,.45,78.6),
        (440.26,-34.8,.76,79.3),(440.63,-33.6,.4,77.6),(441.,-33.,.14,74.9),
        (441.25,-32.,-.14,68.2),(441.39,-30.,-.63,59.1),(441.66,-26.,-1.,45.)])
    p+=mix(g.loc,np.broadcast_to([26.,0.,0.],g.loc.shape),ease(426.21,427.64))
    p+=xyz(lag(g.twist,.10)*.06,lag(g.twist,.08)*.23,lag(g.weight,.04)*.56)*(1-ease(425.78,426.31))[:,None]
    p[:,2]+=(.17*swing(.49)+.10*swing(.79))*(1.-ease(430.56,431.5)+ease(433.2,433.72))
    # The loops of the back bow sit behind the dress. Carry the disc clear
    # of both the waist and the moving lower ribbons until it rounds the hip.
    p+=xyz(curve(406,6.5,409.1,7.5,411.5,6.5,416.44,7.,419.41,6.9,420.37,6.,425.88,6.6,426.32,4.5,426.58,1.7,426.85,0),
           curve(426.36,0,426.57,1.55,426.83,0),
           curve(406,6.7,409.13,6.,410.5,6.1,411.21,6.5,414.2,6.6,418.,7.,420.3,6.,425.8,6.6,426.34,5.6,426.58,5.,426.91,1.,427.18,0))
    tilt=curve(406,78,409,74,411,81,414,78,418,76,420.5,85,425.9,76,426.41,55,426.83,11,
          427.2,-23,427.91,-54,428.49,-58,429.52,-54,430.28,-33,431.44,-1.4,432.5,1,
          433.05,-1,433.71,-37,434.14,-35,434.42,-33,435.4,-23,437.41,-21,
          438.68,-37,439.3,-39,440.3,-24,441.,-33,441.16,-27,441.3,-4,441.7,5)
    tilt+=curve(406,26,416,26,420,23,426,27,426.33,24,426.57,5,426.83,0)
    held=1-ease(425.61,426.36)
    tilt-=held*(24.2+1.45*swing(.529))
    p+=xyz(-.46+.52*swing(.53),.75*swing(.427),-.38+.71*swing(.57))*held[:,None]
    p[:,0]+=curve(433.56,0,434.04,1.32,434.31,1.29,434.66,.44,435.52,1.8,435.9,1.65,436.45,0,439.31,0,439.89,4.14,440.20,4.02,440.66,0)
    roll=curve(406,2,409,-4,411,1,416,-2,419,2,420.5,-2,426,-1,426.83,-8,427.64,5,428.,0,429.,-4,430.,2,431.5,.5,432.4,-.7,433.64,-1.,434.5,.64,
               436,2.,437.84,4.,438.61,-5.,439.5,3.,440.14,-2.,441.,1.,441.6,-7.)
    yaw=curve(406,-92,411,-85,415,-90,419,-93,420,-91,426,-88,426.82,-132,427.35,-104,428.,-86,429.78,-93,431.4,-90,433.3,-90,435,-86,436.56,-98,438,-89,439.3,-101,440.1,-85,441.6,-90)
    return p,rz(yaw)@rx(tilt)@ry(roll)

def digits(a,s,t,active):
    # Stagger the outer fingers. A paper grip keeps its thumb, index and middle
    # pads registered on the rim; the little finger and ring fingertip can breathe.
    g=a.r=='G'
    if g:
        curl=curve(406,14,425.8,18,426.37,9,426.81,14,427.37,5,429.81,12,434.41,4,434.81,8,435.11,22,435.56,11,436.1,6,436.68,21,437.32,17,438.87,10)
        curl+=s*curve(434.41,1,435.09,7,435.88,-4,436.52,3,437.76,0)
        curl+=.24*s*lag(a.swingdot,.11)*ease(435.43,436.65)
        fan=curve(426,1.,426.35,5.,427.04,3.,427.9,1.,434.5,2.,434.75,6.,435.3,1.,436.,5.,436.83,1.,438,2.)
    else:
        curl=curve(406,22,407.37,14,408.19,23,409.74,16,410.69,21,411.65,27,412.32,8,412.87,12,413.93,15,416.29,19,417.27,12,418.01,22,419.47,18,420.51,10,426.,15,427.8,9,428.37,23,429.,15,431.68,21,432.64,15,433.56,3,434.4,9,440.91,9,441.28,4,441.53,18,441.81,14,442.14,4,442.32,8,442.51,2,442.66,18,443.,12)
        curl+=s*curve(406,-4,408,-9,410,-4,411,-8,412.51,3,413.3,-2,418,4,419.7,-2,420.5,3,426,-3,429,4,432,0,442,0)
        fan=curve(406,2,409,1,411,1,412.29,5,413.2,1,417.35,4,418.4,1,420.53,3,426,1,427.75,4,429,1,433.57,6,434,2,441,1,441.39,5,441.62,2,442.31,7,442.52,8,442.72,1,443,3)
    curl+=1.84*swing(.744,.6*s)+1.07*swing(.42)
    root=a.index['thumb.01'+t]
    fitted=read('medallion/grips.npz')[a.r+t[1]]
    free=np.broadcast_to(I,(N,15,3,3)).copy()
    free[:,0]=pose(.40*curl+4,s*(4+.15*curl),s*(.2*curl+7-.7*fan))
    free[:,1]=rx(.36*lag(curl,.022)+5)
    free[:,2]=rx(.39*lag(curl,.056)+3)
    for k in range(4):
        j=3+k*3
        amount=lag(curl,.018*k-.021)
        spread=lag(fan,.015*k)
        free[:,j]=pose((.62+.18*k)*amount+k*1.78,0,s*(1.6-k)*spread)
        free[:,j+1]=rx((.72+.16*k)*lag(amount,.029)+2.4*k)
        free[:,j+2]=rx((.39+.09*k)*lag(amount,.046)+1.34*k)
    secure=np.broadcast_to(fitted,free.shape).copy()
    pressure=curve(406,3,407.6,10,410.29,4,413.,12,416.,5,418.,11,419.67,5,420.45,13,426.,4,427.68,11,428.46,6,429.61,15,430.81,5,431.65,8,432.16,12,432.77,5,433.41,6,434.37,3,435.42,10,437.68,6,438.35,12,439.27,5,440.31,14,441,3)
    pressure=lag(pressure,s*.074)+2.2*swing(.78,s*.57)
    secure[:,12]=secure[:,12]@pose(pressure*.6,0,-s*(2.8+1.6*swing(.61,.45*s)))
    secure[:,13]=secure[:,13]@rx(lag(pressure,.04))
    secure[:,14]=secure[:,14]@rx(lag(pressure,.06)*.56)
    secure[:,11]=secure[:,11]@rx(.26*pressure)
    a.q[:,root:root+15]=blend(free,secure,active)

def hold(a,p,R):
    g=a.r=='G';fit=read('medallion/grips.npz')
    for s,t in sides:
        ref=np.diag([s,1,1])
        # Each wrist can orbit a circle in the paper plane without losing grip.
        if g:
            ang=curve(406,-28,408.2,-32,411.57,-29,415,-32,418,-28,420,-33,426,-30,426.81,-22,427.54,-25,428.41,-31,429.52,-34,430.49,-24,431.27,-15,432.65,-16,433.86,-1,434.45,-1,435,-13)
            ang+=s*curve(406,2,410,-2,415,2,419,-1,426,-3,427.96,3,429.5,-3,431.38,.4,432.19,-1.4,433.8,0)
            ang+=curve(406,12,410,14,415,11,419,13,420.4,17,425.72,12,426.2,0)
            active=1-ease(434.52+.039*s,435.22+.065*s)
            if s>0:active*=1-ease(425.93,426.41)+ease(427.04,427.58)
            pole=xyz(4.,-s*8.,-8.)
        else:
            ang=curve(433.,-5.,433.82,-3.,434.41,-3.,434.84,-22.,435.68,-28.,437.28,-31.,438.51,-24.,439.36,-21.,440.46,-29.,441,-24.,441.18,-22.,441.41,-6.)
            ang+=s*curve(434.33,0,435.23,-2,436.82,3,438.67,-1,439.7,3,441.2,-1)
            active=ease(432.88-.091*s,433.66-.04*s)*(1-ease(441.26 if s<0 else 441.18,441.58 if s<0 else 441.49))
            pole=xyz(-7.,s*8.,-10.)
        frame=R@ry(-s*ang)
        goal=p+mv(frame,ref@fit[a.r+'p'])
        axis=frame@ref@fit[a.r+'r']@ref
        if g:
            take=ease(434.43+.036*s,435.18+.046*s)
            back=pulse(434.37+.022*s,434.69+.026*s,435.2)
            goal+=xyz(10* take+5.8*back,-s*(6*take+3.*back),-9*take+3.3*back)
            axis=axis@rx(-14*take)
            if s>0:
                clear=4.65*pulse(425.73,425.97,426.26)+4.65*pulse(427.31,427.57,427.8)
                goal+=mv(R,xyz(clear,0.,clear*.24))
        else:
            ready=1.-ease(433.49-.046*s,433.866-.046*s)
            clear=4.66*ready+1.6*pulse(433.61,433.71,433.81)
            goal+=mv(R,xyz(-s*clear,-.1*clear,-.62*clear))
            if s>0:
                withdraw=ease(441.066,441.24)
                goal+=mv(R,xyz(-4.9*withdraw,-1.1*withdraw,-4.3*withdraw))
            else:
                # Lift the right hand outside the rim, then catch the loop.
                lift=ease(440.8,441.16)
                goal+=mv(R,xyz(5.7*pulse(440.72,440.94,441.17),0.,0.))
                target=at([(440.8,-10.,-17.,69.),(440.97,-8.,-16.,73.8),
                    (441.09,-5.,-14.8,78.8),(441.23,-2.3,-9.4,80.4),
                    (441.38,-1.5,-5.4,74.2),(441.57,-4.,-1.,65.)])
                goal=mix(goal,target,lift)
                axis=blend(axis,aim(xyz(.92,.22,-.31),xyz(.13,1.,.33)),lift)
        # Opposite the palm axis is the elbow direction that asks least of
        # the wrist. Keep some elbow weight out and down to avoid a singularity.
        h=a.p('upper_arm'+t)
        direction=unit(goal-h)
        pref=-axis[:,:,1]
        pole=pole+pref*curve(406,18,426,17,426.62,7,427.77,16,429.83,17,431.3,14,433.25,14,434.3,12,435.3,17,437.88,19,440.81,16,441.55,8)[:,None]
        err=norm(goal-h)-sum(a.length[a.index[n+t]] for n in ('upper_arm','forearm'))+.14
        j=np.argmax(np.where(active>.99,err,-1e4))
        print(a.r,t,'reach excess',round(err[j],2),'at',round(T[j],3),flush=True)
        if g:
            # Bend the elbows behind the back, allowing the forearms to
            # descend to the ribbon, with the palms facing each other.
            swivel=-s*(curve(406,41,407.48,46,409.13,35,410.12,41,412.27,32,413.38,41,416.67,39,419.39,34,420.36,49,425.94,37)
                       +s*(4.5*swing(.61)+a.twist*.72)-.8*swing(.32,s)-17.)
            hold=mv(matrix(direction*swivel[:,None]),np.array([.0,-s,.0]))
            pole=mix(hold*16,pole,ease(425.82,426.33))
        if not g and s<0:
            pole=mix(pole,np.broadcast_to([-12.,-7.,-17.],pole.shape),ease(440.82,441.08))
        a.ik(s,goal,pole,axis,active)
        hname='hand'+t
        w=rotvec(a[hname]);mag=norm(w)
        # During hand changes guide the wrist from its own local neutral axis,
        # rather than spinning the palm against the turning forearm.
        cap=41.+(22.-9.*gate(441.14,441.24,441.52,441.7))*ease(.73,1.,active)
        a[hname]=matrix(w*np.minimum(1.,cap/np.maximum(1e-7,mag))[:,None])
        a.update(hname)
        digits(a,s,t,active)
        if not g and s<0:
            j=a.index['thumb.01'+t]
            held=fingers([21.,1.,11.,22.,13.,43,59,66,68,48,54,53,51],s)
            for k in range(5):
                start=441.02+.016*k; stop=442.534+.009*k
                amt=gate(start,start+.332,442.411+.003*k,stop)
                for joint in range(k*3,k*3+3):
                    a.q[:,j+joint]=blend(a.q[:,j+joint],held[joint],amt)
    a.solve()
    if not g:
        turn=gate(441.29,441.50,441.59,441.95)
        a.target('upper_arm.L',rz(14.*turn)@a.w('upper_arm.L'))
        a.solve()
        # Release the guiding arm earlier than the throwing hand. Damp
        # the capture's isolated high-velocity wrist roll, preserving the
        # arm trajectory and exact finger release frame.
        a['forearm.L']=rx(curve(441.74,0,442.08,-7,442.28,-17,442.41,-6,442.56,0))@a['forearm.L']
        a['forearm.R']=rx(.4*curve(441.84,0,442.12,-9,442.29,-14,442.41,-10,442.495,-1,442.55,0))@a['forearm.R']
        arm=ease(441.72,442.12)
        for node,sigma in [('forearm.L',1.18),('upper_arm.R',.55),('forearm.R',.71),('hand.R',.495)]:
            filtered=Rot.from_matrix(smooth(a[node],sigma)).as_matrix()
            if node.endswith('.R'):
                delayed=Rot.from_matrix(lag(filtered,1.44/60)).as_matrix()
                filtered=blend(filtered,delayed,ease(442.10,442.44))
            a[node]=blend(a[node],filtered,arm)
        a.solve()

def generate(name):
    b,g=Rig('B'),Rig('G')
    for a in [b,g]:
        legs(a)
        torso(a)
        arms(a)
    p,R=paper(b,g)
    for a in [b,g]:
        hold(a,p,R)
        follow_through(a)
    qb,qg=quat(b.q),quat(g.q)
    b1=place_soles_exact(qb,b.loc.astype('f'),'B')
    g1=place_soles_exact(qg,g.loc.astype('f'),'G')
    p+=mix(g1.loc-g.loc,b1.loc-b.loc,ease(433.7,434.57))
    b,g=b1,g1
    p,R=fly(b,p,R)
    cord,verts,tris=ribbon(b,p,R)
    out=dict(old,b=qb,g=qg,b_loc=b.loc,g_loc=g.loc,medal=M4(p,R).astype('f'),
             cord=cord.astype('f'),cord_verts=verts.astype('f'),cord_tris=tris)
    for key,v in out.items():
        assert old[key].shape==v.shape and old[key].dtype==v.dtype and np.isfinite(v).all(),key
    np.savez(here/name,**out)
    for a in (b,g):
        speeds=norm(rotvec(tr(a.q[:-1])@a.q[1:]))
        print(a.r,'peaks',[ (str(a.names[i]),float(speeds[:,i].max().round(1)),float(T[speeds[:,i].argmax()].round(3))) for i in range(58) if speeds[:,i].max()>10])
        for s,t in sides:
            w=norm(rotvec(a['hand'+t]))
            ix=(T>426)&(T<435.2) if a.r=='G' else (T>433)&(T<441.54)
            print(a.r,t,'wrist median/max/at',np.median(w[ix]).round(2),w.max().round(1),T[w.argmax()].round(3))
            print('wrist samples',w[np.rint((np.array([406,415,420,426.6,427.3,428.6,430.83,432.2,433.8,434.21,435.1,436.6,438.4,440.8,441.2,441.44,442.23])-406)*60).astype(int)].round())
    print('render ready',here/name)
if __name__=='__main__':generate(sys.argv[1] if len(sys.argv)>1 else 'draft.npz')
