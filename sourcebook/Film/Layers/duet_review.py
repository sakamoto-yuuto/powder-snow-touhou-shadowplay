"""Inspect the two independently typeset layers during the TV duet without changing either layer."""
from unit import *
from ink import Typesetter
from edit import base_rgb,over
import numpy as np,cv2
cv2.setNumThreads(1)
class Coverage(Typesetter):
    def plate(self,name,tx,out=None,**values):
        if values['eligible']:
            t=tx['letters']
            assert t.size==(1920,1080) and t.components==4,(t.size,t.components)
            pixels=np.frombuffer(t.read(alignment=1),np.uint8).reshape((1080,1920,4))
            self.letters.append((name,np.ascontiguousarray(pixels[:,:,3]>=64,dtype='u1')))
        return super().plate(name,tx,out,**values)
def target(rows):
    if len(rows)!=2:return
    (a,m),(b,n)=rows
    count=[cv2.countNonZero(v)for v in [m,n]]
    if min(count)<2:return
    box=[cv2.boundingRect(v)for v in [m,n]]
    both=cv2.countNonZero(cv2.bitwise_and(m,n))
    x,y,w,h=box[0];s,t,d,k=box[1]
    lower=max(s-x-w,x-s-d,y-t-k,t-y-h,0)
    sep=lower
    if lower<=20:
        distance=cv2.distanceTransform(1-m,cv2.DIST_L2,3)
        sep=round(float(cv2.minMaxLoc(distance,mask=n)[0]),1)
    return (a,b,count,both,box,sep)
def main():
    proof=HERE/'evidence'/'stack'
    proof.mkdir(parents=True,exist_ok=True)
    record=[];ink=Coverage('TV',output('TV','plate'))
    ids=[14691,14795,14861,14896,15622,15646,15677,15709,17542,17576,17608,17622]
    photos={}
    try:
        for first,stop in [(14691,14692),(14795,14796),(14861,14862),(14896,14897),(15616,15722),(17524,17632)]:
            for f in range(first,stop):
                ink.letters=[]
                buf=ink.frame(f)
                q=target(ink.letters)
                if ink.count==2:record.append((f,q))
                if f in ids:
                    visible=over(base_rgb('TV',f),np.frombuffer(buf,np.uint8).reshape(1080,1920,4))
                    photos[f]=cv2.resize(visible,(576,324),interpolation=cv2.INTER_AREA)
            journal('TV typeset check',first,stop,len(record))
    finally:
        ink.reader.finish()
        ink.ctx.release()
    board=np.vstack([np.hstack([photos[i]for i in ids[k:k+2]]) for k in range(0,len(ids),2)])
    assert cv2.imwrite(str(proof/'pairs.jpg'),board[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,95])
    n=[(f,q)for f,q in record if q]
    collisions=[f for f,q in n if q[3]>0]
    closest=min((q[-1],f)for f,q in n)if n else None
    result=dict(samples=ids,both=len(record),active=len(n),intersect=collisions,closest_px=closest,threshold=64,
                method='Per-frame opacity masks of the two native letters textures before halo/edge colouring. Lower bound by box separation when >20px and distance transform closer.',frames=record)
    write(proof/'type.json',result)
    journal('paired panels',len(record),'active',len(n),'overlaps',len(collisions),'nearest',closest)
    assert len(record)==202 and len(n)>175
if __name__=='__main__':main()
