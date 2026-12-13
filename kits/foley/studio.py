"""POWDER SNOW | A desk, a single leaf and an old projector.
48 kHz stereo, no external sound libraries or recordings.
"""
from pathlib import Path
import os
for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
import scipy.signal as sg
from scipy.io import wavfile
import json, hashlib, sys, math
import argparse

SR=48000
ROOT=None
TAU=2*np.pi
def log(s):
    print(s,flush=True)

def n(t): return int(round(t*SR))
def axis(d): return np.arange(n(d))/SR
def gain(db): return 10**(db/20)
def rms(x): return np.sqrt(np.mean(x*x)+1e-30)
def db(x): return 20*np.log10(max(float(x),1e-12))
def norm(x): return x/rms(x)
def filt(x,lo,hi,order=2):
    return sg.sosfilt(sg.butter(order,[lo,hi],btype='bandpass',fs=SR,output='sos'),x,axis=0)
def texture(t,lo,hi):
    return norm(filt(RNG.normal(size=len(t)),lo,hi))
def lfo(t,hz):
    return norm(sg.sosfilt(sg.butter(2,hz,fs=SR,output='sos'),RNG.normal(size=len(t))))
def sweep(t,rest,amount,decay):
    return rest*(t + amount*decay*(-np.expm1(-t/decay)))
def env(t,attack,decay):
    return -np.expm1(-t/attack)*np.exp(-t/decay)
def window(t,attack=.035,release=.055):
    return np.sin(np.pi*.5*np.minimum(np.clip(t/attack,0,1),np.clip((t[-1]-t)/release,0,1)))**2
def pan(x,p):
    p=np.asarray(p)*np.pi*.25
    return np.column_stack([x*(np.cos(p)-np.sin(p)),x*(np.cos(p)+np.sin(p))])
def place(out,at,x,p=0.):
    if x.ndim==1: x=pan(x,p)
    start=n(at)
    length=min(len(out)-start,len(x))
    if length>0: out[start:start+length]+=x[:length]
def blank(d):
    return np.zeros((n(d),2))
def pulse(out,at,vol,p,modes,grain,tau,attack=.00025,pitch=1.,speed=1.,shift=.015):
    """A few struck modes plus unpitched contact noise. Tuple units Hz, ms, weight."""
    t=axis(max(0.018,7*max([tau]+[b for a,b,c in modes])*.001*speed))
    x=np.zeros_like(t)
    for f,ms,a in modes:
        freq=f*pitch*RNG.uniform(.985,1.015)
        phase=TAU*sweep(t,freq,shift,.0027)+RNG.uniform(-.82,.82)
        x+=a*np.sin(phase)*env(t,attack,ms*.00082*speed)
    for lo,hi,a in grain:
        x+=a*texture(t,lo,hi)*env(t,attack,tau*.001*speed)
    place(out,at,vol*x*window(t,.00004,.003),p)

# Shared acoustics. Dry, close stereo with a weak left wall, desk and carpeted decay.
def room_ir():
    rng=np.random.default_rng(9381)
    t=axis(.2)
    ir=np.zeros((len(t),2))
    for ch in range(2):
        for ms,a in [(1.1,-.057),(2.4,.065),(4.8,.071),(7.9,-.046),
                    (12.2,.053),(15.8,.034),(21.6,-.026),(32.2,.017)]:
            ir[n((ms+rng.uniform(-.29,.29))*.001),ch]=a*rng.uniform(.72,1.23)
        late=filt(rng.normal(size=len(t)),190,4900)*env(t,.009,.034)*(t>.011)
        ir[:,ch]+=late/np.linalg.norm(late)*.109
    return filt(ir,125,6300)
IR=room_ir()
def master(x,wet,low,high,peak):
    x=filt(x,low,high)
    y=np.column_stack([sg.fftconvolve(x[:,ch],IR[:,ch])[:len(x)] for ch in range(2)])
    x+=wet*y
    t=np.arange(len(x))/SR
    x*=window(t,.0018,.032)[:,None]
    x*=gain(peak)/np.max(np.abs(x))
    return x

CAP=[(363,10,.38),(640,6,.31),(912,8,.65),(1290,4,.17),(1893,5.8,.51),(3270,2.1,.20)]
CASE=[(178,15,.54),(274,11,.66),(474,6,.41),(770,9,.30),(1450,3.2,.19)]
CLACK=[(811,3,.21),(1210,4.5,.60),(1870,4.2,.25),(2321,3.6,.37),(3460,2.2,.42),(4520,1.1,.17)]
GRAIN=[(760,6500,.30),(1750,5100,.26),(220,1550,.28)]
def mechanism(out,at,p,a,ratio):
    t=axis(.074)
    excitation=RNG.laplace(size=len(t))
    excite=np.zeros_like(excitation)
    for peak,vol,d in [(0,1,.0014),(.0018,.64,.0017),(.0042,.27,.0028),(.0077,.14,.0019)]:
        excite+=vol*env(np.maximum(0,t-peak),.000084,d)
    # Moving parts couple to the plastic shell and metal backplate differently.
    contact=excitation*excite
    shell=norm(filt(contact,1050*ratio,5080*ratio))
    cavity=norm(filt(contact,495*ratio,1570*ratio))
    edge=norm(filt(contact,4920*ratio,8220*ratio))
    place(out,at,a*(.053*shell+.071*cavity+.038*edge)*window(t,.0001,.003),p)
def key(i):
    enter=i==5
    p=[-.175,.04,.17,-.052,.112,.174][i]
    pitch=[1.02,.91,1.06,.95,1.12,.735][i]
    release=[.069,.086,.060,.073,.099,.115][i]
    t0=[.022,.018,.021,.023,.019,.025][i]
    x=blank(release+.145)
    t=axis(t0+.01)
    place(x,0,.037*texture(t,640,4350)*window(t,.012,.011),p)
    pulse(x,.005,.16,p,CASE,[(850,2000,.33)],4,speed=.8)
    pulse(x,t0-.005,.19,p,CLACK,GRAIN,1.8,pitch=pitch*1.07)
    pulse(x,t0,.53 if enter else .37,p,CASE,[(160,1210,.29)],5.2,
          attack=.00043,pitch=.93 if enter else 1.,speed=1.16 if enter else 1.)
    pulse(x,t0+.0006,.52,p,CAP,GRAIN,3.1,pitch=pitch,speed=1.23 if enter else 1.)
    pulse(x,t0+.0019,.21,p,CLACK,[(2360,6560,.47)],1.5,pitch=pitch)
    if enter:
        pulse(x,t0+.0042,.26,p-.1,CAP,GRAIN,3.6,pitch=.82)
    pulse(x,release-.003,.092,p,CAP,[(790,3000,.62)],3,pitch=1.2*pitch)
    pulse(x,release,.29,p,CLACK,GRAIN,2.8,pitch=pitch*1.02,speed=.91)
    pulse(x,release+.001,.18,p,CAP,GRAIN,3.1,pitch=pitch*1.09)
    pulse(x,release+.0033,.1,p,CLACK,GRAIN,1.8,pitch=pitch*1.016)
    mechanism(x,t0,p,1.16,pitch)
    mechanism(x,release,p,.68,pitch*1.17)
    return master(x,1.15,101,6370 if enter else 8790,-5.3)

def mouse():
    x=blank(.208)
    for at,v,pitch in [(.015,1,1),(.100,.46,1.29)]:
        pulse(x,at-.0028,.14,.16,CASE,GRAIN,1.8,pitch=1.33)
        pulse(x,at,.46*v,.18,[(820,5,.26),(1530,4,.38),(2260,2,.61),(3450,2.1,.28)],
              GRAIN,1.45,.00014,pitch)
        pulse(x,at+.0011,.25*v,.16,CLACK,[(2300,7100,.43)],1.27,.0001,pitch*1.31)
        pulse(x,at+.0028,.14*v,.16,CAP,GRAIN,1.75,.00026,1.5,.68)
    mechanism(x,at,.16,.71*v,1.42*pitch)
    return master(x,1.05,342,10300,-5.5)

# Generate asperities in distance space, then read them according to instantaneous speed.
def stroke(out,at,d,vol,p,drift,force,pitch):
    t=axis(d)
    k=t/d
    pressure=window(t,min(.018,d*.15),min(.026,d*.25))**.69
    speed=(.13+.62*np.sin(np.pi*k)**.67+.19*np.sin(k*5.1+force)+.102*lfo(t,31))
    speed=np.clip(speed,.11,1.07)
    dist=np.cumsum(speed)
    u=np.arange(int(dist[-1])+5)
    rough=RNG.normal(size=len(u))
    ridges=RNG.random(len(u))<.057
    rough+=ridges*RNG.normal(0,4.8,len(u))
    profile=np.interp(dist,u,rough)
    fibre=norm(filt(profile,1240,7300))
    shaft=norm(filt(profile,735*pitch,1090*pitch))
    tip=norm(filt(profile,2440*pitch,3340*pitch))
    dust=norm(filt(profile,4520,10100))
    facets=norm(filt(profile,1360*pitch,1770*pitch))
    grit=np.zeros_like(u,dtype=float)
    particles=RNG.random(len(u))<.017
    grit[particles]=RNG.gamma(2,.42,particles.sum())
    scratches=norm(filt(np.interp(dist,u,grit),670*pitch,4300*pitch,1))
    r=(.21*fibre+.185*tip+.28*shaft+.092*dust+.27*facets+.17*scratches)
    # A short stick/slip at high pressure follows the speed of the stroke.
    modulation=.86+.088*np.cos(TAU*dist*.00228)+.092*np.cos(TAU*dist*.00108)
    r*=modulation*(.79+.45*np.cos(k*4.9+force-.9)**2)
    r+=.115*texture(t,265,910)+.085*texture(t,780,2350)
    r*=pressure*np.maximum(.4,1+.19*lfo(t,52)+.18*lfo(t,93))*(.38+.72*speed)
    place(out,at,vol*r,p+drift*k)
    pulse(out,at+.002,vol*1.83,p,[(334,8,.44),(741,6,.45),(2350,4.6,.54),(3460,2.2,.35)],
          [(950,6200,.53)],3,pitch=pitch)
def pencil():
    x=blank(1.315)
    strokes=[(.036,.201,.95,-.14,.091, .4,.95),(.277,.103,.94,-.082,-.034,2.1,1.11),
             (.393,.188,.88,-.09,.127,-.4,1.04),(.721,.197,1.05,-.01,.095,1.9,.96),
             (.952,.076,.73,.084,-.045,3.,1.16),(1.033,.15,.84,.038,.082,-.7,.93)]
    for args in strokes: stroke(x,*args)
    for at in [.013,.686]:
        t=axis(.46)
        place(x,at,.084*texture(t,210,1240)*window(t,.08,.17),.02)
    return master(x,.81,152,8550,-5.8)

# Crinkling is a sum of many independent, very short pressure releases.
def paper_swish(x,at,d,amp,start,end,band,rate):
    t=axis(d)
    k=t/d
    p=start+(end-start)*(.5-.5*np.cos(np.pi*k))
    a=window(t,d*.43,d*.57)
    a*=np.maximum(.16,1+.25*lfo(t,26)+.18*lfo(t,51))
    tape=np.zeros(len(t))
    hit=RNG.random(len(t))<rate/SR
    tape[hit]=RNG.lognormal(-.24,.72,hit.sum())*RNG.choice([-1.,1.],size=hit.sum())
    snaps=.26*norm(filt(tape,710*band,5400*band))+.11*norm(filt(tape,295*band,1310*band))
    hiss=.36*texture(t,350*band,2180*band)+.26*texture(t,1580*band,6840*band)
    drumhead=norm(filt(RNG.normal(size=len(t)),154*band,357*band))
    fibers=snaps+hiss+.18*drumhead+.14*texture(t,2920,9420)
    place(x,at,amp*a*fibers,p)
def page():
    x=blank(1.023)
    paper_swish(x,.016,.178,.39,.16,.19,1.26,1775)
    paper_swish(x,.125,.209,.64,.19,.116,1.07,3400)
    paper_swish(x,.238,.255,.81,.14,-.058,.92,4800)
    paper_swish(x,.369,.314,.86,.045,-.24,.74,2760)
    paper_swish(x,.535,.194,.61,-.105,-.26,1.05,2680)
    paper_swish(x,.658,.184,.26,-.22,-.245,1.3,1240)
    leaf=[(223,11,.42),(418,8.7,.31),(780,6,.21),(1150,3,.24)]
    for at,vol,p,m in [(.084,.49,.18,1.4),(.195,.58,.109,1.06),(.277,.63,.06,1.16),
                       (.395,.92,-.01,.97),(.465,1.06,-.097,.77),(.517,.91,-.156,.87),
                       (.561,.72,-.19,1.24),(.608,.49,-.20,1.16),(.668,.54,-.20,1.04)]:
        pulse(x,at,vol,p,leaf,[(240,1580,.40),(1620,6350,.31)],6.9,.00052,m)
    pulse(x,.617,1.42,-.19,CASE,[(160,1190,.58),(1020,4950,.34)],9.4,.0009,.84,1.25)
    return master(x,.66,115,9150,-5.9)

def relay():
    x=blank(.325)
    arm=[(307,17,.53),(550,12,.55),(1020,7.9,.37),(1940,7,.24),(3260,3.3,.27)]
    pulse(x,.009,.29,.05,CASE,GRAIN,4,.00076,.79,1.32)
    pulse(x,.027,.74,.035,CLACK,GRAIN,3.3,pitch=.91)
    pulse(x,.035,1.15,.027,arm,GRAIN,5.6,.00016,.89,1.11)
    pulse(x,.038,.71,.027,CASE,GRAIN,4.8,.00021,.91,1.45)
    pulse(x,.041,.48,.012,CLACK,GRAIN,2.7,pitch=.69)
    pulse(x,.047,.25,.025,arm,GRAIN,3.4,pitch=.89)
    return master(x,1.15,99,6900,-5.3)
def projector():
    x=blank(.672)
    bolt=[(156,22,.37),(451,14,.45),(594,8,.32),(784,8,.50),(1260,8,.44),(2600,4,.18)]
    gate=[(621,14,.39),(1130,10,.41),(1954,9.5,.35),(2990,6,.18),(3210,4,.17)]
    pulse(x,.022,.79,-.06,bolt,GRAIN,4.6,pitch=.97)
    pulse(x,.031,.52,-.06,gate,GRAIN,2.7,pitch=1.04)
    t=axis(.31)
    speed=np.sin(np.pi*t/.31)**.67
    cyc=np.cumsum(43*speed)/SR
    rustle=(.055*texture(t,294,1356)+.039*texture(t,900,4850))*(1+.28*np.cos(TAU*cyc))
    motor=.024*np.sin(TAU*cyc*6)+.012*np.sin(TAU*cyc*9.11)
    place(x,.036,(motor+rustle)*speed,-.05+.095*t/.31)
    for i,at in enumerate([.076,.109,.139,.163,.186,.210,.237,.268,.309]):
        pulse(x,at,RNG.uniform(.126,.211),-.05+i*.013,gate,GRAIN,3.2,pitch=.77+.107*speed[n(at-.036)])
    pulse(x,.331,1.1,.062,bolt,GRAIN,5.8,.00031,.92)
    pulse(x,.337,.74,.04,gate,GRAIN,3.1,pitch=.96)
    pulse(x,.345,.47,.038,bolt,GRAIN,4.7,pitch=1.05)
    pulse(x,.371,.28,.022,gate,GRAIN,3.5,pitch=1.04)
    pulse(x,.407,.22,.03,bolt,GRAIN,3.4,pitch=1.18)
    return master(x,1.1,89,7650,-5.25)

def message():
    x=blank(.662)
    for at,f,amp,p,life in [(.012,415.305,.93,-.08,.050),(.114,554.365,.744,.081,.088)]:
        t=axis(.524)
        for ratio,v,d,ph in [(1,.87,1,.0),(2.005,.245,.56,.85),(3.026,.062,.41,-.28),
                              (4.174,.020,.26,.22),(.997,.123,1.13,.39)]:
            osc=np.sin(TAU*sweep(t,f*ratio,.035,.005)+ph)
            place(x,at,amp*v*osc*env(t,.0039,d*life),p)
        pulse(x,at,.065,p,[(621,7,.55),(1295,3,.21)],[(320,2900,.39)],4.5,.0012)
    return master(x,1.21,140,5200,-6.5)
def chime():
    x=blank(1.526)
    t=axis(1.5)
    f=1244.508
    for i,(r,a,d) in enumerate([(1,.64,.263),(1.0028,.32,.191),(2.113,.117,.087),
                                 (2.808,.059,.042),(3.761,.032,.027),(4.88,.013,.013),(.667,.22,.054)]):
        v=np.sin(TAU*sweep(t,r*f,.004,.007)+RNG.uniform(-1.2,1.2))
        place(x,.015,a*v*env(t,.00107,d),.035+(-1)**i*.081)
    pulse(x,.014,.32,.03,[(749,5,.42),(1456,6,.31),(2348,4,.37)],[(580,4210,.26)],2,.00022)
    return master(x,1.43,310,8650,-6.6)
def inhale():
    x=blank(.835)
    t=axis(.764)
    for p,offset in [(-.265,.021),(.265,.011)]:
        k=t/t[-1]
        airy=.51*texture(t,320,1160)+.23*texture(t,900,3600)+.14*texture(t,2330,6160)
        velour=.22*texture(t,153,540)+.18*texture(t,440,680)
        a=np.exp((t-.665)/.151)*(1+.095*lfo(t,14))*window(t,.132,.111)
        place(x,offset,a*(velour+airy*k**1.9),p*(1.14-.86*k))
    return master(x,1.,125,6850,-5.97)

# name, generator, recommended sync point (s), audition offset, audition trim, use
SPECS=[
    *((f'key{i+1}',lambda i=i:key(i),at,.26+i*.42,-3.1,desc) for i,(at,desc) in enumerate([
        (.022,'左侧字母键，较有分量'),(.018,'偏低的中排字母键'),(.021,'右侧短键，快速连打'),
        (.023,'中间短键，衔接停顿'),(.019,'偏亮的右侧键，回弹稍晚')])),
    ('enter',lambda:key(5),.025,2.52,-2.5,'提交对话，按下后有较软的回弹'),
    ('mouse',mouse,.015,3.12,-2.2,'切换视图或勾选参数，含抬指'),
    ('message',message,.012,3.71,-10.5,'对话气泡出现，第二音在 0.114 秒'),
    ('pencil',pencil,.038,4.81,-4.5,'病房书写，六笔之间留出一次换行'),
    ('page',page,.617,6.54,-4.7,'翻开手本或举纸，纸面落下时对齐'),
    ('relay',relay,.035,7.98,-2.8,'舞台灯通电或切黑'),
    ('projector',projector,.331,8.88,-3.4,'放映换镜或 A/B 版本切换，锁止时对齐'),
    ('inhale',inhale,.698,10.08,-5.3,'模型转到实拍，气流收束接画面'),
    ('chime',chime,.015,11.12,-11.5,'批准版本或挂带落掌，仅点一次')
]
def outwav(name,x):
    y=np.rint(np.clip(x,-.99995,.99995)*32768).astype('<i2')
    wavfile.write(ROOT/f'{name}.wav',SR,y)
    return y.astype(float)/32768
def run(destination):
    """Build a new bank. The sample clock and the per-effect seeds are fixed."""
    global RNG, ROOT
    ROOT=Path(destination).expanduser().resolve()
    ROOT.mkdir(parents=True,exist_ok=False)
    audition=blank(13.8)
    cues={}
    for i,(name,func,marker,offset,trim,desc) in enumerate(SPECS):
        RNG=np.random.default_rng(941331+101*i)
        y=outwav(name,func())
        place(audition,offset,y*gain(trim))
        peak_at=np.argmax(np.max(abs(y),axis=1))/SR
        cues[name]={'path':name+'.wav','duration':len(y)/SR,'transient':marker,
                    'peak_at':round(float(peak_at),5),'peak_dbfs':round(db(np.max(abs(y))),3),
                    'audition':round(offset,4),'audition_trim_db':trim,'use':desc}
    # One real-time typing phrase, separate from the individual key examples.
    for at,keyname,trim in [(12.19,'key1',-5.3),(12.301,'key4',-5.1),(12.392,'key2',-3.9),
                            (12.552,'key3',-4.4),(12.631,'key5',-5.2),(12.765,'enter',-3.5)]:
        rate,y=wavfile.read(ROOT/(keyname+'.wav'))
        place(audition,at+.7,y.astype(float)*(gain(trim)/32768))
    audition=outwav('audition',audition*(gain(-5.3)/np.max(abs(audition))))
    (ROOT/'cues.json').write_text(json.dumps(cues,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    log(f'已输出 {len(cues)} 件 48 kHz PCM 立体声 WAV 与试听 {len(audition)/SR} 秒，cues.json。')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Synthesize 14 foley sounds and a 13.8 s audition.')
    cli.add_argument('destination',type=Path,help='New directory, never overwritten')
    args=cli.parse_args()
    try: run(args.destination)
    except FileExistsError:cli.error('Choose a new output folder. Nothing was overwritten.')
