"""Delivery QA. Verify the alpha channel against the pre-encoder receipt and re-compose actual frames."""
from unit import *
from stitch import timing,packets
from assemble import NAMES,MASTERS,dest,audiohash,audiofile
from concurrent.futures import ThreadPoolExecutor
import numpy as np,cv2,argparse
cv2.setNumThreads(2)
PROOF=HERE/'evidence'
PROOF.mkdir(exist_ok=True)
def meta(f):
    d=json.loads(dbfile(f).read_text('utf-8-sig'))
    assert d['file']==f.name and d['bytes']==f.stat().st_size and d['sha256']==sha(f)
    return d
def alpha(ed):
    p=output(ed,'type')
    w,h,n,_=props(ed)
    d=meta(p)
    assert d['frames']==n and d['width']==w
    assert d['voices_sha']==sha(ROOT/'Dialogue/voices.json')
    assert quickvideo(p,w,n,'argb')['codec_name']=='qtrle'
    timing(p,n,30)
    q={row[0]:row[-1] for row in d['frames_sample']}
    assert set(range(0,n,30)).issubset(q)
    filt="select='not(mod(n,30))"+''.join('+eq(n,'+str(f)+')'for f in q if f%30)+"',format=rgba"
    cmd=['ffmpeg','-v','error','-nostdin','-xerror','-threads','2','-i',str(p),'-an','-filter_threads','2','-vf',filt,'-fps_mode','passthrough','-f','framemd5','-']
    start=time.monotonic()
    with sp.Popen(cmd,stdout=sp.PIPE,text=True) as proc:
        journal('verify straight alpha',ed,proc.pid,'frames',n,'raw hashes',len(q),' '.join(cmd))
        result={}
        for line in proc.stdout:
            if line.startswith('#'):continue
            a=line.strip().split(',')
            f=int(a[2]);value=a[-1].strip()
            assert q[f]==value and int(a[-2])==w*h*4,(f,q[f],value)
            result[f]=value
            if len(result)%300==0:journal(ed,'verified alpha hashes',len(result),'of',len(q))
        assert proc.wait()==0 and q==result
    info=dict(edition=ed,sha=d['sha256'],decoded=n,hashes=len(q),inked=d['inked'],dual=d['dual'],
          precision='straight ARGB, 8 bits each, lossless',elapsed=round(time.monotonic()-start,2))
    write(PROOF/('alpha-'+ed+'.json'),info)
    journal('verified straight alpha',info)
def verify_clocks(title,master=None):
    ed=title if title!='BW' else 'Live'
    master=master or dest(title)
    w,h,n,_=props(ed)
    v,a=probe(master);d=meta(master)
    assert int(v['nb_frames'])==n and v['time_base']=='1/60000' and v['width']==w and v['height']==h
    assert v['avg_frame_rate']==v['r_frame_rate']=='60/1'and v['pix_fmt']=='yuv420p'
    assert a['codec_name']=='aac'and a['channels']==2 and int(a['sample_rate'])==48000
    assert abs(float(a['duration'])-n/60.)<.0334 and abs(float(a['start_time']))<.0001
    assert all(v[k]=='bt709'for k in ['color_space','color_transfer','color_primaries'])
    assert v['color_range']=='tv'
    assert d['ink']==meta(output(ed,'type'))['sha256']and d['picture']==meta(output(ed,'plate'))['sha256']
    assert d['audio']==audiohash(master)==audiohash(audiofile(ed))
    p=packets(output(ed,'plate'))
    assert len(p)==n and sorted(k['pts']for k in p)==list(range(0,n*1000,1000))
    timing(master,n,120)
    journal('clock, gop, order and hashes pass',title,n)
    return d
def frames(p,ids,alpha,w,h):
    pix='rgba'if alpha else 'rgb24'
    filt="select='"+'+'.join('eq(n,'+str(i)+')'for i in ids)+"',"
    if not alpha:filt+='scale=iw:ih:in_color_matrix=bt709:in_range=tv:out_range=full:flags=bilinear+accurate_rnd+full_chroma_int,'
    filt+='format='+pix
    cmd=['ffmpeg','-v','error','-xerror','-nostdin','-threads','3' if not alpha else'1','-i',str(p),'-an','-filter_threads','1','-vf',filt,
        '-fps_mode','passthrough','-pix_fmt',pix,'-f','rawvideo','-']
    c=4 if alpha else 3
    with sp.Popen(cmd,stdout=sp.PIPE,bufsize=2*w*h*c)as proc:
        journal('review',p.name,'decode PID',proc.pid,len(ids),'samples',f'{ids[0]}..{ids[-1]}')
        try:
            for i in ids:
                a=proc.stdout.read(w*h*c)
                assert len(a)==w*h*c,(p.name,i,len(a))
                yield np.frombuffer(a,np.uint8).reshape(h,w,c)
            assert proc.stdout.read(1)==b'' and proc.wait()==0,p
        finally:
            proc.stdout.close()
            if proc.poll() is None:proc.terminate()
            proc.wait()
def sheets(images,folder):
    for group in range(0,len(images),12):
        cells=images[group:group+12]
        while len(cells)%3:cells.append(np.zeros_like(cells[0]))
        grid=np.vstack([np.hstack(cells[i:i+3])for i in range(0,len(cells),3)])
        assert cv2.imwrite(str(folder/f'proof-{group//12+1:02d}.jpg'),grid[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,95])
def check(title,installed=False):
    ed=title if title!='BW'else 'Live'
    master=ROOT/'out'/(NAMES[title]+'.mp4') if installed else dest(title)
    d=verify_clocks(title,master)
    from edit import timeline,over
    w,h,n,_=props(ed)
    ids={0,56,102,180,n-2,n-1}
    for k,c in timeline(ed).items():
        if title=='BW'and c['type']=='lyric':continue
        ids.add(int(c['start']*.423+c['end']*.577))
    if ed=='TV':ids.update([4200,4432,10046,14780,14824,15619,15675,15718,17527,17570,17629,22462,25013,26120,26483])
    else:ids.update([3648,3861,4225,4414,5113,5158,5266,5676,7532,11720,14568,15611,18122,20401,22654,23455,24599,25620,26314,26731])
    ids=sorted(ids)
    dir=PROOF/title
    dir.mkdir(exist_ok=True)
    records=[];pics=[]
    streams=[frames(p,ids,a,w,h)for p,a in [(output(ed,'plate'),False),(output(ed,'type'),True),(master,False)]]
    started=time.monotonic()
    for f,(base,ink,rgb)in zip(ids,zip(*streams,strict=True)):
        ref=base if title=='BW'and f>=5295 else over(base,ink)
        if title=='BW':
            ref=cv2.transform(ref,np.array([[.2126,.7152,.0722]]*3,np.float32))
            assert np.array_equal(rgb[:,:,0],rgb[:,:,2]),('non-neutral',f)
        err=cv2.absdiff(rgb,ref)
        lum=cv2.absdiff(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY))
        mask=ink[:,:,3]>120
        mark=float(lum[mask].mean()) if mask.any() else 0.
        record=[f,round(float(err.mean()),5),round(float(lum.mean()),5),round(float((lum>20).mean()),6),round(mark,3),int(mask.sum())]
        records.append(record)
        if record[1]>2. or record[2]>.96 or record[4]>10:journal('inspect manually',title,record)
        pic=cv2.resize(rgb,(480,270),interpolation=cv2.INTER_AREA)
        stamp=np.zeros((20,480,3),'u1')+23
        cv2.putText(stamp,f'{f:05d}    {f//3600:02d}:{f//60%60:02d}.{f%60:02d}',(10,15),cv2.FONT_HERSHEY_SIMPLEX,.46,(220,222,227),1,cv2.LINE_AA)
        pics.append(np.vstack([pic,stamp]))
        if len(pics)%24==0:journal('verified picture',title,len(pics),'/',len(ids),'at frame',f)
    for s in streams:assert next(s,None)is None
    assert len(records)==len(ids)
    sheets(pics,dir)
    maximum=np.max(np.array(records),axis=0).tolist()
    fields=['frame','RGB MAE','Y MAE','frac |Y|>20','Y MAE type','solid px']
    out=dict(file=master.name,sha256=d['sha256'],reviewed=len(records),seconds=round(time.monotonic()-started,1),
             fields=fields,maximum=maximum,rows=records)
    write(dir/'inspection.json',out)
    journal('actual comparison',title,len(records),'maximums',maximum,'inspect',dir)
    assert maximum[1]<3.4 and maximum[2]<2.0 and maximum[3]<.011 and maximum[4]<16.
    run('ffmpeg','-hide_banner','-v','error','-xerror','-nostdin','-i',master,'-vn','-f','null','-')
    journal('passed decoded picture and sound',title,d['sha256'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('ed',choices=NAMES)
    p.add_argument('--alpha',action='store_true')
    p.add_argument('--installed',action='store_true',help='Read the approved master in Film/out, even when staging has been retired.')
    args=p.parse_args()
    if args.alpha:alpha(args.ed)
    else:check(args.ed,args.installed)
