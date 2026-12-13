from base import *
from collections import Counter
import hashlib
s=read(dst/'score.json')
sy=read(dst/'syllables.json')
onsets=read(dst/'onsets.json')
m=np.load(dst/'mouth.npz')
c=np.load(dst/'curves.npz')
z=np.load(dst/'measurement.npz')
text=read(studio/'words/lines.json')
def rep(v):return round(float(v),5)
def ftime(t):return int(round(t*60))
def span(a,b):return slice(ftime(a),ftime(b))
def measured(a,b):
    q=z['rms'][int(a*200):int(b*200)]
    return max(-100,10*np.log10(np.mean(q**2)+1e-12))
def validate():
    assert len(text)==len(s['lines'])==38
    assert s['duration']==451.2 and int(s['duration']*60)==s['frames']==27072 and s['fps']==60
    assert z['samples'].item()==21656560
    assert len(sy)==43 and sum(len(item['syllables']) for item in sy)==388
    assert s['sections'][0]['start']==0 and s['sections'][-1]['end']==451.2
    for a,b in zip(s['sections'],s['sections'][1:]): assert a['start']<a['end']==b['start']
    for i,(a,b) in enumerate(zip(text,s['lines']),1):
        assert i==b['id'] and a['ja']==b['jp'] and a['zh']==b['zh']
        assert a['start']==b['start'] and a['end']==b['end']
        assert {'yuki':'Y','rina':'R','duet':'B'}[a['speaker']]==b['singer']
        assert ''.join(g['jp'] for g in b['groups'])==a['ja']
        assert b['voice_start']==b['groups'][0]['start'] and b['voice_end']==b['groups'][-1]['end']
        assert all(b['voice_start']<=g['start']<g['end']<=b['voice_end'] for g in b['groups'])
    print('source text and caption times identical:',len(text),'lines, groups',sum(len(line['groups']) for line in s['lines']),'singers',dict(Counter(q['singer'] for q in s['lines'])))
    print('sections',len(s['sections']),'accents',len(s['accents']),'kicks',len(s['kicks']),'fine events',len(onsets))
    assert all(m[k].dtype==np.float32 and m[k].shape==(27072,) and m[k].min()>=0 and m[k].max()<=1 and np.isfinite(m[k]).all() for k in m.files)
    assert set(m.files)=={'Y','Y_round','R','R_round'}
    assert all(c[k].dtype==np.float32 and c[k].shape==(27072,) and np.isfinite(c[k]).all() for k in c.files)
    assert np.max(np.abs(np.arange(27072)/60-c['time']))<.00002
    for values in (s['beats'],s['downbeats'],s['kicks'],[r['time'] for r in onsets],[r['time'] for r in s['accents']]):
        assert all(0<a<b<s['duration'] for a,b in zip(values,values[1:]))
    assert set(s['downbeats']).issubset(s['beats'])
    assert len(s['kicks'])==len(s['kicks_strength'])
    print('beats/downbeats',len(s['beats']),len(s['downbeats']))
    print('pitch-clock',s['pulse_validation'])
    consonants=[]; rounded=[]; strength=[]; nteeth=[]; breath=[]
    for who in ['Y','R']:
        jaw=m[who]; roll=m[who+'_round']
        total=[]
        for row in sy:
            if row['singer'] not in ('B',who):continue
            ps=row['syllables']
            a=ps[0]['start']; b=ps[-1]['end']
            total.append(jaw[span(a,b)].max())
            for q in ps:
                n=ftime(q['start']);end=ftime(q['end'])
                y=q['phone']
                if y.startswith(('m','b','p')):consonants.append(float(jaw[n]))
                if y.startswith('n'):nteeth.append(float(jaw[n]))
                if y in ('you','yu','u','hoo','huu','uu'):
                    rounded.append(float(roll[n:end].max()))
            if row['id']<=38:
                for g in s['lines'][row['id']-1]['groups']:
                    assert jaw[span(g['start'],g['end'])].max()>.19,(row['id'],g)
        assert min(total)>.28
        print(who,'verified singer entries',len(total),'peak range',rep(min(total)),rep(max(total)),'delta',rep(np.abs(np.diff(jaw)).max()),'round delta',rep(np.abs(np.diff(roll)).max()))
        assert np.abs(np.diff(jaw)).max()<.153 and np.abs(np.diff(roll)).max()<.15
        for a,b in [(0,131.9),(229.05,253.33),(392.23,451.2)]:
            assert jaw[span(a,b)].max()==0 and roll[span(a,b)].max()==0
        for when,width,am in s['inhales'][who]+s['inhales']['B']:
            breath.append(jaw[ftime(when)])
    print('bilabial closure samples',len(consonants),'max',rep(max(consonants)),'alveolar median',rep(np.median(nteeth)))
    print('rounded samples',len(rounded),'min peak',rep(min(rounded)),'median peak',rep(np.median(rounded)),'breath openings',rep(min(breath)),rep(max(breath)))
    assert max(consonants)<.021 and min(rounded)>.41
    assert min(breath)>.06 and max(breath)<.24
    assert m['R'][span(131.90,187.33)].max()==0
    assert m['Y'][span(253.4,285.14)].max()==0
    assert m['Y'][span(379.6,382.8)].max()==0
    assert m['R_round'][span(379.6,382.8)].mean()>.78
    assert m['Y_round'][span(324.7,325.4)].mean()>.80 and m['R_round'][span(324.7,325.4)].mean()<.30
    print('interval true_stereo_RMS_dBFS  Y Y_round R R_round')
    for a,b in [(0,2.60),(2.72,3.05),(126.86,129.20),(132.05,132.85),(145.73,145.91),(187.55,188.10),
                (203.55,204.42),(226.8,227.58),(231.17,232.00),(253.48,254.3),(285.34,286.43),(301.25,302.21),
                (324.70,325.45),(344.64,345.60),(362.21,362.41),(368.96,369.95),(379.70,382.50),
                (387.6,389.25),(393.0,394.0),(443.60,444.1),(446,447),(449,451.2)]:
        print(f'{a:.3f}-{b:.3f}',f'{measured(a,b):.2f}',*[f'{m[k][span(a,b)].mean():.3f}' for k in ('Y','Y_round','R','R_round')])
    for name in ['score.json','mouth.npz','curves.npz','syllables.json','onsets.json']:
        print(name,hashlib.sha256((dst/name).read_bytes()).hexdigest())
    print('PASS')
if __name__=='__main__':validate()
