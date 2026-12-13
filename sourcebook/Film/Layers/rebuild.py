"""Fresh build in one new workspace/Edits/Rebuild-... folder. No old files reused."""
from unit import *
from assemble import compose,mux,master,dest
from retag import tag
from sound import install
import re
def shot(ed,a,b):
    folder=ASSETS/ed;folder.mkdir()
    w,h,n,_=props(ed);count=b-a
    pic=output(ed,'plate');ink=output(ed,'type')
    song=folder/'03-Sound.wav'
    final=folder/'Preview.mp4'
    visual=ASSETS/'Work';visual.mkdir()
    trial=visual/'raw.mp4'
    launch('negative.py',['--take',ed,a,b,trial],visual/'scene.log')
    quickvideo(trial,w,count,'yuv420p')
    run('ffmpeg','-loglevel','error','-nostdin','-xerror','-i',trial,'-map','0:v:0','-an','-c:v','copy','-bsf:v',
        'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
        '-video_track_timescale','60000','-movflags','+faststart',pic)
    pv=quickvideo(pic,w,count,'yuv420p');assert pv['color_space']=='bt709'
    record(pic,width=w,frames=count,start=a,end=b,stream=pv)
    launch('ink.py',[ed,'--first',a,'--last',b,'--picture',pic,'--slice-picture','--out',ink],visual/'ink.log')
    quickvideo(ink,w,count,'argb')
    music=ROOT/('Dialogue/ear_audio/TV-repaired.wav' if ed=='TV' else 'render/song.m4a')
    # The projection clock is 800 stereo samples per frame, zero pad only the very end of a source.
    run('ffmpeg','-v','error','-nostdin','-xerror','-threads','1','-i',music,'-map','0:a:0','-vn',
        '-af',f'atrim=start_sample={a*800}:end_sample={b*800},asetpts=N/SR/TB,apad=whole_len={count*800}',
        '-c:a','pcm_f32le','-ar','48000','-ac','2',song)
    audio,=probe(song);assert abs(float(audio['duration'])-count/60)<.000002
    record(song,stream=audio,frames=count,first=a)
    t=visual/'composite.mp4'
    compose(pic,ink,0,count,t,threads=4)
    mux(t,song,final,f'{ed}  {a}–{b-1}',compress=True)
    record(final,width=w,frames=count,first=a,streams=probe(final))
    for f in [trial,t]:
        assert f.resolve().parent==visual and f.is_file()and not f.is_symlink()
        f.unlink()
    return [pic,ink,song,final]
def verify_shot(ed,a,b):
    from audit import frames
    from edit import checker,over
    import cv2,numpy as np
    w,h,n,_=props(ed);count=b-a
    folder=ASSETS/ed
    paths=[folder/x for x in ['01-Picture.mp4','02-Type.mov','03-Sound.wav','Preview.mp4']]
    for p in paths:assert existing(p,frames=count)
    pic,ink,song,final=paths
    sv,=probe(song);pv,av=probe(final)
    assert int(pv['nb_frames'])==count and av['codec_type']=='audio'and sv['codec_name']=='pcm_f32le'
    ids=sorted({0,count//5,count//2,4*count//5,count-1})
    streams=[frames(p,ids,t,w,h)for p,t in [(pic,False),(ink,True),(final,False)]]
    rows=[];errors=[]
    def small(img):return cv2.resize(img,(384,216),interpolation=cv2.INTER_AREA)
    for f,(plate,ty,mix)in zip(ids,zip(*streams,strict=True)):
        expected=over(plate,ty);diff=float(cv2.absdiff(mix,expected).mean())
        rows.append(np.hstack([small(plate),small(over(checker(w,h),ty)),small(mix)]))
        errors.append([int(f+a),round(diff,6)])
    for stream in streams:assert next(stream,None)is None
    assert len(rows)==len(ids)
    assert max(x[1]for x in errors)<3.5
    assert cv2.imwrite(str(folder/'Proof.jpg'),np.vstack(rows)[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,96])
    run('ffmpeg','-v','error','-xerror','-nostdin','-threads','2','-i',final,'-f','null','-')
    write(folder/'Proof.json',dict(first=a,endExclusive=b,edition=ed,samples=errors,sha=sha(final),frames=count))
    journal('shot checked',ed,a,b,errors,folder)
def runall(ed):
    from negative import build
    install(ed);build(ed);tag(ed)
    f=output(ed,'type')
    launch('ink.py',[ed],ASSETS/'print-title.log')
    master(ed)
    return [output(ed,'plate'),f,output(ed,'sound'),dest(ed)]
def verify_film(ed):
    import audit
    audit.PROOF=ASSETS/'Checks';audit.PROOF.mkdir(exist_ok=True)
    audit.alpha(ed);audit.check(ed)
    journal('whole reprint checked',ed,dest(ed))
def main(action,ed,a,k):
    parent=Path('workspace/Edits')
    assert parent.resolve()==parent and ed in EDITIONS and ASSETS.parent==parent
    assert re.fullmatch(r'Rebuild-[A-Za-z][A-Za-z0-9_-]{0,44}',ASSETS.name)and ASSETS.resolve()==ASSETS
    config=ASSETS/'Job.json';b=a+k
    if action=='Verify':
        data=json.loads(config.read_text('utf8'))
        assert data['edition']==ed and data['mode'] in ('Shot','Film')and Path(data['work'])==ASSETS
        a,b=data['start'],data['end'];w,h,n,_=props(ed)
        assert 0<=a<b<=n and (data['mode']=='Shot' or (a,b)==(0,n))
        if data['mode']=='Shot':
            exact=[ASSETS/ed/x for x in ('01-Picture.mp4','02-Type.mov','03-Sound.wav','Preview.mp4')]
        else:
            exact=[output(ed,'plate'),output(ed,'type'),output(ed,'sound'),dest(ed)]
        assert data.get('finished')and data.get('files'), 'Build did not finish. Check the job logs before verifying.'
        assert set(data['files'])==set(str(p.relative_to(ASSETS))for p in exact)
        for p in exact:
            assert p.resolve()==p and p.is_file() and not p.is_symlink()
            assert data['files'][str(p.relative_to(ASSETS))]==json.loads(dbfile(p).read_text('utf8'))['sha256']
        if data['mode']=='Shot':verify_shot(ed,a,b)
        else:verify_film(ed)
        return
    assert action in ('Shot','Film')
    w,h,n,_=props(ed)
    if action=='Film':a,b=0,n
    assert 0<=a<b<=n and (action=='Film'or k<=1800)
    space(parent,(30 if w==3840 else 14)if action=='Film' else 4+(b-a)*(.003 if w==3840 else .001))
    ASSETS.mkdir(exist_ok=False)
    setup=dict(mode=action,edition=ed,start=a,end=b,rate=60,started=time.strftime('%FT%T%z'),work=str(ASSETS))
    write(config,setup);journal('fresh build',setup)
    if action=='Shot':files=shot(ed,a,b);verify_shot(ed,a,b)
    else:files=runall(ed);verify_film(ed)
    write(config,setup|dict(files={str(p.relative_to(ASSETS)):sha(p)for p in files},finished=time.strftime('%FT%T%z')))
    journal('reconstruction verified',config)
if __name__=='__main__':main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
