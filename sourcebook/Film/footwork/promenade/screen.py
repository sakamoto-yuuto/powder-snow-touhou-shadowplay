"""Fixed, stage-locked full-body silhouette at left. Actual orbit/travel lens on the right."""
from replay import *
panels=[
 ('arrival',192.65,196.88,'R',[189,108,81],45,2,340),
 ('from wing',246.82,248.33,'R',[100,10,61],55,4,261),
 ('cross',251.05,253.75,'YR',[-29,-15,81],0,3,340),
 ('answer',292.9,294.76,'YR',[0,-75,81],33,5,339),
 ('approach',297.5,299.85,'YR',[0,-75,81],0,4,340),
 ('turn away',325.3,327.96,'YR',[0,-84,81],0,4,329),
 ('pass',334.76,337.71,'YR',[0,-84,81],4,5,335),
 ('face',338.91,341.1,'YR',[0,-88,81],0,4,331),
 ('rally',361.79,364.66,'YR',[0,-100,81],8,6,343),
 ('last',366.73,368.54,'YR',[0,-117,81],42,5,351),
 ('spin',378.84,383.02,'YR',[0,-113,81],-11,9,351)]
def fixed(g,t,tags,c):
    g.begin()
    for tag in tags:cast.stageperson(g,cast.sing(t,tag),t,c)
    g.plate('probe',dict(ink=g.end('person')))
    im=np.frombuffer(g.fetch(),dtype='u1').reshape(g.h,g.w,4)
    return cv2.cvtColor(im[::-1],cv2.COLOR_RGBA2BGR)
def label(img,txt):
    cv2.rectangle(img,(0,0),(195,21),(32,25,24),-1)
    cv2.putText(img,txt,(7,15),cv2.FONT_HERSHEY_SIMPLEX,.47,(236,222,212),1,cv2.LINE_AA)
    return img
def qa():
    w,h=512,288;fps=30;file=HERE/'review.mp4'
    log(f'PID {os.getpid()} python screen.py。Intel GPU 小图 512×288，左固定侧/正机位，右移动镜头，CPU 单线程。')
    cast.feet=candidate;g=show.GPU(w,h,2);film=show.Film(g,None)
    command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-video_size',f'{w*2}x{h}','-framerate',str(fps),'-i','pipe:','-an','-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-crf','15','-preset','veryfast','-threads','1',str(file)]
    enc=subprocess.Popen(command,stdin=subprocess.PIPE)
    log(f'FFmpeg PID {enc.pid} review.mp4 单线程，逐段记录关键帧。')
    n=0;manifest=[];thumb=[]
    try:
        for title,a,b,tags,center,az,el,width in panels:
            cells=[];frames=range(round(a*60),round(b*60),60//fps)
            ids=np.rint(np.linspace(0,len(frames)-1,6)).astype(int)
            manifest.append(dict(section=title,start=n,stop=n+len(frames),time=[float(frames[0]/60),float(frames[-1]/60)],camera=[center,az,el,width]))
            for j,f in enumerate(frames):
                c=core.camera(center,az,el,width)
                m=fixed(g,f/60,tags,c)
                if title=='arrival':
                    # Single inset from the true front of the same trajectory.
                    img=fixed(g,f/60,tags,core.camera([189,108,81],-44,0,330))
                    seg=cv2.resize(img[:,161:351],(93,141),interpolation=cv2.INTER_AREA)
                    xx=12 if j<.51*len(frames) else w-105
                    m[50:191,xx:xx+93]=seg
                    cv2.rectangle(m,(xx,50),(xx+93,191),(205,202,199),1)
                film.frame(f,True,False)
                q=np.frombuffer(g.fetch(),dtype='u1').reshape(h,w,4)
                right=cv2.cvtColor(q[::-1],cv2.COLOR_RGBA2BGR)
                plate=np.hstack([label(m,f'fixed    {title}'),label(right,f'{f/60:7.3f}    {show.cueof(f).name}')])
                if j in ids:
                    cells.append((f'{f/60:.3f}',cv2.resize(plate,(672,189),interpolation=cv2.INTER_AREA)))
                enc.stdin.write(plate.tobytes());n+=1
            grid(cells,2,'proof_'+title.replace(' ','_'))
            thumb.append(cells[3])
    finally:enc.stdin.close();rc=enc.wait()
    assert rc==0
    grid(thumb,2,'evidence')
    (HERE/'review.json').write_text(json.dumps(manifest,indent=1))
    v=cv2.VideoCapture(str(file),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1]);assert v.get(cv2.CAP_PROP_FRAME_COUNT)==n;v.release()
    log(f'review.mp4 共 {n} 帧，视频流回读数量与 11 段制作清单一致。')
if __name__=='__main__':qa()
