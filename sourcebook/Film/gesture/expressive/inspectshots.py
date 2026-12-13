"""Contact sheets taken from local source clips and the reference Cut01 print."""
from pathlib import Path
from datetime import datetime
import os,sys
os.environ['OPENCV_FFMPEG_THREADS']='1'
import cv2
cv2.setNumThreads(1)
from PIL import Image,ImageDraw
here=Path(__file__).resolve().parent
def log(s):
    with (here/'HANDOFF.md').open('a',encoding='utf8') as f:
        print(datetime.now().astimezone().isoformat(),s,file=f)
def read(src,times,filename,size):
    cap=cv2.VideoCapture(str(src),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    assert cap.isOpened()
    w,h=size
    full=Image.new('RGB',(w*len(times[0]),(h+18)*len(times)),(37,37,37))
    label=ImageDraw.Draw(full)
    for j,row in enumerate(times):
        for i,t in enumerate(row):
            cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
            ok,img=cap.read()
            assert ok
            out=Image.fromarray(cv2.resize(img,size,interpolation=cv2.INTER_AREA)[:,:,::-1])
            x,y=w*i,(h+18)*j
            full.paste(out,(x,y));label.text((x+3,y+h+2),f'{t:.3f}')
    cap.release()
    full.save(here/filename,quality=91)
    log(f'{filename} {len(times)*len(times[0])} 帧。下一步检查手势。')
if __name__=='__main__':
    log(f'本机 PID {os.getpid()} {sys.executable} -B inspectshots.py。无端口，仅CPU。下一步核片。')
    a,b=sorted(Path('inputs').glob('*.flv'),key=lambda p:p.stat().st_size)
    times=[[143.78,144.56,146,147.4,148.23],[259,259.8,260.4,261,261.78],[278.98,279.8,280.9,281.38,281.92],
        [312.48,313.9,314.55,315.55,316.59],[316.65,317.52,318.34,319.3,320.32],[362.81,363.78,364.62,365.35,366.44]]
    read(here.parents[1]/'out/Cut01.mp4',times,'before.jpg',(336,189))
    read(a,[[29,32,35,39],[166,170,175,179]],'ref-black.jpg',(224,168))
    read(b,[[43,48,50,56],[337,341,348,352],[359,363,369,375]],'ref-live.jpg',(288,162))
    log('本地取片完成，无遗留进程。下一步 read before.jpg 和参考。')
