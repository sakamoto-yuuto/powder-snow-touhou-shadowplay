"""Time-locked views. A is the shifted original grip, B the new tripod and the same notebook."""
from griprender import *
from wardproof import digest
import cv2 as cv
cv.setNumThreads(1)
base=here.parents[1]
def ranges(name):
    if name=='writing':return [(3312,3626),(4024,4230),(4374,4428)]
    return [(2822,2908),(3312,3408),(3426,3524),(4070,4218),(4372,4598),(5154,5436)]
def encode(name,g,film,old,new):
    cuts=ranges(name)
    mux=';'.join(f'[1:a]atrim=start={a/60:.8f}:end={b/60:.8f},asetpts=PTS-STARTPTS[a{i}]' for i,(a,b) in enumerate(cuts))
    mux+=';'+''.join(f'[a{i}]' for i in range(len(cuts)))+f'concat=n={len(cuts)}:v=0:a=1[song]'
    cmd=['ffmpeg','-loglevel','error','-threads','1','-filter_threads','1','-filter_complex_threads','1','-f','rawvideo','-pix_fmt','rgb24','-s','1280x388','-r','30','-i','pipe:0','-threads','1','-i',str(base/'render/song.m4a'),'-filter_complex',mux,'-map','0:v','-map','[song]','-vcodec','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-threads','1','-y',str(here/(name+'.mp4'))]
    p=sp.Popen(cmd,stdin=sp.PIPE)
    log(f'本机 ffmpeg PID {p.pid} {" ".join(cmd)}。正常等待，不中断。')
    original=None
    if name!='writing':
        original=cv.VideoCapture(str(base/'out/Cut03.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        assert original.isOpened()
    band=np.full((28,1280,3),22,'u1')
    for x,txt in ((14,'A   /   Before' if original is None else 'Cut 03'),(652,'B   /   Tripod' if original is None else 'Ward   /   Revision')):
        cv.putText(band,txt,(x,19),cv.FONT_HERSHEY_SIMPLEX,.52,(230,230,230),1,cv.LINE_AA)
    count=0
    try:
        for a,b in cuts:
            if original is not None:original.set(cv.CAP_PROP_POS_FRAMES,a//2)
            for f in range(a,b,2):
                if original is not None:
                    ok,bgr=original.read();assert ok
                    left=cv.resize(bgr,(640,360),interpolation=cv.INTER_AREA)[:,:,::-1]
                else:
                    inspect(old);left=np.array(frame(g,film,f))
                inspect(new);right=np.array(frame(g,film,f))
                out=np.vstack((band,np.hstack((left,right))))
                cv.putText(out,f'{f/60:.3f} s',(480,19),cv.FONT_HERSHEY_SIMPLEX,.5,(216,216,216),1,cv.LINE_AA)
                p.stdin.write(out.tobytes())
                count+=1
            log(f'{name} 已合成帧段 {a}–{b-2}，继续下段。')
    finally:
        if original is not None:original.release()
        p.stdin.close()
        rc=p.wait()
        log(f'{name}.mp4 视频编码 rc={rc} PID {p.pid} 已退出，共 {count} 帧。下一步解码检查。')
    assert rc==0
    cap=cv.VideoCapture(str(here/(name+'.mp4')),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    n=0;difference=[]
    while True:
        ok,img=cap.read()
        if not ok:break
        n+=1
        difference.append(cv.absdiff(img[28:,:640],img[28:,640:]).mean())
    cap.release()
    assert n==count and np.max(difference)>10.
    log(f'{name}.mp4 完整解码{n}帧，对比差均值{np.mean(difference):.2f}。')
if __name__=='__main__':
    startlog()
    old=dict(np.load(here.parent/'fold/A.npz'))
    new=dict(np.load(here.parent/'fold/B.npz'))
    fresh=dict(np.load(here/'Qgrip.npz'))
    assert np.array_equal(new['q'][:,43:],fresh['q'][:,43:])
    log('本地对照为 A、B 两版，B 的右手和 Qgrip 完全一致。B 哈希 '+digest(here.parent/'fold/B.npz'))
    g=GPU(640,360,2);film=show.Film(g)
    for name in sys.argv[1:] or ['writing','ward_compare']:encode(name,g,film,old,new)
    log('compare.py 所有任务结束，无遗留进程。下一步核表。')
