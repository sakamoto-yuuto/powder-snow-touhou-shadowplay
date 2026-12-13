"""Time the original, CPU and GPU paths from evaluated pose to a 1920x1080 frame.
Run paths sequentially to avoid timing interference. Keep comparison frames in RAM.
"""
import sys,os,gc,subprocess,hashlib,json,time,datetime
from pathlib import Path
sys.dont_write_bytecode=True
from recital import ROOT,Connection,Projector,np,cv2,log,CUTS
from directions import A
def run(tag,mode,report,threads=6,width=1920):
    t0=time.perf_counter()
    refs={}
    samples=[q.i+int((q.last-q.i)*.49)for q in CUTS]
    check=samples[::6]
    with Connection(tag,samples[0],threads,fast=mode)as link:
        renderer=Projector(link.sources,width,2,2)
        stats=dict(process=link.proc.pid,tag=tag,size=[width,round(width/A)],ss=2,threads=threads,measured=len(samples),device=renderer.ctx.info['GL_RENDERER'],frames=samples)
        for i in [212,887]:
            cam,event=link.read(i);renderer.upload();renderer.render(cam)
        stats['setup']=time.perf_counter()-t0
        ms=[];imgs=[]
        tick=time.perf_counter()
        link.ask(samples[0])
        for j,i in enumerate(samples):
            cam,event=link.wait();renderer.upload()
            if j+1<len(samples):link.ask(samples[j+1])
            raw=renderer.render(cam)
            imgs.append(raw);ms.append(event['total'])
        stats['duration']=time.perf_counter()-tick
        stats['frames_s']=len(samples)/stats['duration']
        stats['motion_s']=float(np.mean(ms))
        log('Bench',mode,stats['device'],width,stats['duration'],stats['frames_s'],'fps')
        # Geometry is read only after stopping the timer.
        for i in check:
            cam,event=link.read(i);renderer.upload()
            for a in renderer.actors:
                n=a.skin.src.meta['dynamic']
                for label,buffer in [('xyz',a.w),('n',a.n)]:
                    refs[(i,a.role,label)]=np.frombuffer(buffer.read(n*12),dtype='f4').reshape(-1,3)
        report['tests'][str(mode)]=stats
    renderer.ctx.release()
    del renderer,link
    gc.collect()
    return imgs,refs
def measure(tag):
    report=dict(method='Stereo cast, same read-only scene and one sample per camera angle. Offscreen RGBA read included, no encoder or startup in steady state. One pass, two warmup renders per mode.',tests={},compare={})
    reference,points=run(tag,'base',report)
    for m in (False,True):
        sample,q=run(tag,m,report)
        pix=[]
        for i,(a,b)in enumerate(zip(reference,sample)):
            r=np.frombuffer(a,'u1').reshape(-1,4)[:,:3];s=np.frombuffer(b,'u1').reshape(-1,4)[:,:3]
            d=cv2.absdiff(r,s);pix.append([cv2.PSNR(r,s),float(d.mean()),int(d.max()),int(np.sum(d>32))])
        p=np.asarray(pix)
        pairs=[]
        for k in sorted(points):
            a=points[k];b=q[k]
            if k[2]=='xyz':
                d=np.sum((a-b)**2,axis=1)
                pairs.append([int(k[0]),k[1],float(np.sqrt(d.max())),float(np.sqrt(d.mean())),int(len(a))])
        metrics=dict(speedup=report['tests']['base']['duration']/report['tests'][str(m)]['duration'],meanPSNR=float(p[:,0].mean()),mean_abs_rgb=float(p[:,1].mean()),minPSNR=float(p[:,0].min()),num_channel_diff_gt32=int(p[:,3].sum()),max_cm=float(max(u[2]for u in pairs)),rms_cm=float(np.sqrt(sum(u[3]**2*u[4]for u in pairs)/sum(u[4] for u in pairs))))
        report['compare'][str(m)]=dict(summary=metrics,pixels=pix,points=pairs)
        log('Accuracy',m,metrics)
        del q,sample;gc.collect()
        (ROOT/'evidence'/(tag+'-speed.json')).write_text(json.dumps(report,indent=1),'utf8')
if __name__=='__main__':measure(sys.argv[1])
