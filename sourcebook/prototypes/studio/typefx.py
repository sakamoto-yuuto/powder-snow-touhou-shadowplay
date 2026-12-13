from art import *
lines=json.load(open('words/lines.json',encoding='utf8'))
# center point, typographic character, rail length, key characters, chromatic voice
layout=[
    (1420, 473, 'v', 720, '', 0),
    (580, 495, 'r', 940, '', 0),
    (1140, 315, 's', 1120, '', 0),
    (440, 505, 'v', 730, '', 0),
    (1260, 488, 'a', 1020, '', 0),
    (475, 448, 'f', 735, '', 0),
    (1430, 489, 'v', 837, '', 0),
    (600, 420, 's', 895, '', 0),
    (546, 438, 'd', 785, '', 0),
    (1450, 250, 'e', 715, '', 1),
    (1400, 450, 'd', 747, '', 1),
    (514, 461, 's', 870, '', 2),
    (1443, 479, 'v', 808, '', 1),
    (973, 458, 'd', 762, '', 0),
    (960, 500, 'f', 810, '', 0),
    (960, 456, 'e', 991, '', 2),
    (508, 485, 'v', 741, '', 1),
    (1338, 448, 'a', 938, '', 1),
    (462, 478, 'r', 733, '', 1),
    (1428, 480, 'v', 795, '', 1),
    (952, 457, 's', 926, '', 2),
    (466, 448, 'd', 638, '', 1),
    (1413, 239, 'e', 750, '', 0),
    (520, 466, 'd', 767, '', 1),
    (1393, 452, 'a', 856, '', 2),
    (527, 495, 'v', 812, '', 0),
    (967, 460, 'd', 790, '', 1),
    (960, 460, 's', 960, '', 2),
    (507, 433, 'e', 749, '', 0),
    (1435, 411, 's', 755, '', 1),
    (955, 442, 's', 856, '', 2),
    (960, 463, 'd', 744, '', 0),
    (956, 505, 'f', 845, '', 1),
    (1400, 473, 'v', 852, '', 1),
    (450, 486, 'a', 704, '', 0),
    (1282, 448, 's', 955, '', 0),
    (520, 479, 'v', 678, '', 1),
    (953, 468, 'e', 972, '', 2),
]
divisions={8:6,10:6,13:6,21:7,23:6,26:6,31:6}
def colorpair(q,dark):
 return ([(rose,0xffa41345),(cy,0xff086477),(gold,0xff965930)] if dark else [(rd,0xffad1c44),(blue,0xff006276),(0xff925129,0xff8e522e)])[q]
@lru_cache(None)
def glyph(ch,face):
 f=font(face,128)
 ix=f.unicharToGlyph(ord(ch))
 if not ix:ix=font('NotoSerifJP-VF.ttf',128).unicharToGlyph(ord(ch));f=font('NotoSerifJP-VF.ttf',128)
 path=f.getPath(ix)
 if path is None:return k.Path()
 r=path.computeTightBounds();path.offset(-r.centerX(),-r.centerY())
 return path
@lru_cache(None)
def flecks(ch,face):
 a=np.zeros((148,148,4),np.uint8);can=k.Canvas(a)
 can.translate(74,74);can.drawPath(glyph(ch,face),ink(W))
 yy,xx=np.nonzero(a[:,:,3]>120)
 if len(xx)==0:return []
 g=random.Random(ord(ch));res=[]
 for i in range(168):
  j=g.randrange(len(xx));res.append(((xx[j]-74)/128,(yy[j]-74)/128,g.random(),g.uniform(-1,1),g.uniform(1.5,6)))
 return res
def dial(c,x,y,r,t,accent,u=1,full=0):
 at(c,x,y,r/100,14*t);alpha=.76*u
 dot(c,0,0,97,col(accent,alpha*.78),.82)
 if full:dot(c,0,0,108,col(accent,alpha*.61),.48)
 for j in range(72):
  if j/72>u:break
  a=j*pi/36;z=cos(a);w=sin(a);l=11 if j%6==0 else 4
  if j%18==0:star(c,103*z,103*w,7,accent)
  elif j%6==0 or full:line(c,(98+l)*z,(98+l)*w,z*98,w*98,col(accent,alpha),.9 if j%6==0 else .5)
 c.restore()
def swoosh(c,x,y,w,t,accent,idx,u):
 at(c,x,y,1,(-8 if idx%2 else 9)+3*cos(t*1.6))
 o=k.Rect.MakeXYWH(-w*.57,-83,w*1.14,166)
 c.drawArc(o,194+12*t,246*u,False,ink(col(accent,.74),1.35))
 a=radians(194+12*t+246*u)
 star(c,w*.57*cos(a),83*sin(a),12,accent)
 for j in range(8):
  b=a-.042*(j+1);dot(c,w*.57*cos(b),83*sin(b),1.4+.5*sin(j),accent)
 c.restore()
def piece(c,ch,x,y,s,angle,fg,bg,accent,key,t,out,idx,mode,face=jp):
 if ch==' ' or t<0:return
 u=sat(t/.53);v=sat(out/.52)
 e=1-ease(u);z=1-sm(v);sign=1 if idx%2 else -1
 x+=(-65 if mode=='v' else sign*36)*e+z*z*sign*72
 y+=(-107 if mode!='s' else 135)*e+z*z*95*sign
 scale=(1-e*.74+sin(u*pi)*(.37 if key else .095))*(1+.021*cos(t*3)-z*.2)
 a=sat(u*4)*sat(v*2.7);angle+=sign*(35*e+z*24)
 if key and mode!='e':
  if idx%3!=2 and (mode!='d' or ch in '私時初'):dial(c,x,y,s*.68,t,col(accent,.8),ease(u)*v,idx%2)
  burst(c,x,y,t-.09,accent,s*1.23,45,idx)
 at(c,x,y,s*scale/128,angle)
 vcol=accent if key else fg
 path=glyph(ch,face)
 if key:
  for side in [-1,1]:
   c.save();c.translate(side*(.8+e*19),side*(.55+e*14));c.drawPath(path,ink(col(accent,.32*a)));c.restore()
 c.drawPath(path,ink(col(bg,a*.87),max(1,3*128/s)))
 c.drawPath(path,ink(col(vcol,a)))
 if key:c.drawPath(path,ink(col(vcol,a),1.12))
 c.restore()
 if key and (u<1 or v<1):
  for dx,dy,r,j,h in flecks(ch,face):
   dis=(1-u)**2 if v>=1 else z
   xx=x+dx*s+dis*(r*340+46)*(1 if v<1 else -1)
   yy=y+dy*s+dis*(j*158+45*sin(7*r+dis*7))
   dot(c,xx,yy,h*(1-dis)*min(dis*6,1),accent)
def lyric(c,clock,i,dark):
 L=lines[i];x,y,mode,length,keys,q=layout[i]
 t=clock-L['start'];rem=L['end']-clock;dur=t+rem
 fg,bg=(W,K) if dark else (K,W);accent,seal=colorpair(q,dark)
 s=L['ja'].replace(' ','') if mode!='e' else L['ja']
 if i in (8,21,23):y-=146*sm((clock-(186.52 if i==8 else 284.37))/.95)*(1-sm((clock-(188.2 if i==8 else 288.9))/.94))
 x+=10*sin(t*.93+i);y+=10*cos(t*1.42+i)
 u=sat((t+.08)/.9);alpha=sat(4*u)*sat(rem*3.55)
 smash=i in (14,27,32)
 if smash:
  if i==27:
   for sign in [-1,1]:
    for j in range(7):
     f=(t*.57+j/7)%1
     flake(c,x+sign*(541+407*f),y+409*sin(f*5+j),27+74*f,j*46+t*95,col(accent,(1-f)*.79))
  if i==32:
   at(c,960,539,1+.8*sm(t*.72),-7+sin(t)*7)
   c.scale(6.15,6.15);c.drawPath(glyph('忘',jp),ink(col(accent,.59*sm(t*2)),.42))
   c.restore()
  at(c,x,y,1+(1.38 if i==14 else 2.27)*(1-ease((t+.1)*2.4))+sat(t/dur)**4*.23,-12*(1-u));x=0;y=0
 if mode=='e':
  sz=min(191,int(126*length/font(it,126).measureText(s)))
  if i in (9,22):sz=min(sz,70)
  swoosh(c,x,y,length,t,accent,i,ease(u)*sm(rem*2))
  f=font(it,sz);w=f.measureText(s);xx=x-w/2
  for z,h in enumerate(s):
   ww=f.measureText(h);a=sm((t-z*.026+.1)*3.3)*sat(rem*3.5)
   yy=y+sin(t*1.9+z*.28)*8-65*(1-a)**2
   v=accent if keys in s and s.index(keys)<=z<s.index(keys)+len(keys) else fg
   c.drawString(h,xx,yy+sz*.29,f,ink(col(bg,a),4))
   c.drawString(h,xx,yy+sz*.29,f,ink(col(v,a)));xx+=ww
  ty=y+sz*.79+30
 else:
  vert=mode=='v'
  if mode=='d':
   cut=divisions[i];rows=[s[:cut],s[cut:]]
  else:rows=[s]
  if mode in 'ar' or i in (14,27,32,30):swoosh(c,x,y,length,t,accent,i,ease(u)*sm(rem*2))
  n=0
  for ri,row in enumerate(rows):
   weights=[1.68 if ch in keys else .82 if 'ぁ'<=ch<='ゟ' else 1.01 for ch in row]
   size=min(164 if len(row)<=5 else 124,length/sum(weights))
   total=sum(weights)*size;d=-total/2
   for j,h in enumerate(row):
    w=size*weights[j];r=(d+w/2)/total
    if vert:X=x+33*sin(5*r+t*.49);Y=y+d+w/2;angle=6*sin(t+r*2)
    else:
     X=x+d+w/2+(ri-.5)*89*(mode=='d')
     Y=y+(ri-.5)*181*(mode=='d')
     angle=0
     if mode=='a':Y+=246*r*r-30;angle=r*34
     if mode=='r':Y+=r*154;angle=8
     if mode=='s':Y-=r*149;angle=-8
     if mode=='d':Y-=r*67;angle=-5
     if mode=='f':Y+=47*sin(r*6+t);angle=7*cos(r*7+t)
    delay=(min(1.4,dur*.26)*n/max(1,len(s)-1))+(0 if ri==0 else min(.7,dur*.063))
    tm=t+.16-delay
    piece(c,h,X,Y,w*.91,angle,fg,bg,accent,h in keys,tm,rem+.03-.12*n/len(s),i,mode)
    n+=1;d+=w
  ty=y+(256 if mode=='d' else 180 if len(s)>5 else 199)
 text=L['zh']; fsz=36 if len(text)<11 else 33;size=(fsz+6)*len(text)+46
 if i in (9,22):fsz=30;size=36*len(text)+44
 if smash:
  c.restore()
  x=960;ty=726
  c.save()
 if mode=='v':
  sx=x+(-170 if x>960 else 170);sy=y
  if i%2:
   line(c,sx-39,sy-size*.53*u,sx-39,sy+size*.53*u,col(accent,alpha),1.4)
   v=fg
  else:
   box(c,sx-29,sy-size*ease(u)/2,58,size*ease(u),col(seal,alpha));v=W
  for a,h in enumerate(text):
   label(c,h,sx,sy+(a-(len(text)-1)*.5)*(fsz+5),fsz,col(v,alpha*sat(5*u-3*a/len(text))),zh)
 else:
  ty+=21*(1-u)
  if i%3!=1:
   box(c,x-size*ease(u)/2,ty-29,size*ease(u),58,col(seal,alpha));v=W
   for side in [-1,1]:star(c,x+side*(size/2+24),ty,7*alpha,accent)
  else:
   for side in [-1,1]:line(c,x+side*size*.51,ty,x+side*(size*.51+80*u),ty,col(accent,alpha),1.25)
   v=fg
  label(c,text,x,ty,fsz,col(v,alpha*sm(u*1.5)),zh,6)
 if smash:
  c.restore()
  if i in (27,32):
   for j in range(3):burst(c,683+289*j,428,t-dur+.67-.07*j,accent,832,103,j+28)
def titles(c,clock,dark):
 for i,L in enumerate(lines):
  if L['start']<=clock<L['end']:lyric(c,clock,i,dark)
