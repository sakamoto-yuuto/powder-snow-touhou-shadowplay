"""A true three-track edit. Composite Straight RGB in the display domain, master BT.709 at 60 Hz."""
from unit import *
from sound import audiofile,audiohash
import argparse
MASTERS=CACHE/'masters'
NAMES={'Live':'POWDER-SNOW','Live-UHD':'POWDER-SNOW-UHD','BW':'POWDER-SNOW-BW','TV':'POWDER-SNOW-TV'}
TITLES={'Live':'迟到的回答','Live-UHD':'迟到的回答  ·  UHD','TV':'那个夏天  ·  TV 放送版','BW':'迟到的回答  ·  黑白无歌词'}
def dest(ed):return MASTERS/(NAMES[ed]+'.mp4')
def optical(mono=False,offset=0):
    # A color conversion ONCE at each boundary, with neither a 601 detour nor green-keying.
    blend=("[0:v]settb=1/60,setpts=N,scale=iw:ih:in_color_matrix=bt709:in_range=tv:out_range=full:"
           "flags=bilinear+accurate_rnd+full_chroma_int,format=rgb24,setsar=1[plate];"
           "[1:v]settb=1/60,setpts=N,format=rgba[type];"
           "[plate][type]overlay=x=0:y=0:format=rgb:alpha=straight:shortest=1:repeatlast=0")
    if mono:blend+=":enable='lt(n+"+str(offset)+",5295)'"
    if mono:blend+=",format=rgb24,colorchannelmixer=rr=.2126:rg=.7152:rb=.0722:gr=.2126:gg=.7152:gb=.0722:br=.2126:bg=.7152:bb=.0722"
    return blend+(",format=rgb24,scale=iw:ih:in_range=full:out_range=tv:out_color_matrix=bt709:"
                  "flags=bilinear+accurate_rnd+full_chroma_int,format=yuv420p"+(',hue=s=0'if mono else'')+",setsar=1[v]")
def compose(pic,ink,first,last,out,*,ink_begin=0,mono=False,preset='fast',crf=12,quiet=False,threads=7,progress=None):
    assert first>=ink_begin and first<last and not out.exists(),out
    out.parent.mkdir(parents=True,exist_ok=True)
    part=out.with_name(out.stem+'.printing.mp4')
    n=last-first
    opt=['ffmpeg','-hide_banner','-nostdin','-v','error','-xerror','-y','-filter_complex_threads','3',
          '-ss',f'{first/60:.9f}','-threads','3','-i',str(pic),
          '-ss',f'{(first-ink_begin)/60:.9f}','-threads','2','-i',str(ink),
          '-filter_complex',optical(mono,first),'-map','[v]','-an','-frames:v',str(n),'-fps_mode','passthrough',
          '-c:v','libx264','-crf',str(crf),'-preset',preset,'-threads',str(threads),'-tune','animation',
          '-g','120','-x264-params','open-gop=0:scenecut=0:keyint=120:min-keyint=1:force-cfr=1','-video_track_timescale','60000',
          '-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709',
          '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0','-progress','pipe:1','-nostats',str(part)]
    now=time.perf_counter();a0=now
    with sp.Popen(opt,stdout=sp.PIPE,text=True,encoding='utf8') as job:
        journal('composite',first,last,'ffmpeg PID',job.pid,sp.list2cmdline(opt))
        for line in job.stdout:
            if not line.startswith('frame='):continue
            f=int(line.split('=')[-1].strip());elapsed=time.perf_counter()-now
            if progress:progress(f/n)
            if not quiet and time.perf_counter()-a0>=45:
                journal('stack',out.name,first+f,last,'fps',round(f/max(.1,elapsed),2),'elapsed',round(elapsed,1))
                a0=time.perf_counter()
        rc=job.wait();assert rc==0,(rc,out)
    w=probe(pic)[0]['width']
    f=quickvideo(part,w,n,'yuv420p')
    assert all(f.get(k)=='bt709'for k in ('color_space','color_transfer','color_primaries'))
    os.replace(part,out);journal('stack complete',out,n,'frames',round(time.perf_counter()-now,2),'s')
def mux(video,audio,final,label,start=0,clip=None,*,compress=False):
    assert not final.exists(),final
    final.parent.mkdir(parents=True,exist_ok=True)
    stage=final.with_name(final.stem+'.muxing.mp4')
    cmd=['ffmpeg','-hide_banner','-v','error','-xerror','-y','-nostdin','-i',str(video)]
    if start:cmd+=['-ss',f'{start/60:.9f}']
    if clip:cmd+=['-t',f'{clip/60:.9f}']
    cmd+=['-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy']
    if compress or start or clip:cmd+=['-c:a','aac','-b:a','320k','-ar','48000']
    else:cmd+=['-c:a','copy']
    cmd+=['-video_track_timescale','60000','-metadata','title=POWDER SNOW  ·  '+label,
          '-map_chapters','-1','-metadata','comment=60 fps  |  Picture + Straight RGBA + sound','-movflags','+faststart',str(stage)]
    run(*cmd);orig=probe(video)[0];v,a=probe(stage)
    assert v['codec_name']=='h264' and v['avg_frame_rate']=='60/1' and v['nb_frames']==orig['nb_frames']
    assert float(v['start_time'])==0 and abs(float(a['start_time']))<=.001 and a['codec_name']=='aac'
    assert abs(float(v['duration'])-float(a['duration']))<.0334,(v,a)
    if not(compress or start or clip):assert audiohash(audio)==audiohash(stage)
    os.replace(stage,final)
    journal('sound joined',label,final,v['nb_frames'],'frames',a['duration'],'audio seconds',audiohash(final))
def master(title):
    ed=title if title!='BW'else 'Live'
    pic=output(ed,'plate');ink=output(ed,'type');s=audiofile(ed)
    w,h,n,v=props(ed)
    assert existing(pic,frames=n,width=w) and existing(ink,frames=n,width=w) and s.exists()
    quickvideo(pic,w,n);quickvideo(ink,w,n)
    final=dest(title);final.parent.mkdir(parents=True,exist_ok=True)
    track=final.with_suffix('.muted.mp4')
    if existing(final,frames=n,width=w,picture=sha(pic),ink=sha(ink),audio=audiohash(s)):
        journal('reuse verified master',final);return
    space(final.parent,6.5 if w==1920 else 9.)
    if not track.exists():
        compose(pic,ink,0,n,track,mono=title=='BW',threads=9 if w==3840 else 7)
    else:
        quickvideo(track,w,n,'yuv420p');journal('resuming sound on ready silent roll',track)
    mux(track,s,final,TITLES[title])
    record(final,frames=n,width=w,picture=sha(pic),ink=sha(ink),audio=audiohash(s),streams=probe(final),encoder='libx264 CRF12 fast animation GOP120 closed')
    clear_known(final.parent,[track])
    journal('master pending QC',final,sha(final))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('title',choices=(*NAMES,'test'));o=p.parse_args()
    if o.title=='test':
        dir=CACHE/'Live'
        compose(output('Live','plate'),dir/'Smoke.mov',1290,1800,dir/'Pilot.mp4',ink_begin=1290)
        mux(dir/'Pilot.mp4',output('Live','sound'),dir/'Pilot-mix.mp4','校样',1290,510)
    else:master(o.title)
