from layout import *
import json
rows=json.loads((here/'notes.json').read_text('utf8'))
q=np.load(here/'notes.npz')['press']
for h in ['L','R']:
    items=[r for r in rows if r['hand']==h]
    last={}
    conflicts=[]
    for r in items:
        k=r['finger']
        if k in last and r['frame']<=last[k]['end_frame']:conflicts.append((r['frame'],k,last[k]['midi'],r['midi']))
        last[k]=r
    speeds=[(abs(a['wrist_x']-b['wrist_x'])/(b['start']-a['start']),a['start'],b['start']) for a,b in zip(items,items[1:]) if a['frame']!=b['frame']]
    print(h,'conflicts',conflicts,'speed peaks',sorted(speeds,reverse=True)[:6])
for r in rows:
    if 11.3<r['start']<12 or 17.6<r['start']<21 or 100<r['start']<101.4 or r['activity']<.14: print(r['start'],r['end'],r['midi'],r['hand'],r['finger'],r['wrist_x'],r['activity'])
times=[(a['wrist_x']-b['wrist_x'],a['start'],a['midi'],b['midi']) for i,a in enumerate(rows) if a['hand']=='L' for b in rows[max(0,i-5):i+6] if b['hand']=='R' and a['frame']<=b['end_frame'] and b['frame']<=a['end_frame']]
print('interwrist',sorted(times)[:10])
print('active press',q.shape,q.dtype,q.min(),q.max(),len(rows))
