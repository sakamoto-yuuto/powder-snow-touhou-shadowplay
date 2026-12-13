"""Inspect the delivered bitstream and build a contact sheet via FFmpeg only."""
from pathlib import Path
from fractions import Fraction
import hashlib, json, subprocess, os, sys
import numpy as np

base=Path(__file__).resolve().parent
clip=base/'Touya.mp4'
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def status(s):
    print(s,flush=True)
status(f'validator PID {os.getpid()}')
probe=['ffprobe','-v','error','-threads','2','-show_streams','-show_format','-show_frames',
       '-show_entries','frame=best_effort_timestamp,pict_type:stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,r_frame_rate,time_base,nb_frames,color_space,color_transfer,color_primaries,color_range:format=duration,size',
       '-of','json',str(clip)]
metadata=json.loads(subprocess.check_output(probe))
assert len(metadata['streams'])==1
s=metadata['streams'][0]
assert (s['codec_type'],s['codec_name'],s['width'],s['height'],s['pix_fmt'])==('video','h264',1920,1080,'yuv420p')
assert s['color_space']==s['color_transfer']==s['color_primaries']=='bt709'
assert s['color_range']=='tv'
assert s['avg_frame_rate']==s['r_frame_rate']=='60/1'
assert int(s['nb_frames'])==len(metadata['frames'])==480
assert float(metadata['format']['duration'])==8.0
times=[f['best_effort_timestamp']*Fraction(s['time_base']) for f in metadata.pop('frames')]
assert all(t==Fraction(i,60) for i,t in enumerate(times))
status('480 PTS, all n/60. Single H.264 video stream, BT.709 limited range.')
w,h=s['width'],s['height']
stride=w*h*3//2
proc=subprocess.Popen(['ffmpeg','-hide_banner','-nostdin','-xerror','-err_detect','explode','-v','error',
                '-threads','2','-i',str(clip),'-an','-threads','1','-fps_mode','passthrough',
                '-pix_fmt','yuv420p','-f','rawvideo','-'],stdout=subprocess.PIPE)
status(f'decoder PID {proc.pid}')
records=[]
last=None
try:
    for i in range(480):
        block=proc.stdout.read(stride)
        assert len(block)==stride,(i,len(block))
        y=np.frombuffer(block,dtype=np.uint8,count=w*h).reshape(h,w)
        diff=float(np.abs(y.astype('i2')-last).mean()) if i else 0.
        last=y.astype('i2')
        mask=y<170
        x0,x1=np.flatnonzero(mask.any(axis=0))[[0,-1]].tolist()
        y0,y1=np.flatnonzero(mask.any(axis=1))[[0,-1]].tolist()
        assert y.std()>5.0 and mask.mean()>.003
        if i>=126:assert x0>320 and x1<1900 and y0>30,(i,x0,x1,y0)
        records.append({'frame':i,'sha256':hashlib.sha256(block).hexdigest(),'mae':round(diff,5),
                        'ink_pct':round(float(mask.mean()*100),3),'bounds':[x0,y0,x1,y1]})
    assert proc.stdout.read(1)==b''
finally:
    proc.stdout.close()
    code=proc.wait()
assert code==0
assert len(set(a['sha256'] for a in records))==480
segments={}
for lo,hi in [(0,121),(122,220),(221,306),(307,355),(356,415),(416,479)]:
    sl=records[lo:hi+1]
    k=f'{lo}-{hi}'
    b=np.asarray([a['bounds'] for a in sl])
    peak=max(sl,key=lambda x:x['mae'])
    segments[k]={'min_x':int(b[:,0].min()),'min_y':int(b[:,1].min()),'max_x':int(b[:,2].max()),
                 'largest_step':peak['frame'],'max_mae':peak['mae'],'median_mae':round(float(np.median([a['mae'] for a in sl])),4)}
    status([k,segments[k]])
assert max(a['mae'] for a in records)<25.
frames=[0,76,126,182,241,339,385,479]
select='+'.join(f'eq(n\\,{i})' for i in frames)
sheet=base/'Touya-contact.png'
subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-xerror','-threads','2','-filter_threads','2','-i',str(clip),
               '-vf',f'select={select},scale=640:360:flags=lanczos,tile=4x2:nb_frames=8,format=rgb24',
               '-frames:v','1','-update','1','-threads','2',str(sheet)],check=True)
assert sheet.stat().st_size>20000
metadata.update(clip=clip.name,sha256=digest(clip),all_pts_exact=True,all_decoded_unique=True,segments=segments,
               contact=sheet.name,contact_frames=frames,frame_audit=records)
(base/'verification.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=1),encoding='utf-8')
status('PASS '+metadata['sha256']+' '+str(clip.stat().st_size)+' bytes')
