"""Screen every delivered cut for one-frame jumps and unintended holds. Review flags by eye."""
from unit import *
from assemble import NAMES
from collections import deque
import argparse,cv2,numpy as np
cv2.setNumThreads(1)
EVIDENCE=HERE/'evidence'
WIDTH,HEIGHT=320,180
def mad(a,b):return cv2.mean(cv2.absdiff(a,b))[0]
class Watch:
    def __init__(self):
        self.n=0;self.prev=None;self.old=None;self.history=[];self.flash=[];self.same=0
        self.still=None;self.holds=[];self.edges=[]
    def end(self,i):
        if self.still is not None:
            self.holds.append([self.still,i]);self.still=None
    def push(self,frame):
        k=self.n
        if k:
            d=mad(self.prev,frame)
            if not d:self.same+=1
            if d<.022:
                if self.still is None:self.still=k-1
            else:self.end(k-1)
            if k>=2:
                t=min(d,self.history[-1])
                if t>10:
                    skip=mad(self.old,frame)
                    if skip<min(6,t*.25):self.flash.append([k-1,round(t,3),round(skip,3)])
            if k%1800==0:self.edges.append([k,round(d,4)])
            self.history.append(d)
        self.n+=1;self.old,self.prev=self.prev,frame
    def finish(self,min_count=25):
        self.end(self.n-1)
        holds=[v for v in self.holds if v[1]-v[0]+1>=min_count]
        values=np.array(self.history)
        return dict(count=self.n,exact_pairs=self.same,holds=holds,flash=self.flash,rolls=self.edges,
            rate_mean=round(float(values.mean()),6),rate_percentiles=[round(float(v),6) for v in np.percentile(values,[1,10,50,90,99,99.9])],
            check='Every decoded frame, area-resized 320x180 monochrome. Values 0..255. Holds are low-change review candidates, not proof of duplication.')
def compare(first,second):
    # For obvious differences, check whether the previous or the next reference image is a closer match.
    triples=deque(maxlen=3);errs=[];flags=[]
    for i,(a,b)in enumerate(zip(first,second,strict=True)):
        d=mad(a,b);errs.append(d);triples.append((a,b))
        if i<2 or errs[-2]<2.:continue
        before=mad(triples[0][0],triples[1][1])
        after=mad(a,triples[1][1]);here=errs[-2]
        if min(before,after)<.50*here:flags.append([i-1,-1 if before<after else 1,round(here,4),round(min(before,after),4)])
    values=np.array(errs)
    worst=[[int(k),round(float(values[k]),6)]for k in np.argsort(values)[-15:][::-1]]
    return dict(count=len(errs),mean=round(float(values.mean()),6),max=round(float(values.max()),6),
        p99=round(float(np.percentile(values,99)),6),largest=worst,different_neighbour=flags)
def path(title):return ROOT/'out'/(NAMES[title]+'.mp4')
def frames(title,v):
    p=path(title)
    cmd=['ffmpeg','-v','error','-xerror','-nostdin','-threads','3','-i',str(p),'-map','0:v:0','-an',
        '-filter_threads','1','-vf',f'extractplanes=y,scale={WIDTH}:{HEIGHT}:flags=area,format=gray',
        '-fps_mode','passthrough','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE,bufsize=2*WIDTH*HEIGHT)as sub:
        journal('motion read',title,sub.pid,p)
        try:
            while True:
                block=sub.stdout.read(WIDTH*HEIGHT)
                if not block:break
                assert len(block)==WIDTH*HEIGHT
                raw=np.frombuffer(block,np.uint8).reshape(HEIGHT,WIDTH)
                v.push(raw)
                if v.n%6000==0:journal('motion check',title,v.n)
                yield raw
            assert sub.wait()==0
        finally:
            sub.stdout.close()
            if sub.poll()is None:sub.terminate()
            sub.wait()
def source(title):
    p=path(title);info=json.loads((EVIDENCE/('published-'+title+'.json')).read_text('utf8'))
    assert p.resolve()==Path(info['destination']) and sha(p)==info['sha']
    return info['sha']
def main(title):
    digest=source(title);v=Watch();pair={}
    if title=='Live-UHD':
        reference=source('Live')
        pair=compare(frames('Live',Watch()),frames(title,v));pair['reference']=reference
        journal('HD vs UHD',pair['mean'],pair['max'],'shift flags',len(pair['different_neighbour']))
    else:
        for _ in frames(title,v):pass
    d=v.finish()
    assert d['count']==props('Live'if title=='BW'else title)[2]
    d.update(title=title,sha256=digest,against_hd=pair,date=time.strftime('%FT%T%z'))
    q=EVIDENCE/('cadence-'+title+'.json');write(q,d)
    journal('motion report',title,d['count'],'holds',len(d['holds']),'flash',len(d['flash']),'identical adjacent pairs',d['exact_pairs'],q)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('title',choices=NAMES,nargs='+')
    for entry in parser.parse_args().title:main(entry)
