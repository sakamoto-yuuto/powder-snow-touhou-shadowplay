"""Short extension of the original two-heel solver, no writes outside finale/."""
from pathlib import Path
import sys,os,datetime,json
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent))
import dance
import numpy as np
from staging import rig,ROOT,shoes,N,FPS,T,rz,rx,ry,tr,mv,norm,smoothstep,digest,Rot
from rhythm import walkcurve,rolly
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d as blur
start=round(366.2*FPS); stop=round(374.5*FPS)+1; sl=slice(start,stop);times=T[sl]
TIMES={
 'Y':dict(j=1,launch=366.84,land=367.47,release=372.75,home=373.43,length=21.8,width=1.74,raise_=6.6),
 'R':dict(j=0,launch=367.29,land=367.96,release=372.98,home=373.72,length=20.5,width=2.35,raise_=5.9)}
def log(line):
    with (HERE/'HANDOFF.md').open('a',encoding='utf8') as f:f.write(datetime.datetime.now().astimezone().isoformat()+' '+line+'\n')
    print(line,flush=True)
def pulse(t,left,right):
    return smoothstep((t-left)/(right-left))
def hump(t,a,b,c):
    return pulse(t,a,b)*(1-pulse(t,b,c))
def hold(t,a,b,c,d):
    return pulse(t,a,b)*(1-pulse(t,c,d))
def series(t,rows,width=2.0):
    a=np.array(rows);u=np.clip(t,a[0,0],a[-1,0])
    return blur(PchipInterpolator(a[:,0],a[:,1])(u),width)
def replace(tag):
    old_plan,old_music=dance.plan,dance.music
    p=old_plan(tag)
    config=TIMES[tag]
    j=config['j'];sg=1-2*j
    launch,land,back,home,forward,side,heel=[config[k] for k in ('launch','land','release','home','length','width','raise_')]
    yy=tag=='Y'
    u=(times-launch)/(land-launch)
    b=(times-back)/(home-back)
    x=np.clip(u,0,1);y=np.clip(b,0,1)
    # Keep a real heel-to-toe material contact during pre-load, over the captured swing.
    cap=walkcurve(tag);samp=cap(x);reverse=cap(1-y)
    zshape=shoes(tag)[j]['profile']
    def weight(t):
        u=np.clip((t-.094)/.812,0.,1.)
        return .56*smoothstep(u)+.44*cap(u)[:,0]*pulse(u,0,.17)*(1-pulse(u,.83,1))+.44*smoothstep(u)*(1-pulse(u,0,.17)*(1-pulse(u,.83,1)))
    advance=weight(x)*weight(1-y)
    goal=p.feet[sl,j].copy()
    goal[:,1]-=advance*forward
    outward=sg*(advance*side+1.15*np.sin(np.pi*advance)**2)
    goal[:,0]+=outward
    heat=hold(times,launch-.246,launch,launch+.015,launch+.175)
    front=samp[:,2]*.258*pulse(x,0,.27)*(1-pulse(x,.84,1.))
    contact=-3.4*hold(times,land-.15,land-.014,land+.02,land+.17)
    rear=reverse[:,2]*.175*pulse(y,0,.22)*(1-pulse(y,.72,1.))
    pitch=heel*heat+front+contact+rear
    # Angular position of the outer shoe is zero in this whole sequence.
    assert abs(p.theta[sl,j]).max()<1.e-5
    goal[:,1]+=rolly(tag,j,pitch)
    arc=(2.48*np.sin(np.pi*x)**2+.245*samp[:,1]*pulse(x,0,.29)*(1-pulse(x,.72,1.)))
    arc+=1.85*np.sin(np.pi*y)**2+.182*reverse[:,1]*pulse(y,0,.24)*(1-pulse(y,.71,1.))
    arc=blur(arc,.9)
    goal[:,2]=-(zshape@tr(rx(pitch)))[...,2].min(axis=1)+arc
    unchanged=(times<launch-.26)|(times>home+.10)
    goal[unchanged]=p.feet[sl,j][unchanged]
    p.feet[sl,j]=goal
    p.pitch[sl,j]=pitch
    az=p.pose[sl,2].copy()
    # Travel is concentrated beneath the translated pelvis. The front foot remains fixed while the note is held.
    depth=series(times,[(launch-.35,0.),(launch-.16,-.39),(launch+.03,.54),(launch+.27,2.75),
        (land-.08,7.65),(land+.114,10.8),(land+.44,12.35),(land+1.22,11.22),(370.32,11.86),(371.61,11.2),
        (back-.65,10.67),(back-.27,8.59),(back+.018,5.84),(back+.36,2.12),(home+.008,.18),(home+.38,0.)],2.1)
    depth*=1 if yy else .963
    roll=series(times,[(launch-.36,0.),(launch-.085,-.16),(launch+.15,-.35),(launch+.338,-.09),
        (land,.66),(land+.33,1.32),(land+1.35,.8),(371.84,1.19),(back-.16,.2),(back+.17,-.27),(home,.0),(home+.4,.0)])
    p.pose[sl,0]+=sg*roll
    p.pose[sl,1]-=depth
    action=hold(times,launch-.33,launch+.015,home-.022,home+.47)
    drive=hold(times,launch+.075,land+.28,back-.17,home-.04)
    p.print_curve=dict(depth=depth,arc=arc,advance=advance,pitch=pitch)
    def custom_music(name,plan):
        pelvis,waist,loc,active=old_music(name,plan)
        target=series(times,[(launch-.39,-1.44),(launch-.04,-3.67),(launch+.18,-4.36),(launch+.33,-3.92),
            (land-.07,-1.18),(land+.071,.047),(land+.36,1.95),(land+.64,1.77),(land+1.31,1.1),
            (370.64,1.71),(371.84,1.24),(back-.24,-.77),(back+.13,-3.95),(back+.31,-4.25),
            (home-.17,-3.64),(home+.098,-1.64),(home+.36,.0)],2.0)
        # Blend existing phrase and lateral body load into and out of the isolated step.
        baseX=loc[sl,0].copy()
        loc[sl,0]+=action*(sg*target-.81*baseX)
        dip=hump(times,launch-.325,launch-.06,launch+.21)*.56+hump(times,land-.165,land+.083,land+.41)*.83
        dip+=hump(times,back-.43,back-.022,back+.29)*.54+hump(times,home-.26,home+.026,home+.34)*.44
        rise=hump(times,land+.21,370.65,back-.16)*.17
        loc[sl,2]-=dip+1.08*drive-rise
        loc[sl,1]-=.17*drive
        addYaw=sg*(-2.54*drive + .91*hump(times,launch-.26,launch+.02,launch+.36))
        addRoll=-.34*(loc[sl,0]-baseX)
        addPitch=.77*drive+.35*dip
        pelvis[sl]=rz(addYaw)@ry(addRoll)@rx(addPitch)@pelvis[sl]
        # Keep the absolute spine and all its descendants' rotations as captured by the director.
        return pelvis,waist,loc,active
    dance.plan=lambda name:p
    dance.music=custom_music
    try:g,pp,q,l,w=dance.solve(tag)
    finally:dance.plan=old_plan;dance.music=old_music
    with np.load(ROOT/(tag+'.npz')) as base:
        # The skirt filter has a long tail. Fade only its two quaternions to the original cloth motion at both cuts.
        wt=hold(times,times[0]+.08,times[0]+.49,times[-1]-.38,times[-1]-.08)
        sk=base['q'][sl,24:26].copy()
        mixed=sk+wt[:,None,None]*(q[sl,24:26]-sk)
        q[sl,24:26]=mixed/np.linalg.norm(mixed,axis=2,keepdims=True)
        for key,f in [('q',q),('loc',l),('world',w)]:
            for side0,ref in [('head',slice(start,start+3)),('tail',slice(stop-3,stop))]:
                delta=np.max(abs(f[ref]-base[key][ref]))
                print(tag,side0,key,delta)
                assert delta<1e-5
            f[start:start+3]=base[key][start:start+3];f[stop-3:stop]=base[key][stop-3:stop]
    result=dict(q=q[sl],loc=l[sl],world=w[sl])
    values=pp.print_curve
    values.update(ankle=pp.feet[sl],yaw=pp.theta[sl])
    return result,values
def run():
    log(f'PID {os.getpid()} python step.py > step.log，CPU 2，生成候选 q/loc/world，不覆盖主片数组。')
    out=dict(start=start,stop=stop,fps=FPS);aux={}
    for k in 'YR':
        data,more=replace(k)
        out.update({k+'_'+x:y for x,y in data.items()})
        aux.update({k+'_'+x:y for x,y in more.items()})
        z=data['loc'][:,2]
        log(f'{k} 已求解 {len(z)} 帧，最大前送 {max(more["depth"]):.3f}cm，抬脚 {max(more["arc"]):.3f}cm，最低根Z {min(z):.3f}cm；下一步实测接地。')
    np.savez_compressed(HERE/'candidate.npz',**out)
    np.savez_compressed(HERE/'motion.npz',**aux)
if __name__=='__main__':run()
