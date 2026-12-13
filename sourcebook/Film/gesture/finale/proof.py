"""Proof with the master camera, skinned meshes, shader and lyric composition."""
from score import *
import show, reelthree
import subprocess as sp
import argparse
def proof(mode):
    if mode=='live':
        make()
    elif mode=='patch':
        from insert import prepare
        prepare()
    elif mode=='inverse':
        import inverse
        inverse.level=1
        inverse.reelfour.company=inverse.compare
    if mode in ('patch','live'):
        old=reelthree.camera
        def cam(*a,**k):
            if a[0]==(0.,-122.,133.) and 368.958<=when<372.82:
                return lens(when)
            return old(*a,**k)
        reelthree.camera=cam
    return show.Film(show.GPU(768,432,4))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',default='master')
    parser.add_argument('--name',default='score')
    parser.add_argument('--frames',nargs='*',type=float)
    parser.add_argument('--video',action='store_true')
    p=parser.parse_args()
    log('运行 '+str(sys.argv)+'，Intel GL，查看 '+p.name+'。')
    film=proof(p.mode)
    if p.video:
        frames=range(22006,22566)
        out=DIR/(p.name+'.mp4')
        cmd=['ffmpeg','-y','-nostdin','-loglevel','error','-threads','1','-filter_threads','1','-f','rawvideo','-pix_fmt','rgba','-s','768x432','-r','60','-i','-','-ss',str(frames.start/60),'-i',str(ROOT/'render/song.m4a'),'-map','0:v','-map','1:a','-t',str(len(frames)/60),'-vf','vflip,format=yuv420p','-c:v','libx264','-threads','2','-preset','veryfast','-crf','14','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)]
        proc=sp.Popen(cmd,stdin=sp.PIPE)
        log('ffmpeg PID '+str(proc.pid)+'，预演写入 '+str(out)+', CPU 2，待结束。')
        for f in frames:
            when=f/60
            film.frame(f)
            proc.stdin.write(film.g.fetch())
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('ffmpeg')
        log('试映完成 '+str(out)+'，无后台。下一步核验帧和音频。')
    else:
        for t in p.frames or [367.08,368.25,368.97,369.35,369.70,370.15,370.8,371.58,372.3,372.8,372.85,373.7,374.8,375.55]:
            f=round(t*60)
            when=f/60
            film.art(f,DIR/(p.name+str(f)+'.png'))
            print(f,flush=True)
        log('静帧试拍完成 '+p.name+'<frame>.png ，无后台。下一步检查构图。')
