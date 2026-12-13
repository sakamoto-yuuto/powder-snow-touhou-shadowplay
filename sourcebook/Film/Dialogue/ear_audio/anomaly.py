"""Screen common-music span for other extra transients without editing it."""
from common import *
from scipy.ndimage import gaussian_filter1d
S=12000
def power(x):
    a=sg.resample_poly(x.mean(1),1,4)
    freq,t,y=sg.stft(a,fs=S,nperseg=288,noverlap=240)
    i=(freq>=180)&(freq<=4500)
    return t,abs(y[i])**2
def check(a):
    span=6
    x=F[round(a*R):round((a+span)*R)]
    y=match_e(a,span)
    t,X=power(x)
    _,Y=power(y)
    p=np.sqrt(np.maximum(X,1e-13))
    q=np.sqrt(gaussian_filter(Y,(.65,1.5))+1e-11)
    ratio=np.sqrt(uniform_filter1d(X.sum(0),size=21)/np.maximum(1e-10,uniform_filter1d(Y.sum(0),size=21)))
    gain=gaussian_filter1d(np.clip(median_filter(ratio,201),.08,.7),40)
    count=np.sum((p>2*q*gain[None]+.001),axis=0)
    extra=np.maximum(p-1.8*q*gain[None]-.0002,0)
    excess=np.sqrt(np.sum(extra**2,axis=0))
    z=excess*(1+np.minimum(count,30)/40.)
    k=(t>=.64)&(t<4.64)
    return np.column_stack([t[k]+a,z[k],count[k],excess[k]])
def scan():
    T=np.vstack([check(a) for a in np.arange(130.,428.,4)])
    T=T[(T[:,0]>=130.7)&(T[:,0]<=428.36)]
    v=T[:,1]
    p=sg.find_peaks(v,distance=25)[0]
    p=p[np.argsort(-v[p])]
    labels=[]
    known=[(167.37,167.92,'A'),(374.31,374.86,'B'),(198.15,198.82,'cry'),(200.0,200.80,'cry'),(226.41,239.,'applause/speech'),(246.0,248.91,'speech'),(259.99,261.70,'speech'),(273.90,277.25,'breath'),(405.20,420.35,'speech')]
    for j in p:
        t,q,n,v=T[j]
        label=next((k for a,b,k in known if a<=t<b),'review')
        labels.append((t,q,n,v,label))
    out='seconds\tweighted_extra\textra_bins\textra_power\tcontext\n'+''.join(f'{t:.5f}\t{q:.6f}\t{n:.0f}\t{v:.6f}\t{label}\n' for t,q,n,v,label in labels[:100])
    (ROOT/'outliers.tsv').write_text(out)
    print(out[:1150])
    rev=[(round(float(t),3),round(float(q),4)) for t,q,n,v,k in labels if k=='review'][:25]
    print('Review candidates:',rev)
    note('130.7–428.36 主歌段额外瞬态扫查完成，最高100个写入 outliers.tsv。下一步抽听已知区外的异常峰。')
if __name__=='__main__': scan()
