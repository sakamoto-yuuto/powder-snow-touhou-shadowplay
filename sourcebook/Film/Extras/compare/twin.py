"""Two full frames per screen. No artwork or lettering added. The left eye is 30Hz."""
from pathlib import Path
import sys,os,datetime,subprocess as sp,time,hashlib,json,re,shutil
here=Path(__file__).resolve().parent
root=here.parents[1]
os.chdir(here)
original,=Path('inputs').glob('*Live Ver*.flv')
drawing=root/'out/POWDER-SNOW.mp4'
dest=root/'out/Live-and-Silhouette.mp4'
def log(*s):
    line=datetime.datetime.now().astimezone().isoformat(timespec='seconds')+' '+ ' '.join(map(str,s))
    for fn in [root/'HANDOFF.md',here.parent/'HANDOFF.md',here/'HANDOFF.md']:
        with fn.open('a',encoding='utf8')as f:print(line,file=f)
    print(line,flush=True)
def sha(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def execute(args):
    t=time.monotonic()
    with sp.Popen(args,stdin=sp.DEVNULL) as p:
        log('PID',p.pid,' '.join(map(str,args)))
        if p.wait():raise RuntimeError('command failed '+str(p.returncode))
    return round(time.monotonic()-t,3)
def capture(*args):
    return sp.check_output(list(map(str,args)),encoding='utf8',stdin=sp.DEVNULL).strip()
def probe(p):
    return json.loads(capture('ffprobe','-v','error','-show_entries','stream=index,codec_name,profile,level,color_space,color_range,width,height,nb_frames,duration,start_time,time_base,r_frame_rate,avg_frame_rate','-of','json',p))['streams']
def sources():
    left,right=probe(original),probe(drawing)
    for s,w,h,n in ((left[0],1280,720,13536),(right[0],1920,1080,27072)):
        assert (s['width'],s['height'],int(s['nb_frames']))==(w,h,n)
        assert float(s['start_time'])==0 and s['color_space']=='bt709'
    assert sha(drawing)=='ba67c63843da556ca996b4fa054a2f020d3f4b7aa5f06d6ba7905483ca7ac083'
    for clip in (original,drawing):
        assert sound(clip)=='SHA256=f5bf4b175fa9b61dab0930853cdce3109518baf9be0ff2d83c810f8dc2e40dfe'
    log('both sources validated',original,drawing)
def sound(p):return capture('ffmpeg','-v','error','-i',p,'-map','0:a:0','-c','copy','-f','hash','-hash','SHA256','-')
def inputs(t,n):
    cmd=['ffmpeg','-nostdin','-y','-v','error','-xerror','-filter_complex_threads','2']
    for p in (original,drawing):
        cmd+=['-ss',str(t),'-t',str(n/60+.15),'-threads','2','-i',str(p)]
    return cmd
def canvas(n):
    # FFmpeg 7.1 cannot infer tpad durations from this VFR link. Supply explicit
    # lookahead frames and re-time them so fps emits both copies of the last real frame.
    return (
        '[0:v]settb=1/60,scale=1920:1080:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709,'
        'setsar=1,tpad=stop_mode=clone:stop=2,setpts=2*N,fps=60:start_time=0:round=near,trim=end_frame='+str(n)+',setpts=N[left];'
        '[1:v]settb=1/60,setpts=N,setsar=1,trim=end_frame='+str(n)+'[right];'
        '[left][right]hstack=inputs=2:shortest=1,format=yuv420p[m]')
def settings(style):
    if style=='Software':
        return ['-c:v','libx264','-threads','5','-tune','animation','-crf','13','-preset','fast']
    return ['-c:v','h264_nvenc','-gpu','0','-preset','p6','-tune','hq','-rc','vbr','-cq',style,'-b:v','0','-maxrate','80M','-bufsize','160M','-bf','3','-rc-lookahead','16','-multipass','qres','-spatial-aq','1','-aq-strength','6']
def encode(t,n,p,style):
    cmd=inputs(t,n)+['-filter_complex',canvas(n),'-map','[m]','-an','-frames:v',str(n),'-r','60','-fps_mode','cfr','-video_track_timescale','60000',
      '-map_metadata','-1','-map_chapters','-1','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
      '-profile:v','high','-pix_fmt','yuv420p','-g','120',*settings(style),str(p)]
    if style!='Software':
        enc=here.parent/'work/ffmpeg-compat.exe'
        assert sha(enc)=='2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
        cmd[0]=str(enc)
    elapsed=execute(cmd)
    v,=probe(p)
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(3840,1080,'60/1',n),v
    assert v['color_space']=='bt709'
    log(p,'encoded',p.stat().st_size,'B',n,'frames',elapsed,'s',round(n/elapsed,1),'fps')
    return elapsed
def sample(style,t=186,n=240):
    path=Path('Trial-'+style+'.mp4')
    secs=encode(t,n,path,style)
    g=canvas(n)+';[m]split=2[e][f];[2:v]settb=1/60,setpts=N,split=2[a][b];[a][e]ssim=stats_file=ssim-'+style+'.txt[s];[b][f]psnr=stats_file=psnr-'+style+'.txt[q]'
    execute(inputs(t,n)+['-threads','2','-i',str(path),'-filter_complex',g,'-map','[s]','-map','[q]','-an','-f','null','NUL'])
    for metric,key in [('ssim','All'),('psnr','psnr_y')]:
        lines=Path(metric+'-'+style+'.txt').read_text().splitlines()
        assert len(lines)==n
        values=[float(re.search(key+':([.0-9]+|inf)',s)[1])for s in lines]
        vals=[x for x in values if x<float('inf')]
        log('trial',style,metric,'finite average',round(sum(vals)/len(vals),6),'minimum',min(values))
if __name__=='__main__':
    sources()
    sample(sys.argv[1])
