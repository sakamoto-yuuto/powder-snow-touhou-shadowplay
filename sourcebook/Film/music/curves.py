"""Build event lanes and one float32 control sample for every 1/60 s."""
from assemble import *
from scipy.ndimage import maximum_filter1d, percentile_filter
from scipy.signal import lfilter
voice_ids=['R','Y','R','R','Y']
fps=60
frame_t=np.arange(27072)/fps

def unit(y):
    return np.clip(y,0,1)
def sampled(y):
    return np.interp(frame_t,t,y).astype('f')
def edgepulse(y,rise=.008,release=.125):
    q=smooth(y,.004*200)
    # A causal falling envelope preserves a new peak immediately.
    a=math.exp(-1/(200*release))
    z=q.copy()
    for j in range(1,len(z)): z[j]=max(z[j],a*z[j-1])
    return smooth(z,200*rise)
def banddb(y,sigma):
    return 10*np.log10(np.maximum(smooth(y**2,sigma*200),1e-12))
def voiced(score,who):
    voice=np.zeros(len(t))
    def add(a,b):
        mask=(t>=a)&(t<b)
        voice[mask]=1
    for line in score['lines']:
        if line['singer'] not in (who,'B'):continue
        for group in line['groups']:
            add(group['start'],group['end'])
    for name,(a,b) in zip(voice_ids,score['vocalises']):
        if name==who:add(a,b)
    return smooth(voice,6)
def export(score):
    rms_db=np.maximum(-100,banddb(rms,.035))
    short=unit(10**((banddb(rms,.13)+5.3)/22)-.005)
    long=unit(10**((banddb(rms,.55)+5.8)/25)-.01)
    bass=unit((banddb(np.linalg.norm(e[:3],axis=0),.05)+44)/39)**1.6
    sparkle=unit((banddb(np.linalg.norm(e[7:10],axis=0),.035)+58)/49)**1.45
    transient=(.62*pulse+.24*bright+.19*mid+.14*kick)
    # Suppress peaks caused by low-level reverberation. No metric beat is
    # fabricated here. Align the sensor to the first high-frequency transient.
    transient*=unit((rms_db+49)/16)
    trans=unit((transient-.115)/.73)
    onset=edgepulse(trans,.008,.10)
    bassHit=unit((kick-.16)/1.03)
    kickEnv=edgepulse(bassHit,.009,.135)
    inputs=dict(rms_db=rms_db,energy=short,swell=long,bass=bass,sparkle=sparkle,kick=kickEnv,onset=onset,
                vocal_Y=voiced(score,'Y'),vocal_R=voiced(score,'R'))
    signals={k:sampled(v) for k,v in inputs.items()}
    signals['time']=frame_t.astype('f')
    for name,arr in signals.items():
        assert arr.shape==(27072,) and np.all(np.isfinite(arr))
        print(name,arr.min(),arr.max(),np.percentile(arr,[10,25,50,75,90]).round(2))
    with (dst/'curves.tmp').open('wb') as fp:
        np.savez_compressed(fp,**signals)
    (dst/'curves.tmp').replace(dst/'curves.npz')
    # Event strength is global, not re-normalised per passage. Retain short
    # piano ornaments that disappear under a whole-song loudness threshold.
    cand=find_peaks(transient,distance=14,prominence=.079)[0]
    cand=cand[(transient[cand]>.187)&(t[cand]<444)]
    event=[]
    ex=[(2.727,'key',.98),(2.765,'key',.58),(2.830,'key',.63),(2.900,'key',.62)]
    for i in cand:
        if t[i]<4:continue
        span=slice(i-4,i+5)
        if kick[span].max()>.55: kind='bass'
        elif t[i]<118.515: kind='key'
        elif bright[span].max()>.72: kind='bright'
        else: kind='attack'
        ex.append((float(t[i]),kind,float(unit((transient[i]-.10)/.85))))
    for q,kind,w in ex: event.append(dict(time=rounded(q),kind=kind,strength=rounded(w)))
    dump(event,'onsets.json')
    ks=find_peaks(kick,distance=25,height=.50,prominence=.43)[0]
    hits=[dict(time=rounded(t[i]),strength=rounded(unit(kick[i]/1.6))) for i in ks]
    print('hits',len(hits),'onsets',len(event))
    score['kicks']=[h['time'] for h in hits]
    score['kicks_strength']=[h['strength'] for h in hits]
    score['vocalise_singers']=voice_ids
    score['curves']='curves.npz'
    score['onsets']='onsets.json'
    return score
