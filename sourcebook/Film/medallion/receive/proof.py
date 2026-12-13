"""Read back a real 127-frame cut with Q4 and the proposed exchange camera."""
from views import *
import views as v
from apply import receive
from detail import deliver
from subprocess import Popen,PIPE
from datetime import datetime
def log(s):
    with (here/'HANDOFF.md').open('a',encoding='utf-8') as f:
        print(datetime.now().astimezone().isoformat(),s,file=f)
q=receive(read(here.parent/'acting'/'Q4.npz'))
v.g=g=GPU(768,432,2)
v.film=film=show.Film(g)
v.make('current',q)
v.make('alternative',q,True)
v.projected=q
reelfour.memorial=lambda d:deliver(d,seat) if d.n=='deliver' else native(d)
k=byname['deliver']
enc=Popen(['ffmpeg','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{g.w}x{g.h}','-r','60','-i','-','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-movflags','+faststart',str(here/'exchange.mp4')],stdin=PIPE)
log(f'ffmpeg PID {enc.pid} 本机两线程，60 Hz 127 帧至 exchange.mp4，进程结束后读取校验。')
for f in range(k.start,k.end):enc.stdin.write(snap(f).tobytes())
enc.stdin.close()
assert enc.wait()==0
log(f'ffmpeg PID {enc.pid} 正常退出，开始完整解码。')
movie=cv.VideoCapture(str(here/'exchange.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
cells=[];frames=[];last=None;steps=[];bounds=[]
while True:
    ok,img=movie.read()
    if not ok:break
    f=len(frames)+k.start
    frames.append(f)
    lum=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
    if last is not None:steps.append(cv.absdiff(lum,last).mean())
    last=lum
    if f%3==0 or f in (26011,26012,26079,26080):
        cells.append(label(cv.resize(img,(256,144),interpolation=cv.INTER_AREA),str(f)))
    if 433.53<=f/60<434.66:
        n,labels,stats,centers=cv.connectedComponentsWithStats((lum<50).astype('uint8'))
        islands=[tuple(map(int,r)) for r in stats[1:] if r[4]>190 and r[1]>=3 and r[1]+r[3]<lum.shape[0]-3 and r[0]>3 and r[0]+r[2]<lum.shape[1]-3]
        if islands:print('interior silhouette',f,islands)
        bounds.append([f,(lum[-4:,:384]<50).sum(),(lum[-4:,384:]<50).sum()])
assert len(frames)==k.end-k.start==127
print('decoded',len(frames),'fps',movie.get(cv.CAP_PROP_FPS),'peak frame changes',np.argsort(steps)[-4:]+k.start+1)
print('insert lower border pixels minimum',np.min(np.array(bounds)[:,1:],axis=0))
movie.release()
while len(cells)%6:cells.append(np.full_like(cells[0],255))
cv.imwrite(str(here/'continuity.jpg'),np.vstack([np.hstack(cells[k:k+6]) for k in range(0,len(cells),6)]))
log('exchange.mp4 已完整解码 127 帧，下一步看 continuity.jpg 的入镜、交接和回切。')
