"""Fix just six contaminated mid-channel transients in an otherwise unchanged float32 master."""
from fit import *
import hashlib
import random
from scipy.ndimage import map_coordinates
P=np.array([8035200.,8044485.784,8053817.201,17968320.191,17977606.341,17986936.605])
P0=-.05
N=round(.20*R)
TP=P0+np.arange(N)/R
def shifted(x,p,n):
    return map_coordinates(x,[np.arange(n,dtype='float64')+p],order=5)
def residuals():
    out=[]
    for i,t0 in enumerate(CUES):
        xhat=response(t0)
        delta=xhat[:,0]-xhat[:,1]
        for k in P[3*i:3*i+3]:
            out.append(shifted(delta,k-(t0-.6)*R+P0*R,N))
    return np.array(out).T
def lowpass(x,f):
    return sg.sosfiltfilt(sg.butter(5,f,fs=R,btype='lowpass',output='sos'),x,axis=0)
def corrections(method,delta):
    low=lowpass(delta,123.)
    # The three quieter passages provide the clearest estimate of the shared low tail.
    low_shared=.8*low[:,:3].mean(1)+.2*low.mean(1)
    main=lowpass(delta,2810.)-low
    mid=lowpass(delta,4600.)-lowpass(delta,2810.)
    core=mix(TP,.012,.025)*mix(TP,.083,.056)
    bass=mix(TP,.009,.026)*mix(TP,.103,.078)
    transient=mix(TP,.019,.026)*mix(TP,.051,.036)
    if method=='model':
        out=main*core[:,None]+low_shared[:,None]*bass[:,None]+mid*transient[:,None]
    elif method=='template':
        # Diagnostic control: shared noise subtraction, with no per-tap music replacement.
        out=main.mean(1)[:,None]*core[:,None]+low_shared[:,None]*bass[:,None]+mid.mean(1)[:,None]*transient[:,None]
        out=np.repeat(out,6,axis=1)
    elif method=='original':
        return np.zeros_like(delta)
    else:
        raise ValueError(method)
    return out
def master(method,delta):
    corr=corrections(method,delta)
    y=F.copy()
    intervals=[]
    for j,p in enumerate(P):
        n1=int(np.floor(p+.009*R))
        n2=int(np.ceil(p+.103*R))
        z=shifted(corr[:,j],n1-p-P0*R,n2-n1)
        y[n1:n2]-=np.float32(z)[:,None]
        intervals.append([n1,n2])
    return y,intervals
def blind(delta,seed):
    choices=['original','model','template']
    rng=random.Random(seed)
    pairs=[rng.sample(choices,len(choices)) for _ in CUES]
    lut={}
    for v in choices:
        y,intervals=master(v,delta)
        for j,t0 in enumerate(CUES):
            idx=round((t0-1.5)*R)
            lut[j,v]=np.array(y[idx:idx+int(3.6*R)])
    for j,t0 in enumerate(CUES):
        x=np.concatenate([np.vstack((lut[j,v],np.zeros((round(.42*R),2),'f'))) for v in pairs[j]])
        wavfile.write(TMP/f'blind{j}.wav',R,np.float32(x))
    (TMP/'blind-key.json').write_text(json.dumps(pairs))
    note('盲听素材已生成，临时 blind0.wav、blind1.wav 每段三次，顺序未揭示。下一步分别记判断后揭盲。')
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--blind',action='store_true')
    p.add_argument('--seed',type=int,default=67)
    aa=p.parse_args()
    delta=residuals()
    if aa.blind:
        blind(delta,aa.seed)
    else:
        y,windows=master('model',delta)
        out=ROOT/'TV-repaired.wav'
        wavfile.write(out,R,y)
        sha=hashlib.file_digest(out.open('rb'),'sha256').hexdigest()
        note(f'输出 {out.name}，{len(y)} 帧，SHA256 {sha}。下一步 verify.py 独立读回。')
