"""Picture negative, type and sound share an integer clock. Indices are zero-based, end exclusive."""
import os,sys,json,hashlib,subprocess as sp,time,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
os.chdir(ROOT)
sys.path[:0]=[str(ROOT/'look'),str(HERE)]
os.environ['POWDER_QUARTO']='1'
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('MKL_NUM_THREADS','1')
sys.dont_write_bytecode=True
ASSETS=Path(os.environ.get('PS_ASSETS','workspace')).resolve()
CACHE=ASSETS/'_work'
EDITIONS={'Live':(1920,27072,'E'),'TV':(1920,26790,'F'),'Live-UHD':(3840,27072,'E')}
def props(which):
    w,n,v=EDITIONS[which]
    return w,w*9//16,n,v
def journal(*args):
    stamp=time.strftime('%Y-%m-%dT%H:%M:%S%z')
    msg=stamp+' '+str(os.getpid())+' '+' '.join(map(str,args))
    print(msg,flush=True)
    for path in [HERE/'HANDOFF.md',ROOT/'HANDOFF-FILM.md']:
        with path.open('a',encoding='utf8')as f:f.write(msg+'\n')
def probe(file,fields='codec_type,codec_name,width,height,time_base,start_time,pix_fmt,nb_frames,r_frame_rate,avg_frame_rate,duration,color_space,color_transfer,color_primaries,color_range,sample_rate,channels'):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream='+fields,'-of','json',str(file)]))['streams']
def sha(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def quickvideo(p,w,n,pixel=None):
    v,=probe(p)
    assert v['codec_type']=='video' and v['width']==w and v['height']==w*9//16, (p,v)
    assert v['avg_frame_rate']==v['r_frame_rate']=='60/1' and int(v['nb_frames'])==n,(p,v)
    assert abs(float(v['duration'])-n/60)<1e-5 and float(v['start_time'])==0., (p,v)
    if pixel:assert v['pix_fmt']==pixel,(p,v)
    return v
def run(*args):
    sp.run(list(map(str,args)),check=True)
def space(path,limit=3.2):
    free=shutil.disk_usage(path).free/1e9
    if free<limit:raise OSError(f'{path} has {free:.3f} GB free. Need at least {limit} GB to continue.')
def dbfile(p):return p.with_name(p.name+'.json')
def write(p,d):
    temp=p.with_name(p.name+f'.{os.getpid()}.writing')
    temp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
    # A Windows reader (including status polling) may briefly deny FILE_SHARE_DELETE.
    delay=.009
    for attempt in range(12):
        try:
            os.replace(temp,p)
            break
        except PermissionError as exc:
            if getattr(exc,'winerror',None)not in (5,32,33) or attempt>=11:raise
            time.sleep(delay);delay=min(.24,1.75*delay)
def record(p,**data):
    write(dbfile(p),dict(file=p.name,sha256=sha(p),bytes=p.stat().st_size,**data))
def existing(p,**kw):
    if not p.exists():return False
    d=json.loads(dbfile(p).read_text('utf8'))
    assert p.name==d['file']and p.stat().st_size==d['bytes']and sha(p)==d['sha256'],p
    assert all(d[k]==v for k,v in kw.items()),(d,kw)
    return True
def output(ed,kind):
    return ASSETS/ed/('01-Picture.mp4' if kind=='plate' else ('02-Type.mov' if kind=='type' else ('03-Sound.m4a' if ed!='TV' else '03-Sound.wav')))
def joined(paths,dest,tag='Powder Snow',extra=()):
    assert paths
    name=dest.with_name(dest.stem+'.ffconcat')
    assert all("'" not in str(p) for p in paths)
    name.write_text('ffconcat version 1.0\n'+''.join("file '"+p.resolve().as_posix()+"'\n"for p in paths),'utf8')
    run('ffmpeg','-hide_banner','-y','-nostdin','-loglevel','error','-xerror','-f','concat','-safe','0','-i',name,'-map','0:v','-an','-c:v','copy','-metadata','title='+tag,'-movflags','+faststart',*extra,dest)
    name.unlink()
def spawn(env,cmd,logpath):
    with logpath.open('w',encoding='utf8')as fp:
        with sp.Popen(list(map(str,cmd)),stdout=fp,stderr=sp.STDOUT,env=env) as sub:
            journal('start',sub.pid,sp.list2cmdline(list(map(str,cmd))),'log',logpath)
            rc=sub.wait()
    if rc:
        journal('failed',rc,logpath)
        raise RuntimeError(logpath.read_text('utf8',errors='replace')[-1400:])
    return rc
def launch(script,opts,logpath):
    env={**os.environ,'POWDER_PY':os.environ.get('POWDER_PY',sys.executable)}
    return spawn(env,[ROOT/'render/SnowProjector.exe','-B','-u',HERE/script,*opts],logpath)
def clear_known(folder,items):
    for p in items:
        if p.is_file() and not p.is_symlink() and p.resolve().parent==folder.resolve() and p.resolve().is_relative_to(CACHE):
            p.unlink()
