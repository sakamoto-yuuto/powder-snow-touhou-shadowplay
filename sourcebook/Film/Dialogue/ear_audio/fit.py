"""Predict the TV mid-channel music with sample-aligned music reference and local complex equalization."""
from common import *
from footprint import gather
from scipy.ndimage import gaussian_filter1d
from scipy.io import wavfile
from scipy.interpolate import CubicSpline
CUES=(167.40,374.34)
SUB=np.array([0.,.193454,.387856])
def smooth(z,w):return gaussian_filter1d(z,w,axis=0)
def mix(t,a,b):
    x=np.clip((t-a)/(b-a),0.,1.)
    return .5-.5*np.cos(x*np.pi)
def response(t0,dbg=False):
    t0s=t0-6; d=12
    ems=midside(match_e(t0s,d))
    fms=midside(F[round(t0s*R):round((t0s+d)*R)])
    # Constrained local estimate, rejecting taps for both channels.
    k=dict(fs=R,nperseg=6144,noverlap=6144-384)
    hz,tt,X=sg.stft(fms.T,**k);Y=sg.stft(ems.T,**k)[2]
    ii=hz<6000; hz=hz[ii]; X=X[:,ii]; Y=Y[:,ii]
    ok=(tt<5.91)|(tt>6.55)
    # Estimate common gain envelope from 250–950 Hz with side used to bridge by default.
    bi=(hz>200)&(hz<1050)
    g=np.sqrt(np.sum(abs(X[:,bi])**2,axis=(0,1))/np.maximum(1.e-8,np.sum(abs(Y[:,bi])**2,axis=(0,1))))
    gs=np.sqrt(np.sum(abs(X[1,bi])**2,axis=0)/np.maximum(1.e-8,np.sum(abs(Y[1,bi])**2,axis=0)))
    gi=np.interp(tt,tt[ok],g[ok])
    g=np.where(ok,g,np.clip(gs,gi*.89,gi*1.11))
    g=gaussian_filter1d(median_filter(g,size=9),5)
    Y*=g[None,None]
    w=np.exp(-.5*((tt-6.2)/2.5)**2)*ok
    num=np.sum(w[None,None]*X*Y.conj(),axis=(0,2))
    den=np.sum(w[None,None]*abs(Y)**2,axis=(0,2))
    h=smooth(num,1.2)/np.maximum(smooth(den,1.2),1.e-8)
    # Keep phase, limit loss of music when phase varies within the window.
    xpow=smooth(np.sum(w[None,None]*abs(X)**2,axis=(0,2)),1.2)
    amp=np.sqrt(xpow/np.maximum(smooth(den,1.2),1.e-8))
    coh=np.clip(abs(h)/(amp+1e-8),0,1)
    amp=np.clip(amp,.55,1.8)
    h=np.exp(1j*np.angle(h))*amp
    # Render local predictions from E while preserving F outside.
    pred=Y[0]*h[:,None]
    pp=np.pad(pred,((0,k['nperseg']//2+1-pred.shape[0]),(0,0)))
    xhat=sg.istft(pp,**k)[1]
    if dbg:
        print('t0',t0,'g',np.round(db(np.interp(6+np.arange(-5,10)*.1,tt,g)),2))
        print('f / gain / phase / coherence')
        for j in range(0,len(hz),8):
            if j>300 and j%32: continue
            print(f'{hz[j]:>4.0f} {db(abs(h[j])):6.2f} {np.angle(h[j]):6.2f} {coh[j]:6.2f}')
    a=round((6-.6)*R); b=a+R*2
    return np.stack([fms[a:b,0],xhat[a:b]],axis=1)
def band(y,a,b):
    return sg.sosfiltfilt(sg.butter(4,[a,b],fs=R,btype='bandpass',output='sos'),y,axis=0)
def performance(data):
    t=np.arange(len(data))/R-.6
    for lo,hi in [(40,140),(140,300),(300,700),(700,1400),(1400,2200),(2200,3400),(3400,4600)]:
        f,p=band(data,lo,hi).T
        ok=np.min(abs(t[:,None]-SUB-.046),axis=1)>.08
        hits=np.min(abs(t[:,None]-SUB-.033),axis=1)<.007
        vals=[]
        for k in (ok,hits):
            vals.extend([np.corrcoef(f[k],p[k])[0,1],db(rms(f[k]-p[k])/rms(f[k])),db(rms(p[k])/rms(f[k]))])
        print(f'{lo:>4}-{hi:>4}', ' '.join(f'{q:6.2f}' for q in vals))
if __name__=='__main__':
    for i,t0 in enumerate(CUES):
        data=response(t0,True)
        performance(data)
        np.save(TMP/f'fit{i}.npy',data)
    note('局部 E→F 中置频响拟合完毕，见 fit.txt、临时 fit0/1.npy。下一步复原短脉冲、制作盲听。')
