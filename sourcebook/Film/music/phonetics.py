"""V18. Stereo phase consistency, harmonic ridge and consonant measurements."""
from base import *
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter1d as blur, uniform_filter1d as box, maximum_filter1d as mx, minimum_filter1d as mn
from scipy.signal import find_peaks
from measure import live
hz=120
rate=12000
hop=rate//hz
N=27072*2
first,last=130*hz,394*hz
def feature():
    # Read the AAC in one pass with its native zero PTS. No seeking or resampling
    # offset. Work in bounded batches, never write the sound to disk.
    pcm=np.frombuffer(sp.check_output(['ffmpeg','-threads','1','-filter_threads','1','-nostdin','-v','error','-i',str(live),'-map','0:a:0','-t','395','-ac','2','-ar',str(rate),'-f','f32le','-']),dtype='<f4').reshape(-1,2)
    w=840
    nfft=2048
    window=np.hanning(w).astype('f')*.00476
    wave=np.lib.stride_tricks.sliding_window_view(pcm,w,axis=0)[first*hop-w//2:last*hop-w//2:hop]
    freq=np.fft.rfftfreq(nfft,1/rate)
    candidates=np.arange(41,86.01,.25)
    fund=440.*2**((candidates-69)/12)
    harm=np.arange(1,10)
    bins=np.round(fund[:,None]*harm[None,:]*nfft/rate).astype(int)
    scale=(bins<750)/np.sqrt(harm[None,:])
    bins=np.minimum(bins,800)
    sal=np.zeros((last-first,len(candidates)),dtype='f')
    colour=np.zeros((last-first,6),dtype='f')
    hf=np.zeros(last-first,dtype='f')
    flux=np.zeros(last-first,dtype='f')
    ridge=np.zeros((last-first,165),dtype='f')
    hlevels=np.zeros((last-first,len(candidates)),dtype='f')
    for i in range(0,len(wave),360):
        row=wave[i:i+360]; end=i+len(row)
        fft=rfft(row*window,axis=-1,n=nfft,workers=1)
        L,R=fft[:,0],fft[:,1]
        power=(abs(L)**2+abs(R)**2)/2
        mono=abs((L+R)/2)
        # Geometric coherence includes level inequality. Reject a wide stereo
        # image, but retain the singer even when the backing doubles the note.
        align=np.clip(((L*np.conj(R)).real/(power+1e-9))*.5+.50,.0,1.)
        tight=(align**6*.87+.13)*mono
        tight[:,freq<140]=0.
        floor=box(tight,47,axis=1)
        local=np.log1p(tight/(.00034+.65*floor))
        contrast=np.maximum(0,local-box(local,29,axis=1)*.93)
        look=mx(contrast,5,axis=1)[:,bins]
        sub=np.rint(bins[:,0]/2).astype(int)
        fundamental=np.maximum(look[:,:,0]-.12,0)
        # Score odd and even partials to reject octave and half-pitch aliases.
        c=(look*scale).sum(axis=2)
        c+=.18*look[:,:,1]-.40*contrast[:,sub]
        c*=np.clip((fundamental+.42)/1.13,.35,1.)
        c[:,fund<164]*=.77
        sal[i:end]=c
        hlevels[i:end]=(mx(tight,5,axis=1)[:,bins]*scale).sum(axis=2)
        ridge[i:end]=tight[:,:165]
        for j,(lo,hi) in enumerate([(155,420),(420,800),(800,1500),(1500,2350),(2350,3700),(3700,5600)]):
            band=tight[:,(freq>=lo)&(freq<hi)]
            colour[i:end,j]=np.sqrt((band**2).sum(axis=1))
        hf[i:end]=np.sqrt((tight[:,freq>=2900]**2).sum(axis=1))
        if i%7200==0:print(i//hz,'of',len(wave)//hz,flush=True)
    # A low-cost continuity prior chooses one ridge for time alignment. Its
    # amplitude never dictates a second singer's phoneme or mouth shape.
    raw=blur(sal,.8,axis=0)
    n=len(candidates)
    idx=np.arange(n)
    gap=np.abs(candidates[:,None]-candidates[None,:])
    cost=.30*np.maximum(0,gap-.3)+.11*gap**2
    cost=np.minimum(cost,3.50)
    prev=np.zeros(n,dtype='f')
    hist=np.zeros_like(raw,dtype='int16')
    transition=cost.astype('f')
    for i,row in enumerate(raw):
        q=prev[:,None]-transition
        hist[i]=q.argmax(axis=0)
        prev=q[hist[i],idx]+row
        prev-=prev.max()
    path=np.zeros(len(raw),dtype=int)
    path[-1]=np.argmax(prev)
    for i in range(len(raw)-1,0,-1):
        path[i-1]=hist[i,path[i]]
    local=np.arange(len(path))
    tone=candidates[path]
    voice=hlevels[local,path]
    conf=sal[local,path]
    av=np.max(blur(hlevels,1.0,axis=0),axis=1)
    np.savez_compressed(dst/'speech.npz',time=np.arange(first,last)/hz,tone=tone.astype('f'),conf=conf,voice=voice,colour=colour,hf=hf,ridge=ridge,av=av)
    print('seconds',len(tone)/hz,'pitch-semitone quantiles',np.percentile(tone,[10,50,90]))
if __name__=='__main__': feature()
