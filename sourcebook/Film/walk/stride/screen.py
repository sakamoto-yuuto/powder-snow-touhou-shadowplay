"""Original set, lighting, cue clock and actor shader. Only the motion mapping changes in memory."""
import sys,os,datetime,inspect,re,subprocess
from pathlib import Path
HOME=Path(__file__).resolve().parent
BASE=HOME.parent.parent/'qa'/'motion-base'
sys.path.insert(0,str(BASE))
from show import *
import cast,reelthree,reelone,duets
import cv2
cv2.setNumThreads(1)
def log(s):
    with (HOME/'HANDOFF.md').open('a',encoding='utf8') as fp:fp.write(datetime.now().astimezone().isoformat()+' '+s+'\n')
    print(s,flush=True)
def configure(out):
    def bind(name):
        return data('walk/stride/'+('' if out==HOME else out.name+'/')+name[5:]) if name in ('walk/intro','walk/lane','walk/snow','walk/idle','walk/shadowt') else data(name)
    cast.data=bind
    import reeltwo,gpu,stride_shots
    stride_shots.FOOTSTEPS=out/'footprints.json'
    src=gpu.source
    def source(n):
        if n=='stride_marks.frag':
            return (HOME/n).read_text().replace('#include "common.glsl"',src('common.glsl'))
        return src(n)
    gpu.source=source
    def adapt(method):
        return lambda d:stride_shots.profile(d) if d.n in ('street','sneaker','stop','keysroad','shadowt') else method(d)
    reelone.intro=adapt(reelone.intro)
    reeltwo.reflection=adapt(reeltwo.reflection)
    reelthree.singer=adapt(reelthree.singer)
def rawframe(g,film,f):
    film.frame(f)
    return cv2.cvtColor(np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1],cv2.COLOR_RGBA2BGR)
SETS=[(6.87,8.03,9.71,11.48),(11.57,11.67,12.03,12.91),(13.98,14.52,15.21,16.85),
     (159.99,161.07,162.44,163.86),(178.67,179.22,180.24,182.02),(282.32,283.10,283.95,284.94),(38.83,43.12,155.14,175.80)]
def sheet(out,g,film):
    new=[];old=[]
    cap=cv2.VideoCapture(str(ROOT/'out'/'Cut01.mp4'),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    for j,times in enumerate(SETS):
        a=[];b=[]
        for t in times:
            f=round(t*30)*2
            newframe=rawframe(g,film,f)
            cap.set(cv2.CAP_PROP_POS_FRAMES,f//2)
            ok,im=cap.read()
            assert ok
            for seq,image_,label in [(a,im,'Cut01'),(b,newframe,'Stride')]:
                view=cv2.resize(image_,(416,234),interpolation=cv2.INTER_AREA)
                tag=np.full((23,416,3),31,np.uint8)
                cv2.putText(tag,label+f'  {t:06.2f}s',(9,16),cv2.FONT_HERSHEY_SIMPLEX,.48,(239,240,239),1,cv2.LINE_AA)
                seq.append(np.vstack([tag,view]))
        old.append(np.hstack(a));new.append(np.hstack(b))
    for name,idx in [('street',(0,1,2)),('walk',(3,4,5)),('idle',(6,))]:
        cv2.imwrite(str(out/(name+'-film.jpg')),np.vstack([row for i in idx for row in (old[i],new[i])]),[cv2.IMWRITE_JPEG_QUALITY,95])
    cap.release()
    log(f'{out.name} 真实 Cut01 与冻结版新动作同镜头图生成，{len(SETS)*4} 帧。')
def movie(out,g,film):
    # Match the cut clock, including real transitions and the supplied vocal.
    shots=[(6.1,18.1),(159.47,165.87),(178.10,183.40),(281.87,285.67)]
    ranges=[(round(a*30),round(b*30)) for a,b in shots]
    name=out/'stride.mp4'
    cmd=['ffmpeg','-nostdin','-y','-v','error','-f','rawvideo','-pixel_format','rgba','-video_size',f'{g.w}x{g.h}','-framerate','30','-i','pipe:','-i',str(ROOT/'render/song.m4a'),'-filter_complex_threads','1','-filter_threads','1']
    parts=';'.join(f'[1:a]atrim=start={a/30}:end={b/30},asetpts=PTS-STARTPTS[a{i}]' for i,(a,b) in enumerate(ranges))
    parts+=';'+''.join(f'[a{i}]' for i in range(len(ranges)))+f'concat=n={len(ranges)}:v=0:a=1[snd]'
    cmd+=['-filter_complex',parts,'-map','0:v','-map','[snd]','-vf','vflip,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:v','libx264','-preset','veryfast','-crf','16','-threads','1','-c:a','aac','-b:a','192k','-movflags','+faststart',str(name)]
    ff=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    log(f'样片 GPU Python {os.getpid()}，FFmpeg {ff.pid} 1 编码线程，输出 {name}。')
    try:
        for a,b in ranges:
            for j in range(a,b):
                film.frame(j*2)
                ff.stdin.write(g.fetch())
            log(f'实拍 {a/30:.2f}–{b/30:.2f}s，FFmpeg {ff.pid}。')
    finally:ff.stdin.close();rc=ff.wait()
    assert rc==0
    log('GPU 样片结束。')
if __name__=='__main__':
    out=HOME/sys.argv[1]
    configure(out)
    log(f'PID {os.getpid()} {sys.argv}，GPU 本机。')
    g=GPU(768,432,4)
    film=Film(g)
    if 'sheet' in sys.argv:sheet(out,g,film)
    if 'movie' in sys.argv:movie(out,g,film)
