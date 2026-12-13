"""Tracks disappearing into a white morning and an arriving urban electric train."""
from winter_city import _machiya
from winter_grove import *

def _track_city(c):
    skyline(c,1074,1977,748,272,841,73)
    skyline(c,1194,1590,757,364,820,75)
    skyline(c,1762,1977,757,401,823,75)
    halo(c,1650,480,301,W,215,True)
    tokyo(c,1659,689,609)
    skyline(c,1317,2048,769,321,313)
    for a,b,s in [(546,764,.42),(317,776,.57),(-44,815,.91),(741,749,.19)]:
        elm(c,a,b,s,290+a,40,3)
    for x,s in [(925,-.17),(813,-.36),(683,-.49),(496,-.68),(281,-1.08),(15,-1.56)]:
        _machiya(c,x,760+(s**2)*30,s)
    mist(c,(1027,795),(1119,368),181,3)
    halo(c,1032,736,849,W,255,True)
    halo(c,1050,744,266,W,255,True)
    shape(c,(-65,812),(272,795,731,782,989,741),(1084,743),(1225,746,1480,762,1998,807),
          (1998,886),(-65,910),k=W)

def shrubs(c,x,y,s,seed):
    r=Random(seed)
    place(c,x,y,s)
    for i in range(41):
        a=r.uniform(-106,104);b=r.uniform(-78,-12)
        b+=abs(a)*.19
        rad=r.uniform(11,27)
        dot(c,a,b,rad)
        for _ in range(4):
            dot(c,a+r.uniform(-rad,rad),b+r.uniform(-rad,rad),r.uniform(2,10))
        if r.random()<.55:
            snowcap(c,a-rad*.77,b-rad*.61,a+rad*.78,b-rad*.72,rad*.52,r.randrange(73))
    shape(c,(-137,0),(-98,-17,-55,-6,-12,-16),(42,-34,82,-3,136,-15),(145,55),(-133,46),k=W)
    c.restore()

def _track_bank(c):
    # Side fences follow the vanishing point without occluding the rails.
    for j in range(35,0,-1):
        s=1/(.18+.24*j)
        x=1050+830*s;y=740+136*s
        box(c,x-6*s,y-117*s,12*s,122*s,K,2*s)
        dot(c,x,y-114*s,8*s)
        dot(c,x,y-117*s,5*s,W)
    for by in (16,58,88):
        poly(c,(1050,740),(2078,740+by*1.218),(2078,740+(by+8)*1.218))
    for i in range(16,0,-1):
        scale=1/(.68+.26*i)
        x=1050-869*scale;y=740+109*scale
        shrubs(c,x,y,scale,439-i)
        if i%3:shrubs(c,1050+948*scale,y-119*scale,.88*scale,563+i)
    r=Random(346)
    for i in range(636):
        v=r.uniform(.1,1.18)
        dx=v*r.uniform(1.9,4.4)*340*r.choice((-1,1))
        x=1050+dx;y=740+340*v
        if x<-125 or x>2045:continue
        w=r.uniform(1.2,13)*v
        shape(c,(x-w,y),(x-.46*w,y-w*.74,x+w,y),(x+.65*w,y+v*2),k=r.choice([0,0,0,46,151]))
    mist(c,(1051,753),(1050,872),226,0)

def _catenary(c,x,y,s,k):
    place(c,x,y,s)
    poly(c,(-17,0),(-12,-912),(11,-912),(18,0),k=k)
    for j in (120,211,327,522,611,648,834,859):
        box(c,-21,-j,42,9,k)
    line(c,11,-843,11,-525,2,W)
    line(c,11,-501,11,-243,2,W)
    line(c,11,-231,11,-128,2,W)
    box(c,-164,-810,330,11,k)
    for sign in (-1,1):
        line(c,0,-758,158*sign,-806,4,k)
        line(c,152*sign,-809,152*sign,-756,4,k)
        for i in range(5):oval(c,152*sign,-757-i*4,9,2,k)
    # Bracket and suspended catenary contact.
    line(c,0,-613,862,-613,13,k)
    line(c,-8,-419,312,-608,12,k)
    line(c,381,-613,545,-448,5,k)
    line(c,792,-613,718,-451,5,k)
    line(c,715,-486,715,-430,4,k)
    line(c,531,-452,718,-452,6,k)
    for dx in (390,726,827):
        line(c,dx,-644,dx,-604,5,k)
        for j in range(4):oval(c,dx,-637+6*j,11,2.6,k)
    for j in range(5):
        line(c,245+j*7,-583-j*4,252+j*7,-569-j*4,4,k)
    line(c,609,-611,609,-452,2,k)
    line(c,14,-502,68,-526,6,k)
    c.restore()

def rails(c,u,t,pan,z):
    plate(c,_track_city,(-62,0,1982,896),pan,22,z)
    plate(c,_track_bank,(-129,191,2050,1080),pan,84,z)
    place(c,-pan*39,0)
    # Catenary passes the lens three times per shot, at constant world speed.
    advance=u*3.5
    for i in range(13,-1,-1):
        d=.91+(i-advance)*.935
        if d<.37:continue
        s=1/d
        _catenary(c,1050-718*s,740+105*s,s,max(0,int(232-347*s)))
    for off,dy,w in ((-870,-649,3.3),(-566,-649,2.6),(-739,-739,3),
                     (-326,-539,2),(-3,-347,2.2),(102,-535,2.5)):
        poly(c,(1050,740),(1050+off*2,740+dy*2),(1050+(off+w)*2,740+dy*2),k=19)
    # Ballast partially buried under fresh powder. Visible, growing ties are projected,
    # never translated in screen coordinates, and recede smoothly into the haze.
    for i in range(65,-1,-1):
        d=.96+(i-33*u)*.215
        if d<.78:continue
        s=1/d
        y=740+340*s
        h=21*s*s
        k=max(0,int(216-611*s))
        if s<.113:
            line(c,1050-636*s,y,1050+636*s,y,.77,189)
            continue
        for sign in (-1,1):
            a=1050+sign*512*s
            poly(c,(a-sign*49*s,y-h*1.2),(a+sign*88*s,y-h*1.2),
                 (a+sign*102*s,y+h*.67),(a-sign*50*s,y+h*.67),k=k)
            box(c,a+sign*54*s-8*s,y-h*1.41,15*s,1.12*h,k,2*s)
        if s>.12:
            r=Random(289+i)
            x=1050-662*s;pts=[]
            for j in range(36):
                pts.append((x+j*37.8*s,y+(-.15+r.uniform(-.55,1.03))*h))
            poly(c,*pts,(1050+675*s,y+1.16*h),(1050-677*s,y+1.16*h),k=k)
    for sign in (-1,1):
        def rail(a,b,k):
            poly(c,(1050,740),(1050+sign*a,1083),(1050+sign*b,1083),k=k)
        rail(473,592,0)
        rail(484,493,165)
        rail(516,572,255)
        rail(574,582,131)
    c.restore()


# THE STATION
def _platform_distance(c):
    skyline(c,-62,1984,711,213,42,68)
    tokyo(c,1491,683,389,15)
    skyline(c,-28,1985,716,147,815,17)
    for x,s in [(141,.53),(469,.35),(1552,.53),(1766,.74),(1968,.89)]:
        elm(c,x,697,s,49+x,17,3)
    mast(c,1257,655,.44)
    mast(c,1853,759,1.14)
    for i in range(4):
        cable(c,(741,582+i*9),(1250,395+i*36),22,1.8)
        cable(c,(1250,395+i*36),(1855,26+i*73),51,2.5)
        cable(c,(1855,26+i*73),(2210,-112+i*62),17,2.5)
    # Opposite platform and receding roof.
    poly(c,(977,554),(2059,82),(2059,170),(977,573))
    poly(c,(988,569),(2059,184),(2059,235))
    for i in range(26):
        x=1129+i*42
        a=560-(x-1000)*.416
        line(c,x,a,x+18,a+48,6)
    for i in range(8):
        d=1/(.53+.31*i);x=740+723*d
        a=630-255*d
        box(c,x,a-21*d,19*d,344*d)
        line(c,x,a+48*d,x+79*d,a-21*d,8*d)
        line(c,x,a+44*d,x-45*d,a+11*d,6*d)
        line(c,x-21*d,a+18*d,x-120*d,a+54*d,7*d,W)
    poly(c,(690,631),(2031,764),(2031,901),(715,640))
    line(c,691,633,2028,777,4.5,W)
    mist(c,(842,627),(2062,172),255,5)
    halo(c,707,557,737,W,230,True)
    halo(c,72,503,468,W,147,True)

def _train_side(c,d,car):
    # Pinhole projection. d is the front bogie's distance from the camera plane.
    def xx(f):return 895/max(.47,d+1.17*f)
    if d+1.17<.50 or d>3.9:return
    a,b=xx(1),xx(0)
    if b-a<.5:return
    col=max(4,min(220,int(206-292/max(.25,d+.4))))
    def strip(l,r,top,bottom,k):
        x=xx(l);y=xx(r)
        if abs(x-y)>.24:
            poly(c,(x,x*top),(y,y*top),(y,y*bottom),(x,x*bottom),k=k)
    strip(0,1.02,-.352,.223,col)
    strip(.015,.99,-.387,-.341,col)
    if car%2:
        v=xx(.64)
        line(c,v,v*-.39,v*1.068,v*-.436,v*.006,col)
        line(c,v*1.068,v*-.436,v*.95,v*-.461,v*.006,col)
        line(c,v*.917,v*-.459,v*1.04,v*-.47,v*.006,col)
    if car%3==0:strip(.23,.64,-.405,-.379,col)
    strip(.012,.975,-.368,-.363,W)
    strip(.003,.98,-.32,-.308,W)
    strip(.01,.987,.054,.068,W)
    strip(.01,.987,.135,.137,W)
    strip(.0,.01,-.334,.157,min(W,col+79))
    for i in range(4):
        m=.057+i*.242
        strip(m,m+.063,-.281,.079,min(W,col+54))
        strip(m+.002,m+.06,-.274,.074,col)
        for j in range(2):strip(m+.006+j*.028,m+.026+j*.028,-.218,-.081,W)
        strip(m+.031,m+.032,-.266,.074,W)
        for j in range(3):
            a=m+.078+j*.049
            if a+.04>.984:break
            strip(a,a+.044,-.242,-.053,W)
            strip(a,a+.044,-.17,-.162,min(W,col+81))
            strip(a+.016,a+.024,-.242,-.217,col)
            strip(a+.021,a+.026,-.214,-.196,min(W,col+112))
    strip(.987,.993,-.31,.18,W)
    for f in (.15,.84):strip(f,f+.08,.163,.25,col)

def _train_face(c,d):
    if d<.63 or d>3.87:return
    size=895/d
    place(c,size,0,size/1000)
    # A rail shadow tucks the leading bogie under the nose.
    poly(c,(-47,201),(438,149),(560,198),(284,268),(-162,223))
    box(c,24,161,392,72,K,15)
    line(c,46,221,196,221,4,91)
    box(c,-6,-381,466,579,K,40)
    box(c,13,-359,424,320,22,24)
    shape(c,(-1,-323),(-8,-376,41,-393,109,-391),(360,-383),
          (436,-383,464,-358,459,-300),(450,-312,422,-347,379,-357),
          (58,-366),(13,-360,11,-349,-1,-323),k=W)
    box(c,0,-320,462,22,K,12)
    for x in [47,405]:
        dot(c,x,-309,19,W,2)
        dot(c,x,-309,14,W)
        halo(c,x,-309,71,W,91)
    for x in (93,300):
        box(c,x,-327,56,36,K,6)
        box(c,x+4,-324,47,30,138,5)
    box(c,160,-325,130,36,W,6)
    box(c,17,-267,422,212,0,21)
    for a,w in [(24,162),(198,85),(297,136)]:
        box(c,a,-259,w,184,W,12)
        # Reflected station lights on windscreen.
        poly(c,(a+3,-247),(a+w*.77,-257),(a+w*.47,-208),(a+1,-198),k=186)
        poly(c,(a+w,-129),(a+w*.72,-80),(a+w*.43,-80),(a+w,-189),k=202)
        line(c,a+4,-243,a+w-4,-243,6)
        if a!=198:
            line(c,a+w*.72,-65,a+w*.37,-139,5)
            line(c,a+w*.98,-176,a+w*.25,-111,4)
            line(c,a+w*.84,-68,a+w*.61,-126,2.5)
    for y,w in [(-38,4),(-11,18),(18,2),(111,4),(134,2)]:
        line(c,11,y,450,y+4,w,W)
    for x in [46,408]:
        dot(c,x,65,19,W)
        dot(c,x,65,15,K)
        dot(c,x,65,9,83)
    box(c,171,137,120,47,K,5)
    line(c,184,142,271,142,4,W)
    box(c,194,176,65,32,K,6)
    for x in [75,340]:
        shape(c,(x,179),(x,245,x+41,237,x+39,177),w=8)
    box(c,39,187,79,42)
    box(c,314,187,91,40)
    snowcap(c,79,96,177,96,7,22)
    snowcap(c,284,116,451,116,8,48)
    c.restore()

def _filigree(c,x,y,s):
    place(c,x,y,s,abs(s))
    # Cast iron acanthus scrollwork.
    shape(c,(0,198),(23,29,153,20,241,0),w=13)
    shape(c,(0,110),(82,108,112,-4,36,0),(0,3,0,71,40,59),
          (65,54,56,25,39,34),w=8)
    dot(c,38,36,7)
    shape(c,(59,70),(115,18,74,-14,116,-10),(156,-7,154,34,127,32),
          (107,31,115,12,126,19),w=7)
    dot(c,126,19,5)
    shape(c,(12,129),(49,108,55,150,10,187),(14,158,6,151,12,129))
    shape(c,(47,85),(69,45,33,80,22,64),(34,92,33,83,47,85))
    c.restore()

def _platform_front(c):
    # A white bank of mist separates the performer from the moving train.
    wash(c,(757,645),(1333,525),[(0,W,254),(.27,W,213),(.62,W,86),(1,W,0)],False)
    poly(c,(-168,618),(701,618),(2097,961),(2097,1137),(-168,1137),k=W)
    poly(c,(714,622),(2097,953),(2097,973))
    poly(c,(766,639),(2080,976),(2081,982))
    poly(c,(755,649),(2073,1013),(2080,1027))
    for j in range(27):
        s=1/(.56+.103*j); x=703+815*s;y=631+237*s
        line(c,x,y,x-44*s,y-12*s,max(.65,4*s),63)
        line(c,x+4*s,y+12*s,x-40*s,y,2.6*s,63)
    # Patches of black reflective slush, stretching toward the camera.
    shape(c,(-186,877),(128,873,201,868,367,868),(556,867,477,888,593,893),
          (366,901,526,911,452,919),(53,914,429,941,-168,965))
    shape(c,(-137,989),(127,963,640,964,740,975),(788,989,460,996,620,1003),
          (764,1011,608,1049,1289,1041),(1642,1056,1441,1067,1844,1116),(-134,1115))
    r=Random(953)
    for j in range(95):
        x=r.uniform(-140,2001)
        y=r.uniform(841,1122)
        if 634<x<1191 and y<1000:continue
        hatch(c,x,y,r.uniform(27,187),r.uniform(4,21),r,W if j%3 else K,r.randint(4,22))
    # Water reflection of the cast iron column.
    poly(c,(159,903),(326,900),(382,1081),(180,1081),k=16)
    hatch(c,237,995,218,97,r,W,116)
    # Laminated platform canopy and long diagonal seams.
    poly(c,(-138,-52),(2230,-52),(2080,214),(1135,69),(851,45),(302,181),(-144,82))
    for i in range(5):
        a=471+i*71
        line(c,a,112-i*15,a+270,46-i*15,2.5,W)
    for i in range(19):
        x=1013+61*i
        line(c,x,-24,x-64,28+7.45*i,3,W)
        if i%2:line(c,x-68,27+7.45*i,x-19,34+7.45*i,3,W)
    line(c,1101,54,1932,181,7,W)
    line(c,1144,39,1956,163,3,W)
    # Cast iron column, with deep fluting and glints.
    place(c,242,0)
    poly(c,(-33,35),(32,36),(40,871),(-44,871))
    box(c,-54,164,108,44,K,8)
    box(c,-59,178,118,12,K,5)
    box(c,-46,217,92,13,K,4)
    box(c,-57,659,114,231,K,13)
    for y,w in [(662,120),(688,121),(712,115),(854,127),(880,149),(890,158)]:
        box(c,-w*.5,y,w,14,K,4)
    for y,h in [(245,384),(721,119)]:
        line(c,27,y,28,y+h,5,W)
        line(c,16,y,17,y+h,2.2,W)
    for y in (189,203,675,704,869):
        line(c,19,y,47,y,2.1,W)
    c.restore()
    _filigree(c,261,172,1.12)
    _filigree(c,224,136,-1.18)
    for x,s in [(513,.83),(615,.65),(704,.54)]:
        place(c,x,116-(x-510)*.227,s)
        c.rotate(-15)
        shape(c,(-30,9),(-16,81,55,60,51,13),(44,-20,-18,-4,1,27),
              (11,49,38,25,22,17),w=8)
        dot(c,21,17,6)
        c.restore()
    line(c,227,234,901,48,16)
    line(c,227,204,628,102,3,W)
    line(c,321,184,538,130,2,W)
    # Hanging lantern
    x=942
    line(c,x,12,x,138,8)
    dot(c,x,83,11)
    line(c,x-46,172,x+46,172,8)
    shape(c,(x-57,172),(x-41,128,x+35,119,x+57,172),(x+34,249),(x-29,249))
    poly(c,(x-43,177),(x+42,177),(x+25,235),(x-23,235),k=W)
    for a in (-1,1):line(c,x+a*27,172,x+a*16,237,5)
    dot(c,x,252,7)
    line(c,x,247,x,269,4)
    line(c,x-28,242,x+26,242,2,W)

def platform(c,u,t,pan,z,train=True):
    plate(c,_platform_distance,(-62,0,1982,933),pan,23,z)
    if train:
        d=3.42-u*9.65
        place(c,744-58*pan,630)
        for j in range(4,-1,-1):_train_side(c,d+j*1.17,j)
        _train_face(c,d)
        c.restore()
    plate(c,_platform_front,(-134,0,2054,1080),pan,103,z)

def platform_empty(c,u,t,pan,z):
    platform(c,u,t,pan,z,False)
