"""Local-only motion studies, never touches film assets."""
from capture_src import *
from PIL import Image,ImageDraw,ImageFont
import math,os
from gather import log
try:font=ImageFont.truetype('local-fonts/consola.ttf',13)
except OSError:font=ImageFont.load_default()
def paint(img,cell,points,name,angle):
    # points are heads then ends at corresponding body part identifiers
    x,y,w,h=cell
    d=ImageDraw.Draw(img)
    d.rectangle((x,y,x+w,y+h),fill='#faf8f4',outline='#dbd5ce')
    dx=np.array([np.cos(angle),np.sin(angle),0])
    vp=np.array([-np.sin(angle),np.cos(angle),0])
    dy=Z-.085*vp
    f=min((w-6)/155,(h-24)/223)
    def xy(p):
        return (round(x+w/2+np.dot(dx,p)*f),round(y+h-10-np.dot(dy,p)*f))
    def stroke(a,b,c,t):
        d.line([xy(a),xy(b)],fill=c,width=max(1,round(f*t)))
    def circle(a,c,t):
        xx,yy=xy(a);rr=t*f
        d.ellipse((xx-rr,yy-rr,xx+rr,yy+rr),fill=c)
    stroke(-70*dx,70*dx,'#c6beb7',.8)
    lines=[('pelvis','spine',8),('spine','chest',9),('chest','neck',11),('neck','head',5),('head','crown',9),('face','crown',2)]
    for s in ('.L','.R'):
        lines.extend([(b+s,t+s,g) for b,t,g in [('clav','upper_arm',4),('upper_arm','forearm',5),('forearm','hand',4),('hand','fingertip',2),('thigh','shin',7),('shin','foot',5),('foot','toe',4)]])
        lines.append(('pelvis','thigh'+s,6))
    for a,b,t in sorted(lines,key=lambda pair:np.dot(vp,points[pair[0]]+points[pair[1]]),reverse=True):
        c='#31354b' if '.' not in b else ('#0f8e99' if '.L' in b else '#c14539')
        stroke(points[a],points[b],c,t)
        if a=='head':
            circle(points['crown'],c,8)
            stroke(points['crown'],points['face'],'#a7a4a0',1.7)
    d.text((x+4,y+3),name,font=font,fill='#625852')

def sheet(rows,file,cols=12,views=(0,),w=127,h=171):
    im=Image.new('RGB',(cols*w,len(rows)*len(views)*h),'white')
    for row,(name,pts,fps) in enumerate(rows):
        n=len(pts['pelvis'])
        for x,t in enumerate(np.linspace(0,n-1,cols).round().astype(int)):
            center=pts['pelvis'][t]*[1,1,0]
            for j,ang in enumerate(views):
                y=(row*len(views)+j)*h
                data={k:v[t]-center for k,v in pts.items()}
                paint(im,(x*w,y,w,h),data,('%s  '%name if x==0 else '')+'%.2f'%(t/fps),ang)
    im.save(P/'proof'/file)
def src(code):
    r,h,l,f,p=read(code)
    b='_' in code
    a=r['chest'][:int(f*.13),:,0].mean(0)
    view=Rot.from_rotvec(-np.arctan2(a[1],a[0])*Z).as_matrix()
    z=80/l
    d=dict(pelvis=h,spine=p['lowerback' if b else 'Spine'],chest=p['upperback' if b else 'Spine1'],neck=p['thorax' if b else 'Neck'],head=p['lowerneck' if b else 'Head'])
    d['crown']=d['head']+r['head']@(Z*10)
    d['face']=d['crown']+r['head']@(-Y*12)
    for s,t in zip('lr',['Left','Right']):
        for name,ca,cb in zip(['clav','upper_arm','forearm','hand','fingertip','thigh','shin','foot','toe'],['','clavicle','humerus','wrist','hand','hipjoint','femur','tibia','toes'],['Shoulder','Arm','ForeArm','Hand','HandEnd','UpLeg','Leg','Foot','ToeBaseEnd']):
            d[name+'.'+s.upper()]=p[(s+ca if ca else 'thorax') if b else t+cb]
    return code,{k:z*v@view.T for k,v in d.items()},f
if __name__=='__main__':
    log(f'PID {os.getpid()} python studies.py > studies.log 生成原动捕关节筛选图，无 GPU。')
    for i,codes in enumerate(['49_13 49_18 49_04 05_02 05_07 05_11 05_12 05_19 113_04','15_06 15_07 137_22 23_03 22_03 22_08 23_08 23_04 80_46','B01 B02 B03 B04 B07 B08 B15 A04 A07 B24 C02 C03 C05 C17']):
        rows=[src(c) for c in codes.split()]
        sheet(rows,'sample_%d.png'%i,views=(.17 if i==0 else 1.2,),cols=13,w=121,h=157)
        log(f'proof/sample_{i}.png 已生成，候选 {codes}；生成其余图或人工复核。')
