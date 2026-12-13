"""Print the six original 60 fps takes with source audio and compare to the 30 fps Cut01."""
from scenes import *
import inspect
src=inspect.getsource(duets.hands)
legacy='.466*step(143.71' in src
if legacy:
    # Only for an unintegrated look checkout. Do not alter any production module on disk.
    fx=show.Unit.fx
    def landing(d,img,snow=0.,style=0,prop=(.5,.5,0.,0.),**kwargs):
        if d.n=='catch' and style==1:
            t=d.t
            x=read('gesture/catch')
            q=arr(x['point'][int(clamp(d.f-int(x['start_frame']),0,len(x['point'])-1))])
            j=V(.558+.026*sin(1.97*t),-.093+.287*step(143.71,146.,t))
            j=mix(j,q,step(145.43,146.,t))
            prop=(*j,*prop[2:])
            kwargs['light']=(*j,*kwargs['light'][2:])
            kwargs['ripple']=(*j,*kwargs['ripple'][2:])
        return fx(d,img,snow,style,prop,**kwargs)
    show.Unit.fx=landing
def encode(name,w,h,fps,handler):
    rows=[byname[n] for n in names]
    cuts=';'.join(f'[1:a]atrim=start={c.a:.8f}:end={c.b:.8f},asetpts=PTS-STARTPTS[a{i}]' for i,c in enumerate(rows))
    cuts+=';'+''.join(f'[a{i}]' for i in range(len(rows)))+f'concat=n={len(rows)}:v=0:a=1[voice]'
    args=['ffmpeg','-loglevel','error','-threads','1','-filter_threads','1','-filter_complex_threads','1','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0','-threads','1','-i',str(ROOT/'render/song.m4a'),'-filter_complex',cuts,'-map','0:v','-map','[voice]','-vcodec','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-threads','1','-y',str(here/(name+'.mp4'))]
    p=sp.Popen(args,stdin=sp.PIPE)
    log(f'本机 ffmpeg PID {p.pid} {" ".join(args)}。等待正常退出。')
    count=0
    try:
        for buf in handler():
            p.stdin.write(buf)
            count+=1
    finally:
        p.stdin.close()
        rc=p.wait()
        log(f'{name}.mp4 结束，ffmpeg PID {p.pid} 退出 {rc}，共 {count} 帧。下一步解码验证。')
    assert rc==0
def reel():
    g=GPU(768,432,2);film=show.Film(g)
    for n in names:
        c=byname[n]
        for f in range(c.start,c.end):
            film.frame(f,False,True)
            pix=np.frombuffer(g.fetch(),'u1').reshape(g.h,g.w,4)
            yield np.ascontiguousarray(pix[::-1,:,:3]).tobytes()
        log(f'{n} 抽片完成，合成{c.duration}帧。下一步连续输出。')
def compare():
    import cv2 as cv
    cv.setNumThreads(1)
    def capture(path):
        cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        assert cap.isOpened()
        return cap
    before=capture(ROOT/'out/Cut01.mp4')
    after=capture(here/'hands.mp4')
    band=np.full((32,1280,3),22,'u1')
    cv.putText(band,'CUT 01',(12,22),cv.FONT_HERSHEY_SIMPLEX,.52,(184,184,184),1,cv.LINE_AA)
    cv.putText(band,'REVISION',(653,22),cv.FONT_HERSHEY_SIMPLEX,.52,(245,245,245),1,cv.LINE_AA)
    for n in names:
        c=byname[n]
        before.set(cv.CAP_PROP_POS_FRAMES,int((c.start+1)//2))
        for f in range(c.start,c.end):
            valid,new=after.read()
            assert valid
            if f%2:continue
            valid,oldframe=before.read()
            assert valid
            image=np.vstack((band,np.hstack([cv.resize(frame,(640,360),interpolation=cv.INTER_AREA) for frame in (oldframe,new)])))
            cv.putText(image,f'{n}    {f/60:.3f} s',(454,22),cv.FONT_HERSHEY_SIMPLEX,.51,(205,205,205),1,cv.LINE_AA)
            yield np.ascontiguousarray(image[:,:,::-1]).tobytes()
    before.release();after.release()
if __name__=='__main__':
    start()
    log(f'预演使用当前 look 与原曲，接雪预落合成参数局部补丁启用={legacy}。无改动外部模块。')
    tasks=sys.argv[1:] or ['after','reel','compare']
    if 'after' in tasks:grid('after')
    if 'reel' in tasks:encode('hands',768,432,60,reel)
    if 'compare' in tasks:encode('compare',1280,392,30,compare)
    log('printpreview 全部完成，无遗留进程。下一步 ffprobe 核帧长。')
