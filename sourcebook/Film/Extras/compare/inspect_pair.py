"""Verify both halves all the way through against the two source videos."""
from twin import *
from fractions import Fraction
def inspect():
    v,a=probe(dest)
    values=json.loads(Path('output.json').read_text(encoding='utf8'))
    log('inspect pair local PID',os.getpid())
    assert sha(dest)==values['sha256'] and sha(original)==values['source'] and sha(drawing)==values['drawing']
    assert sound(original)==sound(dest)==sound(drawing)
    assert v['width']==3840 and v['height']==1080 and v['r_frame_rate']==v['avg_frame_rate']=='60/1'
    assert float(v['start_time'])==float(a['start_time'])==0 and float(v['duration'])==451.2 and float(a['duration'])>451.17
    assert not json.loads(capture('ffprobe','-v','error','-show_chapters','-of','json',dest))['chapters']
    def pts(fn):
        return sorted(int(x) for x in capture('ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts','-of','csv=p=0',fn).splitlines())
    times=pts(dest); assert len(times)==27072
    tbase=Fraction(v['time_base'])
    assert all(t*tbase*60==i for i,t in enumerate(times))
    raw=pts(original)
    assert len(raw)==13536
    error=max(abs(float(Fraction(probe0)*n)-i/30.) for i,n in enumerate(raw)) if (probe0:=probe(original)[0]['time_base']) else 0.
    assert error<.0011
    log('full PTS ok. left frame n duplicated at 2n and 2n+1. max input jitter',error,'s. AAC packet SHA256 identical.')
    # Two independent comparisons against the continuous inputs. Includes every boundary.
    f=('[0:v]settb=1/60,setpts=2*N,scale=1920:1080:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709,setsar=1,'
       'tpad=stop_mode=clone:stop_duration=0.10,fps=60:start_time=0:round=near,trim=end_frame=27072,setpts=N[left];'
       '[1:v]settb=1/60,setpts=N,setsar=1[right];[2:v]settb=1/60,setpts=N,split=2[us][them];'
       '[us]crop=1920:1080:0:0[a];[them]crop=1920:1080:1920:0[b];'
       '[a][left]ssim=stats_file=left.log:shortest=1[ol];[b][right]ssim=stats_file=right.log:shortest=1[or]')
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-filter_complex_threads','2']
    for p,k in ((original,1),(drawing,2),(dest,3)):cmd+=['-threads',str(k),'-i',str(p)]
    cmd+=['-filter_complex',f,'-map','[ol]','-map','[or]','-map','2:a','-fps_mode','passthrough','-f','null','NUL']
    duration=execute(cmd)
    results=dict(video=v,audio=a,sha256=values['sha256'],bytes=dest.stat().st_size,sound=sound(dest),max_input_jitter_s=error,decoded_s=duration)
    for label in ['left','right']:
        text=Path(label+'.log').read_text().splitlines()
        assert len(text)==27072 and all(int(x.split()[0][2:])==i for i,x in enumerate(text,1))
        y=[float(re.search('All:([0-9.]+)',s)[1]) for s in text]
        summary=dict(checked_frames=len(y),mean_ssim=sum(y)/len(y),min_ssim=min(y),worst_f=y.index(min(y)),below_97=sum(x<.97 for x in y))
        results[label]=summary
        log('pair',label,summary)
    Path('check.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    for label in ('left','right'):
        assert results[label]['min_ssim']>.97 and results[label]['mean_ssim']>.996,results[label]
    log('pair both sources complete',dest,results['sha256'])
if __name__=='__main__':inspect()
