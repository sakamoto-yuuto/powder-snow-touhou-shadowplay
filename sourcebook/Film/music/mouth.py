"""Independent V18 singer-specific phonetic aligned jaw and protrusion curves."""
from base import *
from attacks import TABLE, PAUSES, ENDS, CUTS
from groups import labels as chunks
from scipy.ndimage import gaussian_filter1d as blur
import re,math
freq=240
duration=451.2
size=int(freq*duration)
grid=np.arange(size)/freq
hum=['R','Y','R','R','Y']

def annotated(score):
    # Pause and attack markers came from short isolated audio windows.
    ret=[]
    for i,row in TABLE.items():
        seq=[]; pending=False; rests=list(PAUSES.get(i,[]))
        for tok in row.split():
            if tok=='-':
                seq[-1]['end']=rests.pop(0)
                pending=True
                continue
            name,start=re.fullmatch(r'([a-zA-Z]+)([.0-9]+)',tok).groups()
            start=float(start)
            if seq and not pending:seq[-1]['end']=start
            seq.append(dict(phone=name,start=start))
            pending=False
        seq[-1]['end']=ENDS[i-1]
        assert not rests
        assert all(.075<q['end']-q['start']<6 for q in seq),(i,seq)
        assert all(seq[k]['end']<=seq[k+1]['start'] for k in range(len(seq)-1))
        if i<=38:
            src=score['lines'][i-1]; singer=src['singer']
            labels=chunks[i-1].split('|')
            cuts=CUTS[i-1]+[len(seq)]
            assert len(cuts)==len(labels)+1
            gs=[dict(jp=word,start=seq[a]['start'],end=seq[b-1]['end']) for word,a,b in zip(labels,cuts,cuts[1:])]
            assert ''.join(k['jp'] for k in gs)==src['jp']
            src.update(voice_start=seq[0]['start'],voice_end=seq[-1]['end'],groups=gs)
        else: singer=hum[i-39]
        ret.append(dict(id=i,singer=singer,syllables=seq))
    return ret

# The aperture is a scalar proportional to separation at the incisors.
# Protrusion is independent. A Japanese /u/ is generally less protruded than
# English 'you'. The distinction matters during the long exposed held vowels.
VOWELS={'a':(.90,.075),'i':(.39,.02),'u':(.365,.57),'e':(.67,.075),'o':(.672,.79)}
# Sorted phonetic lookup. No transcription is bundled.
OTHER={'I': (0.84, 0.09), 'N': (0.095, 0.08), 'aa': (0.77, 0.22), 'ah': (0.76, 0.24), 'falls': (0.73, 0.6), 'ho': (0.6, 0.79), 'hoo': (0.5, 0.935), 'huu': (0.38, 0.9), 'in': (0.39, 0.04), 'love': (0.81, 0.18), 'oo': (0.67, 0.78), 'ou': (0.57, 0.86), 'snow': (0.635, 0.87), 'still': (0.45, 0.06), 'the': (0.52, 0.15), 'uu': (0.42, 0.92), 'white': (0.86, 0.12), 'wo': (0.58, 0.85), 'you': (0.5, 0.97)}

def shape(s):
    return OTHER[s] if s in OTHER else VOWELS[s[-1]]
def onset(s):
    # consonant minimum and timing relative to the centre of closure.
    if s in ('I','in','N','ah','aa','oo','uu','ou'):return None
    if s in ('white','wo'):return (.255,.89,.056)
    if s in ('the','still','snow'):return (.155,.12,.070)
    if s in ('falls','fu'):return (.125,.235,.050)
    if s in ('love','you'):return (.29,.26 if s=='love' else .63,.055)
    if len(s)<=1:return None
    if s.startswith(('m','p','b')):return (0.,.045,.052)
    if s.startswith('n'):return (.125,.09,.043)
    if s.startswith(('sh','ch','ts','j')):return (.14,.29,.065)
    if s.startswith(('s','z')):return (.115,.075,.060)
    if s.startswith(('t','d','r')):return (.21,.1,.042)
    if s.startswith(('k','g')):return (.245,.13,.044)
    if s.startswith('y'):return (.255,.34,.042)
    if s.startswith('w'):return (.235,.70,.054)
    return None

def control(row,piece,prev,following,amplitude,roundness):
    # Use a local interpolated envelope so that rounded vowels and dental /
    # nasal transitions can anticipate a clearly heard onset by a few frames.
    s,a,b=(piece[k] for k in ('phone','start','end'))
    length=b-a
    n0=round(a*freq); n1=round(b*freq)
    ar=grid[n0:n1]-a
    ap,ro=shape(s)
    name=row['id']
    lead=prev is None or a-prev['end']>.025
    tail=following is None or following['start']-b>.025
    nextc=None if tail else onset(following['phone'])
    thisc=onset(s)
    k=min(.082,length*.33)
    c=ap if prev is None else shape(prev['phone'])[0]
    r=ro if prev is None else shape(prev['phone'])[1]
    x=[0.]; jaw=[0 if lead else (ap+c)/2]; roll=[0 if lead else (ro+r)/2]
    def point(when,h,y):
        if when>x[-1]+.0002:
            x.append(when);jaw.append(h);roll.append(y)
    if thisc:
        h,y,lag=thisc
        jaw[0]=h; roll[0]=y
        if h<.035:
            point(min(.030,length*.14),0,.04)
        elif h<.19:
            point(min(lag*.71,length*.19),h,y)
        k=min(max(k,lag+.045),length*.44)
    if s=='N':
        jaw[0]=.13;roll[0]=.08
    if s=='you':k=min(.125,length*.25)
    point(k,ap,ro)
    if s in ('I','white'):
        point(length*.43,ap,.06)
        point(length*.79,.41,.02)
        ap=.39;ro=.02
    elif s=='love':
        point(length*.68,ap,.14)
        point(length*.87,.135,.205)
        ap=.13;ro=.205
    elif s=='in':
        point(length*.60,ap,ro)
        point(length*.77,.12,.04)
        ap=.10;ro=.04
    elif s=='still':
        point(length*.78,.425,.055)
        ap=.32;ro=.08
    elif s=='you':
        point(min(.30,length*.44),.49,.99)
        point(length*.72,.425,.93)
        ap=.40;ro=.915
    if tail:
        factor=.65 if name>=39 else .78
        point(length-min(.140,.32*length),ap*factor,ro*.94)
        point(length,0,0)
    elif nextc:
        h,y,lag=nextc
        leadtime=min(.34*length,.11 if h<.03 else .073)
        point(length-leadtime,ap,ro)
        if h<.03: point(length-min(.030,leadtime*.4),0,.04)
        point(length,h,y)
    else:
        v,w=shape(following['phone'])
        point(length-min(.065,length*.27),ap,ro)
        floor=.125 if following['phone']=='N' else .95*(ap+v)/2
        point(length,floor,(ro+w)/2)
    amplitude[n0:n1]=np.interp(ar,x,jaw)
    roundness[n0:n1]=np.interp(ar,x,roll)

def effective_strength(items):
    z=np.load(dst/'speech.npz')
    time=z['time']; tone=z['tone']
    level=z['voice']*.55+z['av']*.25+np.linalg.norm(z['colour'][:,:4],axis=1)*.20
    db=20*np.log10(np.maximum(level,.0001))
    energy=blur(db,4.25)
    power=np.zeros_like(time)
    for item in items:
        a=item['syllables'][0]['start']; b=item['syllables'][-1]['end']
        m=(time>=a)&(time<=b)
        ref=np.percentile(energy[m],80)
        tone_depth=np.clip((blur(tone,10)[m]-62)/12,-.55,.82)
        stress=np.clip((energy[m]-ref)/11,-1,.38)
        # Tone and level are low-amplitude modifiers only. The measured
        # melody is sometimes a simultaneous instrumental or harmony note.
        extra=.035 if item['singer']=='B' else -.045
        if item['id']>=39: extra=.012
        power[m]=np.maximum(power[m],.97+.14*stress+.065*tone_depth+extra)
    return np.interp(grid,time,blur(power,2.4),left=0,right=0)
# Short inhales heard in isolation. In the louder passages only clear breaths
# are included. Peak time, approximate span, and a restrained jaw opening.
INHALES={'B': [], 'R': [], 'Y': []}

def build(score,items):
    tracks={}
    modulation=effective_strength(items)
    for who in ['Y','R']:
        jaw=np.zeros(size); rounded=np.zeros(size)
        for row in items:
            if row['singer'] not in (who,'B'):continue
            ps=row['syllables']
            for j,p in enumerate(ps):
                control(row,p,ps[j-1] if j else None,ps[j+1] if j+1<len(ps) else None,jaw,rounded)
        jaw*=modulation
        # No forced jaw pulses on a held note. Ease both the attack and
        # release in physical time. Close both completely outside activity.
        for when,width,amount in INHALES[who]+INHALES['B']:
            m=np.abs(grid-when)<width*.5
            jaw[m]=np.maximum(jaw[m],amount*np.cos((grid[m]-when)*np.pi/width)**2)
        work=blur(jaw,7.6)
        rnd=blur(rounded,8.3)
        # Preserve a visible seal on bilabials through the easing stage.
        for row in items:
            if row['singer'] not in (who,'B'):continue
            for q in row['syllables']:
                if q['phone'][0] not in 'bmp':continue
                t0=q['start']
                sl=slice(round((t0-.090)*freq),round((t0+.090)*freq))
                fade=np.clip((np.abs(grid[sl]-t0)-.009)/.078,0,1)
                work[sl]*=fade**.85
        jaw60=np.clip(work[::4],0,1)
        # Cap both opening and closing velocity at 0.152 per frame. A minimum
        # envelope retains real bilabial seals, unlike another broad blur.
        src=jaw60.copy()
        for n in range(1,7):
            jaw60[n:]=np.minimum(jaw60[n:],src[:-n]+.152*n)
            jaw60[:-n]=np.minimum(jaw60[:-n],src[n:]+.152*n)
        tracks[who]=jaw60.astype('f')
        tracks[who+'_round']=np.clip(rnd[::4],0,1).astype('f')
    # Convert inaudible subpixel Gaussian residue to hard rest.
    for values in tracks.values(): values[values<.0001]=0
    return tracks
def save(score,items,tracks):
    dump(items,'syllables.json')
    for key,z in tracks.items():
        print(key,z.shape,z.dtype,'max',z.max(),'max delta',abs(np.diff(z)).max(),'active',int((z>.08).sum()))
        assert z.dtype==np.float32 and z.shape==(27072,) and z.min()>=0 and z.max()<=1
    with (dst/'mouth.tmp').open('wb') as f:
        np.savez_compressed(f,**tracks)
    (dst/'mouth.tmp').replace(dst/'mouth.npz')
    score['inhales']=INHALES
    score['mouth']='mouth.npz'
    score['syllables']='syllables.json'
