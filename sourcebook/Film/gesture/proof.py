"""Draw the exported assets through the production GPU skin shader and FFmpeg."""
from make import *
from gpu import GPU
import subprocess as sp
def proof(movie=False):
    w,h=(768,432) if movie else (400,225)
    gpu=GPU(w,h,samples=4)
    if movie:
        cmd=['-vf','vflip','-vcodec','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','-threads','2',str(here/'gestures.mp4')]
    else:
        cmd=['-vf','vflip,tile=5x6:padding=3:color=gray','-frames:v','1',str(here/'shots.png')]
    args=['ffmpeg','-loglevel','error','-threads','2','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{h}','-r','15','-i','-','-y',*cmd]
    pipe=sp.Popen(args,stdin=sp.PIPE)
    log(f'ffmpeg PID {pipe.pid} {sp.list2cmdline(args)} 接 GPU 原始帧，勿停。')
    count=0
    try:
        for n in names:
            d=dict(np.load(here/(n+'.npz')))
            frames=range(0,len(d['q']),4) if movie else np.round(np.linspace(0,len(d['q'])-1,5)).astype(int)
            for k in frames:
                gpu.begin()
                gpu.raster.clear(1.,1.,1.,1.,depth=1.)
                p=Pose(str(d['who']),d['q'][k],d['loc'][k])
                gpu.draw(p,d['cam'][k])
                if 'tq' in d:gpu.draw(Pose('T',d['tq'][k],d['tloc'][k]),d['tcam'][k])
                gpu.end('result')
                pipe.stdin.write(gpu.target('result')[1].read(components=1,alignment=1))
                count+=1
            print(n,count,flush=True)
    finally:
        pipe.stdin.close();rc=pipe.wait()
        log(f'ffmpeg PID {pipe.pid} 退出 {rc}，共 {count} 帧。下一步审片。')
    assert rc==0
if __name__=='__main__':proof('movie' in sys.argv)
