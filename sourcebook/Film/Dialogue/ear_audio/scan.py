from common import *
S=12000
def whiten(x):
    xx=sg.resample_poly(x,1,4)
    n=768; k=dict(fs=S,nperseg=n,noverlap=n-144)
    f,t,y=sg.stft(xx,**k)
    z=gaussian_filter(abs(y),(3,9))
    mask=np.minimum(1.,np.minimum(f/180,(5200/np.maximum(f,50))**6))[:,None]
    q=y*mask.astype(np.float32)/(z+.00010)**.93
    return sg.istft(q,**k)[1]
def search(y,q0,d,qsource=None):
    a=round(q0*S);b=a+round(d*S)
    q=(qsource if qsource is not None else y)[a:b]
    q=q/(np.linalg.norm(q)+1.e-12)
    c=sg.oaconvolve(y,q[::-1],mode='valid')
    n=len(q)
    den=uniform_filter1d(y*y,size=n)[n//2:n//2+len(c)]
    c/=np.sqrt(n*den+1e-8)
    p=sg.find_peaks(abs(c),distance=S*.08)[0]
    p=p[np.argsort(abs(c[p]))[::-1]][:12]
    out=[(round(float(i/S),5),round(float(c[i]),4)) for i in p]
    return out
if __name__=='__main__':
    results={}
    for mode in ('mid','side'):
        y=whiten(np.float32(.5)*(F[:,0]+(1 if mode=='mid' else -1)*F[:,1]))
        np.save(TMP/f'white-{mode}.npy',y)
        for t,d in [(167.35,.60),(167.36,.16),(167.56,.16),(167.76,.16),(167.40,.07),(167.6,.07),(167.8,.07)]:
            out=search(y,t,d)
            results[f'{mode} {t} {d}']=out
            print(mode,t,d,out[:7])
        note(f'{mode} 12k 白化匹配扫描完成，缓存 white-{mode}.npy。下一步判读相同间距序列。')
    (ROOT/'matches.json').write_text(json.dumps(results,indent=2))
