"""Character staging of Powder Snow. One clock, seven rigs. All angles in degrees."""
from core import *
from portal import atkeys
from phrasing import free_hand,natural_grip,diaphragm,counterstep
from fixtures import grand,rendercord,getprop,swingarm
sys.path.append(str(ROOT/'pad'))
from cameras import camera_args
PIANO=mat(Rz(119),(-169,67,0))@tr(0,-42,0)
def yawof(p):return math.degrees(math.atan2(p.world[1,0],p.world[0,0]))
def loc(p,i=1,point=None):
    return at(p.world,p.pt(i,point))
def center(p,i=5,eye=False):
    h=p.r.h[i].copy()
    if i==5:h+=V(0,-2.1,6.4 if p.who=='T' else 4.8)
    return loc(p,i,h)
def hair(p,t,force=1.,turn=0.,lift=0.):
    phase=t+(2.15 if p.who=='R' else .3)
    # Head movement is separated from cloth and the four long hair joints.
    straight=p.who in ('S','Y')
    head=p.skin[5,:3,:3]
    pitch=math.degrees(math.asin(clamp(head[2,1],-1.,1.)))
    wag=sin(phase*2.41+.49*sin(phase*1.749))
    gust=.56*wag+.35*sin(phase*4.38)+.09*cos(phase*8.5)
    loft=force*(9+4.9*gust+1.68*sin(phase*1.24))+lift
    if not straight:loft*=1.1
    pitch=clamp(pitch,-22.,20.)
    p.set(20,(-.74*pitch+loft)*(1. if straight else .68),-turn*.28,-.4*turn+2.8*wag*force)
    p.set(21,-pitch*.23+3.3*force*sin(phase*2.41-.57)+.36*loft,-turn*.03,1.8*force*cos(phase*2.4)-turn*.25)
    p.set(22,-loft*.51+force*5.5*sin(phase*2.38-1.03),turn*.06,force*4.2*sin(phase*2.16-.84)+turn*.19)
    p.set(23,-loft*.37+force*6.7*sin(phase*2.46-1.87),turn*.14,force*5.2*sin(phase*2.4-1.6)+turn*.29)
    for j,s in ((26,1),(42,-1)):
        p.set(j,-pitch+force*6.*sin(phase*6.14+.22*s),turn*.08,4*s+force*4*sin(phase*5.41)+turn*.22)
    p.breeze=(.28*force+.045*turn,.54*force+lift*.031,phase*3.65)
    return p.refresh()
def piano(t):
    if 245.4<=t<=251.05 and (ROOT/'depart/Q.npz').exists():
        m=data('depart/Q')
        i=min(len(m['q'])-1,max(0,fnum(t)-int(m['start_frame'])))
        p=Pose('S',m['q'][i],m['loc'][i])
        p.mic=arr(m['mic'][i])
        p.seat=m['seat'][i]
        att=step(246.,247.,t)
        p.add(5,6*(1.-att),-4+8*sin(beat(t)*.19))
        return hair(p.refresh(),t,1.+.68*gate(t,248.3,249.9,250.55,251.34),7*arc((t-249.)/2.),5.)
    t=clamp(t,0.,245.4)
    p=atkeys(t)
    p.mic=arr(data('depart/fixed')['mic'])
    b=beat(t);e=sound(t)
    song=gate(t,120.6,129.3,229.64,232.1)
    rec=play(t,(0,0,0,0),(5,4,-5,1),(8,-5,8,-4),(12.15,1,0,0),(20,6,-14,-4),(25,2,5,4),(27.5,-6,8,0),(32,10,-9,4),(34,-2,-6,2),(95,4,7,4),(99,6,-7,1),(103,1,2,-4),(106,-6,6,0),(111,3,2,0),(112.7,0,3,0),(113.2,-14,-28,4),(114,-17,-40,6),(114.77,-9,-20,-2),(116.7,8,7,-3),(120,5,-1,-1),(123.31,1,0,0),(125.55,-15,3,-2),(126.6,-7,0,0),(128.72,-2,3,1),(130.72,-11,0,2),(131.43,-16,0,2),(132.3,-12,6,3),(135.45,-19,3,0),(137.68,-14,1,3),(141.61,-22,-5,3),(143.4,-12,-2,-2),(148.42,-9,5,-4),(150.1,-12,7,-6),(152.32,-21,3,2),(154.66,-11,-2,1),(158.46,-15,-9,-4),(161.3,-7,-1,-2),(164.21,-18,6,1),(170.12,-12,4,4),(175.86,-22,0,1),(178.22,-16,-4,3),(182.65,-11,-6,0),(185.5,-18,5,3),(187.35,-14,0,-2),(188.35,-9,-4,-3),(188.57,-8,-9,-4),(188.98,-15,-46,-6),(189.23,-16,-50,-6),(189.94,-11,-38,0),(191.3,-10,0,0),(196.85,-7,0,0),(200.86,-13,-9,-2),(201.66,-15,-38,-6),(202.26,-10,-33,-5),(203.45,-16,0,0),(207.74,-23,5,0),(210.81,-14,-1,-4),(214.25,-11,-9,-2),(219.15,-20,-4,4),(220.8,-13,-2,3),(223.08,-11,4,-1),(225.25,-17,4,-5),(227.2,-24,1,-3),(228.92,-19,-3,1),(230.45,-6,7,-5),(233.24,4,12,-2),(241.6,7,-8,3),(244,-4,-8,2),(245.4,6,-2,0))
    nod=(2.2+1.2*e)*sin(b*.5-.23)+1.4*sin(b*.247)
    if song>.5:nod=nod*.67-.92*voice(t,'Y')[0]
    rec+=V(nod,1.8*sin(.63*t+.91),1.7*sin(b*.263))
    p.set(4,*(rec*[.36,.42,.31])).set(5,*(rec*[.64,.58,.69])).refresh()
    p.face(t)
    p.smile=gate(t,201.22,201.89,202.6,203.8)
    return hair(p,t,.73+song*.22+e*.37,rec[1]*.23,2.5+e*2.4)
def pianist(g,p,t,cam,instrument=True,boom=True,hide=0):
    g.draw(p,cam,.88)
    if instrument:grand(g,t,cam,p.world,hide,boom,False)
    if boom:
        g.objdraw('mic',cam,t,p.world@p.mic)
def walking(t,mode,hold=False):
    m=data(('walk/' if mode=='throw' else 'walk/stride/')+mode)
    i=(fnum(t)%300 if mode=='idle' else int(clamp(fnum(t)-round(float(m['start_s'])*60),0,len(m['q'])-1)))
    if hold and mode=='throw':i=m['hold_index'][i]
    p=Pose('T',m['q'][i],m['loc'][i])
    if mode=='throw':
        cam=movecam(*(m[key][i] for key in ('eye','right','up','forward','vfov_deg')))
        return p,cam
    return p
def watcher(t,mode='theatre'):
    p=walking(t,'idle')
    # Torso is a beat behind the change in his gaze. His hands stay buried in his pockets.
    if mode=='ward':
        dx=play(t,(35,-5,-2,0),(38,0,6,0),(40,1,-6,-2),(41.4,3,-8,0),(42.2,6,-9,-1),(42.85,11,-12,-2),(44.1,9,-13,-3),(45.8,19,-22,-7),(49.1,16,-20,-4),(55,8,-12,0),(62,5,-7,0),(62.83,3,3,0),(63.66,1,5,0),(65.28,9,-4,1),(66.5,11,-6,5),(70,9,-11,2),(74,6,-15,1),(80.26,11,-7,2),(81.95,14,-10,1),(82.29,-3,14,0),(83.65,-5,23,1),(85.32,-5,18,1),(85.78,-9,47,-4),(86.25,-9,69,-4),(87.62,-2,72,-3),(90,1,72,-3))
        p.add(3,0,19*step(85.62,86.47,t),0)
        p.jaw=.27*gate(t,41.8,42.1,44.4,44.9)*(.57+.43*cos(t*24.3))
    elif mode=='street':
        dx=play(t,(150,2,-8,1),(155,4,6,3),(158,-9,14,-1),(160,0,3,-1),(165,3,2,2),(169,-8,-8,-2),(171.4,1,-7,3),(172.58,-2,-1,0),(173.37,-10,3,1),(175.61,-39,7,2),(177.38,-46,12,2),(179,-35,8,-1),(301,-6,-13,-6),(307,-14,7,0))
    elif mode=='intimate':
        dx=play(t,(214,9,-3,3),(215.39,15,-5,5),(216.98,23,-8,7),(218.81,19,-9,8))
    else:
        dx=play(t,(90,-13,0,0),(205,-16,1,1),(213,-21,-4,0),(233,-11,-9,3),(237,-17,13,0),(260,-13,4,0),(270.05,-16,7,2),(271.8,-12,-29,-5),(273,-14,-32,-2),(282,-14,16,-2),(282.5,-8,10,0),(283.86,-17,4,1),(285.67,-19,-1,-3),(310,-11,-3,1),(334,-19,4,0),(390,-21,-6,5),(394.5,-17,0,1),(397.01,-18,2,0),(397.8,-21,0,-1),(399.85,-12,-6,-3),(401.68,-19,-3,-1),(420.32,-17,3,0),(421.16,-23,7,-1),(422.65,-15,11,2),(423.96,-13,10,1),(448,-28,-8,1),(451,-31,4,0))
        if 282<=t<=286:p.add(2,5.1*arc((t-282)/3.6))
        p.jaw=.35*gate(t,397.,397.8,399.55,400.1)
    dx+=V(.96*sin(t*2.01),1.23*cos(t*1.42),.64*sin(t*1.74))
    p.add(4,*(dx*[.37,.32,.38])).add(5,*(dx*[.63,.68,.62]))
    p.breeze=(.13,.25,2.3*t)
    return p.refresh()
def notebook():
    if not pages4:return data('pad/fold/B')
    return data('pad/leaves/fan' if os.getenv('PS_FAN','1')=='1' else 'pad/leaves/take')
def hospital(t):
    k=fnum(t)
    m=notebook()
    p=Pose('W',m['q'][k],m['loc'][k])
    p.jaw=float(m['jaw'][k])
    if pages4 and os.getenv('PS_FAN','1')=='1':p.round=.62*gate(t,85.42,85.54,85.617,85.72)
    return p,framecam(*camera_args(m,k,p.world))
def penpaper(g,p,t,cam):
    k=fnum(t)
    m=notebook()
    g.draw(p,cam)
    if m['show_paper'][k]:
        M=p.world@m['paper'][k]
        mask=(60^(1<<int(1+m['leaf'][k]))) if pages4 else 0
        if pages4 and (3763<=k<3794 or 4280<=k<4297):mask=60
        g.objdraw('folio',cam,t,M,hide=mask,count=int(m['ink_end'][k]))
        if pages4 and ((3763<=k<3794) or (3978<=k<4049) or (4280<=k<4297)) and hasattr(g,'get'):
            from quarto_lens import peel
            peel(g,cam@M,t)
    if m['show_pen'][k]:g.objdraw('pen',cam,t,p.world@m['pen'][k])
    if 3312<=k<3407:g.objdraw('ward_tray',cam,t,p.world)
def little(t):
    m=data('medallion/final/souvenir')
    i=int(clamp(fnum(t)-int(m['start_frame']),0,len(m['b'])-1))
    return (Pose('B',m['b'][i],m['b_loc'][i]),Pose('G',m['g'][i],m['g_loc'][i]),m,i)
def token(g,t,m,i,cam,cord=True):
    g.objdraw('medal',cam,t,m['medal'][i],4)
    if cord:rendercord(g,t,cam,m,i)

# The concert score and its distinct wrist paths live in phrasing.py.
@lru_cache(None)
def feet(who):
    m=dict(data('footwork/promenade/'+who))
    if who=='Y':
        z=data('footwork/promenade/union/breath')
        a,b=int(z['start']),int(z['stop'])
        for k in ('q','loc','ankle_world_cm'):
            m[k]=m[k].copy()
            m[k][a:b]=z[k]
    from scipy.ndimage import gaussian_filter1d as blur
    yaw=np.unwrap(np.arctan2(m['world'][:,1,0],m['world'][:,0,0]))*180/pi
    m['spin']=np.clip(blur(np.gradient(yaw)*60,7)*.153,-34.,34.)
    velocity=blur(np.gradient(m['world'][:,:2,3].astype(float),axis=0)*60,5,axis=0)
    m['travel']=np.tanh(np.linalg.norm(velocity,axis=1)/31.)
    m['energy']=blur(curves['vocal_'+who],9)
    m['beat']=blur(curves['onset'],3)
    m['song']=blur(mouth[who],7)
    return m
@lru_cache(None)
def microphone(who):
    m=data('grip/'+who)
    p=Pose(who,m['q'])
    return p,arr(m['mic'])
def holdmic(p,t,gain=1.,out=0.):
    base,m=microphone(p.who)
    return natural_grip(p,t,gain,base,m,out)
# Head direction and phrasing are independent for the two vocalists, including the overlaps.
RVOICE=[
 (0,6,5,-2,.04),(108,-3,3,0,.62),(110.5,-9,0,2,.94),(111.7,4,-11,-3,.8),(114.3,14,-14,-7,.3),
 (186.65,11,-14,-4,.71),(187.49,-12,-8,2,1),(190.6,-3,8,3,.99),(192.73,3,-10,-4,.93),(194.81,-8,-6,-5,1),(196.8,-16,1,5,1),(198.75,-3,-12,8,.97),(200.6,-13,-21,-3,.99),(201.67,-8,-21,-4,.9),(202.48,3,-9,0,.84),(203.36,-6,-2,0,1),
 (207.69,-12,7,5,.97),(211,-3,-13,-3,.99),(213.99,-18,5,-5,.94),(218.5,-6,11,2,1),(221.84,-15,-11,4,.975),(223.5,-5,7,-4,1),(225.9,-13,-4,-2,.993),(228.41,-20,6,5,.97),(230.26,5,5,-2,.72),(232.3,10,10,5,.16),
 (244.5,6,-15,1,.23),(247.17,12,-10,-3,.31),(249.45,1,-32,3,.46),(251.75,7,-8,5,.58),(252.87,2,3,2,.88),(253.53,-7,7,-3,1),(256.6,-12,-6,-1,.98),(258.95,3,4,6,.98),(261.3,-18,13,-4,1),(262.31,-8,17,3,.98),(263.71,0,-20,-5,.97),(264.76,-4,-10,-5,.98),(268.71,-7,4,1,1),(271.21,4,7,0,.95),(273.67,-4,-8,8,1),(276.2,-6,-13,6,1),(277.96,-15,8,-7,.94),(281.27,-4,1,2,1),(284.99,-13,-7,-5,.97),
 (285.78,4,-29,3,.76),(286.74,2,-26,3,.69),(287.62,-7,-5,-7,1),(291.81,-11,12,-4,.98),(295.05,6,-9,3,1),(298.62,-13,-12,-3,.95),(300.16,5,-28,4,.79),(301.34,-4,-6,0,1),
 (303.6,-19,8,6,.97),(306.42,5,8,-5,.98),(309.28,-15,-14,4,1),(312.65,-5,-9,5,.99),(316.73,2,9,-5,.96),(320.27,-12,4,-2,1),(321.38,5,-21,-6,.94),(322.79,0,-13,1,.79),(323.62,-7,2,8,1),(326.09,-18,16,-4,.97),(327.73,2,-16,4,.85),(328.56,-13,1,-4,1),(331.62,-6,-16,5,.99),(334.5,-13,18,4,.97),(336.45,1,-11,-6,1),(337.88,-13,-6,5,.98),(340.85,-19,0,-5,.94),(343.1,5,11,-6,.994),(343.93,1,1,-2,.85),(344.67,-4,-8,3,.995),
 (347.31,-8,3,-5,.99),(349.92,3,9,3,.89),(352.4,9,-10,0,.45),(355.53,-1,-22,-7,.37),(359.8,6,-13,4,.55),(361.36,11,-2,-2,.74),(362.66,-7,7,-3,1),(365.72,-20,4,4,.95),(366.96,2,-6,-2,.99),(370.64,-16,-5,3,1),
 (374.51,-25,9,-3,.96),(376.77,-14,15,9,1),(378.68,6,-12,-6,.87),(379.66,-9,-16,3,1),(381.35,-19,16,5,.98),(383.67,-21,-9,-6,.97),(386.85,-18,5,4,.95),(389.83,-1,4,0,.9),(391.75,11,-17,-4,.53),(394.52,3,-23,-5,.15),(399,1,4,1,0),(420,12,-16,3,.18),(427.4,0,-26,5,.1),(437.06,-2,3,-5,.12),(445.32,3,11,4,.09),(448.6,4,-19,3,.18),(451,6,-14,0,.16)]
YVOICE=[
 (0,0,2,3,.26),(108,5,-9,4,.71),(110,-12,9,-3,.99),(113,-5,-19,2,.78),(117,-6,-27,-5,.36),(131,-2,-3,0,.98),(151,-8,5,-2,1),(211,0,13,5,1),(214,3,-4,2,.1),(215,-9,2,2,0),(217.8,-18,9,-4,0),(219,-9,1,0,.9),
 (249,2,12,-6,.91),(251.05,5,5,1,.46),(253.22,-4,16,-4,.24),(257.5,2,21,-5,.32),(267.2,-4,7,0,.27),(276.87,7,2,-2,.13),(282,2,-8,-4,.12),(284,7,15,-3,.68),(285.46,-5,3,2,1),(287.55,-19,-12,-5,.97),(289.01,0,12,2,.83),(291.86,1,17,7,.26),(294.1,6,-7,2,.38),(296.94,-9,24,-4,.42),(299.77,6,13,-6,.67),(301.43,-9,5,2,.99),
 (304.48,-17,-12,-5,.97),(307.22,-2,-8,6,1),(311.73,-22,8,7,.98),(315.37,-7,13,2,1),(317.88,3,-5,-2,.98),(320.47,-4,-1,-4,1),(321.62,8,-7,1,.91),(322.62,-12,-2,4,1),(325.39,-20,7,-5,.96),(326.82,-2,21,-5,.72),(327.91,4,16,3,.78),(328.6,-4,1,-3,1),(331.4,-16,-14,5,.96),(334.54,-8,16,-4,.98),(336.72,4,-17,6,1),(338.6,-8,-7,3,1),(342.81,-10,4,-3,.98),(344.44,6,14,4,.74),(347.55,10,25,0,.44),(349.86,3,4,0,.76),(350.57,-6,-4,3,.99),(353.15,-13,4,6,.98),(355.13,-7,3,-4,1),(357.71,1,-11,-6,.99),(360.7,-12,8,-5,.98),(362.38,5,9,3,.84),(364.56,9,18,5,.56),(366.91,-5,3,-5,.99),
 (369.89,-13,-5,2,1),(372.65,-20,9,6,.97),(375.61,-25,-9,-2,.98),(378.63,0,-15,-4,.9),(379.87,-7,18,6,.98),(381.65,-21,-5,2,.99),(384.1,-24,6,4,.96),(386.3,-15,-14,-4,1),(388.4,-21,-6,0,.96),(389.91,-8,4,4,.92),(392.2,9,5,1,.67),(394.58,1,11,-2,.35),(399.61,3,-1,4,.19),(421.37,1,2,3,.35),(423.85,-8,11,-5,.69),(425,0,6,0,.42),(426.2,5,2,4,.05),
 (440.92,7,6,-3,.04),(443.6,3,1,1,.16),(445.36,-2,-8,0,.25),(445.78,-9,-7,4,.19),(446.65,10,4,6,.08),(447.04,12,6,6,.09),(447.81,-3,2,-5,.1),(448.99,-5,3,-4,.21),(451,3,6,-2,.19)]
def sing(t,who,exact=None,foo=False):
    m=feet(who);f=fnum(t)
    p=Pose(who,m['q'][f],m['loc'][f])
    p.world=arr(m['world'][f])
    r=who=='R'
    k=RVOICE if r else YVOICE
    dx,dy,dz,a=play(t,*k)
    # Rina lets the note go and glances across. Yuki turns after placing her weight,
    # breathes in, dips to cue the pickup, and only then raises the microphone.
    if 299.14<t<301.32:
        if r:
            dy-=12.1*gate(t,299.14,299.75,300.29,301.13)
            dx+=4.8*gate(t,300.12,300.44,300.48,300.92)
        else:
            meet=gate(t,299.31,299.95,300.45,301.32)
            dy+=32.4*meet
            dx+=12.*gate(t,299.99,300.26,300.31,300.63)-6.*meet
            dz+=4.8*meet
            a-=.066*meet
    if exact is not None:a=exact
    peak=m['energy'][f];s=m['song'][f]
    speed=m['spin'][f]
    beta=beat(t);h=beta+(.17 if r else 1.54)
    mag=.37+.56*peak+.34*s
    # Use the higher notes to open the sternum. Fast pulses don't make a metronome of the chin.
    pitch=-1.3*s+mag*(2.05*sin(.257*h)+1.45*sin(.503*h-.51))
    weight=mag*(2.8*sin(.123*h)+2.33*sin(.264*h-.86))
    yaw=mag*(3.5*sin(.125*h-1.91)+1.75*sin(.39*h))
    back,chest,chin=diaphragm(who)[f]
    p.carry=counterstep(p,m['travel'][f])
    p.add(2,*(back+V(dx*.065+.36*pitch,dy*.075+yaw*.26,dz*.083+weight*.31)))
    p.add(3,*(chest+V(dx*.091+.42*pitch,dy*.113+.31*yaw+.125*speed-1.88*p.carry,dz*.113+weight*.19)))
    breath=peak*(1.21*sin(.51*h)+.71*cos(.78*h-.5))+.61*sin(2.35*t)
    head=chin+V(dx*.78+breath-1.62*s,dy*.713+1.47*sin(t*1.87)+speed*.14,dz*.67+1.41*cos(.23*h)-weight*.36)
    p.add(4,*(head*[.34,.32,.37])).add(5,*(head*[.66,.68,.63]))
    p.face(t)
    p.smile=(gate(t,446.06,446.93,449.42,451.2) if not r else 0)
    holdmic(p,t,a)
    free_hand(p,t)
    if 21990<=f<22566:
        take=data('gesture/finale/duet')
        p.B[take['bone'],:3,:3]=rots(take['q'][f-int(take['start']),int(r)])
        p.refresh()
        p.mic=p.skin[16]@microphone(who)[1]
    gust=.75+.68*sound(t)+.19*cos(1.1*t)+.31*gate(t,291,298,340,344)
    spin=float(speed*.82+head[1]*.14)
    return hair(p,t,gust,spin,6.6*mag+abs(spin)*.71)
def stageperson(g,p,t,cam,trim=.82):
    g.draw(p,cam,trim)
    if p.mic is not None:
        g.objdraw('mic',cam,t,p.world@p.mic)
        if p.who=='S' and t<=251.05:
            getprop(g,'boom',swingarm).hard(cam@p.world,t)
def isolate(p):
    p.world=eye()
    return p
def azface(p):
    v=p.look()
    return math.degrees(math.atan2(v[0],-v[1]))+yawof(p)
