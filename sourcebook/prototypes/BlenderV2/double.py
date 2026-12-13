# Reversible exposure across the two profiles in the closing instrumental.
def nested(module,c,i,t,p,q,fg,bg):
 s=module
 import cv2 as cv
 from math import sin,cos,pi
 from ink3d import Actor
 k=s.k
 full=s.raster.pixels[id(c)]
 role,x,h0,h1,take,ta,tb,az0,az1=s.portraits[i]
 h=s.slide(h0,h1,q)
 zoom=0
 if i==97:zoom=s.sm((p-.415)/.585)
 if i==98:zoom=1-s.sm(p/.83)
 h=s.slide(h,.091,zoom)
 x=s.slide(x+114*(q-.5)*(-1 if i%2 else 1),960,zoom)
 s.face(c,role,x,465+56*zoom,h,take,s.slide(ta,tb,p),s.slide(az0,az1,q),5*sin(pi*p+i),-3+6*q,fg,bg,0,1-zoom,True)
 if i==95:
  u=s.sm(p/.59)
  x2=331+97*q;y2=515
  a=Actor(0,'05_11',.26+3.45*p)
  az=-95+86*p;el=3;vh=4.15/max(.002,u)
 elif i==96:
  x2=1569-129*q;y2=537
  a=Actor(1,'05_10',2.17+3.09*p)
  az=122-129*p;el=4;vh=4.12-.44*q
 else:
  u=((s.starts[i]-s.starts[97])+t)/(s.starts[99]-s.starts[97])
  x2=s.slide(237,1694,.52*u+.48*s.sm(u));y2=540-82*sin(pi*u)
  a=Actor(0,'05_17',2.28+5.05*u);az=-33+197*u;el=7+11*sin(pi*u);vh=4.66-2.38*sin(pi*u)**2
 if i==95 and p<.44:s.flake(c,x2,515,193*(1-s.sm(p/.44)),p*180,fg)
 if i==98:vh=vh/max(.001,1-s.sm((p-.79)/.21))
 if vh<91:
  mask,mc=s.aux(full.shape[1]);mc.drawColor(s.K)
  a.lens(x2,y2,vh,az,el,0,[*a.root[:2],.9+max(0,a.root[2]-.9)*.58]).draw(mc,s.W,s.K,0,s.WID)
  for j in range(2):
   r=(.85+j*.09)*1080/vh
   s.dot(mc,x2,y2,r*1.18,s.W,1.7)
   angle=t*(1.47+.5*j)+j*pi
   s.star(mc,x2+r*1.18*cos(angle),y2+r*1.18*sin(angle),max(.1,48/vh),s.W)
  cv.absdiff(full,mask,dst=full);full[:,:,3]=255
 if i==97:s.burst(c,x2,y2,t-1.84,s.rose,735,124)
 if i==98:s.flake(c,1640,516,113*s.sm((p-.77)*4.5),-194*p,fg)
