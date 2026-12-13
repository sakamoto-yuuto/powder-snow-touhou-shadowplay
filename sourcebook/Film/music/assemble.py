from meter import *
from phrases import originals,structure
import math

def rounded(x): return round(float(x),3)
def rhythm():
    # Directly observed, separated rubato runs. A first beat is marked only
    # where at least one full bar repeats. Notes in suspensions live in accents.
    segments=[]
    def segment(tag,beat,bar,certainty):
        segments.append(dict(name=tag,beats=[rounded(x) for x in beat],downbeats=[rounded(x) for x in bar],confidence=certainty))
    segment('高音动机 A',[6.97,7.75,8.52,9.30,10.07,10.85,11.725],[],'medium')
    segment('高音动机 B',[13.17,13.95,14.725,15.50,16.27,17.05,17.785],[],'medium')
    segment('左手进入',[22.305,23.075,23.845,24.620,25.380,26.160,26.88,27.645,28.515],[23.075,26.16],'medium')
    # Pulse peaks agree within a few ms for both two verse-like piano phrases.
    keys=.48*norm(c)[:7].mean(axis=0)+.2*bright+.45*norm(f)[:7].mean(axis=0)
    piano=np.r_[np.linspace(29.24,52.245,33)[:-1],np.linspace(52.245,66.19,21)]
    v,at=nearby(keys,piano,.033)
    piano=np.where(v>.13,at,piano)
    segment('钢琴展开',piano,piano[::4],'high')
    segment('华彩',[67.73,68.49,69.20,69.935,70.64,71.425],[],'medium')
    # Use the quarter pulse at 86 as a prior only. Weight local phase by
    # attacks with agreement across several bands, restraining late snares.
    hits=.57*pulse+.23*bright+.30*kick+.12*mid
    amp,at=nearby(hits,nom,.05)
    weight=np.minimum(np.maximum(amp-.19,0),.75)**1.5
    weight*=np.exp(-((at-nom+.016)/.049)**2/2)
    smoothDelta=smooth((at-nom)*weight,5)/smooth(weight,5)
    model=nom+smoothDelta
    delta=at-model
    alpha=np.clip((amp-.24)/.4,0,1)*np.clip((.031-np.abs(delta))/.019,0,1)
    direct=model+alpha*delta
    direct[0]=73.87
    # Measured kick burst with sustained silence after the 4th note.
    for target in [126.875,127.565,128.27,128.965,231.52]:
        k=np.argmin(np.abs(direct-target)); assert abs(direct[k]-target)<.03
        direct[k]=target
    segment('前奏至第一轮问句',direct[:142],direct[:142:4],'high')
    direct[512:]=[431.05,431.745,432.46,433.175]
    segment('尾音悬停后至尾奏',direct[142:],direct[142::4],'high')
    segment('渐慢收束',[433.895,434.74,435.345,436.125],[435.345],'medium')
    rel=(amp>=.50)&(np.abs(at-model)<.05)&(nom<431)
    stats={'reliable_count':int(rel.sum()),'grid_count':int((nom<431).sum()),'median_abs_error_ms':rounded(np.median(abs(delta[rel]))*1e3),'p90_abs_error_ms':rounded(np.percentile(abs(delta[rel]),90)*1e3)}
    return segments,stats

def sections():
    sections=structure()
    fixes={0:(0,'2.727、2.765、2.830、2.900 秒四个琶音，和声悬住。'),
        22.29:(22.305,None),29.22:(29.24,None),46:(46.495,None),60:(59.92,None),
        90.5:(90.62,None),97.91:(97.93,None),118.51:(118.515,None),126.86:(126.875,'126.875、127.565、128.270、128.965 秒齐击后收住。'),
        231.16:(231.175,'器乐在第一记低鼓前约三分之一秒先起，231.520 秒鼓组落下。'),
        242.65:(242.665,None),433.4:(433.175,'节奏放宽，旋律下行至末和弦。'),
        436.1:(436.125,None),443.61:(443.63,'443.630 秒短促起拍，443.830 秒低鼓落定。'),
        446.4:(446.34,'峰值低于 −50 dBFS，约 448.56 秒后归零。')}
    for row in sections:
        t2,txt=fixes.get(row['start'],(row['start'],None))
        row['start']=t2
        if txt: row['notes']=txt
    for row,nxt in zip(sections,sections[1:]): row['end']=nxt['start']
    return sections

def make():
    lines,rests,voc=originals()
    seg,stats=rhythm()
    beats=sum([row['beats'] for row in seg],[])
    bars=sum([row['downbeats'] for row in seg],[])
    print('stats',stats,'beats,bars',len(beats),len(bars))
    print('bars',bars)
    assert all(a<b for a,b in zip(beats,beats[1:]))
    return dict(duration=451.2,fps=60,frames=27072,origin='interlude FLV, AAC 48 kHz, first sample = 0s',stage='meter and lyrics final',lines=lines,sections=sections(),beats=beats,downbeats=bars,rests=rests,vocalises=voc,rhythm_regions=[dict(name=s['name'],start=s['beats'][0],end=s['beats'][-1],confidence=s['confidence']) for s in seg],pulse_validation=stats)
