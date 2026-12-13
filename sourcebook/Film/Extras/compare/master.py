"""Write only the synchronized pair. One original AAC stream, no graphic overlays."""
from twin import *
if __name__=='__main__':
    log('build compare',os.getpid())
    sources()
    if dest.exists():raise FileExistsError(dest)
    work=here/'blocks'
    work.mkdir(exist_ok=True)
    records=[]
    cq='15'
    for i in range(15):
        n=1800 if i<14 else 1872
        block=work/f'{i:02}.mp4'
        temp=block.with_suffix('.part.mp4')
        rec=block.with_suffix('.json')
        if not (block.is_file() and rec.is_file()):
            assert shutil.disk_usage(here).free>3_900_000_000
            dt=encode(i*30,n,temp,cq)
            record=dict(index=i,frame=i*1800,n=n,cq=cq,elapsed=dt,sha256=sha(temp))
            rec.write_text(json.dumps(record,indent=2),encoding='utf8');os.replace(temp,block)
        r=json.loads(rec.read_text('utf8'))
        assert r['frame']==1800*i and r['cq']==cq and r['sha256']==sha(block) and r['n']==n
        records.append(r)
        log('compare sealed',i,block.name,r['sha256'])
    index=work/'blocks.ffconcat'
    index.write_text('ffconcat version 1.0\n'+''.join("file '%02d.mp4'\n"%i for i in range(15)),encoding='ascii')
    tmp=dest.with_suffix('.assembling.mp4')
    execute(['ffmpeg','-nostdin','-v','error','-xerror','-y','-f','concat','-safe','1','-i',str(index),'-i',str(original),'-map','0:v:0','-map','1:a:0','-c','copy','-map_metadata','-1','-map_chapters','-1','-movflags','+faststart',str(tmp)])
    v,a=probe(tmp)
    assert int(v['nb_frames'])==27072 and v['r_frame_rate']==v['avg_frame_rate']=='60/1' and float(v['duration'])==451.2
    assert float(a['start_time'])==float(v['start_time'])==0 and a['codec_name']=='aac'
    assert sound(tmp)==sound(original)
    os.replace(tmp,dest)
    log('comparison assembled',dest,'time',sum(r['elapsed'] for r in records),'bytes',dest.stat().st_size)
    Path('output.json').write_text(json.dumps(dict(records=records,video=v,audio=a,sha256=sha(dest),source=sha(original),drawing=sha(drawing)),indent=2),'utf8')
    if Path('inspect_pair.py').exists():execute([sys.executable,'-B','-u','inspect_pair.py'])
