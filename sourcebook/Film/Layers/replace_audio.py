"""One local audio file plus an existing 60 Hz picture. The supplied picture is copied packet for packet."""
from unit import *
from assemble import dest,NAMES,mux,audiohash,audiofile
import uuid,argparse,tempfile
def video_hash(p):
    return sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(p),'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-']).decode().strip().split('=')[-1]
def source(ed,plate):
    if plate:return output(ed,'plate')
    for p in [dest(ed),ROOT/'out'/(NAMES[ed]+'.mp4')]:
        if p.is_file()and dbfile(p).is_file():
            d=json.loads(dbfile(p).read_text('utf8'))
            if d.get('picture')==json.loads(dbfile(output(ed,'plate')).read_text('utf8'))['sha256'] and d.get('bytes')==p.stat().st_size:return p
    raise ValueError('新版成片尚未就绪，请等待合成完成。')
def validate(track,n):
    if not track.is_file()or track.suffix.lower()not in ('.wav','.m4a','.mp3','.flac','.mp4','.mov','.mkv','.flv','.ogg','.opus','.aif','.aiff'):
        raise ValueError('请选择一个本机 WAV、FLAC、M4A 或含音轨的本地视频文件。')
    audio=next((s for s in probe(track)if s['codec_type']=='audio'),None)
    if audio is None:raise ValueError('没有找到音轨。')
    if 'duration'not in audio:raise ValueError('音轨没有有效时长。请先在剪辑软件中导出对齐的 WAV。')
    delta=float(audio['duration'])-n/60
    if abs(delta)>.0330:raise ValueError(f'声轨为 {float(audio["duration"]):.3f} 秒，画面为 {n/60:.3f} 秒，请先在工程里对齐时间。')
    return audio
def swap(ed,track,output_dir,plate=False):
    w,h,n,_=props(ed);audio=validate(track,n)
    video=source(ed,plate)
    vs=probe(video)[0];assert vs['width']==w and int(vs['nb_frames'])==n
    copied=audio['codec_name']=='aac' and int(audio['sample_rate'])==48000 and audio.get('channels')==2 and abs(float(audio.get('start_time',0)))<.0005 and track.suffix.lower()in ('.m4a','.mov','.mp4')
    folder=output_dir/(time.strftime('%Y%m%d-%H%M%S')+'-'+ed+'-Sound-'+uuid.uuid4().hex[:10])
    folder.mkdir(parents=True)
    space(folder,2.5+video.stat().st_size/1e9)
    final=folder/(NAMES[ed]+('-Clean'if plate else'')+'-Audio.mp4')
    journal('换声',ed,'mode','copy AAC' if copied else 'AAC 320k','video copy',video,'to',final)
    mux(video,track,final,'原画换声',compress=not copied)
    hs=video_hash(video)
    assert hs==video_hash(final)
    data=audiohash(final)
    if copied:assert data==audiohash(track)
    record(final,width=w,frames=n,source_video=video.name,video_payload=hs,source_sound=track.name,audio_payload=data,audio_mode='copy' if copied else 'encode')
    journal('已验证全部视频包一致',hs,final)
    return final
def smoke():
    base=CACHE/'audio-check';base.mkdir(exist_ok=True)
    try:validate(output('TV','sound'),props('Live')[2])
    except ValueError as e:journal('正确拒绝错版音轨',e)
    else:raise AssertionError('Mismatched TV to Live')
    with tempfile.TemporaryDirectory(dir=base)as d:
        p=swap('Live',output('Live','sound'),Path(d),False)
        assert audiohash(p)==audiohash(audiofile('Live'))
        assert len(probe(p))==2
        run('ffmpeg','-xerror','-v','error','-i',p,'-vn','-f','null','-')
        write(HERE/'evidence/replace-audio.json',json.loads(dbfile(p).read_text('utf8')))
    journal('full lossless swap verified, only the ephemeral test copy removed')
if __name__=='__main__':
    x=argparse.ArgumentParser()
    x.add_argument('edition',choices=EDITIONS)
    x.add_argument('audio',type=Path,nargs='?')
    x.add_argument('--plate',action='store_true')
    x.add_argument('--test',action='store_true')
    x.add_argument('--reveal',action='store_true')
    o=x.parse_args()
    if o.test:smoke()
    else:
        try:
            if not o.audio:raise ValueError('请把对齐画面的本地音轨拖到这个入口上。')
            if str(o.audio).startswith(('//',chr(92)*2)):raise ValueError('请选择本机文件。')
            p=swap(o.edition,o.audio.resolve(),ASSETS/'Edits',o.plate)
            if o.reveal:os.startfile(str(p.parent))
        except (ValueError,FileNotFoundError,sp.CalledProcessError)as e:
            print(e)
            sys.exit(2)
