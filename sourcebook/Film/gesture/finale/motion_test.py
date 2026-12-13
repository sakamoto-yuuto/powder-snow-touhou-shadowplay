"""Sample screen space, hand continuity and posed triangle intersections."""
from score import *
import contact
from diagnose import anatomy
from collections import defaultdict
from scipy.ndimage import minimum_filter1d
import argparse
def measure(who,frames):
    a=[];q=[];fg=[];tips=[];hn=[];gap=[];poses=[]
    for f in frames:
        t=f/60
        p=cast.sing(t,who)
        poses.append(p)
        q.append(p.q())
        a.append([*anatomy(p,1),*anatomy(p,-1),*p.marks,p.griproll,np.linalg.norm(p.lip()-at(p.mic,[0,0,10.95]))])
        tips.append([at(p.world,p.pt(i,p.r.tail[i])) for i in range(29,42,3)])
        c=lens(t)
        kk=arr([project(c,x) for x in tips[-1]])
        fg.append(kk)
        gap.append(kk[:,0].min()-project(c,cast.loc(p,7))[0])
    a=np.array(a);q=np.array(q);fg=arr(fg);tips=arr(tips);t=frames/60
    angle=np.rad2deg(2*np.arccos(np.clip(abs((q[1:]*q[:-1]).sum(2)),0.,1.)))/np.diff(frames)[:,None]
    finger_speed=np.linalg.norm(np.diff(tips,axis=0),axis=2)/np.diff(frames)[:,None]
    print(who,'measured',len(t),'start',min(t),'end',max(t),'summary degrees/centimetres')
    print('L: bend,flex,dev,quat,elbow,fan, four gaps / R same / twists, support, mic to lip')
    print(np.round(np.percentile(a,[0,50,100],0),1))
    print('max rotation/frame [deg], f time and bone')
    for n in (2,3,4,5,6,7,8,9,13,14,15,16,27,30):
        j=np.argmax(angle[:,n])
        print(n,t[j].round(3),angle[j,n].round(3))
    print('min intertip distances',[(round(t[a[:,j].argmin()],3),round(a[:,j].min(),3)) for j in range(6,10)])
    aa=np.flatnonzero((t>=370.15)&(t<=371.9))
    dd=np.linalg.norm(np.diff(fg[aa],axis=1)*[1920,1080],axis=2)
    print('tip X/Y',fg[aa].min(axis=(0,1)),fg[aa].max(axis=(0,1)),'closest shoulder x',arr(gap)[aa].min(),'tip gaps projected',dd.min(0),'median',np.median(dd,0))
    bad=np.flatnonzero(np.max(angle[:,[7,8,9]],axis=1)>6)
    print('rare peaks',t[bad][:17])
    j=finger_speed.max(1).argmax()
    print('max tip speed cm/frame',round(t[j],3),finger_speed[j].max(),flush=True)
    return a,q,fg,poses
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--step',type=int,default=1)
    parser.add_argument('--mode',default='live')
    parser.add_argument('--collision',action='store_true')
    parser.add_argument('--from_',type=int,default=F0)
    parser.add_argument('--to',type=int,default=F1)
    args=parser.parse_args()
    if args.mode=='live':make()
    if args.mode=='patch':
        from insert import prepare
        prepare()
    log(' '.join(sys.argv)+' CPU1，运行中。')
    frames=np.arange(args.from_,args.to,args.step)
    for w in 'YR':
        a,q,fg,poses=measure(w,frames)
        log('已测 '+w+' '+str(len(frames))+' 帧，见输出。')
        if args.collision:
            contact.HERE=DIR
            contact.test(w,args.step/60,frames/60)
            log('已测 '+w+' 三角面，见 '+w+'-collisions.json。')
    log('motion_test.py 完成，无残留进程。下步核验掌形和网格碰撞。')
