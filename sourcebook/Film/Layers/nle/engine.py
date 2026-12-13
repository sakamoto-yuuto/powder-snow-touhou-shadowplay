"""Use the verified portable Shotcut engine, isolated from the GUI and its settings."""
import os,subprocess as sp
from pathlib import Path
from project import CACHE,PROJECT,mark
TOOL=CACHE/'Shotcut'
OUT=CACHE/'renders'
def environment():
    plugins=TOOL/'lib'/'mlt'
    # Skip optional effect suites. Keep the XML, color, Qt composite and FFmpeg modules.
    skip=':'.join(p.stem for p in plugins.glob('*.dll') if p.stem not in {
        'libmltcore','libmltavformat','libmltqt6','libmltresample','libmltxml','libmltnormalize','libmltplus','libmltsox'})
    qt=TOOL/'lib'/'qt6'
    return dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_PLUGIN_PATH=str(qt),QT_QPA_PLATFORM_PLUGIN_PATH=str(qt/'platforms'),
                MLT_REPOSITORY=plugins.as_posix(),MLT_REPOSITORY_DENY=skip,MLT_DATA=str(TOOL/'share'/'mlt'),
                MLT_PROFILES_PATH=str(TOOL/'share'/'mlt'/'profiles'),MLT_APPDIR=str(TOOL),TEMP=str(CACHE),TMP=str(CACHE),
                OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MLT_SLICES_COUNT='2')
def render(project,stem,first=None,last=None,onlyaudio=False):
    OUT.mkdir(parents=True,exist_ok=True)
    ext='.wav' if onlyaudio else '.mov'
    out=OUT/(stem+ext)
    log=OUT/(stem+'.log')
    args=[str(TOOL/'melt.exe'),'-silent',str(project)]
    if first is not None:args+=['in='+str(first)]
    if last is not None:args+=['out='+str(last)]
    args+=['-consumer','avformat:'+out.name,'real_time=-1','threads=2','terminate_on_pause=1','acodec=pcm_f32le','ar=48000','channels=2']
    if onlyaudio:args+=['vn=1','video_off=1','f=wav']
    else:args+=['vcodec=png','pix_fmt=rgba','mlt_image_format=rgba','f=mov']
    with log.open('wb') as f:
        p=sp.Popen(args,env=environment(),cwd=OUT,stdout=f,stderr=sp.STDOUT,stdin=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW)
        mark(f'MLT child PID {p.pid} cwd={OUT} log={log} {sp.list2cmdline(args)}')
        try:code=p.wait(timeout=1800 if onlyaudio else 300)
        except sp.TimeoutExpired:
            p.kill()
            p.wait()
            raise
    if code or not out.exists() or out.stat().st_size<100:
        raise RuntimeError(f'MLT exited {code} {log.read_text("utf8",errors="replace")[-900:]}')
    mark(f'MLT exit={code} {out} {out.stat().st_size} B. Next compare decoded media.')
    return out
if __name__=='__main__':
    render(CACHE/'fixtures'/'Live'/PROJECT,'initial')
