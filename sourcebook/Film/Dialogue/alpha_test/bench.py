r"""Run from project root with $env:TEMP\PowderStudio\venv\Scripts\python.exe -B .\Dialogue\alpha_test\bench.py. CPU only."""
import os,sys,time,json,subprocess as sp
from pathlib import Path
from datetime import datetime
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import skia as sk,numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'type'))
import snowtype as sn
BASE=Path(os.environ['TEMP'])/'PowderStudio'/'alpha_test'
BASE.mkdir(exist_ok=True,parents=True)
sz=int(sys.argv[1]) if len(sys.argv)>1 else 1920
scale=sz/1920
h=int(1080*scale)
def log(s):
    t=datetime.now().astimezone().isoformat(timespec='seconds')
    with open(HERE/'HANDOFF.md','a',encoding='utf-8') as f:
        f.write(f'\n- {t} bench.py {sz}, PID {os.getpid()} {s}\n')
    print(s,flush=True)
def cache():
    return sum(p.stat().st_size for p in BASE.glob('*') if p.is_file())
def command(args):
    return ['ffmpeg','-loglevel','error','-nostdin','-filter_threads','1','-threads','2',*args]
def generate():
    pix=np.zeros((h,sz,4),np.uint8)
    c=sk.Canvas(pix,colorType=sk.kRGBA_8888_ColorType,alphaType=sk.kPremul_AlphaType)
    c.scale(scale,scale)
    # Five consecutive bursts, spaced across five different poses, plus a clear tail.
    for start in (133.9,149.45,182.7,255.7,306.02,30.0):
        for j in range(10 if sz==1920 else 4):
            c.clear(0)
            sn.draw(c,start+j/60)
            yield c.toarray(colorType=sk.kRGBA_8888_ColorType,alphaType=sk.kUnpremul_AlphaType)
def encode(name,suffix,options,frames):
    dst=BASE/f'{name}-{sz}.{suffix}'
    if cache() > 246_000_000: raise ValueError('cache cap reached')
    args=command(['-n','-f','rawvideo','-pix_fmt','rgba','-s:v',f'{sz}x{h}','-r','60','-i','pipe:0','-an','-threads','2',*options.split(),'-fs','44000000',str(dst)])
    tic=time.perf_counter()
    with sp.Popen(args,stdin=sp.PIPE) as p:
        try:
            for frame in frames:
                p.stdin.write(frame)
        finally:
            p.stdin.close()
        if p.wait()!=0:raise RuntimeError('encoder error')
    wall=time.perf_counter()-tic
    return dict(path=str(dst),bytes=dst.stat().st_size,sec=round(wall,3),fps=round(len(frames)/wall,2),
                GB450=round(dst.stat().st_size/len(frames)*27000/1e9,3),cmd=sp.list2cmdline(args))
def decode(row,frames,vpx):
    src=row['path']
    probe=json.loads(sp.check_output(['ffprobe','-loglevel','error','-show_entries','stream=codec_type,codec_name,pix_fmt,avg_frame_rate,duration,nb_frames:stream_tags=alpha_mode','-of','json',src]))
    assert len(probe['streams'])==1
    stream=probe['streams'][0]
    assert stream['codec_type']=='video' and stream['avg_frame_rate']=='60/1'
    args=command([*(['-c:v','libvpx-vp9'] if vpx else []),'-i',src,'-an','-f','rawvideo','-pix_fmt','rgba','-threads','1','pipe:1'])
    aerr=changed=rgbmax=rgbtotal=cnt=compmax=comptotal=0
    with sp.Popen(args,stdout=sp.PIPE) as p:
        for k,ref in enumerate(frames):
            data=p.stdout.read(ref.nbytes)
            if len(data)!=ref.nbytes:raise RuntimeError(f'truncated at frame {k}')
            out=np.frombuffer(data,np.uint8).reshape(ref.shape)
            if np.array_equal(ref,out):
                cnt+=np.count_nonzero(ref[:,:,3])*3
                continue
            mask=(ref[:,:,3]|out[:,:,3])!=0
            a=ref[mask].astype(np.int32)
            b=out[mask].astype(np.int32)
            cnt+=3*len(a)
            if not len(a):continue
            changed+=np.count_nonzero(a[:,3]!=b[:,3])
            aerr=max(aerr,int(np.abs(a[:,3]-b[:,3]).max()))
            drgb=np.abs(a[:,:3]-b[:,:3])
            rgbmax=max(rgbmax,int(drgb.max()))
            rgbtotal+=int(drgb.sum())
            for bg in (0,255):
                def comp(v):
                    return (v[:,:3]*v[:,3:]+bg*(255-v[:,3:])+127)//255
                dc=np.abs(comp(a)-comp(b))
                compmax=max(compmax,int(dc.max()))
                comptotal+=int(dc.sum())
        assert not p.stdout.read(1)
        assert p.wait()==0
    row.update(stream=stream,maxA=aerr,changedA=int(changed),rgbMax=rgbmax,rgbMAE=round(float(rgbtotal/cnt),5),overMax=compmax,overMAE=round(float(comptotal/(2*cnt)),5))
config=[
('rle','mov','-c:v qtrle -pix_fmt argb -g 30 -video_track_timescale 60000'),
('rleI','mov','-c:v qtrle -pix_fmt argb -g 1'),
('png','mov','-c:v png -pix_fmt rgba -compression_level 6 -pred none'),
('pngFast','mov','-c:v png -pix_fmt rgba -compression_level 1 -pred none'),
('prores9','mov','-vf scale=out_color_matrix=bt709:out_range=tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:v prores_ks -profile:v 4 -qscale:v 9 -pix_fmt yuva444p10le -alpha_bits 16'),
('prores3','mov','-vf scale=out_color_matrix=bt709:out_range=tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:v prores_ks -profile:v 4 -qscale:v 3 -pix_fmt yuva444p10le -alpha_bits 16 -video_track_timescale 60000'),
('ffv1','mkv','-c:v ffv1 -level 3 -pix_fmt bgra -coder 1 -context 0 -slices 4'),
('utvideo','avi','-c:v utvideo -pix_fmt gbrap'),
('cineform','mov','-c:v cfhd -pix_fmt gbrap12le -quality 3'),
('vp9','webm','-c:v libvpx-vp9 -cpu-used 6 -lossless 1 -pix_fmt yuva420p -auto-alt-ref 0 -lag-in-frames 0'),
('vp9exprgb','webm','-c:v libvpx-vp9 -strict experimental -cpu-used 6 -lossless 1 -pix_fmt gbrap -auto-alt-ref 0 -lag-in-frames 0'),
]
if __name__=='__main__':
    if len(sys.argv)>2:config=[x for x in config if x[0] in sys.argv[2:]]
    log(f'CPU-only CPU threads=2, workdir={BASE}. Start {config[0][0]}.')
    F=list(generate())
    ac=np.sum([np.bincount(i[:,:,3].flatten(),minlength=256) for i in F],axis=0)
    log(f'{len(F)} frames. Alpha=0 {ac[0]}, 1..254 {ac[1:-1].sum()}, 255 {ac[255]}. Encoding.')
    for i,(name,suffix,opts) in enumerate(config):
        row=dict(name=name)
        try:
            sample=F[:42] if name=='utvideo' else F
            row.update(encode(name,suffix,opts,sample))
            decode(row,sample,name.startswith('vp9'))
        except Exception as e:
            row.update(error=repr(e))
        with open(HERE/f'result-{sz}.jsonl','a',encoding='utf8') as f:
            f.write(json.dumps(row)+'\n')
        nxt=config[i+1][0] if i+1<len(config) else 'return'
        log(str({k:v for k,v in row.items() if k not in ('cmd','stream')})+f' cache={cache()}. Next={nxt}')
