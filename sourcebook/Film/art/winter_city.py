"""Two walks home: a snowed-over call box, and the colonnade of trees."""
from winter_grove import *

def _machiya(c,x,y,s,k=K):
    place(c,x,y,s,abs(s))
    box(c,0,-203,213,205,k)
    poly(c,(-48,-188),(125,-275),(273,-202),(235,-190),(151,-222),(8,-163),k=k)
    poly(c,(8,-180),(116,-241),(196,-213),(207,-184),k=k)
    antenna(c,78,-241,.82,k)
    box(c,173,-270,17,44,k)
    box(c,167,-271,29,5,k)
    for i in (0,1):
        for j in range(4):
            a=12+97*i+j*19
            box(c,a,-166,15,53,W)
            if j%3==0:box(c,a,-166,12,35,k)
        box(c,15+92*i,-79,78,66,W)
        for j in range(5):box(c,14+92*i+j*16,-78,2.5,72,k)
        box(c,13+92*i,-61,84,3,k)
    poly(c,(-14,-97),(229,-97),(219,-86),(-20,-82),k=k)
    for j in range(23):box(c,1+j*9.4,-126,3.1,32,k)
    box(c,-11,-123,226,3,k)
    snowcap(c,-18,-95,226,-95,9,77)
    snowcap(c,-28,-194,123,-263,13,67)
    snowcap(c,124,-264,261,-203,13,32)
    c.restore()

def _street_far(c):
    # A side street dips over a ridge beyond the crossing.
    skyline(c,-90,897,720,122,44,165)
    skyline(c,1006,2030,720,147,63,165)
    skyline(c,-90,705,709,157,5,46)
    skyline(c,1188,2010,707,176,8,46)
    for x,y,s in [(1323,712,.36),(1473,711,.73),(1686,711,.96),
                  (602,713,-.53),(343,716,.81),(65,712,-1.12)]:
        _machiya(c,x,y,s)
    for x,s in ((651,.26),(729,.13),(1279,.24),(1207,.13)):
        mast(c,x,730,s)
        if s<.2:continue
        side=-1 if x<960 else 1
        for q in (-609,-571,-390):
            cable(c,(x,730+s*q),(x+330*side,730+q*.68),24,1.6)
            cable(c,(x,730+s*q),(x-76*side,730+.13*q),9,1.2)
    shape(c,(-80,732),(160,677,516,725,653,700),(703,703,778,727,827,726),
          (778,739,606,715,577,729),(-80,801),k=W)
    shape(c,(1210,732),(1267,691,1312,725,1437,693),(1570,712,1729,677,2020,691),(2020,757),(1192,740),k=W)
    for x,y,s in [(656,719,.23),(1240,716,.18),(1408,732,.35),(525,752,.35)]:reeds(c,x,y,s,4+x)
    for x,s in [(700,.19),(609,.28),(1249,-.22),(1390,-.36)]:
        lamp(c,x,767+100*abs(s),s)
    halo(c,939,653,663,W,247,True)
    mist(c,(960,735),(960,513),177,35)
    # Bundled wires climbing toward the foreground.
    for n,(a,b,f) in enumerate([(660,572,52),(625,563,74),(578,533,39),(568,525,32),
                              (548,519,61),(347,411,54),(329,393,82),(313,371,102)]):
        cable(c,(622,722-.28*a),(60,827-1.32*b),f,2.4 if n%3 else 4.8)
    mast(c,652,744,.43)
    for n in range(5):
        cable(c,(647,470+56*n),(173,26+62*n),48+n*7,1.8+n*.32)
    # Horizon snowbanks and curb shadows
    shape(c,(-88,909),(291,827),(559,775,827,744,890,731),(698,752,462,787,289,814),(-78,875))
    shape(c,(1174,735),(1400,759,1610,789,2034,779),(2034,821),(1552,785,1311,764,1174,735))
    r=Random(245)
    for i in range(64):
        x=r.uniform(1220,1960)
        hatch(c,x,738+.085*(x-1260),r.uniform(4,48),6,r,K,3)

def _street_mid(c):
    mast(c,114,866,1.55)
    mast(c,1516,792,-.86)
    for i in range(4):
        cable(c,(1517+i*14,231+i*51),(1276,571+13*i),26+i*6,2.25)
        cable(c,(1512,238+i*47),(2092,-32+i*43),71+i*9,3.8)
    for i,b in enumerate((237,240,287)):
        cable(c,(53,-204+i*36),(1514,b),141-i*22,2.1+i*.64)
    # Old horizontal three-lens signal on a steel extension.
    poly(c,(1356,784),(1360,365),(1369,365),(1376,784))
    box(c,1353,694,24,90,K,5)
    box(c,1355,374,18,28,K,3)
    line(c,1368,404,1194,404,7)
    line(c,1366,362,1223,400,3)
    line(c,1362,363,1362,405,4)
    box(c,1216,393,7,26);box(c,1304,393,7,26)
    box(c,1187,414,151,53,K,13)
    for i in range(3):
        a=1212+50*i
        dot(c,a,440,18,W,1.7)
        shape(c,(a-20,438),(a-20,411,a+20,411,a+20,438),(a+25,428),
              (a+20,410,a-24,410,a-24,428))
    snowcap(c,1186,419,1338,419,10,7,1.8)
    box(c,1333,507,48,79,K,6)
    line(c,1345,549,1369,549,3,W)
    oval(c,1367,781,58,5)
    # Metal guard, interrupted by the crossing.
    for i in range(6):
        x=1440+125*i;y=792+11*i
        box(c,x,y-121,11,121,K,4)
        dot(c,x+5,y-115,8)
        if i>0:
            line(c,x-123,y-118,x+2,y-107,11)
            line(c,x-123,y-78,x+2,y-67,7)
            snowcap(c,x-123,y-122,x+2,y-111,7,i)
    lamp(c,651,834,1.12)
    # A few strips of wet pavement remain visible under the fresh snow.
    shape(c,(-132,940),(68,876,542,830,779,833),(600,863,454,867,292,902),(217,919,72,936,-132,949))
    shape(c,(1309,874),(1540,827,1903,880,2050,836),(2050,940),(1900,912,1561,851,1309,874))
    r=Random(626)
    for i in range(88):
        x=r.uniform(-126,748)
        hatch(c,x,929-.133*x,r.uniform(20,73),25,r, W if i%4 else K,4)
    for i in range(5):
        a=1158+i*168;b=904+11*i
        poly(c,(a,b),(a+64,b+5),(a+296,b+104),(a+182,b+86))
        hatch(c,a+82,b+35,122,38,r,W,17)

def _phone(c,offhook=False):
    """A card-and-coin telephone, public directory shelf and spiral receiver lead."""
    place(c,399,508)
    # glass shelf
    poly(c,(-77,86),(78,78),(121,91),(-44,106))
    poly(c,(-43,105),(122,91),(122,102),(-43,117))
    line(c,-42,104,120,91,2.3,W)
    shape(c,(-33,114),(-31,172,46,219,69,100),w=5)
    box(c,71,-110,16,213)
    # chassis
    poly(c,(-26,-79),(49,-79),(69,-64),(70,78),(-15,89),(-42,74),(-42,-53))
    box(c,-30,-73,87,153,K,9)
    poly(c,(-27,-57),(49,-57),(46,-23),(-27,-22),k=W)
    box(c,-24,-54,64,27,K,2)
    box(c,6,-66,28,3,W)
    box(c,-17,-47,26,6,W)
    for i in range(4):
        for j in range(3):box(c,-12+j*11,-9+i*10,8,6,W,1.8)
    box(c,28,-13,9,6,W,1.4)
    line(c,29,6,40,5,3,W)
    line(c,29,11,40,10,1.4,W)
    line(c,54,-59,54,60,1.65,W)
    box(c,-21,39,39,6,W,1.2)
    box(c,16,56,21,11,W,2)
    box(c,19,59,16,7)
    dot(c,-9,58,4,W)
    if offhook:
        c.restore()
        return
    # Handset on the hook; hollow cradle and a slack cord with a second contour.
    shape(c,(-34,-63),(-48,-69,-58,-63,-57,-46),(-56,-13,-62,17,-48,32),
          (-43,38,-29,37,-29,30),(-27,19,-30,11,-39,11),(-45,7,-43,-32,-40,-37),
          (-30,-34,-29,-53,-34,-63))
    shape(c,(-43,-37),(-48,-4,-47,14,-39,13),k=W,w=2.4)
    shape(c,(-49,26),(-97,176,-37,219,0,85),w=4.5)
    shape(c,(-47,32),(-87,161,-36,219,4,85),w=1.9)
    c.restore()

def _booth(c,offhook=False):
    # Street-facing folding door and rear panes in shallow two-point perspective.
    poly(c,(194,291),(313,269),(583,299),(577,880),(322,906),(205,860),k=W)
    poly(c,(182,252),(313,221),(596,257),(595,312),(313,288),(183,309))
    poly(c,(195,300),(314,281),(314,903),(202,863))
    poly(c,(205,313),(292,301),(293,858),(211,837),k=W)
    poly(c,(219,833),(222,303),(241,300),(245,381),(230,565),(234,837))
    poly(c,(196,299),(244,300),(212,374),(219,374),(212,461))
    poly(c,(240,702),(292,508),(292,586),(251,739))
    poly(c,(240,734),(287,596),(270,669))
    # cross braces, glass bevels and vents
    poly(c,(236,439),(564,450),(566,459),(235,448))
    poly(c,(235,642),(565,634),(565,646),(235,655))
    line(c,218,320,218,820,2.5)
    line(c,298,299,298,871,2.2,W)
    line(c,308,316,317,902,3,W)
    line(c,553,308,553,875,3.7)
    line(c,330,292,337,882,3.6)
    poly(c,(565,302),(582,298),(579,884),(564,879))
    poly(c,(432,290),(444,296),(446,890),(434,891))
    poly(c,(317,875),(580,852),(580,886),(321,915))
    poly(c,(201,839),(322,875),(328,916),(201,867))
    line(c,315,893,566,870,2,W)
    line(c,226,861,308,885,1.8,W)
    line(c,199,285,307,262,2.6,W)
    line(c,336,261,555,285,3.4,W)
    poly(c,(331,275),(573,297),(568,304),(331,284),k=W)
    poly(c,(325,294),(538,311),(538,317),(325,305))
    for j in range(9):line(c,506+j*6,260+j*.6,506+j*6,271+j*.6,2.3,W)
    wash(c,(180,300),(548,654),[(0,K,89),(.27,K,37),(.63,K,0),(.97,K,0)])
    # Ceiling fixture
    poly(c,(351,304),(527,317),(512,332),(368,322))
    line(c,372,315,506,324,4,W)
    snowcap(c,179,252,314,222,23,656,2.1)
    snowcap(c,302,223,592,257,28,234,2.6)
    shape(c,(173,254),(177,236,209,221,248,214),(269,195,295,202,332,197),(382,199,397,209,444,209),
          (475,203,518,225,559,224),(588,229,606,239,603,266),(552,263,479,247,405,244),
          (308,235),(235,255,191,258,173,254),k=W)
    # Layered reflections at different angles across the panes
    poly(c,(338,382),(365,309),(370,310),(337,405))
    poly(c,(343,418),(375,330),(360,386))
    poly(c,(557,519),(561,616),(483,845),(475,846))
    poly(c,(548,632),(553,644),(494,805))
    poly(c,(332,771),(411,624),(363,736),(363,754),(334,822))
    _phone(c,offhook)
    box(c,517,538,19,86,K,6)
    box(c,521,547,9,67,W,4)
    box(c,531,566,22,27)
    # Small folded notice in a holder
    poly(c,(341,369),(399,371),(399,416),(341,415))
    line(c,346,378,393,380,5,W)
    box(c,346,385,15,22,W);box(c,370,390,23,14,W)
    shape(c,(144,870),(212,856,241,881,278,876),(314,866,340,896,381,895),
          (431,908,476,866,528,876),(549,866,597,873,638,893),(499,927),(330,945),(132,903),k=W)
    r=Random(163);hatch(c,409,914,273,15,r,K,70)
    shape(c,(71,1080),(286,934),(375,930),(172,1080))
    shape(c,(190,1080),(389,926),(440,923),(283,1080))
    for i in range(70):
        y=r.uniform(943,1082)
        hatch(c,355-(y-922)*1.2,y,173,7,r,W,9)
    reeds(c,191,876,.46,66)
    reeds(c,157,885,.33,188)

def _street_tree(c):
    elm(c,1754,911,-1.35,912)
    # A second, much closer bough enters the picture from the top right.
    spray(c,2114,287,-1.17,372,416,1.55,depth=4)
    reeds(c,1712,922,.57,49)
    reeds(c,1898,921,.93,127)
    shape(c,(1477,1098),(1737,944),(1811,931),(1767,969),(2110,947),(2110,1089))
    r=Random(441);hatch(c,1754,972,342,28,r,W,48)
    for a in (1748,1812,1915,1999):
        reeds(c,a,1020,r.uniform(.49,1.51),a)

def street(c,u,t,pan,z):
    plate(c,_street_far,(-58,0,1978,837),pan,30,z)
    plate(c,_street_mid,(-113,0,2033,1060),pan,74,z)
    # The far-right lens is lit. A slight variation in incandescent glow.
    dot(c,1312-74*pan,440,13.6+.38*sin(t*2.15)+.29*sin(t*5.72),W)
    plate(c,_booth,(-35,155,772,1080),pan,106,z)
    plate(c,_street_tree,(520,0,2128,1080),pan,171,z)


def _phone_street(c):
    skyline(c,1214,2080,864,831,228,11)
    skyline(c,1145,2080,917,534,227,42)
    elm(c,1850,1040,-1.41,652,32)
    mist(c,(1175,668),(1753,390),255,72)
    halo(c,1315,530,406,W,243,True)

def _callbox(c):
    place(c,953,-252,2.0)
    _booth(c,True)
    c.restore()

def phone(c,u,t,pan,z):
    plate(c,_phone_street,(1050,0,1990,1080),pan,34,z)
    plate(c,_callbox,(1220,0,2058,1080),pan,106,z)

def _roofs_city(c):
    skyline(c,-45,1970,972,161,231,99)
    tokyo(c,580,904,573,23)
    skyline(c,-45,1970,991,274,329,2)
    mist(c,(324,946),(337,668),121,12)
    halo(c,937,836,493,W,124,True)

def _tiles(c,x,y,w,h,slope,seed):
    """Gabled ceramic roof with irregular front snow skirt and snow-locked gutters."""
    r=Random(seed)
    poly(c,(x,y),(x+w,y+slope),(x+w,y+h+slope),(x,y+h))
    poly(c,(x+25,y-112),(x+w+50,y+slope-140),(x+w+15,y+slope),(x-64,y),k=W)
    for i in range(int(w/17)+4):
        a=x-61+i*17;b=y+slope*((a-x)/w)
        d=a+83-i*.83
        line(c,a,b,d,b-115,5+r.random()*4,11)
        if r.random()>.51:line(c,d,b-115,d-18,b-90,9,W)
        oval(c,a,b,11,6)
        if i%3:
            shape(c,(a-4,b-1),(a+10,b-10,a+22,b+r.uniform(5,16),a+31,b-r.uniform(6,13)),
                  (d+14,b-r.uniform(72,142)),k=W)
    snowcap(c,x-54,y-5,x+w+14,y+slope-3,17,seed,3.5)
    line(c,x-57,y+14,x+w+12,y+slope+12,11)
    line(c,x+4,y+22,x+w-14,y+slope+21,2.6,W)
    for i in range(int(w/121)):
        a=x+31+i*121;b=y+51+slope*(a-x)/w
        poly(c,(a,b),(a+95,b+slope*95/w),(a+95,b+117+slope*95/w),(a,b+117),k=W)
        for j in range(1,4):line(c,a+j*23,b-15,a+j*23,b+128,4)
        for j in range(2):
            l=b+29+j*46
            line(c,a-3,l,a+100,l+slope*100/w,6)
        if r.random()<.48:
            poly(c,(a,b-11),(a+105,b-11+slope*95/w),(a+105,b+31+slope*95/w),(a,b+31))

def _roofs_close(c):
    skyline(c,316,1392,1106,145,55,29)
    _machiya(c,382,1173,1.19)
    _machiya(c,1066,1169,1.13)
    _machiya(c,830,1131,-.94)
    _tiles(c,-205,828,659,306,172,59)
    _tiles(c,1335,841,845,340,-129,125)
    _tiles(c,991,1085,415,167,-100,529)
    place(c,1708,672,1.09)
    poly(c,(-18,23),(-18,-105),(23,-105),(28,74),(-18,71))
    box(c,-28,-104,64,15)
    line(c,20,-86,22,31,3,W)
    snowcap(c,-25,-104,36,-104,11,42,2.8)
    c.restore()
    antenna(c,231,893,2.22)
    antenna(c,1183,931,1.32)
    mast(c,1960,1159,-1.13)
    for i in range(3):
        cable(c,(1989,451+i*27),(1250,924),106-i*9,2.4)

def roofs(c,u,t,pan,z):
    plate(c,_roofs_city,(-34,184,1954,1080),pan,29,z)
    # When inverted, this plume is illuminated from below.
    for j in range(3):
        phase=.83*t+1.21*j
        sway=38*sin(phase)
        a=1708-pan*111
        shape(c,(a-8,568),(a+20,507,a-57+sway,503,a-68,442),
              (a-98-sway,361,a-261,446+sway,a-310,276),
              (a-247,425+sway,a-98,298,a-34,417),
              (a-22+sway,464,a+41,512,a+10,568),k=224+j*9)
    plate(c,_roofs_close,(-141,316,2061,1080),pan,111,z)
