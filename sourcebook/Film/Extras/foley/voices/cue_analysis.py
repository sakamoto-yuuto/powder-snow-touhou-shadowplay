from edges import *
from scipy.ndimage import gaussian_filter, maximum_filter1d
def cache():
    for path,tag in [(F,'tv'),(D,'live')]:
        file=ROOT/f'{tag}_12k.npy'
        if not file.exists():
            x=audio(path,FS)
            np.save(file,x)
            log(f'已测 {tag} 轨 {len(x)/FS:.6f} s，缓存12k分析样本 {file.name}。')
        else: x=np.load(file)
        for lo,hi,sfx in [(121,138,'intro'),(226,242,'verse'),(405,452,'outro')]:
            y=x[lo*FS:hi*FS]
            wavfile.write(ROOT/(tag+'_'+sfx+'.wav'),FS,np.int16(np.clip(y[:,0],-.999,.999)*32767))
        if not (ROOT/f'{tag}_whitened.npy').exists(): np.save(ROOT/(tag+'_whitened.npy'),prewhiten(x,FS))
def wav(name,y):
    wavfile.write(ROOT/(name+'.wav'),FS,np.int16(np.clip(y,-.998,.998)*32767))
def detect():
    u,v=[np.load(ROOT/f'{p}_12k.npy',mmap_mode='r') for p in ('tv','live')]
    windows=[(163,171),(194,204),(226,252),(272,278),(404,423)]
    summary=[]
    for lo,hi in windows:
        start=round(lo*FS)
        stop=round(hi*FS)
        shift=round((1.8599025+.000012645*(lo+hi)*.5)*FS)
        y=u[start:stop]
        ref=v[start+shift:stop+shift]
        def transform(sig): return sg.stft(sig,fs=FS,nperseg=960,noverlap=900,axis=0)[2]
        X=transform(y)
        Y=transform(ref)
        M=np.abs(X)**2
        P=np.abs(Y)**2
        # Learn scale in side channel while avoiding audience applause where stereo energy spikes.
        G=gaussian_filter1d(np.median(np.abs(X[15:120,1])/(np.abs(Y[15:120,1])+2.e-7),axis=0),20.)
        scale=np.minimum(G,.51)
        Y*=scale
        M0=M[:,0]
        P0=np.abs(Y[:,0])**2
        # Keep material stronger than music; reject ambience not centre-panned.
        mask=M0/(M0+P0*2.4+M[:,1]*1.7+2.e-9)
        mask=gaussian_filter(mask,(.5,1.2))**2.1
        z=sg.istft(X[:,0]*mask,fs=FS,nperseg=960,noverlap=900)[1]
        wav(f'check_{lo}',z)
        z=sg.sosfilt(sg.butter(2,105,btype='highpass',fs=FS,output='sos'),z)
        pt=20
        w=FS//pt
        r=db(rms(z[:(hi-lo)*FS].reshape(-1,w),1))
        values=db(rms(y[:,0].reshape(-1,w),1))
        summary.extend(np.c_[lo+np.arange(len(r))/pt,values,r].tolist())
    np.savetxt(ROOT/'overlay.tsv',summary,fmt='%.3f',delimiter='\t',header='F start / source mid RMS dB / centre residual RMS dB 50ms')
    log('cue_analysis.py 追加台词候选区解混完成。下一步按 overlay.tsv 与实际听感定位。')
if __name__=='__main__':
    cache()
    detect()
