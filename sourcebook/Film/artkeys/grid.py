"""Compact inspection utility for short runs and chord changes."""
from probe import *
from scipy.ndimage import uniform_filter1d
def view(a,b,width=.17442,limit=.33):
    step=np.arange(a,b,width)
    for i,s in enumerate(step):
        start=int(round(s*hz))
        stop=int(round((s+width)*hz))
        cur=n[:,start:stop,:].max(0).mean(0)
        old=n[:,max(0,start-9):start,:].max(0).mean(0)
        onset=o[:,start-6:start+6,:].max((0,1))
        val=.55*cur+.25*(cur-old)+.3*onset
        chosen=[j for j in np.argsort(-val)[:7] if val[j]>limit and cur[j]>.27 and (onset[j]>.54 or cur[j]-old[j]>.22)]
        held=[j for j in np.argsort(-cur)[:8] if cur[j]>.32]
        if not chosen and i%4:continue
        print(f'{s:6.2f}'," ".join(f'{x+21}' for x in sorted(chosen)),'|'," ".join(f'{x+21}' for x in held))
if __name__=='__main__':
    for a,b in [(73.870,132.3),(132.464,435.6),(435.6,444.3)]:view(a,b)
