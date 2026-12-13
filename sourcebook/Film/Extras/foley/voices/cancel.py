"""Local music-reference rejection, F audio timeline in seconds, mono PCM 48k.
Windowed FFT, common stereo clock, side-chain level control and robust, causal-source-independent IR fit.
"""
from match import *
from scipy.ndimage import median_filter, gaussian_filter, gaussian_filter1d, uniform_filter
N=4096
H=480
B=1025   # keep up to 12k
HZ=np.arange(B)*R/N
T=118
def stft(x):
    return sg.stft(x,fs=R,nperseg=N,noverlap=N-H,axis=0)[2][:B]
def istft(x):
    return sg.istft(np.pad(x,((0,N//2+1-B),(0,0))),fs=R,nperseg=N,noverlap=N-H)[1]
def frame(f,d,a,b):
    si=round(a*R)
    ei=round(b*R)
    shift=round(90022+.632*(a+b)*.5)
    X=stft(f[si:ei])
    Y=stft(d[si+shift:ei+shift])
    t=a+np.arange(X.shape[-1])*(H/R)
    phase=(2*np.pi*HZ[:,None]/R*(90022+.632*t-shift)).astype(np.float32)
    Y*=np.exp(1j*phase[:,None,:])
    return t,X,Y

def level(X,Y):
    # The difference channel carries the music yet very little speech.
    # Clip outliers before taking a robust median over time.
    k=(HZ>209)&(HZ<1060)
    A=np.abs(X[k,1])**2
    B=np.abs(Y[k,1])**2
    energy=B.sum(0)
    ratio=np.sqrt((A.sum(0)+1.e-14)/(energy+1.e-14))
    dot=np.sum(X[k,1]*np.conj(Y[k,1]),axis=0).real/(energy+1.e-14)
    g=np.where((dot>.36*ratio)&(energy>1.e-8),np.maximum(.56*ratio,np.abs(dot)*1.07),np.minimum(.61*ratio,.75))
    return np.exp(gaussian_filter1d(median_filter(np.log(np.clip(g,.04,.95)),size=17),4.))

def fit(f,d):
    # With multiple programme levels and independently mastered AAC tracks a global inversion is unstable.
    # Use a trimmed complex ratio from non-vocal anchor regions. Limit each channel vote.
    H0=np.zeros(B,dtype=np.complex128)
    binweights=np.zeros(B,dtype=np.float64)
    divs=[]
    for a,b in [(4.6,5.65),(59.9,65.5),(66.7,69.4),(69.5,75.6),(84,89.8),(100.5,103),(109,112)]:
        t,X,Y=frame(f,d,a,b)
        g=level(X,Y)
        Y*=g
        h=X*np.conj(Y)/(np.abs(Y)**2+1.e-14)
        w=(np.abs(Y)**2)**.75
        w*=((abs(h)<1.85)&(abs(h)>.37))
        H0+=(w*h).sum((1,2))
        binweights+=w.sum((1,2))
        divs.append([a,b,np.percentile(g,[10,50,90]).tolist()])
    ir=H0/(binweights+1.e-14)
    smoothed=gaussian_filter1d(ir,1.25)
    ir=np.where(HZ<280,ir*.75+.25*smoothed,smoothed)
    ir=np.roll(ir,0)
    np.savetxt(ROOT/'response.tsv',np.c_[HZ,abs(ir),np.angle(ir),binweights],fmt='%.5f',header='Hz gain angle weight',delimiter='\t')
    log(f'校准特征 {divs}，见 response.tsv。下一步用受限局部复数拟合，避免把无关的语音投影进钢琴。')
    return ir.astype(np.complex64)
def css(x,size=(3,11)): return uniform_filter(x,size=size)
def blend(a,b,w): return a*(1.-w)+b*w

def separate(t,X,Y,ir,verbose=False):
    g=level(X,Y)
    Y*=g
    ref=Y[:,0,:]
    mid=X[:,0,:]
    side=X[:,1,:]
    pred=ref*ir[:,None]
    # Joint local fit anchored to learned IR, excluding high-residual bins.
    h=ir[:,None]
    base=1.e-10
    energy=np.abs(Y)**2
    z=X-Y*h[:,None,:]
    weight=1./(1+abs(z)**2/(energy*.65+2.e-10))
    weight[:,1,:]*=2.3
    num=(weight*z*np.conj(Y)).sum(axis=1)
    den=(weight*energy).sum(axis=1)
    update=css(num)/(css(den)+1.e-10)
    update*=np.minimum(1.,.55/(np.abs(update)+1e-9))
    pred=ref*(h+.8*update)
    residual=mid-pred
    # Reference magnitude and observed side give a ceiling on unresolved backing; protect speech above it.
    ysq=np.abs(ref)**2
    xsq=np.abs(mid)**2
    rsq=np.abs(residual)**2
    side2=np.abs(side)**2
    predicted2=np.abs(pred)**2
    diffuse=css(ysq,(3,5))
    uncertainty=.6*np.abs(1.-np.minimum(np.abs(ir),1.))
    leak=(.068+uncertainty[:,None]**2)*ysq+.056*diffuse+.031*side2
    # Loud unrelated events should pass transparently. When the backing dominates,
    # smooth masks over frequencies and 10–30ms to suppress chirps.
    known=np.minimum(ysq,2.6*xsq)
    expected=predicted2+.28*ysq+.09*diffuse
    clear=rsq/(rsq+leak*2.4+2.e-12)
    foreground=xsq/(xsq+expected*2.6+1.e-11)
    mask=clear*foreground**.75
    mask=gaussian_filter(mask,(.60,.85))
    # Keep the spectral floor smoothly tapered instead of hard-gating gaps.
    mild=residual*(.105+.895*mask**.62)
    clean=residual*(.021+.979*mask**1.08)
    # Limit gain when the reference signal itself has no valid counterpart.
    for y in (mild,clean):
        y*=np.minimum(1.,1.06*abs(mid)/(abs(y)+1.e-9))
    return mild,clean,g,mask


def wav(name,x):
    assert np.max(np.abs(x))<1
    wavfile.write(ROOT/(name+'.wav'),R,np.rint(x*32767).astype(np.int16))

def render():
    f,d=unpack()
    log('python -B cancel.py，单线程，读取 source.wav / reference.wav 并拟合。')
    ir=fit(f,d)
    mild=np.zeros(R*T,np.float32)
    clean=mild.copy()
    gains=[]
    for s in range(0,T,8):
        e=min(T,s+8)
        a=max(0,s-1)
        b=min(T,e+1)
        t,X,Y=frame(f,d,a,b)
        m,c,g,mask=separate(t,X,Y,ir)
        for target,spec in [(mild,m),(clean,c)]:
            target[s*R:e*R]=istft(spec)[(s-a)*R:(e-a)*R]
        gains.extend(np.c_[t,g][(t>=s)&(t<e)].tolist())
        if s in (0,32,56,88,112): log(f'已处理 {e}s，下一段 {e}，G={np.median(g):.4f}。')
    np.savetxt(ROOT/'levels.tsv',gains,fmt='%.5f',delimiter='\t',header='F time and relative backing gain')
    for name,y in [('mild',mild),('clean',clean)]:
        y[:round(4.44*R)]=0
        y[round(4.44*R):round(4.60*R)]*=np.linspace(0,1,int(.16*R))
        y[-int(.016*R):]*=np.linspace(1,0,int(.016*R))
        y=sg.sosfiltfilt(sg.butter(2,66,fs=R,btype='highpass',output='sos'),y)
        wav(name,y)
    log('已输出 mild.wav 和 clean.wav，两档保留 F 时间轴 118 秒。下一步试听对比，并按无对白区残留与语音区表现校正。')
if __name__=='__main__': render()
