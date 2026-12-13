"""Hand-shaped concert acting in chest space, designed at 60 Hz.

The arm follows a succession of goals in the moving thorax. Pitch, roll and
deviation are kept separate. Forearm roll carries the thumb, the fingers move
with individual timing. Coordinates in centimetres, angles in degrees.
"""
from core import *
from scipy.ndimage import gaussian_filter1d
# thumb opposition, thumb tip; index..little: MCP, PIP, DIP and lateral
# spread at the first phalanx. The rest-hand mesh already has a shallow arc.
SHAPE={
  'rest': (-7,5,4,  5,14,6,-1,  9,18,9,0,  13,24,13,-1,  15,24,12,0),
  'skirt':(-5,7,3,  0,7,2,1,   5,10,4,1,   8,11,7,0,  15,17,8,0),
  'light':(-22,9,2, -4,4,1,5,   0,5,1,1,   5,5,2,0,   1,6,4,-3),
  'offer':(-19,11,1,1,6,4,4,    6,5,2,2,   9,12,4,0,  12,19,5,-1),
  'leaf':(-11,9,2, -3,3,0,6,    2,9,3,2,  14,16,4,1,  19,21,9,-1),
  'fold':(-4,16,12, 17,20,12,1, 22,28,16,1, 29,40,18,0, 30,42,18,-1),
  'reach':(-19,12,5,-4,1,-2,8,  0,3,0,3,   3,11,3,-1,  8,25,8,-4),
  'reach2':(-25,11,3, 2,1,-2,9, -2,3,0,0,  2,3,2,-1,   9,7,1,-6),
  'trace':(-15,15,11,-4,4,-1,4, 12,22,10,2, 21,34,18,1, 29,38,22,1),
  'bless':(-15,6,1, -5,0,2,3,   0,4,3,2,   5,7,5,0,   8,7,3,-3),
  'lift':(-26,10,5, 1,8,2,8,   -3,1,0,0,   3,4,2,1,  -3,7,3,-7),
  'tender':(-5,13,5, 7,8,2,1,   3,11,3,1,  4,15,9,-1, 10,22,9,-1),
  'bud':(-2,21,17, 24,36,19,2, 28,47,29,0, 33,58,34,0, 39,55,33,0),
  'quiet':(-8,9,4, 3,7,3,2,  4,16,4,1,  7,21,9,-1,   8,18,7,-1),
  'start':(-18,12,3, 5,20,10,4, 14,31,16,0, 19,33,18,-1, 20,28,19,-4),
}
# wrist, elbow hint, forearm turn about the radius, wrist flexion, radial
# deviation, clavicle elevation, clavicle carry, relaxed finger state.
MARK={
 'rest':((30,-7,86),(21,2,105),8, 3,-3, 0,0,'rest'),
 'weight':((28,-13,88),(18,2,104),-6,2,-7, 1,2,'skirt'),
 'walk':((34,2,88),(26,8,105),7,4,1, 1,-2,'rest'),
 'lasso':((33,12,92),(25,15,111),16,12,3, 4,-6,'skirt'),
 'pass':((29,-20,94),(23,-4,103),-12,5,-8, 2,5,'quiet'),
 'stir':((20,-24,102),(21,-3,104),-7, -7,-6,1,7,'start'),
 'wait':((9,-22,105),(21,-4,105),-21,1,4, -1,6,'rest'),
 'cradle':((3,-21,109),(20,-4,105),-33,9,-1,0,8,'quiet'),
 'reply':((22,-35,120),(23,-14,109),-46,-3,-3,4,7,'tender'),
 'whisper':((14,-33,114),(22,-10,106),-42,3,2,1,8,'quiet'),
 'take':((7,-24,117),(22,-6,103),-27,2,0, 4,7,'fold'),
 'join':((4,-21,126),(17,-10,106),-5,6,4,4,10,'tender'),
 'heart':((9,-17,119),(20,-5,103),24,5,7,1,7,'quiet'),
 'throat':((12,-14,126),(18,-6,106),43,8,10,4,6,'tender'),
 'pledge':((10.9,-12.5,115.1),(21,-10,106),31,8,8,3,3,'tender'),
 'knock':((15,-15,111.1),(24,-6,106),21,8,5,1,2,'start'),
 'show':((27,-30,119),(25,-16,105),-42,-5,-5,5,9,'offer'),
 'plead':((13,-21,124),(22,-1,104),14,10,2,2,4,'bud'),
 'cheek':((17.2,-15.8,131.4),(21,-12.7,107),15,13,-5,5,9,'leaf'),
 'ear':((17.9,-6.7,135.8),(26,-6.5,112),18,10,-3,6,4,'tender'),
 'detail':((19,-21,136),(27,-10,109),-4,11,-4,5,5,'trace'),
 'wonder':((27,-29,135),(30,-14,109),-17,9,-4,5,8,'start'),
 'rain':((24,-34,142),(30,-21,117),-33,6,-4,9,9,'leaf'),
 'star':((30,-28,150),(34,-17,124),-37,1,2,11,7,'reach'),
 'crown':((28,-16,163),(39,-13,138),-4,-9,1,14,6,'lift'),
 'sweep':((49,-11,152),(39,0,137),-16,-4,-2,11,1,'reach2'),
 'bloom':((54,-7,138),(40,3,128),-24,-8,-5,7,-1,'lift'),
 'horizon':((56,-3,126),(41,2,124),-37,-8,-8,4,-4,'offer'),
 'wing':((53,1,114),(36,9,120),-14,-14,-6,2,-3,'bless'),
 'peel':((47,-3,105),(35,11,117),12,-15,-7,2,-4,'leaf'),
 'release':((38,-5,94),(31,9,109),11,-9,-5,1,-3,'skirt'),
 'spill':((39,-23,104),(34,-5,113),36,17,-4,3,3,'leaf'),
 'turn':((43,-24,119),(31,-5,109),-18,7,-8,4,3,'fold'),
 'reach':((28,-37,124),(25,-16,115),-23,-13,-4,6,11,'reach'),
 'skate':((25,-39,118),(24,-17,111),-9,13,0,3,12,'leaf'),
 'palm':((29,-34,130),(27,-16,111),-63,4,-7,6,8,'offer'),
 'cup':((28,-28,117),(32,-5,110),-59,12,0,3,4,'start'),
 'snow':((23,-29,131),(26,-14,110),-51,7,-1,4,9,'leaf'),
 'present':((41,-29,120),(30,-7,110),-54,-8,1,5,4,'light'),
 'thaw':((47,-20,129),(33,-4,114),-59,3,-5,6,3,'offer'),
 'bow':((35,-18,101),(30,2,109),6,12,-3,0,2,'quiet'),
 'breathe':((24,-25,115),(27,-5,105),3,9,1,3,6,'start')
}
# Different profiles. No generic pulse or repeated loop is applied to a held note.
# Time, action, optional finger override, and how strongly the second hand cradles the mic.
R=[
 (0,'rest'),(107.,'weight'),(109.2,'wait'),(111.,'heart'),(113.,'weight'),
 (187.1,'cradle'),(190.78,'wait'),(191.62,'stir'),(192.77,'pass'),(193.51,'weight'),(194.19,'walk'),(194.93,'weight'),
 (195.65,'stir','quiet'),(196.36,'wait'),(197.22,'cradle'),(197.94,'cradle','tender'),(198.64,'take','quiet'),(199.36,'whisper','quiet'),
 (200.13,'reply','leaf'),(200.81,'reply','tender'),(201.42,'take','fold'),(202.12,'stir','bud'),(203.33,'pass','quiet'),
 (204.76,'weight'),(205.63,'rest','light'),(206.25,'pass','light'),(206.99,'cup','tender'),(208.13,'palm'),(208.66,'snow'),
 (210.15,'heart'),(211.83,'throat'),(213.72,'heart','tender'),(215.85,'wait'),(219.22,'cradle'),
 (221.52,'take'),(222.46,'heart','bud'),(223.62,'plead'),(224.48,'breathe'),(225.71,'present','start'),
 (226.49,'thaw'),(228.08,'horizon','reach2'),(228.77,'horizon','offer'),(229.4,'wing'),(230.29,'release'),(231.62,'weight'),(234.75,'walk'),
 (244.3,'weight'),(246.33,'walk'),(247.72,'pass'),(248.84,'wait'),(250.18,'take'),(251.4,'stir'),(252.38,'knock'),
 (253.41,'pledge','quiet'),(255.1,'pledge','tender'),(256.29,'knock','quiet'),(257.25,'cup','start'),(258.73,'show','offer'),
 (260.5,'rain'),(261.71,'star','leaf'),(262.36,'rain','quiet'),(263.51,'throat','tender'),(264.94,'throat'),
 (267.76,'heart','quiet'),(269.7,'weight'),(271.77,'walk'),(272.66,'stir'),(273.45,'breathe','leaf'),(274.32,'reach','trace'),
 (275.19,'palm','light'),(275.94,'breathe','offer'),(276.69,'plead','fold'),(277.44,'throat','quiet'),(278.75,'reach'),(280.8,'skate','trace'),
 (282.16,'cup'),(283.65,'pass'),(285.13,'rest'),(286.68,'walk','skirt'),(287.68,'weight'),(288.59,'pass'),
 (289.51,'stir'),(290.43,'breathe','tender'),(291.46,'snow','start'),(292.69,'wonder','bud'),
 (294.4,'plead','bud'),(297.1,'heart'),(298.5,'heart','leaf'),(299.43,'wait'),(300.08,'stir','fold'),(300.88,'turn'),
 (301.41,'thaw'),(302.19,'bloom'),(303.76,'sweep','reach2'),(304.69,'horizon','light'),(305.73,'peel','offer'),
 (307.29,'release'),(308.38,'pass'),(309.66,'stir'),(311.46,'wonder'),(312.46,'rain'),(314.73,'snow'),
 (316.72,'heart'),(319.78,'wait'),(320.92,'cradle'),(322.14,'heart','tender'),(323.49,'breathe','bud'),
 (324.6,'wonder','leaf'),(325.71,'star'),(326.39,'rain','start'),(327.44,'cup','quiet'),(328.76,'pass'),
 (329.75,'weight'),(330.58,'walk'),(331.55,'release'),(333.41,'peel'),(334.66,'wing'),(335.43,'horizon','offer'),
 (336.63,'thaw','light'),(337.53,'turn'),(338.62,'stir','quiet'),(339.21,'breathe'),(340.12,'throat'),(340.97,'ear'),
 (342.18,'cheek','tender'),(343.55,'heart'),(345.05,'take'),(346.85,'wait'),(348.52,'cradle'),(350.51,'weight'),
 (355.1,'walk'),(358.81,'pass'),(361.82,'breathe'),(363.09,'wonder','leaf'),(365.41,'rain','light'),(366.22,'star','start'),
 (366.95,'palm','leaf'),(367.96,'cup','fold'),(369.21,'plead'),(370.2,'heart','bud'),(371.46,'throat','leaf'),
 (372.46,'wonder','light'),(373.32,'star'),(374.18,'crown','reach2'),(375.11,'sweep','lift'),(376.43,'bloom','reach2'),
 (377.43,'wing'),(378.36,'release'),(379.29,'walk'),(380.32,'lasso'),(381.23,'peel'),(382.84,'horizon'),
 (383.74,'thaw','start'),(384.76,'palm'),(386.72,'heart'),(388.71,'cradle','tender'),(390.52,'wait'),
 (391.49,'pass'),(393.38,'rest'),(398.39,'walk'),(420.,'rest'),(445.,'weight'),(451.2,'rest')]


Y=[
 (0,'weight'),(107.83,'wait'),(108.72,'stir','start'),(110.4,'heart'),(112.4,'wait'),(119.,'weight'),
 (142.,'rest'),(145.7,'palm'),(149.,'heart'),(214.,'rest'),(219.,'stir'),
 (248.16,'pass'),(250.95,'weight'),(251.83,'walk'),(252.36,'rest'),(253.57,'pass'),(255.,'wait'),(258.85,'cradle'),
 (263.85,'weight'),(271.74,'rest'),(276.93,'walk'),(281.06,'rest'),(283.44,'stir'),(284.41,'take'),
 (285.5,'join','tender',.97),(287.21,'join','quiet',1.),(288.52,'take','tender',.49),
 (289.77,'cradle'),(291.84,'weight'),(292.67,'walk'),(293.19,'weight'),(293.77,'walk','skirt'),(294.46,'pass','quiet'),
 (295.51,'stir','quiet'),(296.41,'wait'),(297.63,'take','quiet'),(298.87,'heart','fold'),(300.1,'throat','quiet'),
 (301.09,'plead','bud'),(301.98,'breathe','leaf'),(302.85,'palm','offer'),(303.6,'reach','light'),
 (305.3,'palm','leaf'),(306.46,'cup'),(307.59,'breathe'),(309.41,'wonder'),(310.58,'rain','offer'),
 (312.2,'skate','reach'),(315.29,'reach','trace'),(317.65,'cup','leaf'),(319.38,'heart','bud'),(321.42,'plead'),
 (322.23,'take','fold'),(323.23,'join','tender',.83),(324.95,'join','quiet',1.),(325.97,'join','quiet',.85),
 (327.16,'heart'),(328.41,'wait','light'),(329.44,'pass','skirt'),(331.09,'weight'),(332.91,'walk'),(334.57,'lasso'),
 (335.81,'release'),(336.81,'pass','light'),(337.94,'cup','offer'),(339.36,'snow','leaf'),(340.52,'rain','light'),
 (341.57,'wonder','fold'),(343.51,'heart'),(344.47,'plead','quiet'),(346.36,'take'),(348.24,'wait'),
 (349.84,'take','quiet'),(350.97,'join','tender',.79),(352.98,'join','tender',1.),(354.68,'take','quiet',.73),
 (356.45,'heart'),(358.36,'heart','leaf'),(360.22,'throat','tender'),(361.94,'stir'),(364.46,'weight'),
 (365.78,'stir'),(366.63,'take'),(367.43,'join','tender',.91),(369.03,'join','tender',1.),(370.18,'take','fold',.64),
 (371.04,'heart','tender'),(372.35,'plead','quiet'),(373.61,'breathe','leaf'),(374.75,'reach','offer'),
 (375.7,'palm','light'),(376.75,'rain','offer'),(377.73,'star','reach'),(378.86,'crown','lift'),
 (379.63,'star','leaf'),(380.66,'thaw','start'),(381.7,'turn','fold'),(382.55,'heart','bud'),
 (383.68,'plead','bud'),(384.83,'breathe','tender'),(386.18,'palm','offer'),(387.4,'reach','light'),
 (388.76,'skate','leaf'),(389.88,'pass','relaxed'),(391.11,'weight'),(392.47,'rest'),(394.,'stir'),(396.5,'wait'),
 (416.77,'weight'),(422.35,'take'),(423.97,'heart'),(425.77,'wait'),(441.61,'weight'),(445.34,'pass'),
 (446.58,'take','tender'),(447.53,'throat','fold'),(449.16,'heart','quiet'),(451.2,'heart','tender')]
SHAPE['relaxed']=SHAPE['rest']
def palmFrame(forward,normal):
    y=unit(arr(forward));x=unit(np.cross(y,normal));z=np.cross(x,y)
    return np.stack([x,y,z],axis=1)
def axisrot(axis,degrees):
    return Rotation.from_rotvec(unit(axis)*rad(degrees)).as_matrix()
def normal_to(axis,v):
    return unit(v-axis*(v@axis))
def signed(a,b,k):
    a=normal_to(k,a);b=normal_to(k,b)
    return math.degrees(math.atan2(k@np.cross(a,b),a@b))
@lru_cache(None)
def unitHand(who,side=1):
    h=rig(who).h
    order=27 if side==1 else 43
    c=h[9 if side==1 else 16]
    f=unit((h[order+6]+h[order+9])*.5-c)
    n=-side*unit(np.cross(h[order+3]-c,h[order+12]-c))
    return palmFrame(f,n)
def wrist(p,s,orient,distribute=.74,debug=False):
    # Keep hand roll in the forearm rather than concentrating the full twist at the carpus.
    b=8 if s==1 else 15
    f=unit(p.pt(b+1)-p.pt(b))
    n=unitHand(p.who,s)[:,2];A=p.skin[b,:3,:3]
    roll=signed(A@n,orient@n,f)
    p.skinrot(b,axisrot(f,roll*distribute)@A)
    p.skinrot(b+1,orient)
    return roll
@lru_cache(None)
def cuesheet(who):
    steps=Y if who=='Y' else R
    x=[];points=[];hands=[]
    p=Pose(who)
    for key in steps:
        t,name=key[:2]
        w,e,spin,bend,dev,h,l,sh=MARK[name]
        if len(key)>2:sh=key[2]
        k=key[3] if len(key)>3 else 0.
        x.append(t)
        points.append([*w,*e,spin,bend,dev,h,l,k])
        hands.append(SHAPE[sh])
    x=arr(x);points=arr(points);hands=arr(hands)
    # The clavicle initiates each sweep, then elbow, palm, and finally the individual digits arrive.
    t=curves['time'].astype(float)
    out=np.zeros((len(t),12))
    for cols,lead,sigma in [([0,1,2],0.,5.7),([3,4,5],.088,6.1),([6,7,8],-.078,5.4),([9,10],.168,7.8),([11],0.,4.35)]:
        vals=PchipInterpolator(x,points[:,cols])(np.clip(t+lead,x[0],x[-1]))
        out[:,cols]=gaussian_filter1d(vals,sigma,axis=0,mode='nearest')
    release=gaussian_filter1d(np.gradient(out[:,1]),4)
    rise=gaussian_filter1d(np.gradient(out[:,2]),5)
    vel=np.linalg.norm(np.gradient(out[:,:3],axis=0),axis=1)
    out[:,7]+=np.clip(-rise*12.4+release*5.1,-9.,7.)
    out[:,8]+=np.clip(.7*np.gradient(out[:,0])-rise*4.,-5.,4.)
    delta=(.24 if who=='R' else .68)
    out[:,0]+=.442*np.cos(t*1.79+delta)
    out[:,1]+=.53*np.sin(t*2.17+delta)+.21*np.sin(t*4.03+delta)
    out[:,2]+=.41*np.sin(t*1.66+delta)+.16*np.cos(t*4.17-delta)
    out[:,6]+=2.32*np.sin(t*2.19+.08)+1.63*np.sin(t*3.29+delta)
    out[:,7]+=1.67*np.cos(t*2.57-.6*delta)
    # Rolling from the tip side during recoil and from the index during a reach.
    hs=np.zeros((len(t),19))
    for j,delay in enumerate([.111,.062,.034,.097,.152]):
        a,b=(0,3) if j==0 else (3+4*(j-1),3+4*j)
        vals=PchipInterpolator(x,hands[:,a:b])(np.clip(t-delay,x[0],x[-1]))
        hs[:,a:b]=gaussian_filter1d(vals,3.8,axis=0)
    turns=np.zeros((len(t),15,3))
    turns[:,0]=np.stack([hs[:,0],-hs[:,1]*.41,hs[:,1]],1)
    turns[:,1,0]=hs[:,2]*.87;turns[:,2,0]=hs[:,2]*.66
    turns[:,1,2]=hs[:,1]*.33
    for i in range(4):
        r=hs[:,3+i*4:7+i*4]
        j=3+i*3
        m=(1.16*np.cos(t*3.73+.79*i)+.68*np.sin(t*4.4-i*.69)+.612*np.cos(t*1.483+delta+i*.16))
        inert=np.clip((np.roll(rise,3*i+1)*4.-np.roll(release,3*i-7)*3.),-3.8,4.)
        turns[:,j,0]=r[:,0]+m+inert
        turns[:,j,1]=(.7-i*.65)*(1.48+.11*r[:,0])
        turns[:,j,2]=r[:,3]+.39*np.sin(3.1*t-i*.39+delta)
        turns[:,j+1,0]=np.roll(r[:,1],2)+.64*np.roll(m+inert,2)
        turns[:,j+2,0]=np.roll(r[:,2],3)+.48*np.roll(m,4)
    r=Rotation.from_euler('XYZ',turns.reshape(-1,3),degrees=True).as_matrix().reshape(len(t),15,3,3)
    return out,r,vel
def limitedreach(start,target,L,d=.054):
    v=target-start;length=np.linalg.norm(v)
    # Soft IK near extension. An almost straight arm still has a bend at the elbow.
    edge=L*(1.-d)
    if length>edge:
        length=edge+(L*.986-edge)*(1.-math.exp(-(length-edge)/(L*.986-edge)))
    return start+unit(v)*length
def free_hand(p,t):
    i=fnum(t)
    poses,fingers,vel=cuesheet(p.who)
    e=poses[i].copy()
    C=p.skin[3]
    s=e[11]
    stride=getattr(p,'carry',0.)*step(119.,93.,e[2])
    e[1]-=10.6*stride
    e[2]+=2.65*stride*stride
    e[4]-=7.4*stride
    e[7]-=2.9*stride
    e[10]+=6.3*stride
    p.set(6,e[9],.11*e[6],e[10]*.47).refresh()
    if p.who=='Y' and 299.8<t<301.2:
        e[:3]+=gate(t,299.8,300.42,300.78,301.2)*V(4.,3.,0.)
    local=e[:3]
    w=at(C,local);pole=at(C,e[3:6])
    # Under the last phalanx of the partner hand, at the foot of the mic.
    if s>.001:
        lock=data('performance/phrasing/support')
        near=at(p.mic,lock['w'])
        # Meet laterally, below the right little finger. A final slide transfers the weight.
        fhold=step(.018,.82,s)
        base=mix(w,near,fhold)
        w=base+(p.mic[:3,:3]@V(-1.74,5.32,-3.78))*arc(fhold)
    h=p.r.h;S=p.pt(7)
    L=np.linalg.norm(h[8]-h[7])+np.linalg.norm(h[9]-h[8])
    w=limitedreach(S,w,L)
    p.ik(1,w,pole).refresh()
    E=p.pt(8);F=unit(p.pt(9)-E)
    normal=-unit(np.cross(F,E-S))
    roll,bend,dev=e[6:9]
    palm=axisrot(F,roll)@normal
    side=unit(np.cross(palm,F))
    fw=unit(F+math.tan(rad(bend))*palm+math.tan(rad(dev))*side)
    orient=palmFrame(fw,palm)@unitHand(p.who).T
    digits=fingers[i]
    if s>.001:
        fixed=p.mic[:3,:3]@lock['orient']
        hold=step(.006,.711,s)
        orient=rots(qmix(quat(orient),quat(fixed),hold))
        # Ease the radial bend before the supporting fingers reach the body of the microphone.
        if s<.815:
            soft=direct_hand(orient,unitHand(p.who),F,16.,19.)
            orient=rots(qmix(quat(soft),quat(orient),step(.49,.809,s)))
        u=step(.094,.82,s)
        digits=rots(qmix(quat(digits),quat(lock['fingers']),u))
    twist=wrist(p,1,orient)
    p.B[27:42,:3,:3]=digits
    p.marks=(twist,s)
    return p.refresh()
def direct_hand(orient,H,F,dev=17.,flex=23.):
    # Nearest forearm vector inside a soft radial/ulnar cone in the actual palm basis.
    u,v,w=(orient@H).T@F
    xl=sin(rad(dev));zl=sin(rad(flex))
    x=xl*math.tanh(u/xl);z=zl*math.tanh(w/zl)
    src=(orient@H)@V(x,sqrt(max(.01,1.-x*x-z*z)),z)
    return ax(src,F)@orient
def natural_grip(p,t,gain,base,m,out):
    g=clamp(gain);r=p.who=='R';b=beat(t)
    # The instant of turning the chin is distinct from the hand's recovery.
    p.B[43:58]=base.B[43:58];p.B[13]=base.B[13]
    p.add(13,-3.65*(1.-g)+1.36*cos(t*2.21),1.2*sin(.24*b),1.42*sin(.224*b)+(g-.9)*1.7).refresh()
    c=p.skin[3];face=p.skin[5];L=face[:3,:3];C=c[:3,:3]
    H=unitHand(p.who,-1)
    # Rotate the microphone about its grille, not the knuckles. This brings the handle further
    # from the chest and removes the old steep wrist kink while maintaining the fingertip contacts.
    note=(sin(.273*b+1.74*r)+.41*sin(.59*b))
    height=-24.5+(2.8 if r else -.8)+4.8*cos(.201*b+1.32*r)+1.12*note
    T=rot(height,2.61*cos(1.91*t)+out,.9*note+4.82*sin(.149*b-.74*r)+(3. if r else -1.))
    Q=L@T@base.skin[16,:3,:3]
    tiplocal=at(m,(0.,0.,10.95))-p.r.h[16]
    tip=p.lip()+L@V(-.93+.76*sin(.161*b+.25),-4.33-.31*note-.27*cos(2.1*t),-2.14+.38*cos(2.02*t))
    fixed=tip-Q@tiplocal
    loose=at(c,V(-32.4-2.37*sin(t*1.61),-7.2-3.66*sin(b*.29),87.69+2.14*sin(.222*b)))
    swing=getattr(p,'carry',0.)
    loose+=C@V(-3.8*gate(t,413.,420.,427.,431.),0.,1.66*gate(t,413.,420.,427.,431.))
    loose+=C@V(.7*abs(swing),8.5*swing,1.85*swing*swing)
    S=p.pt(14);h=p.r.h
    pole=S+C@unit(mix(V(-.47,.98,-.31),V(-.34-.048*note,-.025,-.944),g))*29.2
    w=mix(loose,fixed,g)+C@V(-1.6,-10.25,-2.28)*arc(g)
    length=np.linalg.norm(h[14]-h[15])+np.linalg.norm(h[15]-h[16])
    w=limitedreach(S,w,length)
    p.ik(-1,w,pole).refresh()
    F=unit(p.pt(16)-p.pt(15))
    normal=axisrot(F,-6.+9.3*cos(t*1.73+.7*r))@(C@V(1.,.08,.12))
    natural=palmFrame(F,normal)
    idle=axisrot(F,4.8*note)@natural@Rz(-7.6-2.3*note)@H.T
    # Supination is carried through the radius. Maintain the same grip through the entire lift.
    q=rots(qmix(quat(idle),quat(Q),step(.48,.965,g)))
    Q1=direct_hand(q,H,F,18.,24.)
    p.griproll=wrist(p,-1,Q1,.69)
    p.mic=p.skin[16]@m
    return p.refresh()
# Specific breath and weight shifts for each voice. The singer's hips are already
# steered by the walk performance. These values play on spine and chest only.
# t, forward lean, chest heading, lateral fold, head accent (pitch).
BREATH_R=[
 (0.,0,0,0,0),(108,1,6,-2,1),(110.4,-2,-7,2,-2),(112.3,3,-5,3,2),(114.1,6,4,1,1),
 (186.67,3,-8,-1,3),(187.37,-1,-6,-2,-2),(190.65,1,4,2,0),
 (192.68,3,-2,1,-1),(193.9,1,6,-1,-1),(195.7,-1,1,-1,-1),(196.86,-2,6,-2,-2),
 (197.57,2,4,-2,2),(198.91,3,-9,3,1),(200.33,-2,-15,5,-4),(201.13,-1,-12,4,0),
 (202.64,5,2,1,3),(203.41,2,6,0,-3),(204.49,0,0,-2,-1),(205.89,-1,-13,4,-2),
 (206.76,1,-8,2,1),(207.99,-2,7,-4,-2),(209.26,-1,4,-1,-2),(210.68,2,-5,2,0),
 (213.49,-2,4,-3,-3),(216.1,2,7,-3,1),(218.37,2,0,2,1),(220.37,1,-9,5,-1),
 (222.75,3,-4,1,3),(224.21,4,8,-3,1),(225.68,0,5,-4,-2),(227.9,-4,12,-6,-2),
 (228.98,-1,6,-3,1),(230.79,6,-6,2,4),(233.27,1,-8,3,2),(244.89,0,-5,3,1),
 (247.03,3,-7,2,2),(248.58,1,-16,4,3),(250.78,0,-3,1,0),(251.6,3,5,-1,1),
 (252.69,1,7,-2,-2),(253.89,-1,4,-1,-1),(255.05,-2,-5,2,-2),
 (256.79,0,-7,3,1),(258.34,4,4,-3,3),(259.35,3,9,-4,0),(260.93,-4,14,-6,-4),
 (261.85,-2,7,-4,0),(262.69,5,-2,2,3),(263.71,6,-15,6,4),(264.68,1,-6,3,-2),
 (267.61,-1,6,-3,-1),(270.6,3,2,-1,3),(272.68,3,-10,4,1),
 (273.88,4,-6,3,-1),(275.12,1,4,-3,-3),(276.39,-2,1,1,-2),(278.36,2,11,-4,1),
 (280.72,6,16,-5,2),(281.84,3,11,-2,1),(284.53,-1,-8,2,-2),
 (285.88,0,-16,3,1),(286.75,4,-13,4,2),(287.67,3,-6,2,-2),
 (289.06,1,6,-3,-2),(290.83,-4,9,-6,-2),(291.85,-1,12,-4,2),(292.42,3,2,-2,0),
 (294.18,2,-8,3,2),(296.07,1,-3,2,0),(297.83,0,-7,2,-2),(298.83,-2,-11,3,2),
 (300.07,5,-15,6,4),(300.76,3,-5,2,-3),(301.56,-1,8,-3,-3),
 (303.11,-4,18,-6,-3),(304.33,-1,14,-4,2),(305.76,4,3,1,2),(307.48,1,-9,3,-2),
 (309.25,-2,-13,4,-3),(310.67,0,-7,2,1),(312.42,3,4,-3,1),
 (315.14,5,8,-4,2),(316.67,2,-2,0,2),(318.13,3,-9,4,0),(320.11,-2,-6,3,-1),
 (321.79,4,-14,6,3),(322.63,3,2,-1,2),(323.54,0,13,-4,-2),(325.34,-4,14,-3,-3),
 (326.31,-1,2,1,1),(327.64,3,-5,2,2),(328.56,0,-6,2,-1),(331.03,-3,-13,3,-3),
 (333.28,1,9,-3,1),(334.89,-2,8,-4,-2),(336.65,4,-14,6,3),(338.13,2,-8,4,-1),
 (340.32,-3,-8,4,-2),(341.01,-2,-4,0,2),(342.35,4,6,-3,3),(343.5,4,-3,-1,1),
 (344.37,1,-8,2,-1),(345.73,-2,-7,1,-1),(347.77,-1,4,-2,1),(349.85,5,9,-3,3),
 (351.71,6,3,0,4),(355.5,1,-12,3,2),(359.8,2,-15,2,2),(361.44,5,-8,1,2),
 (362.62,1,4,-2,-1),(364.98,-2,9,-3,-3),(366.01,-1,6,-3,1),
 (366.8,3,3,-1,2),(368.1,2,-7,2,-2),(370.16,-1,-4,1,-1),
 (371.62,-3,-10,3,-1),(372.46,0,3,0,2),(373.54,-3,13,-6,-3),(374.45,-5,16,-6,-2),
 (376.14,-2,12,-3,1),(377.39,0,5,0,2),(378.5,6,-10,5,2),(379.12,4,-12,2,0),
 (380.96,-2,7,-3,-3),(382.37,-4,8,-4,-1),(383.64,-3,2,-3,2),
 (384.75,0,7,-1,1),(386.29,-4,3,-2,-2),(387.43,-2,-7,3,-1),
 (389.21,0,-9,3,1),(390.22,5,-4,2,3),(391.69,7,-15,4,2),
 (394.32,2,-16,3,1),(396.,0,-5,1,0),(400,0,-3,1,0),(423.5,2,-13,3,1),(445.,0,8,-2,2),(448.26,-1,-6,2,-1),(451.2,0,-4,1,0)]

BREATH_Y=[
 (0,0,0,0,0),(108.,2,-4,2,1),(109.97,-1,6,-2,-2),(112.6,2,-10,3,1),(115.8,0,-4,3,2),
 (214.13,4,3,2,3),(217.52,-2,-7,3,-2),(250.,0,0,0,0),(251.18,3,0,0,1),
 (252.48,1,6,-2,0),(253.91,2,7,-3,0),(255.9,0,11,-2,-1),(259.29,1,7,-4,1),
 (263.46,2,5,-3,2),(269.85,-1,3,-2,-2),(275.44,2,-3,1,2),(281.87,1,11,-3,2),
 (283.39,3,13,-4,1),(284.49,4,9,-3,3),(285.56,1,-1,2,-2),(287.35,-3,-7,3,-2),
 (288.66,3,1,1,1),(290.78,2,9,-3,3),(292.46,0,6,-2,-2),(293.5,4,1,1,2),
 (295.71,1,-2,-1,-1),(297.27,0,12,-3,-3),(298.67,1,8,-1,1),(299.45,3,2,1,2),
 (300.95,2,5,-2,-1),(301.64,-1,8,-3,-2),(303.16,-3,13,-5,-2),
 (304.34,-2,6,-2,0),(306.86,2,-2,1,3),(308.45,3,6,-3,0),(309.96,-2,11,-4,-2),
 (311.79,-4,12,-6,-2),(313.44,1,9,-4,1),(315.25,4,16,-6,2),(316.74,2,14,-4,2),
 (318.27,6,6,-2,3),(320.36,3,-3,2,1),(321.86,5,-4,2,2),(323.49,1,6,-2,-3),
 (325.19,-3,4,-2,-2),(326.16,1,5,-1,0),(327.45,4,9,-2,3),(328.64,-1,-9,2,-2),
 (329.54,-2,-13,3,-2),(331.34,-4,-9,3,-2),(332.76,2,6,-2,3),(334.63,3,7,-3,2),
 (335.84,3,-3,3,-1),(337.35,2,9,-5,-2),(339.66,-1,11,-6,-2),(341.21,2,4,-2,2),
 (342.68,2,9,-3,-2),(344.08,4,13,-3,2),(346.02,6,17,-4,2),(348.54,4,9,-2,2),
 (350.44,3,1,2,1),(352.73,-1,-3,3,-2),(354.67,-2,4,-1,-1),(356.1,1,8,-3,1),
 (358.28,2,-6,3,1),(360.81,-2,-11,3,-2),(361.87,3,-2,1,1),(363.45,4,11,-3,2),
 (365.78,3,5,-1,2),(366.93,1,2,-1,-2),(368.4,1,-7,3,0),(370.8,-2,-8,3,-2),
 (372.19,-3,-6,2,-2),(373.78,1,5,-2,1),(375.18,-2,11,-4,-2),(376.81,-3,9,-5,-3),
 (378.33,0,12,-6,0),(379.05,4,6,-2,2),(380.21,1,-6,3,-1),(381.5,-3,-11,4,-2),
 (383.9,-4,-7,3,-2),(385.54,-1,3,1,-1),(387.55,-2,12,-4,-2),
 (389.24,1,14,-5,1),(390.34,5,5,-1,2),(392.04,7,1,1,3),(393.66,3,6,-2,-1),
 (395.7,0,9,-2,0),(399.,2,5,-1,1),(421,1,3,-1,0),(423.33,-1,8,-3,-2),
 (425.42,2,6,-2,2),(441.,2,3,0,1),(445.4,1,-7,2,-1),(446.88,5,-1,2,3),
 (447.69,1,-2,1,-1),(449.2,-1,5,-1,-2),(451.2,0,1,0,1)]
@lru_cache(None)
def diaphragm(who):
    k=arr(BREATH_R if who=='R' else BREATH_Y)
    spline=PchipInterpolator(k[:,0],k[:,1:])
    t=curves['time'].astype(float)
    def at_time(scale):
        return gaussian_filter1d(spline(np.clip(t+scale,0.,451.2)),4.6,axis=0)
    # Asymmetric order: the lumbar region initiates a bow, eyes precede the ribcage on a turn.
    trunk=at_time(.085);chest=at_time(-.036);chin=at_time(.135)
    pelvis=np.stack([.435*trunk[:,0],.36*chest[:,1],.5*trunk[:,2]],axis=1)
    ribs=chest[:,:3]*V(.565,.64,.5)
    neck=np.stack([chin[:,3]-.52*chest[:,0],.39*chin[:,1]-.73*chest[:,1],-.57*chest[:,2]],axis=1)
    return np.asarray([pelvis,ribs,neck]).transpose(1,0,2)
def counterstep(p,tracking):
    # Positive is a left knee trailing. The opposite shoulder then comes back, with the supporting
    # arm deliberately less free when a note or the weight of the microphone restrains it.
    a=p.skin[1,:3,1]@(p.pt(11)-p.pt(18))
    return math.tanh(a*.053)*tracking
