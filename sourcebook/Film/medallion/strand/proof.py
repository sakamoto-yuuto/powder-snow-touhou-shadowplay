"""Real cut and tracked hand comparison, with the live adult cut included."""
from shots import *
import shots as s
from apply import grasp
from subprocess import Popen,PIPE
from datetime import datetime

def log(text):
    with (here/'HANDOFF.md').open('a',encoding='utf8') as f:
        print(datetime.now().astimezone().isoformat(),text,file=f)

g=s.g=GPU(960,540,2)
cams=[]
def keep(p,cam):
    if p.who=='B':cams.append(cam.copy())
film=s.film=show.Film(g,keep)
new=grasp(base)
out=here/'comparison.mp4'
enc=Popen(['ffmpeg','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','1536x672','-r','60','-i','-','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-movflags','+faststart',str(out)],stdin=PIPE)
log(f'ffmpeg PID {enc.pid} 双线程，本机 60 帧 comparison.mp4 对照，下一步完整解码。')
start=26455
end=byname['smallthrow'].end+10
examples=[]
for f in range(start,end):
    pair=[]
    for name,q in [('Frozen',base),('Revised',new)]:
        s.projected=q
        cams.clear()
        img=snap(f)
        top=label(cv.resize(img,(768,432),interpolation=cv.INTER_AREA),name)
        if cams:
            center=base['cord'][f-24360,32]
            cam=cams[-1]
            x,y=np.rint(np.array(project(cam,center))*[g.w,g.h]).astype(int)
            x=np.clip(x,128,g.w-128);y=np.clip(y,38,g.h-42)
            bottom=cv.resize(img[y-38:y+42,x-128:x+128],(768,240),interpolation=cv.INTER_CUBIC)
            label(bottom,f'{f/60:.3f}')
        else:
            bottom=np.full((240,768,3),9,np.uint8)
            label(bottom,f'{f/60:.3f}')
        pair.append(np.vstack([top,bottom]))
    image=np.hstack(pair)
    enc.stdin.write(image.tobytes())
    if f in [26465,26480,26490,26498,26508,26520,26525,26540,26547]:
        examples.append(cv.resize(image[432:,224:1312],(816,180),interpolation=cv.INTER_AREA))
enc.stdin.close()
assert enc.wait()==0
log(f'ffmpeg PID {enc.pid} 正常退出。开始逐帧解码。')
movie=cv.VideoCapture(str(out),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
count=0
while True:
    valid,img=movie.read()
    if not valid:break
    assert img.shape==(672,1536,3)
    count+=1
assert count==end-start and movie.get(cv.CAP_PROP_FPS)==60.
movie.release()
print('Decoded',start,end,count)
cv.imwrite(str(here/'compare.jpg'),np.vstack(examples),[cv.IMWRITE_JPEG_QUALITY,96])
log(f'comparison.mp4 解码无缺帧，{count} 帧，实拍同深度合层下的旧姿势与新握带同屏。下一步验图。')
