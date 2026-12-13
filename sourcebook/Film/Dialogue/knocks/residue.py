from locate import *
def compare():
    sr=8000; n=256;step=64
    f=audio(F,sr).mean(1)
    e=audio(E,sr,length=452).mean(1)
    out=[]
    for sec in range(118,428,10):
        t=np.arange(sec*sr,(sec+10)*sr)
        x=f[t];y=np.interp(t+sr*(1.862+(t/sr-165)*.00262/207),np.arange(len(e)),e).astype('f')
        fx=abs(stft(x,n,step))
        ex=ndimage.maximum_filter(abs(stft(y,n,step)),size=(3,3))
        for low,high in [(120,3800),(440,1400),(1400,3600)]:
            sl=slice(round(low*n/sr),round(high*n/sr))
            # Retain only spectral energy absent in the corresponding E passage.
            residue=np.maximum(fx[:,sl]-ex[:,sl]*1.3,0)
            v=np.linalg.norm(residue,axis=1)
            ids=signal.find_peaks(v,distance=.12*sr/step)[0]
            out.extend((float(v[i]),round(sec+(i*step+n/2)/sr,4),low) for i in ids)
    for low in [120,440,1400]:
        seq=sorted((v,t) for v,t,l in out if l==low)[::-1]
        for start,stop in [(118,227),(227,252),(252,300),(300,406),(406,428)]:
            sub=[(v,t) for v,t in seq if start<t<stop][:12]
            print(low,start,stop,' '.join(f'{t:.3f}/{v:.1f}' for v,t in sub))
if __name__=='__main__':compare()
