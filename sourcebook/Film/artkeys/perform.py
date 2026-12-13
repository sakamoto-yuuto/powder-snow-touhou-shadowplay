"""Performable piano reduction of Live FLV. No audio is generated or republished."""
from attack import *
from itertools import combinations
from math import sqrt,cos,pi
import os
FPS=60
N=27072
def hands(notes):
    return [int(m) for m in notes.split('+') if m]
def handwritten():
    out=[]
    for filename in ['solo.txt','bridge.txt']:
        for row in (here/filename).read_text('utf-8-sig').splitlines():
            if not row or row.startswith('#'):continue
            s,ch=row.split();a,b=ch.split('/')
            out.append((float(s),hands(a),hands(b),'ear'))
    return out
def candidates(s):
    h=round(s*hz)
    b=n[:,h-16:h-3].max(0).mean(0)
    c=n[:,h+1:h+15].max(0).mean(0)
    f=n[:,h+1:h+22].max(0).max(0)
    a=o[:,h-5:h+6].max((0,1))
    return c+np.maximum(c-b,0)*.38+a*.24+f*.1, c, a, c-b
def playable(a,b):
    return abs(a-b)<=12 and abs(keyx[a]-keyx[b])<=17.15
def accompaniment():
    beats=score['beats']
    strong=set(score['downbeats'])
    result=[]
    lastl=lastr=-20
    previous=[40,65]
    for i,s in enumerate(beats):
        if not 132<s<433.1:continue
        for j in [0,1,2,3]:
            start=s+(beats[i+1]-s)*j*.25
            lead=(231<start<253.4 or 391.9<start<433.1)
            slow=(344.5<=start<391.9)
            refrain=203<start<229 or 301.25<start<344.5
            if j%2 and not lead:continue
            if 230.1<start<231.12:continue
            actual=nearest(start,.050)
            st=pulse[round(actual*200)]
            if st<.33:actual=round(start,3)
            v,c,a,b=candidates(actual)
            l=[];r=[]
            # Find a physical bass note, favor strong roots and compact movement.
            bass=list(range(30,56))
            weight=lambda p:v[p-21]-.012*abs(p-previous[0])+.14*(p<47)+.05*(p<40)
            root=max(bass,key=weight)
            if j%2==0 and c[root-21]>.245 and (j==0 or actual-lastl>.74 or (b[root-21]>.27 and root!=previous[0])):
                if actual-lastl>.81 or previous[0]!=root or (s in strong and not j):
                    l=[root];lastl=actual;previous[0]=root
                    if (refrain or lead) and s in strong and not j and root<41 and c[root-9]>.37:l.append(root+12)
            # Melody and prominent upper harmonies. Drop quiet, repeated sustain.
            upper=[p for p in range(57,86) if c[p-21]>.21]
            if upper:
                weight=lambda p:v[p-21]-.012*abs(p-previous[1])+.25*b[p-21]+(.16 if lead else .085)*(p>=65)+(.18 if lead and p>=72 else 0.)
                top=max(upper,key=weight)
                attack=b[top-21]>.21 or a[top-21]>.72
                if j%2 and (top==previous[1] or b[top-21]<.24 or c[top-21]<.33):continue
                if actual-lastr>.78 or (top!=previous[1] and (j==0 or attack)) or (j==0 and (s in strong or b[top-21]>.18)):
                    previous[1]=top
                    lastr=actual
                    r=[top]
                    if not j and (s in strong or (not slow and st>1.35)):
                        pitches=[p for p in upper if abs(p-top) in [3,4,5,7,8,9] and c[p-21]>.36]
                        if pitches:r.append(max(pitches,key=lambda p:c[p-21]-.02*abs(p-64)))
            if l or r:result.append((actual,sorted(l),sorted(r),'reduction'))
    return result
def poses(hand,chord):
    # Centimetres from the central metacarpal to the relaxed finger tips.
    sign=1 if hand=='R' else -1
    span=abs(keyx[chord[-1]]-keyx[chord[0]])
    for f in combinations(range(1,6),len(chord)):
        fingers=f if sign==1 else f[::-1]
        if span>13.4 and (1 not in f or 5 not in f):continue
        if span>10. and (1 not in f or max(f)<4):continue
        if span>6. and max(f)-min(f)<2:continue
        if span>4.4 and max(f)-min(f)<2 and 1 not in f:continue
        if span>0 and span<4.5 and max(f)-min(f)>2:continue
        offs=np.array([5.15,2.05,.05,-1.87,-3.95])[np.asarray(fingers)-1]*sign
        size=np.clip(span/max(.1,abs(offs[0]-offs[-1])),.84,1.82) if span else 1
        center=[keyx[p]-d*size for p,d in zip(chord,offs)]
        wrist=sum(center)/len(center)
        cost=.04*sum((x-wrist)**2 for x in center)+.32*(size-1)**2
        cost+=sum(.42 if m not in white and k==1 else .145 if m not in white and k==5 else .055 if k in [1,5] else .015 if k==4 else .0 for m,k in zip(chord,fingers))
        cost+=sum(.15*max(0,abs(keyx[m]-keyx[z])-3.9*abs(k-y)-1.3)**2 for (m,k),(z,y) in combinations(zip(chord,fingers),2))
        yield float(cost),fingers,round(float(wrist),3)
def fingering(hand,groups):
    choices=[]
    for s,keys,src in groups:
        now=[]
        for cost,fingers,wrist in poses(hand,keys):
            if not choices:
                now.append((cost,fingers,wrist,0))
                continue
            dt=s-groups[len(choices)-1][0]
            prev=groups[len(choices)-1][1]
            def edge(row):
                prevcost,old,palm,_=row
                jump=(wrist-palm)**2*min(.095,.0049/max(.05,dt)**1.65)
                extra=0.
                if dt<.66:
                    for fk,pk in zip(fingers,keys):
                        for fo,po in zip(old,prev):
                            if fk==fo and pk!=po:extra+=2.55*max(0,.5-dt)
                            if pk==po and fk!=fo:extra+=.8*max(0,.57-dt)
                            if (fk-fo)*(pk-po)*(1 if hand=='R' else -1)<0 and 1 not in [fk,fo]:extra+=1.7*max(0,.57-dt)
                return prevcost+jump+extra
            c,index=min((edge(row),k) for k,row in enumerate(choices[-1]))
            now.append((cost+c,fingers,wrist,index))
        assert now, (hand,s,keys)
        choices.append(now)
    f=min(range(len(now)),key=lambda j:now[j][0])
    results=[]
    for states in choices[::-1]:
        _,fingers,wrist,f=states[f]
        results.append((fingers,wrist))
    return results[::-1]
def prepare(sequence):
    songs=[]
    press=np.zeros((N,88),'f')
    for hand in ['L','R']:
        groups=[(s,L if hand=='L' else R,src) for s,L,R,src in sequence if (L if hand=='L' else R)]
        fingers=fingering(hand,groups)
        for idx,((start,chord,src),(fing,wrist)) in enumerate(zip(groups,fingers)):
            frame=round(start*FPS)
            nxt=groups[idx+1][0] if idx+1<len(groups) else 443.
            jump=abs(fingers[idx+1][1]-wrist) if idx+1<len(groups) else 0.
            strong=float(pulse[round(start*200)])
            # At note onset the hammer has escaped and the key is almost at bottom.
            vel=min(1.,.31+.53*(1-np.exp(-strong*.97))+.09*(len(chord)>1))
            down=2 if vel>.56 else 3
            dur=(nxt-start)
            sustain=min(1.42,max(.086,dur*.86-min(.28,.009*jump)))
            if start<3.:sustain=1.53-(start-2.727)
            if 19.2<start<20.:sustain=1.62-(start-19.29)
            if 11.5<start<12.:sustain=.97-(start-11.55)
            if 17.6<start<18.:sustain=.93-(start-17.705)
            if start==440.670:sustain=1.62
            for m,f in zip(chord,fing):
                n0=round(start*hz);k=m-21
                end=frame+max(4,round(sustain*FPS))
                if idx+1<len(groups):
                    same=m in groups[idx+1][1] or f in fingers[idx+1][0]
                    if same:end=min(end,round(nxt*FPS)-(5 if m in groups[idx+1][1] else 3))
                end=max(frame+2,end)
                release=4
                envelope=np.arange(frame-down,end+release+1)
                depth=np.clip(np.minimum(1+(envelope-frame)/down,1-(envelope-end)/release),0,1)
                press[envelope,k]=np.maximum(.5-.5*np.cos(pi*depth),press[envelope,k])
                row=dict(start=start,end=round(end/FPS,5),frame=frame,end_frame=end,midi=int(m),key=pname(m),hand=hand,finger=f,vel=round(float(vel),3),wrist_x=wrist,source=src,
                         activity=round(float(n[:,n0:n0+11,k].max()),3),onset=round(float(o[:,n0-4:n0+5,k].max()),3))
                songs.append(row)
    songs.sort(key=lambda r:(r['frame'],r['midi']))
    return press,songs
def write():
    seq=sorted(handwritten()+accompaniment())
    press,songs=prepare(seq)
    print(len(seq),'chord groups',len(songs),'notes')
    for x,y in [(0,22.3),(22.3,73.87),(73.87,132),(132,231),(231,253.4),(253.4,344.5),(344.5,392.1),(392.1,433.1),(433.1,450)]:
        sub=[r for r in songs if x<=r['start']<y]
        print(x,y,len(sub),'pitch range',min(r['midi'] for r in sub),max(r['midi'] for r in sub),'activity',np.round(np.percentile([r['activity'] for r in sub],[10,50,90]),3))
    for row in songs[:18]:print(row)
    print('frame range',press.shape,press.min(),press.max(),'polyphony',np.max((press>.5).sum(axis=1)))
    assert all(press[r['frame'],r['midi']-21]==1. for r in songs)
    assert all(a[0]>=2.72 for a in seq)
    def atomic(name,data):
        temp=here/(name+'.tmp')
        temp.write_bytes(data)
        temp.replace(here/name)
    import io
    buf=io.BytesIO()
    np.savez_compressed(buf,press=press)
    atomic('notes.npz',buf.getvalue())
    atomic('notes.json',('[\n'+',\n'.join(json.dumps(s,ensure_ascii=False) for s in songs)+'\n]\n').encode())
if __name__=='__main__':print(os.getpid(),flush=True);write()
