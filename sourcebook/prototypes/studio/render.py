from director import *
import os,sys,time,subprocess as sub,cv2 as cv
cv.setNumThreads(1)
def aperture(c,num,u,kind=-1):
 v=sm(u)
 if kind<0:kind=(num*23+num//4)%8
 p=k.Path();x,y=960,540
 if kind==0:
  p.addCircle(x,y,1140*v)
 elif kind==1:
  for j in range(10):
   h=1082*sm(u*1.9-j*.1)
   p.addRect(k.Rect.MakeXYWH(j*192-1,(1080-h)*(j%2),194,h+1))
 elif kind==2:
  p.addPoly([(-10,-10),(2210*v-278,-10),(2210*v,1100),(-10,1100)],True)
 elif kind==3:
  for j in range(8):
   a=45*j+64*v
   p.moveTo(x,y);p.arcTo(k.Rect.MakeXYWH(-340,-760,2600,2600),a,v*45.2,False);p.close()
 elif kind==4:
  for j in range(6):
   r=1860*sm(u*1.6-.118*j)
   p.addCircle(1780-324*j,530+370*cos(j*2),r)
 elif kind==5:
  pts=[]
  for j in range(24):
   a=j*pi/12+1.56*v;d=(3020 if j%2==0 else 1250)*v
   pts.append((x+d*cos(a),y+d*sin(a)))
  p.addPoly(pts,True)
 elif kind==6:
  p.addCircle(x,y,1250*(1-v));p.toggleInverseFillType()
 else:
  dx=1380*v
  p.addPoly([(x-dx+140,-5),(x+dx+140,-5),(x+dx-140,1085),(x-dx-140,1085)],True)
 c.clipPath(p,True)
def frame(c,t):
 i=min(bisect_right(starts,t)-1,len(score)-2);cut=starts[i];d=score[i][1]
 if cut in (126.87,127.56,128.28,129,130,443.61):st=0
 else:st=min(.79,.26*min(cut-starts[i-1],starts[i+1]-cut))
 if i not in [3,11,47,85]:st=min(st,.43 if 125<t<384 else .61)
 if i==92:st=0
 if i in (45,69,75):st=.16
 if i and t-cut<st and st>0:
  u=(t-cut)/st
  draw(c,i-1,t);titles(c,t,score[i-1][1])
  c.save()
  kind={6.38:0,34.8:0,40.72:6,66:1,79.4:4,90.5:3,97.91:6,118.51:5,131.9:6,187.33:7,222.57:5,230:1,283.13:3,320.42:5,386:1,436.1:0}.get(cut,-1)
  if i in [27,33,38,42,44,54,59,62,66,68,73,74,77]:kind=7 if i%2 else 6
  if i in [56,58,70,71,72,76,79,80]:kind=2
  aperture(c,i,u,kind)
  draw(c,i,t);titles(c,t,d);c.restore()
 else:draw(c,i,t);titles(c,t,d)
def render(W=1920):
 a=np.empty((W*9//16,W,4),np.uint8);c=k.Canvas(a);c.scale(W/1920,W/1920)
 return a,c
def proof():
 a,c=render(640)
 for j in range(0,len(starts)-1,36):
  panel=np.zeros((6*180,6*320,3),np.uint8)
  for i in range(j,min(j+36,len(starts)-1)):
   t=.51*starts[i]+.49*starts[i+1];frame(c,t)
   y,x=divmod(i-j,6)
   im=cv.resize(a[:,:,:3],(320,180),interpolation=cv.INTER_AREA)
   cv.putText(im,'%d %.1f'%(i,t),(4,17),0,.48,(0,0,255),1,cv.LINE_AA)
   panel[y*180:y*180+180,x*320:x*320+320]=im
  cv.imwrite('pv%d.jpg'%j,panel,[1,95])
if __name__=='__main__':
 if len(sys.argv)==1:proof()
 else:
  a,c=render(1280)
  for idx,t in enumerate(map(float,sys.argv[1:])):
   frame(c,t);cv.imwrite('v%d.jpg'%idx,a,[1,96])
