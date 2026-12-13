"""Generate isolated 60 fps fixtures with the three final filenames."""
import os,subprocess as sp,shutil,sys
from datetime import datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent
TEMP=Path(os.environ['TEMP'])/'PowderStudio'
CACHE=TEMP/'nle'
def mark(text):
    with (HERE/'HANDOFF.md').open('a',encoding='utf8') as f:
        f.write(f'\n- {datetime.now().astimezone().isoformat(timespec="seconds")} PID {os.getpid()} {text}\n')
    print(text,flush=True)
def ff(*args):
    sp.run(['ffmpeg','-hide_banner','-v','error','-n','-nostdin','-filter_threads','1','-threads','2',*map(str,args)],check=True)
def fixtures():
    for name,width,height in [('Live',1920,1080),('TV',1920,1080),('Live-UHD',3840,2160)]:
        d=CACHE/'fixtures'/name
        d.mkdir(parents=True,exist_ok=True)
        n=60 if width==1920 else 24
        t=n/60
        pic=d/'01-Picture.mp4'
        typ=d/'02-Type.mov'
        snd=d/('03-Sound.wav' if name=='TV' else '03-Sound.m4a')
        if not pic.exists():
            ff('-f','lavfi','-i',rf'nullsrc=size={width}x{height}:rate=60:duration={t},geq=lum=55+mod(X/12+Y/15+N*2\,170):cb=128:cr=128','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','2','-preset','ultrafast','-crf','12','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',pic)
        if not typ.exists():
            shutil.copyfile(TEMP/'alpha_test'/f'rle-{width}.mov',typ)
        if not snd.exists():
            duration=t-(.015 if name=='TV' else .021833)
            wave='aevalsrc=0.35*sin(2*PI*431*t+211*t*t)+0.06*sin(2*PI*109*t)|0.26*sin(2*PI*598*t+311*t*t):s=48000:d='+str(duration)
            ff('-f','lavfi','-i',wave,'-vn','-ar','48000','-ac','2',*(['-c:a','pcm_f32le'] if name=='TV' else ['-c:a','aac','-b:a','224k']),snd)
        mark(f'Fixture {d} 60 fps {width}x{height} {n} frames. Next prepare test profile and render.')
def transfer():
    """Create a moved copy whose AAC has zero priming, like the actual source."""
    from project import PROJECT,SETS,media_files,measure,project
    from engine import render
    for name in SETS:
        src=CACHE/'fixtures'/name
        d=CACHE/'迁移 测试'/name
        d.mkdir(exist_ok=True,parents=True)
        for fn in media_files(name):
            if (d/fn).exists():continue
            if fn.endswith('m4a'):
                ff('-ss','133.90','-i',HERE.parents[1]/'render'/'song.m4a','-map','0:a:0',
                   '-frames:a',('46' if name=='Live' else '18'),'-c:a','copy','-avoid_negative_ts','make_zero',d/fn)
            else:shutil.copyfile(src/fn,d/fn)
        size=measure(d,name,True)
        (d/PROJECT).write_bytes(project(name,*size))
        mark(f'Transfer fixture {d} {size}; next sample MLT render.')
        render(d/PROJECT,'moved-'+name)
if __name__=='__main__':
    mark('Starting sample generation. FFmpeg libx264 CPU, 2 threads.')
    fixtures()
    if "--transfer" in sys.argv:transfer()
