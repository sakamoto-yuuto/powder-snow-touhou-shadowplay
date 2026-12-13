"""Plot Blender-evaluated slices from verified.json. No scenes or screenshots required."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import json
import os

here=Path(__file__).resolve().parent
a=json.loads((here/'verified.json').read_text(encoding='utf-8'))
clip=json.loads((here/'clip.json').read_text(encoding='utf-8'))
rod=clip['rod']
k=2
im=Image.new('RGB',(1620*k,1040*k),'#f7f7f2')
d=ImageDraw.Draw(im)
ink='#18353d'
muted='#516a73'
jade='#087f7b'
rust='#c45833'
border='#c9d7d5'
def put(x,y,s,size=24,color=ink,bold=False,anchor='la'):
    f=ImageFont.truetype('local-fonts/msyh'+('bd' if bold else '')+'.ttc',size*k)
    d.text((x*k,y*k),s,fill=color,font=f,anchor=anchor)
def line(pts,color=ink,w=2):
    d.line([(round(k*x),round(k*y)) for x,y in pts],fill=color,width=max(1,int(w*k)),joint='curve')
def dot(x,y,r,fill,outline=None,w=1):
    d.ellipse(((x-r)*k,(y-r)*k,(x+r)*k,(y+r)*k),fill=fill,outline=outline,width=int(w*k))
def section(method,frame):
    return np.array(a[method]['frames'][2*frame]['sections']['middle'])
def trace(data,origin,s,c,fill=None,rings=False,wide=2):
    q=data*s+origin
    poly=np.concatenate((q[:,0],q[::-1,1],q[:1,0]))
    if fill:
        d.polygon([tuple(p*k) for p in poly],fill)
    if rings:
        for pp in q[::4]:
            line(pp,'#8ccac2',.85)
    line(poly,c,wide)
    return q

put(60,34,'握住圆杆时，指节还剩多厚？',42,bold=True)
put(1558,48,'BLENDER  5.2.2     /     CPU     /     60 Hz',21,muted,True,'ra')
put(60,106,'中指纵截面取自重新打开的工程。三幅图比例相同，浅色细线连接同一圈的两侧顶点。',23,muted)
line([(60,160),(1560,160)],border)
for i,(t,tag) in enumerate([(0,'张开'),(20,'屈曲'),(30,'保持')]):
    x=60+i*508
    put(x+4,181,f'F{t:02d}   {tag}',25,bold=True)
    origin=np.array([x+34,265])
    scale=5.35
    c=origin+np.array([rod['x'],rod['y']])*scale
    dot(*c,rod['radius']*scale,'#f3e3bf','#c39a55',2)
    put(c[0],c[1],'Ø 28',21,'#926332',True,'mm')
    trace(section('DQ',t),origin,scale,jade,'#c6ebe3',True)
    if i==0:
        line([(x+324,482),(x+324+scale*10,482)],ink,3)
        put(x+351,501,'10 mm',16,muted,False,'mm')
    if i<2:
        line([(x+489,182),(x+489,527)],border,1)
line([(60,555),(1560,555)],border)
put(60,580,'近侧指间关节   /   F30',26,bold=True)
put(814,580,'近侧关节横径保留比例   /   F30',26,bold=True)
f=clip['fingers'][1]
j=np.argmin(abs(section('DQ',0).mean(1)[:,0]-(f['base_x']+f['lengths'][0])))
o=np.array([424,783])-section('DQ',30)[j].mean(0)*14
# Isolate the same patch around the middle finger PIP in both runs.
for mode,color,fill in [('DQ',jade,'#cfebe4'),('LBS',rust,None)]:
    p=trace(section(mode,30)[j-12:j+12],o,14,color,fill,False,3)
    a1,b1=p[12]
    line([a1,b1],color,3)
    for x,y in [a1,b1]:
        dot(x,y,5,color)
line([(70,660),(110,660)],jade,4)
put(122,643,'保持体积',21,jade,True)
line([(70,697),(110,697)],rust,4)
put(122,680,'线性混合',21,rust,True)
for x,txt in [(818,'手指'),(998,'保持体积'),(1202,'线性混合'),(1404,'线性加修形')]:
    put(x,642,txt,20,muted)
for i,n in enumerate(['食指','中指','无名指','小指']):
    y=690+i*61
    line([(816,y-11),(1559,y-11)],border,1)
    put(818,y,n,23,bold=i==1)
    for x,m,color in [(998,'DQ',jade),(1202,'LBS',rust)]:
        ratio=a[m]['frames'][60]['thickness_ratio'][i][0]
        put(x,y,f'{ratio*100:.2f}%',23,color,i==1)
    fixed=a['Corrected']['frames'][60]['thickness_ratio'][i][0]
    put(1404,y,f'{fixed*100:.2f}%',23,ink,i==1)
line([(60,952),(1560,952)],border)
put(60,973,'以「保持体积」作为参考，8 个形态键让全程最大顶点偏差从 1.201 降到 0.061 mm。等粗圆管未模拟软组织或拇指对握。',20,muted)
im.resize((1620,1040),Image.Resampling.LANCZOS).save(here/'sections.png')
print('PID',os.getpid(),'sections.png / PIP row',j)
