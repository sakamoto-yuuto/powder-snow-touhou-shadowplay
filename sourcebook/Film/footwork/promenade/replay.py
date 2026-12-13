"""Small native replay with a frozen cast, lighting, lenses and edits. No master encoder."""
from views import *
sys.path.insert(0,str(FILM/'qa'/'motion-base'))
import show,subprocess
times=[('entry',192.75,197.14),('wing',245.90,247.94),('cross',251.12,254.15),('duet',293.01,294.84),('near',297.5,299.96),('turn',325.38,328.08),('pass',334.96,337.71),('front',339.,341.42),('rally',361.65,364.75),('last',366.82,368.5),('spin',378.82,382.91)]
def retake(prefix='replay',fps=15,compare=True):
    log(f'PID {os.getpid()} {prefix}.mp4。短片 GPU 576×324 解算冻结 show.Film，CPU FFmpeg 单线程。')
    w,h=576,324
    g=show.GPU(w,h,2)
    film=show.Film(g,None)
    width=w*2 if compare else w
    file=HERE/(prefix+'.mp4')
    command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-video_size',f'{width}x{h}','-framerate',str(fps),'-i','pipe:','-an','-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-crf','15','-preset','veryfast','-threads','1',str(file)]
    enc=subprocess.Popen(command,stdin=subprocess.PIPE)
    log(f'FFmpeg PID {enc.pid} {prefix}.mp4，渲染每段递进。')
    n=0
    try:
        for name,a,b in times:
            frames=range(round(a*60),round(b*60),60//fps)
            sample_idx=np.rint(np.linspace(0,len(frames)-1,6)).astype(int)
            out=[]
            for j,f in enumerate(frames):
                images=[]
                for label,handler in ([('01',old),('new',candidate)] if compare else [('new',candidate)]):
                    cast.feet=handler
                    film.frame(f,True,False)
                    u=np.frombuffer(g.fetch(),dtype='u1').reshape(h,w,4)
                    tile=cv2.cvtColor(u[::-1],cv2.COLOR_RGBA2BGR)
                    cv2.rectangle(tile,(0,0),(145,21),(32,23,20),-1)
                    cv2.putText(tile,f'{label}   {f/60:.2f}',(6,15),cv2.FONT_HERSHEY_SIMPLEX,.47,(231,233,245),1,cv2.LINE_AA)
                    images.append(tile)
                m=np.hstack(images)
                if j in sample_idx:out.append((f'{f/60:.3f}   {show.cueof(f).name}',cv2.resize(m,(width*2//3,h*2//3),interpolation=cv2.INTER_AREA)))
                enc.stdin.write(m.tobytes());n+=1
            grid(out,2,prefix+'_'+name)
    finally:enc.stdin.close();rc=enc.wait()
    assert rc==0
    v=cv2.VideoCapture(str(file),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1]);assert v.get(cv2.CAP_PROP_FRAME_COUNT)==n;v.release()
    log(f'{prefix}.mp4 验证 {n} 帧，{fps}fps，{width}×{h}，FFmpeg 返回 0。下一步复核镜头内步态。')
if __name__=='__main__':retake()
