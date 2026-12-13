"""Optional view-space diagnostics. No scene writes or character assets."""
from pathlib import Path
import os
import numpy as np
from PIL import Image,ImageDraw
from build import rig,decode,proxy,P,X,Y,Z,mv,rz,log
from release import signal
# output frame, horizontal offset in degrees, tilt, vertical field and depth (cm), head cadrage
ADULT=[(0,0,10,58,104,.505,.245),(16,0,12,60,108,.53,.20),(38,-1,14,60,108,.57,.195),
       (50,-2,13,56,103,.58,.165),(58,-4,11,50,94,.56,.15),(66,-6,9,47,83,.55,.225),
       (70,-7.3,7.5,44,74,.55,.32),(76,-8.4,2.6,41,69,.55,.42),(80,-7,-2,40,72,.55,.42),
       (94,0,-16,36,78,.53,.4),(116,0,-16,36,79,.53,.4),(148,2,-9,36,82,.53,.39),(168,2,-8,36,82,.53,.39)]
CHILD=[(0,119,-37,322,748,.56,.627),(24,119,-37,322,748,.551,.627),(46,119,-37,322,748,.487,.627),(62,119,-37,322,748,.464,.627),(86,119,-37,322,748,.463,.627)]
PICKS={'medal_memory':[0,8,24,32,40,46,52,56,60,62],'medal_throw':[0,8,16,24,30,38,46,50,58,66,70,74,75,76,77,78,80,88,94,106,116,124,130,148,166]}
TAGS=['medal_memory','medal_throw']
def project(p,c):
    a=p-c['eye']
    z=(a*c['forward']).sum(-1)
    u=.5+(a*c['right']).sum(-1)*c['focal']/z*9/16
    v=.5-(a*c['up']).sum(-1)*c['focal']/z
    return np.stack((u,v,z),axis=-1)
def sample(slug,tag):
    g=rig(tag);adult=slug=='medal_throw'
    with np.load(P/'clips'/(slug+'.npz')) as a:
        h,m=decode(g,a[tag].astype(float),a[tag+'_loc'].astype(float))
        p=proxy(g,h,m)
        t=float(a['reference_start_s'])+np.arange(len(a[tag]))/60
    p['rib']=p['chest']*.4+p['neck']*.6
    for s in ['.L','.R']:
        p['palm'+s]=p['hand'+s]+m['hand'+s]@(g.d['hand'+s]*.67)
        for finger in ('thumb','little','ring','middle','index'):
            for stage in ('base','tip'):
                n=finger+('.01' if stage=='base' else '.03')+s
                joint=g.h[n] if stage=='base' else g.tails[g.names.index(n)]
                p[finger+stage+s]=p['hand'+s]+m['hand'+s]@(joint-g.h['hand'+s])
    a,b,H,D,u,v=signal(np.arange(len(t)),ADULT if adult else CHILD).T
    if adult and tag=="R":b=b-signal(np.arange(len(t)),[(62,0),(76,1.1),(90,0)])[:,0]
    right=rz(a)@X
    forward=(rz(a)@Y)*np.cos(np.radians(b))[:,None]+Z*np.sin(np.radians(b))[:,None]
    up=np.cross(right,forward)
    anchor=p['crown'] if adult else p['pelvis'][0]
    eye=anchor-D[:,None]*forward-((u-.5)*H*16/9)[:,None]*right-((.5-v)*H)[:,None]*up
    c=dict(eye=eye,right=right,forward=forward,up=up,focal=D/H,vfov_deg=np.degrees(2*np.arctan(H/(2*D))),yaw_deg=a,pitch_deg=b,reference_s=t)
    q={n:project(x,c) for n,x in p.items()}
    near=min(v[:,2].min() for v in q.values())
    i=76 if adult else 62
    print(slug,tag,'near',round(near,3),'palm',q['palm.R'][i].round(3),'face',q['crown'][i].round(3),flush=True)
    assert near>1
    assert np.allclose(np.cross(right,forward),up,atol=.00001)
    return c,q
# Orthogonal reference axes and a simple, untextured volume study. Fingers stay at rest.
def render(c,p,j,adult):
    W,H=960,540
    im=Image.new('RGB',(W,H),'#182632' if adult else '#20332e')
    draw=ImageDraw.Draw(im)
    scale=c['focal'][j]*H
    segments=[]
    def line(a,b,rad,col,rb=None,offset=0):
        A=p[a][j];B=p[b][j];rb=rad if rb is None else rb
        for t in np.linspace(0,1,25):
            pa=A[:2]*A[2];pb=B[:2]*B[2];z=(1-t)*A[2]+t*B[2]
            x,y=((1-t)*pa+t*pb)*[W,H]/z
            r=scale*((1-t)*rad+t*rb)/z
            segments.append((z+offset,x,y,r,col))
    neutral='#d2d6cf'
    line('pelvis','spine',12,neutral,11)
    line('spine','rib',11,'#cdd2cb',14)
    line('upper_arm.R','upper_arm.L',7.6,'#ced4cd')
    line('neck','head',4,'#bea480')
    line('head','crown',7,'#e9cda3',10)
    line('crown','face',1.4,'#976d5c',1.1)
    for s,col,pale,dark in [('.R','#be604a','#ffc0a7','#da8169'),('.L','#278681','#8cd9cc','#51b2ac')]:
        line('thigh'+s,'shin'+s,7.3,col,5)
        line('shin'+s,'foot'+s,4.9,dark,3.4)
        line('foot'+s,'toe'+s,3.7,pale,2.6)
        line('upper_arm'+s,'forearm'+s,6.7,col,5.3)
        line('forearm'+s,'hand'+s,5.4,dark,3.9)
        line('hand'+s,'palm'+s,2.3,pale,3.4)
        line('indexbase'+s,'littlebase'+s,1.7,pale)
        for finger in ('thumb','index','middle','ring','little'):
            line(finger+'base'+s,finger+'tip'+s,1 if finger=='thumb' else .88,pale,.59)
    for z,x,y,r,col in sorted(segments,reverse=True):
        if x+r>0 and x-r<W and y+r>0 and y-r<H:
            draw.ellipse((x-r,y-r,x+r,y+r),fill=col)
    im=im.resize((320,180),Image.Resampling.LANCZOS)
    return im
def main():
    log(f'PID {os.getpid()} python release_camera.py > cameras.log 独立镜位估计、近裁切与诊断投影，未建场景。')
    data={}
    board=Image.new('RGB',(1600,7*201),'#0e161f')
    draw=ImageDraw.Draw(board);i=0
    for slug in TAGS:
        for tag in 'YR':
            c,p=sample(slug,tag)
            prefix=slug+'_'+tag+'_'
            data.update({prefix+k:v for k,v in c.items()})
            for k in ['palm.R','crown','toe.R','toe.L']:
                data[prefix+k+'_uvz']=p[k]
            if tag=='Y':
                for j in PICKS[slug]:
                    adult=slug==TAGS[1];u,v=(i%5)*320,(i//5)*201
                    board.paste(render(c,p,j,adult),(u,v+20))
                    draw.text((u+4,v+3),f"{'A' if adult else 'B'} {j:03}  {c['reference_s'][j]:.3f}s    {c['yaw_deg'][j]:.1f} / {c['pitch_deg'][j]:.1f}",fill='#d6dfed')
                    i+=1
    board.save(P/'proof'/'medal_camera.png')
    np.savez_compressed(P/'medal'/'cameras.npz',**data)
    log('medal/cameras.npz 与 proof/medal_camera.png 写入。下一步核查透视遮挡、头肩在画位置。')
if __name__=='__main__':main()
