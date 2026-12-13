"""Authoring coordinates in cm. Positive X is the bass end."""
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
W=2.36
notes=range(21,109)
alter={1:0.23,3:-0.23,6:0.28,8:0.,10:-0.28}
white=[i for i in notes if i%12 not in alter]
keyx={m:(25.5-i)*W for i,m in enumerate(white)}
for m in notes:
    if m not in white: keyx[m]=.5*(keyx[m-1]+keyx[m+1])+alter[m%12]
anchors=np.array([(keyx[m],-3.65,74) if m in white else (keyx[m],-7.1,75.25) for m in notes],'f')
pivots=np.array([(keyx[m],-24,73) for m in notes],'f')
bench=np.array((0,45,49),'f')
pedals=np.array([(x,-13.2,6.3) for x in (5.7,0,-5.7)],'f')
angle=np.float32(-.049)
meta=dict(anchors=anchors,pivots=pivots,bench=bench,pedals=pedals,angle=angle)
if __name__=='__main__':
    assert len(white)==52 and np.all(np.diff(anchors[:,0])<0)
    np.savez(here/'anchors.npz',**meta)
    print([(i,anchors[i-21]) for i in (21,60,61,64,69,108)])
