"""Silent blocking reel, CPU-only with direct, uncompressed RGB frame transfer."""
import sys,time,subprocess,shutil
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *

def face(t):
    def envelope(a,b,c,d):
        return solo._smooth(a,b,t)*(1.-solo._smooth(c,d,t))
    blink=max(envelope(.090,.101,.105,.122),envelope(.656,.667,.672,.690))
    vowel=envelope(.323,.368,.60,.66)
    rounded=envelope(.435,.482,.520,.570)
    for name,values in [(ROLE+'.Gaze',dict(Blink=blink,AimX=SIDE*(.22+.105*vowel),AimZ=-.22*envelope(.02,.10,.18,.264))),
        (ROLE+'.Voice',dict(Open=vowel*(.66+.11*sin((t-.32)*pi*19)-.16*rounded),Smile=.43,Round=.14+.61*rounded))]:
        obj=bpy.data.objects[name]
        for key,value in values.items():obj[key]=float(value)
        obj.update_tag()

def frame(arm,obs,t,w,h):
    face(t)
    solo.perform(arm,t)
    lift=solo._smooth(.13,.4,min(t,1.-t))
    cam=(w,h,(SIDE*(1.+1.4*lift),-8.,114.+20.*lift),110.-45.*lift,217.-47.*lift,
         SIDE*(25.+10.*lift),1.+2.*lift,1)
    return card(obs,[cam],None)

def main():
    assert tag.isalnum() and tag.isascii()
    arm,obs,mic=create(True)
    obs+=mic
    w,h=504,720
    fps=12 if 'on2' in args else 24
    smoke='smoke' in args
    times=[0.,.2,.3,.47,.56,.665,.85,1.] if smoke else np.linspace(0.,1.,8*fps).tolist()
    enc=shutil.which('ffmpeg')
    assert enc
    dest=here/(tag+'.mp4')
    cmd=[enc,'-y','-hide_banner','-loglevel','error','-filter_threads','1','-threads','1','-f','rawvideo',
         '-pixel_format','rgb24','-s',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264',
         '-threads','1','-x264-params','lookahead-threads=1:sync-lookahead=0','-crf','15','-preset','veryfast',
         '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    start=time.perf_counter()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        say('encoder PID',proc.pid,subprocess.list2cmdline(cmd))
        for i,t in enumerate(times):
            img=frame(arm,obs,t,w,h)
            proc.stdin.write(img.tobytes())
            if smoke or i%24==0 or i==len(times)-1:
                say('frame',i+1,'of',len(times),'elapsed',round(time.perf_counter()-start,2))
            if smoke:png(img,tag+str(i))
        proc.stdin.close()
        assert not proc.wait()
    say('saved',dest,dest.stat().st_size)

if __name__=='__main__':main()
