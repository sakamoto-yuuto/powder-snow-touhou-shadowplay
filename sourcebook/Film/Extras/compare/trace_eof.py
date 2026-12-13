"""Cheap filter-chain reproducer. Operates on small crops of actual input frames."""
import subprocess,sys,re,os,datetime
from pathlib import Path
from twin import original,drawing,here,canvas,inputs
def note(text):
    line=datetime.datetime.now().astimezone().isoformat(timespec='seconds')+' '+text
    print(line,flush=True)
    with (here/'HANDOFF.md').open('a',encoding='utf8') as f:print(line,file=f)
def test(begin,variant,exe):
    n=27072-begin*60
    cmd=inputs(begin,n)
    cmd[0]=str(here.parent/'work/ffmpeg-compat.exe') if exe=='compat' else 'ffmpeg'
    cmd[cmd.index('error')]='info'
    graph=canvas(n).replace('[0:v]','[0:v]crop=32:32:608:350,showinfo@a=checksum=1,').replace('[1:v]','[1:v]crop=48:48:904:530,showinfo@b=checksum=1,').replace('1920:1080:','48:48:').replace('[left];',',showinfo@l=checksum=1[left];').replace('[right];',',showinfo@r=checksum=1[right];').replace('format=yuv420p[m]','format=yuv420p,showinfo@m=checksum=1[m]').replace('tpad=','showinfo@raw=checksum=1,tpad=').replace('fps=60:', 'showinfo@pad=checksum=1,fps=60:')
    if variant=='full':graph=graph.replace('crop=32:32:608:350,','').replace('crop=48:48:904:530,','').replace('scale=48:48:','scale=1920:1080:')
    if variant not in ('fixed','full'):graph=graph.replace('settb=1/60,scale','settb=1/60,setpts=2*N,scale').replace('stop=2,setpts=2*N,fps','stop_duration=0.1,fps').replace('stop=2,setpts=2*N,showinfo@pad','stop_duration=0.1,showinfo@pad')
    if variant=='count':graph=graph.replace('stop_duration=0.1','stop=2,setpts=2*N')
    if variant=='countonly':graph=graph.replace('stop_duration=0.1','stop=2')
    if variant=='longer':graph=graph.replace('shortest=1','shortest=0')
    if variant=='drop_t': 
        for _ in range(2):
            i=cmd.index('-t');del cmd[i:i+2]

    cmd+=['-filter_complex',graph,'-map','[m]','-an','-threads','1','-fps_mode','passthrough','-f','null','NUL']
    p=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    note(f'{exe} PID={p.pid} EOF {variant} {begin}s→451.2s，Extras/compare/trace_eof.py，内存抓取 showinfo，日志 eof.log。')
    _,log=p.communicate()
    txt=log.decode('utf8','replace')
    if p.returncode:print(txt[-1700:]);raise RuntimeError(p.returncode)
    rows={}
    for k,m in re.findall(r'\[showinfo@(\w+) [^\]]+\]\s*(.*)',txt):
        found=re.search(r'n:\s*(\d+) pts:\s*(-?\d+).*?checksum:([A-Z0-9]+)',m)
        if found:rows.setdefault(k,[]).append(tuple(found.groups()))
    if variant in ('fixed','full'):
        assert len(rows['l'])==len(rows['r'])==len(rows['m'])==n
        assert [x[2] for x in rows['l']]==[x[2] for x in rows['raw'] for _ in range(2)]
        assert [x[2] for x in rows['r']]==[x[2] for x in rows['b']]
    print('tails',[(k,v[0],v[-5:]) for k,v in rows.items()])
    note(str([(k,len(v)) for k,v in rows.items()])+f' expected output {n}, variant {variant}.')
if __name__=='__main__':
    for h in sys.argv[1:]:
        t,v,e=h.split(':')
        test(int(t),v,e)
