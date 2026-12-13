"""Lossless packet cuts at common 2s random-access boundaries. No picture codec in this step."""
from unit import *
def packets(path):
    out=sp.check_output(['ffprobe','-loglevel','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,dts,flags,pos,size','-of','json',str(path)])
    return json.loads(out)['packets']
def timing(p,n,key):
    items=packets(p)
    assert len(items)==n,(len(items),n)
    assert sorted(i['pts']for i in items)==list(range(0,n*1000,1000)),p
    d0=items[0]['dts']
    assert all(i['dts']==d0+k*1000 for k,i in enumerate(items)),(p,d0)
    for i in range(0,n,key):assert items[i]['flags'][0]=='K' and items[i]['pts']==i*1000,(p,i,items[i])
    return items
def spans(n,ranges):
    ranges=sorted((a//120*120,min(n,(b+119)//120*120))for a,b in ranges)
    q=[]
    for i,j in ranges:
        assert 0<=i<j<=n
        if q and i<=q[-1][1]:q[-1]=(q[-1][0],max(j,q[-1][1]))
        else:q.append((i,j))
    return q
def cutlist(src,n,swaps):
    a=0
    for x,y,path in sorted(swaps):
        assert x>=a and x%120==0 and y>x and (y==n or y%120==0)
        if x>a:yield (a,x,src,a)
        yield (x,y,path,0)
        a=y
    if a<n:yield(a,n,src,a)
def packet_hash(path,items):
    # Group adjacent samples to keep this check inexpensive. Interleaved AAC is excluded.
    sha256=hashlib.sha256();a=b=-1
    with path.open('rb',buffering=1024**2)as h:
        for item in items:
            pos=int(item['pos']);end=pos+int(item['size'])
            if a>=0 and (pos!=b or end-a>=8*1024**2):
                h.seek(a);sha256.update(h.read(b-a));a=-1
            if a<0:a=pos
            b=end
        if a>=0:h.seek(a);sha256.update(h.read(b-a))
    return sha256.hexdigest()
def verify(pieces,out,w,n,key,deep=False):
    rows=timing(out,n,key)
    original={};verified=[]
    for a,b,path,off in pieces:
        if path not in original:original[path]=packets(path)
        q=original[path][off:off+b-a];r=rows[a:b]
        assert len(q)==b-a and all(x['size']==y['size'] and x['pts']+(a-off)*1000==y['pts'] for x,y in zip(q,r)),(a,b,path)
        sub=lambda t:t if deep or len(t)<12 else t[:5]+t[len(t)//2:len(t)//2+1]+t[-5:]
        dh=packet_hash(path,sub(q));assert dh==packet_hash(out,sub(r)),(a,b,path,'packet payload')
        verified.append([a,b,path.name,off,dh])
    return verified
def splice(src,swaps,dest,w,n,deep=False,progress=None):
    assert dest.parent.exists() and not dest.exists()
    alpha=dest.suffix.lower()=='.mov';key=30 if alpha else 120
    p=dest.with_name(dest.stem+'.writing'+dest.suffix)
    playlist=dest.with_suffix('.ffconcat')
    lines=['ffconcat version 1.0'];pieces=list(cutlist(src,n,swaps));scratch=[]
    opts=['ffmpeg','-v','error','-nostdin','-xerror','-y']
    old_frames=int(probe(src)[0]['nb_frames'])
    assert old_frames>=n
    try:
        for idx,(a,b,file,off) in enumerate(pieces):
            path=file
            if not alpha and path==src and (off>0 or b-a!=old_frames):
                # H.264 has B frames. Cut by true packet count, never by display duration.
                path=dest.parent/f'hold-{idx:03d}.mp4'
                scratch.append(path)
                run(*opts,'-ss',f'{off/60:.9f}','-i',file,'-map','0:v:0','-an','-c:v','copy',
                    '-frames:v',b-a,'-video_track_timescale','60000',path)
                quickvideo(path,w,b-a)
            name=path.resolve().as_posix()
            assert "'" not in name and '\n'not in name
            lines.append("file '"+name+"'")
            if alpha and path==src:
                lines.extend([f'inpoint {off/60:.9f}',f'outpoint {(off+b-a)/60:.9f}'])
            lines.append(f'duration {(b-a)/60:.9f}')
        if progress:progress(.18)
        playlist.write_text('\n'.join(lines)+'\n','utf8')
        run(*opts,'-f','concat','-safe','0','-auto_convert','0','-i',playlist,'-map','0:v:0','-an','-c:v','copy',
            '-metadata','title=POWDER SNOW · '+('Type · Straight ARGB' if alpha else 'Print'),
            '-video_track_timescale','60000','-movflags','+faststart',p)
        if progress:progress(.76)
        quickvideo(p,w,n,'argb' if alpha else 'yuv420p')
        v=verify(pieces,p,w,n,key,deep)
        os.replace(p,dest)
        if progress:progress(1.)
        return v
    finally:
        for x in scratch+[playlist,p]:
            if x.is_file() and not x.is_symlink() and x.resolve().parent==dest.parent.resolve():x.unlink()
if __name__=='__main__':
    a=CACHE/'Live';test=a/'splice'
    test.mkdir(exist_ok=True)
    assert spans(510,[(122,129),(245,281),(500,505)])==[(120,360),(480,510)]
    for suffix,src in [('mp4',a/'Pilot.mp4'),('mov',a/'Smoke.mov')]:
        label='test.'+suffix;p=test/label;replace=test/('replace.'+suffix)
        for x in [p,replace]:
            if x.is_file()and x.resolve().parent==test and not x.is_symlink():x.unlink()
        run('ffmpeg','-v','error','-nostdin','-xerror','-ss','4','-i',src,'-an','-c:v','copy','-frames:v',120,'-video_track_timescale',60000,replace)
        journal('splice proof',src,splice(src,[(120,240,replace)],p,1920,510,deep=True))
        run('ffmpeg','-v','error','-nostdin','-xerror','-threads','3','-i',p,'-f','null','-')
    journal('splice proof complete, both decodable and all packets identical to the plan')
