from source import *
import subprocess
sys.path.insert(0,str(film/'look'))
import show as sh,core,cast,gpu
def camera(t,mode,px):
    if mode=='side':return sh.camera([152 if t<416.8 else 54,0,57.],0.,0.,240.,(.5,.5),1650.)
    if mode=='front':return sh.camera([px,3,58.],-90.,-1.,232.,(.5,.5),1650.)
    if mode=='near':return sh.camera([px,3,28.],-11.,-3.,114.,(.5,.50),1650.)
    if mode=='behind':return sh.camera([px,3,58.],121.,-2.,232.,(.5,.5),1650.)
    raise ValueError(mode)
def frame(f,mode='film'):
    if mode=='film':shoot.frame(f,True,False)
    else:
        t=f/60
        b,y,m,i=cast.little(t);cam=camera(t,mode,m['g_loc'][i,0])
        unit=sh.Unit(g,sh.cueof(f),f)
        def draw(dev):
            dev.draw(y,cam,.72)
            cast.token(dev,t,m,i,cam,True)
        img=unit.ink(unit.sky(),unit.raw(draw),e=1.45,d=.78,line=.21,tint=.7,rim=.30)
        sh.settled(g,img,None)
    return cv2.cvtColor(np.frombuffer(g.fetch(),np.uint8).reshape(g.h,g.w,4)[::-1],cv2.COLOR_RGBA2BGR)
def screen(label='joint1',modes=['film','near','side','front']):
    times=[413.4,413.63,413.78,413.98,414.21,414.35,414.49,414.655,414.805,414.937,415.081,415.21,415.33,415.465,415.693,415.904,416.063,416.261,416.434,416.592,416.79,416.864,417.035,417.242,417.426,417.576,417.747,417.945,418.12,418.33,418.60,418.95]
    for mode in modes:
        cells=[]
        for t in times:
            f=round(t*60)
            im=frame(f,mode)
            if mode in ('front','behind'): im=im[:,g.w//3:2*g.w//3]
            if mode=='near':im=im[:,g.w//6:5*g.w//6]
            cells.append((f'{f/60:.3f}',im))
        stage(cells,8 if mode in ('front','behind') else 4,label+'-'+mode)
def label(im,txt):
    for c,s in [((255,255,255),3),((0,0,0),1)]:cv2.putText(im,txt,(6,16),cv2.FONT_HERSHEY_SIMPLEX,.44,c,s,cv2.LINE_AA)
    return im
def movie(src,package,master):
    path=here/(src+'-review.mp4')
    args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{2*g.w}x{2*g.h}','-r','30','-i','pipe:','-an','-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','16','-threads','1','-movflags','+faststart',str(path)]
    proc=subprocess.Popen(args,stdin=subprocess.PIPE)
    log(f'本机 ffmpeg PID {proc.pid}，原 Q3 与 {src} 拼接 30Hz，输出 {path}，勿停。')
    base=dict(np.load(orig))
    try:
        for f in range(round(413.16666*60),round(419.96666*60),2):
            panels=[]
            for name,clip in [('Q3',base),(src,package)]:
                master.update(clip)
                panels.append(np.vstack([label(frame(f,'film'),f'{name}   {f/60:.3f}'),label(frame(f,'near'),name+'   footfall')]))
            proc.stdin.write(np.hstack(panels).tobytes())
            if f%120==0:log(f'{src}-review.mp4 写入至 {f/60:.2f}s。')
    finally:
        proc.stdin.close();rc=proc.wait()
        log(f'ffmpeg PID {proc.pid} 返回 {rc}。')
    assert rc==0
if __name__=='__main__':
    src=sys.argv[1];pkg=home/'acting'/(src+'.npz')
    log(f'本地短 GL PID {os.getpid()} python -B {" ".join(sys.argv)}，{pkg}。')
    package=dict(np.load(pkg))
    if '--legs' in sys.argv:
        lower=Path(sys.argv[sys.argv.index('--legs')+1])
        d=dict(np.load(lower))
        ids=[0,1,10,11,12,17,18,19];package['g'][:,ids]=d['g'][:,ids];package['g_loc']=d['g_loc']
        src+='-'+lower.stem
    master=cast.little(414.)[2];master.update(package)
    assert np.array_equal(cast.little(414.)[2]['g_loc'],package['g_loc'])
    w=512 if 'movie' in sys.argv else 352
    g=sh.GPU(w,w*9//16,2);shoot=sh.Film(g)
    if 'movie' in sys.argv:movie(src,package,master)
    else:screen(src,sys.argv[2].split(','))
    log(f'GL PID {os.getpid()} 完成，下一步检查 {src} 连帧。')
