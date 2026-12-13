"""Local vocal assist, preserves 0 in the viewer-supplied TV cut. No network."""
from pathlib import Path
import sys,hashlib,subprocess as sp,os,datetime,random,time
HOME=Path(__file__).resolve().parent
ROOT=HOME.parents[1]
def log(*args):
    line=datetime.datetime.now().astimezone().isoformat(timespec='seconds')+'  WARD  '+' '.join(map(str,args))
    for p in (HOME,ROOT):
        with open(p/'HANDOFF.md','a',encoding='utf8') as f:print(line,file=f)
    print(line,flush=True)
source=Path('inputs/telecast.flv')
def sha(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p,sr=48000,duration=121):
    import numpy as np
    f=['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',str(p)]
    if duration:f+=['-t',str(duration)]
    return np.frombuffer(sp.check_output(f+['-vn','-ac','2','-ar',str(sr),'-f','f32le','pipe:1']),dtype='<f4').copy().reshape(-1,2)
def main():
    import torch
    import numpy as np
    from demucs.states import load_model
    from demucs.apply import apply_model
    from scipy.signal import resample_poly
    from scipy.io import wavfile
    st=time.perf_counter()
    torch.set_num_threads(3);torch.set_num_interop_threads(1)
    torch.manual_seed(12176);random.seed(12176)
    repo=Path.home()/'.cache/torch/hub/checkpoints/955717e8-8726e21a.th'
    assert sha(repo)=='8726e21a993978c7ba086d3872e7608d7d5bfca646ca4aca459ffda844faa8b4'
    assert sha(source)=='5c5f7e324f0c312b086a17df4ea0219936e3a3680bbcbb0ced6cb960e67aa33a'
    model=load_model(repo).cpu().eval()
    assert model.samplerate==44100
    ii=model.sources.index('vocals')
    audio=read(source,44100)
    x=torch.from_numpy(audio.T.copy())
    ref=x.mean(dim=0)
    mean=ref.mean();sigma=ref.std()
    x=(x-mean)/sigma
    log('PID',os.getpid(),'3 CPU threads',torch.__version__,'CUDA',torch.cuda.is_available(),'input TV',len(audio),sigma.item(),'HTDemucs',model.samplerate)
    vs=[]
    for i,shift in enumerate([0,9973,16863]):
        p=HOME/f'vocal{i}.wav'
        if p.exists():
            sr,y=wavfile.read(p)
            assert y.shape==(48000*121,2) and sr==48000
            vs.append(y)
            continue
        def progress(d):
            if d.get('state')=='end' and d.get('segment_offset',0)%2==0:
                print(i,d.get('segment_offset'),round(time.perf_counter()-st,1),flush=True)
        with torch.inference_mode():
            v=apply_model(model,torch.nn.functional.pad(x,(shift,0))[None],device='cpu',shifts=0,split=True,overlap=.34,transition_power=1.65,num_workers=0,callback=progress)
            y=(v[0,ii,:,shift:]*sigma).t().contiguous().numpy()
        b=resample_poly(y,160,147,axis=0).astype('f4')
        assert b.shape==(48000*121,2) and np.isfinite(b).all()
        wavfile.write(p,48000,b)
        vs.append(b)
        log('pass',i,'seconds',round(time.perf_counter()-st,1),p,sha(p),'peak',np.abs(b).max())
        del v,y
    y=np.mean(vs,axis=0)
    wavfile.write(HOME/'voices.wav',48000,y)
    log('Demucs complete. F timing 121s',sha(HOME/'voices.wav'),'peak',np.abs(y).max(),round(time.perf_counter()-st,1),'s CPU')
if __name__=='__main__':main()
