"""Validate the absolute cut mapping and all PTS with the local film sources."""
import hashlib,json,subprocess,sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'look'))
from core import data

shots=[
 ('pen',3420,3630,'W',[3484,3610]),
 ('stage',22138,22369,'YR',[22315]),
 ('hand',25990,26117,'BG',[26005,26049,26079]),
 ('walk',26117,26278,'BG',[26120,26188,26246,26275])
]
poses=data('edition/poses')
report=[]
for name,a,b,who,samples in shots:
    path=here/f'rig-{name}.mp4'
    q=json.loads(subprocess.check_output(['ffprobe','-v','error','-threads','2','-show_frames','-show_entries','frame=pts:stream=codec_type,width,height,r_frame_rate,avg_frame_rate,codec_name,time_base,nb_frames,pix_fmt,color_space','-of','json',str(path)]))
    assert len(q['streams'])==1
    v=q['streams'][0]
    assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['color_space'])==('h264',1920,1080,'yuv420p','bt709')
    assert v['avg_frame_rate']==v['r_frame_rate']=='60/1'
    assert len(q['frames'])==int(v['nb_frames'])==b-a
    assert all(Fraction(v['time_base'])*p['pts']==Fraction(i,60) for i,p in enumerate(q['frames']))
    cameras=[]
    for w in who:
        indices=np.searchsorted(poses[w+'_f'],np.arange(a,b))
        assert np.array_equal(poses[w+'_f'][indices],np.arange(a,b))
        assert np.isfinite(poses[w+'_q'][indices]).all()
        cameras.append(poses[w+'_cam'][indices])
    assert all(np.array_equal(c,cameras[0]) for c in cameras)
    if name=='pen':
        m=data('pad/fold/B')
        assert np.all(m['show_pen'][a:b]) and np.all(m['show_paper'][a:b])
        assert m['ink_end'][a]==578 and m['ink_end'][b-1]==1132
    expression='+'.join(f'eq(n,{k-a})' for k in samples)
    raw=subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',str(path),'-vf',f"select='{expression}'",'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    frames=np.frombuffer(raw,dtype='u1').reshape(len(samples),1080,1920,3)
    sampleMAE={}
    for f,img in zip(samples,frames):
        reference=np.array(Image.open(here/f'rig-{f}.png'),dtype='i2')
        mae=float(np.abs(reference-img).mean())
        assert mae<5.5
        sampleMAE[f]=round(mae,3)
    report.append(dict(file=path.name,inclusive_first=a,exclusive_end=b,number_of_frames=b-a,decoded_CFR60=True,actors=list(who),metadata=v,verified_frame_MAE_rgb8=sampleMAE,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    print(path.name,a,b,b-a,sampleMAE,flush=True)
(here/'verified.json').write_text(json.dumps(report,indent=2),'utf8')
print('verified',sum(d['number_of_frames'] for d in report),'frames',sum(d['bytes'] for d in report),'bytes')
