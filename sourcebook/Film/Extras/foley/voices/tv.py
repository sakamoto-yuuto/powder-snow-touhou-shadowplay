"""Align the Japanese TV cut against the live release. Decoded sample zero throughout."""
from alignment import *
from scipy.ndimage import gaussian_filter1d
def audio(path,fs=8000):
    cmd=['ffmpeg','-nostdin','-threads','1','-filter_threads','1','-v','error','-i',str(path),
         '-map','0:a:0','-ar',str(fs),'-ac','2','-f','f32le','pipe:1']
    raw=sp.check_output(cmd)
    v=np.frombuffer(raw,'<f4').reshape(-1,2)
    return ms(v)

# Whiten using a moving RMS per-bin estimate over time. Retain clipped phase on strongly tonal content.
def prewhiten(x,fs):
    N=round(.064*fs)
    out=np.empty_like(x)
    for ch in range(2):
        f,t,Z=sg.stft(x[:,ch],fs=fs,nperseg=N,noverlap=N*3//4)
        blur=gaussian_filter1d(np.abs(Z),4,axis=1)
        Y=Z/(blur+1.e-5)**.85
        Y[(f<144)|(f>min(.47*fs,9500))]=0
        out[:,ch]=sg.istft(Y,fs=fs,nperseg=N,noverlap=N*3//4)[1][:len(x)]
    return out

def cc(u,v):
    """Whitened Pearson correlation over every integer translation."""
    dots=sg.correlate(v,u,mode='valid',method='fft')
    B=np.r_[0.,np.cumsum(v*v,dtype=float)]
    rho=dots/np.sqrt((np.sum(u*u)+1.e-10)*np.maximum(1.e-10,B[len(u):]-B[:-len(u)]))
    rho[(B[len(u):]-B[:-len(u)]) < max(1.e-6,(B[-1]/len(v))*len(u)*1.e-4)]=0.
    i=np.argmax(abs(rho))
    return i, rho[i], abs(rho[i])/rms(rho)
def scan(fs=6000):
    f=audio(F,fs)
    d=audio(D,fs)
    log(f'python -B tv.py scan。解码全片至 {fs} Hz。F {len(f)/fs:.6f} D {len(d)/fs:.6f}。下一步逐 .5s 取 1.0 秒白化窗，范围 ±14s。')
    f=prewhiten(f,fs)
    d=prewhiten(d,fs)
    table=np.loadtxt(ROOT/'tv_scan.tsv')[:856].tolist() if 'tail' in sys.argv else []
    for at in np.arange(428.5 if table else .5,446.25,.5):
        a=round((at-.5)*fs)
        b=a+fs
        c=max(0,a-14*fs)
        e=min(len(d),b+14*fs)
        row=[at]
        for k in (0,1):
            ix,s,q=cc(f[a:b,k],d[c:e,k])
            row.extend([(ix+c-a)/fs,s,q])
        table.append(row)
    np.savetxt(ROOT/'tv_scan.tsv',table,fmt='%.6f',delimiter='\t',header='F_t   mid_dt r q side_dt r q')
    tab=np.array(table)
    for at in range(428 if 'tail' in sys.argv else 120,446,4):
        m=(tab[:,0]>=at)&(tab[:,0]<at+4)
        z=tab[m]
        pick=np.where(abs(z[:,2])>abs(z[:,5]),z[:,1],z[:,4])
        strength=np.max(abs(z[:,[2,5]]),axis=1)
        print(at,' '.join(f'{v:.4f}' if p>.042 else '-----' for v,p in zip(pick,strength)),np.round(np.median(abs(z[:,[2,5]]),axis=0),3))
    log('tv_scan.tsv 全段粗查完毕。下一步核实峰位跳变、薄弱窗和双重峰。')
if __name__=='__main__' and sys.argv[1]=='scan': scan()
