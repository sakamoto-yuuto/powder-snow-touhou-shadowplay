"""Check a fresh build against the released native animation and decoded MP4."""
import sys,hashlib,json,datetime
from pathlib import Path
import numpy as np
import cv2
root=Path(__file__).resolve().parent
out=root/'evidence'
def read(key):
    return json.loads((out/key).read_text(encoding='utf-8-sig'))
def verify(tag):
    assert tag.isalnum()
    native={}
    for t in ['Encore',tag]:
        a=read(t+'-native.json')
        p=root/'library'/a['file']
        assert a['sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
        assert a['invalid']==0
        native[t]=a
    def core(d):return {k:v for k,v in d.items()if k not in ('file','sha256','bytes')}
    assert core(native[tag])==core(native['Encore'])
    with np.load(root/'score/Encore.npz')as a,np.load(root/'score'/(tag+'.npz'))as b:
        assert set(a.files)==set(b.files)
        motion={}
        for k in a.files:
            x,y=a[k],b[k]
            assert x.dtype==y.dtype and x.shape==y.shape and len(x)==6120 and np.isfinite(y).all()
            motion[k]=[x.size,float(np.max(np.abs(x-y))),bool(x.tobytes()==y.tobytes())]
        assert max(x[1]for x in motion.values())<0.00001
    fg=read(tag+'Excerpt-check.json')
    short=root/'proof'/(tag+'Excerpt.mp4')
    assert fg['frames']==120 and fg['sha256']==hashlib.sha256(short.read_bytes()).hexdigest()
    def stream(p):
        return cv2.VideoCapture(str(p), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 2])
    a,b=stream(root/'out/Encore.mp4'),stream(short)
    assert a.get(cv2.CAP_PROP_FRAME_COUNT)==6120 and b.get(cv2.CAP_PROP_FRAME_COUNT)==120
    assert a.set(cv2.CAP_PROP_POS_FRAMES,1680)
    measures=[]
    try:
        for f in range(1680,1800):
            ok,x=a.read(); success,y=b.read()
            assert ok and success and x.shape==y.shape==(1080,1920,3)
            measures.append([f,float(cv2.absdiff(x,y).mean()),float(cv2.PSNR(x,y))])
    finally:
        a.release();b.release()
    M=np.array(measures)
    v={'generated':datetime.datetime.now().astimezone().isoformat(),'source':'Encore | SS4','test':tag+'Excerpt | SS2','verification':'Compare full native animation tables and the same 120 decoded 1080p frames. Different oversampling and GOP boundaries. Container sizes and names are not required to match.','native':native,'summary':{'arrays':len(motion),'entries':sum(q[0] for q in motion.values()),'max_error':max(q[1]for q in motion.values()),'bit_exact_arrays':sum(q[2]for q in motion.values()),'count':len(measures),'mean_rgb_abs':float(M[:,1].mean()),'worst_abs':float(M[:,1].max()),'mean_psnr_db':float(M[:,2].mean()),'worst_psnr_db':float(M[:,2].min()),'worst_frame':int(M[np.argmin(M[:,2]),0])},'motion':motion,'pictures':measures}
    (out/(tag+'-repeat.json')).write_text(json.dumps(v,indent=1),encoding='utf-8')
    print(v['summary'],flush=True)
    assert v['summary']['worst_psnr_db']>29.5
if __name__=='__main__':
    verify(sys.argv[1])
