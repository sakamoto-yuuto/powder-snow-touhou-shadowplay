"""Independent decoded samples at all reel starts and the final twelve real frames."""
from pathlib import Path
from fractions import Fraction
import os,json,sys,re,subprocess as sp
from twin import original,drawing,here,probe,capture
from trace_eof import note
ff=here.parent/'work/ffmpeg-compat.exe'
work=here/'blocks'

def packets(path):
    base=Fraction(probe(path)[0]['time_base'])
    t=sorted(int(x) for x in capture('ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts','-of','csv=p=0',path).splitlines())
    return base,t

def locate(index,offs,count):
    path=work/f'{index:02}.mp4'
    b,ts=packets(path)
    rec=json.loads(path.with_suffix('.json').read_text('utf8'))
    assert rec['n']==len(ts)==(1872 if index==14 else 1800)
    assert all(i==pt*b*60 for i,pt in enumerate(ts))
    f=1800*index+offs
    begin=f//2
    assert f%2==count%2==0
    assert abs(float(lpts[begin]*lb)-f/60.)<.0011 and rpts[f]*rb*60==f
    if offs==0:assert lpts[begin]*lb*60==f
    args=[str(ff),'-v','info','-nostdin','-xerror','-copyts','-filter_complex_threads','1']
    graph=[]
    req=((original,lpts[begin],lb,count//2),(drawing,rpts[f],rb,count),(path,ts[offs],b,count))
    for k,(src,pts,base,n) in enumerate(req):
        # Seek before the cut and identify the exact absolute timestamp, without reusing production seek logic.
        args+=['-ss',str(max(0.,float(pts*base)-.12)),'-threads','1','-i',str(src)]
        graph.append(f'[{k}:v]trim=start_pts={pts},trim=end_frame={n},showinfo@src{k}=checksum=0,settb=1/60,setpts=N[s{k}]')
    graph+=['[s0]scale=1920:1080:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709,setsar=1,split=2[l0][l1]',
            '[l1]setpts=2*N+1[odd]','[l0]setpts=2*N[even]',
            '[even][odd]interleave=duration=longest,settb=1/60,setpts=N[left]',
            '[s2]split=2[c][d]','[c]crop=1920:1080:0:0[cl]','[d]crop=1920:1080:1920:0[cr]',
            '[left][cl]ssim@left=shortest=1,showinfo@vl=checksum=0[ol]',
            '[s1][cr]ssim@right=shortest=1,showinfo@vr=checksum=0[or]']
    args+=['-filter_complex',';'.join(graph),'-map','[ol]','-map','[or]','-an','-threads','1','-fps_mode','passthrough','-f','null','NUL']
    p=sp.Popen(args,stdout=sp.DEVNULL,stderr=sp.PIPE)
    print('PID',p.pid,'block',index,'absolute',f,'command',sp.list2cmdline(args),flush=True)
    _,data=p.communicate()
    txt=data.decode('utf8','replace')
    if p.returncode:print(txt[-1800:]);raise RuntimeError(p.returncode)
    pts={}
    for label,t in re.findall(r'\[showinfo@(\w+) [^\]]+\]\s*n:\s*\d+\s+pts:\s*(-?\d+)',txt):pts.setdefault(label,[]).append(int(t))
    metric={name:float(num) for name,num in re.findall(r'\[ssim@(left|right) [^\]]+\].*?All:([.\d]+)',txt)}
    print('decoded PTS',pts,'SSIM',metric,flush=True)
    assert pts['src0']==lpts[begin:begin+count//2] and pts['src1']==rpts[f:f+count] and pts['src2']==ts[offs:offs+count]
    assert pts['vl']==pts['vr']==list(range(count))
    assert len(metric)==2 and min(metric.values())>.97
    note(f'块{index:02} 绝对帧{f}..{f+count-1} 双侧PTS准确，逐帧解码，平均 SSIM {metric}。进程{p.pid}已退。继续其余镜头。')
    return dict(block=index,offset=offs,start=f,frames=count,exact_pts=pts,ssim=metric,block_sha256=rec['sha256'])
if __name__=='__main__':
    note(f'PID={os.getpid()} TEMP/PowderStudio/venv/Scripts/python.exe -B -u Extras/compare/check_starts.py，日志 starts.log。只抽检每段首6帧和尾卷末12帧。')
    lb,lpts=packets(original);rb,rpts=packets(drawing)
    assert len(lpts)==13536 and len(rpts)==27072
    assert all(lpts[900*i]*lb==rpts[1800*i]*rb==30*i for i in range(15))
    results=[]
    for i,offs,n in [(14,1860,12)]+[(i,0,6) for i in [1,2,0,*range(3,15)]]:
        results.append(locate(i,offs,n))
        (here/'starts.json').write_text(json.dumps(results,indent=2),'utf8')
    note('15段双屏首帧和最后12帧检查完毕，starts.json。下一步主控负责组装和完整SSIM。')
