from locate import *
def top_match(x,q,sr,k=6,minsep=.3,require_amp=None):
    scores=signal.correlate(x,q,mode='valid')
    nr=np.cumsum(np.r_[0.,x.astype('f8')**2])
    power=nr[len(q):]-nr[:-len(q)]
    score=scores/(np.sqrt(np.maximum(power,1e-12))*np.linalg.norm(q)+1e-9)
    if require_amp is not None:
        score[power<require_amp*np.linalg.norm(q)**2]=-1
    ids=signal.find_peaks(score,distance=round(sr*minsep),height=.01)[0]
    ids=ids[np.argsort(score[ids])[-k:]][::-1]
    return ' '.join(f'{i/sr:.5f}/{score[i]:.3f}' for i in ids)
def band(a,sr,lo=340,hi=2900):
    return signal.sosfiltfilt(signal.butter(4,[lo,hi],btype='bandpass',fs=sr,output='sos'),a).astype('f')
if __name__=='__main__':
    sr=8000
    f=audio(F,sr)
    e=audio(E,sr,length=452)
    fm=band(f.mean(1),sr)
    em=band(e.mean(1),sr)
    for t in [167.425,167.620,167.815]:
        st=round(t*sr)-16
        q=fm[st:st+160]
        print('F',t,top_match(fm,q,sr,9,.05,.23))
        print('E',t,top_match(em,q,sr,4,.05,.23))
    for diff in [False,True]:
        x=band(np.diff(f,axis=1).ravel() if diff else f.mean(1),sr,110,3300)
        y=band(np.diff(e,axis=1).ravel() if diff else e.mean(1),sr,110,3300)
        for t in [165,245,317,372]:
            q=x[t*sr:(t+5)*sr]
            print(t,'diff' if diff else 'mono',top_match(y,q,sr,3,1))
