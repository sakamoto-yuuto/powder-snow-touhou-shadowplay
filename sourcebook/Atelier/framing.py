import sys,numpy as np,json
from pathlib import Path
from directions import *
from phrasing import smooth
ROOT=Path(__file__).resolve().parent
def projection_set(score,new=False):
    eye={r:score['actor_'+r+'_eye']for r in 'YR'}
    tracking={r:np.stack([smooth(q,.195)for q in b.T],axis=1)for r,b in eye.items()}
    m=np.array([projection(camera_at(i,{r:b[i]for r,b in tracking.items()}))for i in range(FRAMES)],'f8')if new else None
    if not new:
        cache={k[7:]:score[k]for k in score.files if k.startswith('camera_')}
        m=np.array([projection({k:cache[k][i]for k in ('eye','normal','up','right','height','distance')}) for i in range(FRAMES)],'f8')
    def screen(p):
        a=np.einsum('ijk,ik->ij',m[:,:,:3],p)+m[:,:,3]
        return (.5+.5*a[:,0]/a[:,3],.5-.5*a[:,1]/a[:,3])
    def point(r,p):return np.einsum('ijk,k->ij',heads[r][:,:3,:],np.r_[p,1.])
    def foot(r,p):
        x,y,s,d=BLOCK[r]
        return np.array([x+s*p[0],y+s*p[1],s*p[2]])+np.zeros_like(eye[r])
    heads={r:score['actor_'+r+'_head'] for r in 'YR'}
    boxes={}
    for r in 'YR':
        cap=[(0.,-.57,163.36 if r=='Y'else 162.47),(0.,12.68 if r=='R'else 5.,161.73 if r=='Y'else 163.824),(-7.85,5.915,160.42 if r=='Y'else 162.4),(7.85,5.915,160.05 if r=='Y'else 162.62)]
        headroom=np.array([screen(point(r,p))[1]for p in cap]).min(0)
        shoes=np.array([screen(foot(r,p))[1]for p in [(3.3,-13,0.),(-3.3,-13,.0),(0.,1.,.0)]]).max(0)
        chin=screen(point(r,(0,-6.86,139.11)))[1]
        x,y=screen(point(r,(0.,-8.35,148.33)))
        corners=[screen(point(r,p))[0]for p in [(7.84,0.,148.73),(-7.84,0.,148.73),(0.,-9.66,147.16)]]
        lo=np.min(corners,0);hi=np.max(corners,0)
        lips=screen(score['actor_'+r+'_mouth'])
        mike=screen(score['actor_'+r+'_mic'])
        boxes[r]=dict(x=x,y=y,l=lo,h=hi,top=headroom,shoe=shoes,chin=chin,lips=lips[1],mic=mike[1])
    return boxes
def analyse(tag,new=False):
    score=np.load(ROOT/'score'/(tag+'.npz'))
    b=projection_set(score,new)
    records=[]
    for i,c in enumerate(CUTS):
        cut=slice(c.i,c.last)
        row=[f'{i+1:02} {c.subject}']
        r='YR'if c.subject=='B'else c.subject
        v=lambda k:np.concatenate([b[n][k][cut]for n in r])
        row+=['head=%2.0f..%2.0f'%(v('top').min()*100,v('top').max()*100),'eyes=%2.0f..%2.0f'%(v('y').min()*100,v('y').max()*100)]
        if v('shoe').min()<1.23:row+=['feet %.0f..%.0f'%(v('shoe').min()*100,v('shoe').max()*100)]
        if r!='YR':
            r2='Y' if r=='R'else 'R'
            other=b[r2]
            l,h=other['l'][cut],other['h'][cut]
            edge=((l<0.)&(h>.0))|((h>1.)&(l<1.))
            row+=['other=%3.0f..%3.0f split=%d'%(l.min()*100,h.max()*100,edge.sum())]
        print(' '.join(row))
        records.append(row)
    return records
if __name__=='__main__':analyse(sys.argv[1],'--new'in sys.argv)
