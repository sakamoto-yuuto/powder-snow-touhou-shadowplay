import stage as s,time,skia as k,numpy as np
from raster import Paper,fn
a,c=s.render();act=s.Actor(1,'sing8',2.3);act.lens(960,540,.4,87,0,0,act.head)
cpu=Paper(1920)
m=cpu.m[1];vp=act.vp.astype('f');M=act.M
def timing(f,n=4):
 t=time.perf_counter()
 for j in range(n):f()
 print(round((time.perf_counter()-t)*1000/n,2),flush=True)
def fill():fn(1920,1080,len(m[0]),len(m[3]),len(m[4]),*(x.ctypes.data for x in m+[M,vp,cpu.a]))
def image():return k.Image.fromarray(cpu.a,k.ColorType.kAlpha_8_ColorType,k.AlphaType.kPremul_AlphaType,copy=False)
fill();im=image()
timing(fill)
timing(image)
timing(lambda:c.drawImage(im,0,0,paint=k.Paint(Color=s.K)))
timing(lambda:c.drawColor(s.W))
timing(lambda:s.cv.cvtColor(a,s.cv.COLOR_BGRA2YUV_I420))
timing(lambda:cpu.paint(c,1,act.M,vp,s.K))
timing(lambda:s.frame(c,142))
