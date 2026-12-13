"""A child's memory of late summer, and the leafless avenue many years later."""
from winter_grove import *

def _oak(c,x,y,s,seed,summer=False):
    """Exposed, buttressed roots. Basal trunk bifurcates into two sweeping arms."""
    place(c,x,y,s,abs(s))
    r=Random(seed)
    for i,(a,b,angle,ds) in enumerate([(-78,-582,-1.25,308),(39,-613,.91,283),
                                       (104,-733,.49,284),(223,-745,1.42,241),
                                       (347,-815,1.28,185),(-62,-721,-.54,261)]):
        spray(c,a,b,angle,ds,seed+13*i,1,depth=3)
    shape(c,(-221,18),(-182,-18,-131,10,-104,-48),(-58,-110,-76,-269,-69,-321),
          (-68,-406,-98,-492,-137,-537),(-211,-627,-304,-657,-366,-678),
          (-181,-654,-156,-602,-104,-613),(-115,-694,-164,-751,-211,-791),
          (-167,-776,-109,-712,-99,-721),(-108,-832,-98,-1021,-158,-1101),
          (-78,-1109),(2,-987,-28,-884,-32,-791),(-36,-703,-19,-669,19,-657),
          (72,-680,79,-725,102,-818),(130,-856,136,-944,177,-1147),
          (208,-1146),(191,-967,205,-924,195,-865),(219,-879,271,-941,322,-1003),
          (311,-949,284,-898,241,-846),(357,-853,401,-904,521,-909),
          (392,-876,407,-870,315,-829),(359,-815,428,-853,503,-825),
          (423,-833,383,-801,328,-800),(275,-805,257,-766,214,-742),
          (168,-733,133,-707,96,-624),(66,-593,38,-565,45,-526),
          (73,-565,111,-567,158,-577),(261,-587,295,-671,365,-676),
          (289,-632,278,-583,218,-559),(124,-527,128,-521,90,-478),
          (37,-439,44,-329,40,-264),(38,-129,69,-67,104,-49),
          (132,-27,206,-27,244,-3),(182,-17,153,1,112,-7),
          (145,20,182,21,196,45),(154,37,114,14,66,17),
          (27,10,29,38,-1,61),(-29,14,-66,5,-111,43),(-104,9,-151,16,-221,18))
    # Gouge cuts follow the trunk's grain instead of screen-space noise.
    for a,b,d,e,j in [(-69,-81,-34,-382,-13),(-39,-14,-21,-231,5),
                      (76,7,24,-242,-20),(53,-58,12,-199,-4),(32,-248,12,-429,-7),
                      (36,-42,-7,-163,8),(29,-356,49,-535,-14),(-21,-534,-86,-741,21),
                      (4,-549,107,-744,-13),(69,-501,224,-568,-32),(110,-672,219,-793,7),
                      (-72,-497,-173,-603,14),(154,11,50,-21,3)]:
        shape(c,(a,b),((a+d)*.5+j,(b+e)*.49,d,e),((a+d)*.5+j+r.uniform(5,18),(b+e)*.5,a,b),k=W)
    for i in range(95):
        a=r.uniform(-51,24);b=r.uniform(-540,-57)
        h=r.uniform(6,65)
        poly(c,(a,b),(a+r.uniform(-2,2),b-h),(a+r.uniform(.6,2.1),b-h*.25),k=W)
    if not summer:
        for a,b,d,e,h in [(-287,-650,-122,-585,14),(61,-555,202,-577,17),(225,-581,339,-661,11),
                          (229,-788,300,-815,14),(325,-825,489,-835,9),(56,-54,134,-30,14)]:
            snowcap(c,a,b,d,e,h,r.randrange(571))
    c.restore()

def _leaf(c,x,y,angle,s,k):
    place(c,x,y,s,angle=angle)
    shape(c,(0,0),(5,-2,6,-8,25,-9),(16,8,9,6,0,0),k=k)
    c.restore()

def _bough(c,x,y,s,seed,k=K):
    """Patch of broadleaf canopy; individual outer leaves break up the sky edge."""
    r=Random(seed)
    place(c,x,y,s)
    for i in range(25):
        a=r.uniform(-117,117);b=r.uniform(-50,54)*(1-abs(a)/198)
        w=r.uniform(13,46)
        oval(c,a,b,w,w*.7,k)
        for j in range(9):
            angle=r.uniform(0,2*pi)
            d=r.uniform(.6,1.23)*w
            _leaf(c,a+cos(angle)*d,b+sin(angle)*d*.8,angle*180/pi+41,r.uniform(.42,1.3),k)
    for i in range(19):
        a=r.uniform(-123,118);b=r.uniform(-31,37)
        _leaf(c,a,b,r.uniform(-151,36),r.uniform(.39,.91),W)
    c.restore()

def _glade(c):
    r=Random(712)
    # Far silhouettes recede behind light from the right.
    for i in range(21):
        x=-112+i*107+r.uniform(-13,13)
        y=r.uniform(651,699)
        s=r.uniform(.71,1.16)
        place(c,x,y,s,s,angle=r.uniform(-7,8))
        shape(c,(-33,5),(-12,-6,-7,-141,-13,-276),(-73,-302,-135,-357,-144,-378),
              (-54,-335,-37,-318,-19,-328),(-34,-612),(-56,-993),(14,-993),
              (7,-405),(20,-372,81,-448,101,-490),(61,-375,19,-346,15,-306),
              (2,-84,26,-34,36,10),k=67)
        c.restore()
    for i in range(27):
        x=-125+i*83
        _bough(c,x,r.uniform(60,225),r.uniform(.78,1.33),i+43,48)
        _bough(c,x,r.uniform(654,680),r.uniform(.27,.57),i+73,18)
    mist(c,(969,754),(200,371),240,69)
    halo(c,931,471,599,W,249,True)
    halo(c,1405,236,764,W,220,True)

def _wood_edge(c):
    r=Random(264)
    for i,(x,y,s) in enumerate([(502,735,.83),(1457,711,-.8),(634,704,-.62),(1333,715,.57)]):
        _oak(c,x,y,s,641+i,True)
        shape(c,(x-61,y+3),(x-231,y+94,x-612,y+192),(x-141,y+33,x+68,y-7))
        for j in range(4):_bough(c,x+r.uniform(-122,117),y+14,.25,571+i*4+j)
    for i in range(4):
        _bough(c,576+i*234,r.uniform(36,126),1.25,489+i)
    mist(c,(997,707),(516,299),223,83)
    halo(c,942,479,573,W,251,True)
    # Bands of light between the trunks.
    for x,w,a in [(910,33,156),(975,165,123),(1204,81,194),(1334,20,214),
                  (1501,67,153),(1550,121,114),(1712,56,173)]:
        q=skia.Path().moveTo(x,-63).lineTo(x+w,-63)
        q.lineTo(x+w*2.4-943,938).lineTo(x-969,945).close()
        c.drawPath(q,skia.Paint(Color=skia.Color(W,W,W,a),AntiAlias=True))

def _forest_floor(c):
    r=Random(418)
    for a,b,d,s in [(1393,732,891,64),(557,736,18,95),(1933,808,960,155),
                    (371,797,-181,145),(1720,896,994,161)]:
        shape(c,(a-28,b-3),(a-146,b+8,d-41,b+s),(d+119,b+s-9),(a-72,b+26,a+84,b),k=19)
    for j in range(339):
        a=r.uniform(-148,2118);b=r.uniform(706,1109)
        if 620<a<1280 and b<925:continue
        w=r.uniform(5,61)*(b-550)/366
        k=W if r.random()<.46 else r.choice([0,38,67])
        h=w*r.uniform(.09,.26)
        shape(c,(a-w,b),(a-.78*w,b-h,a-.3*w,b-h*.13,a+.3*w,b-h*.66),
              (a+w,b-h*.52),(a+w*.42,b+h,a-.71*w,b+h,a-w,b),k=k)
        if j%2:_leaf(c,a+w,b+6,r.uniform(12,177),w*.026,k)
    halo(c,951,829,573,W,213,True)

def _oak_left(c):
    _oak(c,208,863,1.08,82,True)
    r=Random(526)
    for i,(a,b,s) in enumerate([(100,217,1.65),(285,61,1.92),(515,114,1.29),
                                 (771,37,1.12),(131,397,1.52),(449,228,.79)]):
        _bough(c,a,b,s,813+i)
    for i in range(9):
        a=r.uniform(-194,443)
        _bough(c,a,893+r.uniform(-31,47),r.uniform(.22,.61),572+i)
        reeds(c,a,914,r.uniform(.4,.76),992+i)
    shape(c,(-209,928),(89,949,263,862,528,963),(192,978,268,1027,-209,1109))

def _oak_right(c):
    _oak(c,1780,914,-1.38,289,True)
    for i,(a,b,s) in enumerate([(1071,37,.92),(1368,47,1.91),(1555,110,1.48),
                                 (1814,96,1.65),(1876,278,2.1),(1570,293,.93)]):
        _bough(c,a,b,s,679+i)
    r=Random(872)
    for i in range(11):
        a=r.uniform(1490,2116)
        _bough(c,a,957+r.uniform(-41,43),r.uniform(.42,.81),365+i)
        reeds(c,a,978,r.uniform(.34,1.24),i+643)
    shape(c,(2138,917),(1882,918,1357,1017,1074,1120),(2157,1120))
    halo(c,1416,277,386,W,203,True)

def memory(c,u,t,pan,z):
    plate(c,_glade,(-62,0,1982,748),pan,26,z)
    plate(c,_wood_edge,(-98,0,2018,977),pan,52,z)
    plate(c,_forest_floor,(-111,675,2031,1080),pan,88,z)
    plate(c,_oak_left,(-178,0,984,1080),pan,137,z)
    plate(c,_oak_right,(822,0,2112,1080),pan,152,z)
    # Three leaves moving on independent gusts, well outside the two faces.
    for j in range(3):
        f=(t*.117+j*.393)%1
        x=(609,1380,1529)[j]+64*sin(15*f+j)-pan*98
        y=-76+f*1264+17*sin(22*f)
        _leaf(c,x,y,71+149*sin(19*f),.68+abs(.52*sin(t*2+j)),K)


def _avenue_distance(c):
    skyline(c,-84,758,741,216,284,24)
    skyline(c,1199,2016,741,243,655,48)
    for i in range(8,0,-1):
        s=1/(1.32+.39*i)
        x=960-1025*s;y=682+255*s
        elm(c,x,y,s,739+i,7,3)
        elm(c,1920-x,y,-s,832+i,9,3)
    mist(c,(933,689),(732,179),218,37)
    halo(c,972,622,536,W,243,True)
    halo(c,937,368,422,W,133,True)

def _lantern(c,x,y,s):
    place(c,x,y,s,abs(s))
    box(c,-8,-577,16,577,K,6)
    box(c,-16,-160,32,160,K,7)
    box(c,-21,-36,42,36,K,4)
    for b in (138,154,174,450,491,559):
        w=21 if b<199 else 13
        box(c,-w,-b,w*2,8,K,3)
    line(c,11,-58,11,-143,3,W)
    line(c,4,-208,4,-433,2,W)
    for sign in (-1,1):
        place(c,0,0,sign,1)
        shape(c,(1,-463),(38,-458,56,-439,72,-516),(74,-539,40,-547,38,-528),
              (34,-518,50,-509,55,-524),w=6)
        shape(c,(5,-480),(9,-541,54,-532,64,-509),w=3)
        dot(c,55,-525,4)
        c.restore()
    for a,b,q in [(-71,-506,.78),(71,-506,.78),(0,-562,1)]:
        place(c,a,b,q)
        poly(c,(-37,-91),(36,-91),(21,-8),(11,0),(-11,0),(-21,-8))
        poly(c,(-28,-84),(28,-84),(16,-14),(-16,-14),k=W)
        line(c,-11,-83,-6,-14,3)
        line(c,11,-83,6,-14,3)
        shape(c,(-41,-88),(-41,-101,-17,-103,0,-124),(16,-105,39,-102,41,-88))
        snowcap(c,-37,-98,38,-98,7)
        dot(c,0,-122,6)
        line(c,0,-123,0,-139,4)
        c.restore()
    c.restore()

def _pram_lane(c):
    for i in range(11,-1,-1):
        s=1/(.98+.49*i)
        x=960-630*s;y=679+245*s
        for sign in (-1,1):
            q=960+(x-960)*sign
            box(c,q-7*s,y-176*s,14*s,179*s,K,2*s)
            dot(c,q,y-176*s,12*s)
            dot(c,q,y-182*s,7*s,W)
            if i>0 and i%2==0:_lantern(c,960+(x-960)*sign*1.02,y,s)
    for sign in (-1,1):
        for a in (96,155):
            poly(c,(960+sign*173,679+a*.275),(960+sign*1098,679+a*1.74),
                 (960+sign*1098,679+(a+11)*1.74))
    halo(c,960,644,603,W,251,True)
    # Repaint the two lamps nearest the lens against the white snow.
    for x in (317,1603):_lantern(c,x,935,.873)
    r=Random(488)
    for sign in (-1,1):
        for i in range(38):
            a=r.uniform(469,1173)
            hatch(c,960+a*sign,737+a*.264,r.uniform(20,121),r.uniform(6,22),r,K,11)
        x=960+643*sign
        poly(c,(x-26,944),(x+23,944),(x+130*sign+71,1082),(x+130*sign-61,1082))
        hatch(c,x+72*sign,1029,191,86,r,W,97)
    halo(c,953,628,411,W,242,True)

def _winter_left(c):
    _oak(c,98,949,1.194,966)
    spray(c,-122,346,1.50,394,412,1.49)
    spray(c,-176,194,1.64,305,427,1.5)
    for i in range(8):reeds(c,-112+39*i,964+i*3,.58+.26*sin(i),681+i)
    shape(c,(-209,942),(117,928,314,1044,586,1080),(-154,1123))
    hatch(c,182,1012,444,65,Random(862),W,100)

def _winter_right(c):
    _oak(c,1808,955,-1.23,267)
    spray(c,2055,224,1.61,338,262,-1.49)
    spray(c,2096,86,1.31,418,267,-1.12)
    for i in range(7):reeds(c,1752+49*i,960+i*2,.62+.26*sin(i),371+i)
    shape(c,(2117,903),(1632,966,1521,1091,1396,1112),(2108,1123))
    hatch(c,1760,1019,354,55,Random(263),W,93)

def _festoons(c):
    cable(c,(-142,-103),(2034,-97),282,4.1)
    for j in range(37):
        f=(j+.5)/37
        a=-142+2176*f;b=-103+6*f+1128*f*(1-f)
        line(c,a,b,a,b+13,3.6)
        box(c,a-5,b+8,10,12,K,2)
        dot(c,a,b+24,10)
        dot(c,a,b+24,7.4,W)

def avenue(c,u,t,pan,z):
    plate(c,_avenue_distance,(-71,0,1991,811),pan,28,z)
    plate(c,_pram_lane,(-128,0,2048,1080),pan,76,z)
    plate(c,_festoons,(-142,0,2062,250),pan,101,z)
    plate(c,_winter_left,(-185,0,1118,1080),pan,167,z)
    plate(c,_winter_right,(678,0,2122,1080),pan,179,z)
