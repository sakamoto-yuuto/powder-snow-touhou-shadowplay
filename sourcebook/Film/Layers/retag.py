"""Normalize stream metadata without recompressing pictures. Idempotent for pre-tagged VUI."""
from unit import *
def tag(ed):
    dst=output(ed,'plate')
    w,h,n,v=props(ed)
    data=json.loads(dbfile(dst).read_text('utf8'))
    assert existing(dst,frames=n,width=w)
    s=quickvideo(dst,w,n,'yuv420p')
    if all(s.get(k)=='bt709'for k in ('color_space','color_transfer','color_primaries')):
        journal('flags OK',ed);return
    file=CACHE/ed/'tagged.mp4'
    space(file.parent,2.2+dst.stat().st_size/1e9)
    run('ffmpeg','-nostdin','-loglevel','error','-xerror','-y','-i',dst,'-map','0:v:0','-an','-c','copy',
        '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
        '-video_track_timescale','60000','-movflags','+faststart',file)
    news=quickvideo(file,w,n,'yuv420p')
    assert all(news.get(k)=='bt709'for k in ('color_space','color_transfer','color_primaries'))
    def frame_hash(p):
        # Hash all compressed slice payloads after extracting VCL (type 1 and 5) from H.264.
        return sp.check_output(['ffmpeg','-loglevel','error','-nostdin','-xerror','-i',str(p),'-c:v','copy',
             '-bsf:v','h264_mp4toannexb,filter_units=pass_types=1|5','-map','0:v','-an','-f','hash','-hash','sha256','-']).decode().strip()
    payload=frame_hash(dst)
    assert payload==frame_hash(file)
    assert data['sha256']==sha(dst)
    os.replace(file,dst)
    record(dst,frames=n,width=w,stream=news,rolls=data['rolls'],original_vui=data['sha256'],slice_hash=payload)
    journal('normalized BT.709',dst,sha(dst),'all VCL packets identical',payload)
if __name__=='__main__':tag(sys.argv[1])
