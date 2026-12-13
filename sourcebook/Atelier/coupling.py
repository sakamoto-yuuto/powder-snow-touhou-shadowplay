"""Frame queue with one request in flight, fixed memory, no caches of individual frames."""
import sys,subprocess,uuid,os,json,time,atexit
from pathlib import Path
import numpy as np
from gallery import log,ROOT,Stock
from relay import shared,LIMIT
from directions import CUTS
BLENDER=os.environ.get('SNOW_BLENDER','blender')
class Skin:
    def __init__(self,info):
        self.role=info['role'];self.cc=bool(info['fast']);self.cache=Path(info['path'])
        self.moving=info['dynamic']
        self.h,self.transforms,self.p,self.n=shared(info['name'],self.moving)
        self.src=Stock(Path(info['path']))
        self.mark=self.transforms[LIMIT].T
        self.head=self.transforms[LIMIT+1].T
        assert self.src.v.shape==(info['n'],12)
    def digest(self):
        return dict(moving=self.moving,xyz=self.p.min(axis=0).tolist(),normals=float(np.mean(np.linalg.norm(self.n,axis=1))),place=self.mark[:3,3].tolist())
class Connection:
    def __init__(self,tag,start=0,threads=5,release=True,fast=False):
        assert tag.isalnum()
        self.tag=tag
        self.score=np.load(ROOT/'score'/(tag+'.npz'))
        self.lenses={k[7:]:self.score[k]for k in self.score.files if k.startswith('camera_')}
        if 'jewel' not in self.lenses and 'actor_Y_palm'in self.score.files:
            from crystal import from_score
            self.lenses['jewel']=from_score(self.score)
        path=ROOT/'library'/(tag+'.blend')
        key='PSHall'+uuid.uuid4().hex[:17]
        p=[BLENDER,'-b','-t',str(threads),'--factory-startup','--disable-autoexec',str(path),'--python-exit-code','1','-P',str(ROOT/'relay.py'),'--',key,str(start)]
        self.temp=release;self.paths=[];self.queue=None
        self.f=open(ROOT/'evidence'/(tag+'-stream-'+str(os.getpid())+'.log'),'w',encoding='utf8')
        self.cachetag=tag+key[-5:]
        self.proc=subprocess.Popen(p,cwd=ROOT,env={**os.environ,'PLUME_CC':'base' if fast=='base'else str(int(fast))},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=1024*32)
        log(tag,'Blender reader PID',self.proc.pid,'threads',threads,'frame',start,'log',self.f.name)
        atexit.register(self.close)
        try:
            data=self.receive('READY')
            self.frames=data['frames']
            self.sources={i['role']:Skin(i)for i in data['actors']}
            self.paths=[Path(i['path'])for i in data['actors']]
        except BaseException:
            self.close();raise
        log('Connected',round(data['seconds'],3),'s',[(r,s.moving) for r,s in self.sources.items()])
    def receive(self,want):
        while True:
            raw=self.proc.stdout.readline()
            if not raw:
                raise RuntimeError('Blender closed while awaiting '+want+'; see '+self.f.name)
            line=raw.decode('utf8',errors='replace').rstrip()
            if not line.startswith('PLUME '):
                print(line,file=self.f,flush=True)
            else:
                _,flag,record=line.split(' ',2)
                if flag!=want:raise RuntimeError((want,flag))
                return json.loads(record)
    def close(self):
        if not getattr(self,'proc',None):return
        p=self.proc
        try:
            if p.poll()is None:
                p.stdin.write(b'END\n');p.stdin.flush()
            p.stdin.close()
            tail=p.stdout.read().decode('utf8','replace')
            print(tail,file=self.f,flush=True)
            rc=p.wait(timeout=50)
            log('Reader exit',p.pid,rc)
        finally:
            self.proc=None;self.f.close();self.score.close()
            if self.temp:
                import tempfile
                root=Path(tempfile.gettempdir())/'PowderStudio/atelier/mesh'
                for path in self.paths:
                    if path.parent.resolve()==root.resolve() and path.name in (self.cachetag+'-Y-live.npz',self.cachetag+'-R-live.npz'):path.unlink(missing_ok=True)
            atexit.unregister(self.close)
    def __enter__(self):return self
    def __exit__(self,*a):self.close()
    def ask(self,k):
        assert self.queue is None and 0<=k<self.frames
        self.queue=k
        self.proc.stdin.write((str(k)+'\n').encode());self.proc.stdin.flush()
    def wait(self):
        event=self.receive('FRAME')
        i=self.queue;self.queue=None
        assert event['i']==i
        frame={k:v[i]for k,v in self.lenses.items()}
        frame['cut']=int(frame['cut'])
        frame['subject']=CUTS[frame['cut']].subject
        frame['i']=i
        w,x,y,z=event['rot'];mat=np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
        event['error']=[float(np.linalg.norm(np.asarray(event['pos'])-frame['eye'])),float(np.linalg.norm(mat[:,2]-frame['normal'])),float(abs(frame['lens']-event['lens']))]
        frame['eye']=np.asarray(event['pos']);frame['right']=mat[:,0];frame['up']=mat[:,1];frame['normal']=mat[:,2]
        frame['distance']=float(event['focus']);frame['lens']=float(event['lens']);frame['height']=frame['distance']*36./(16/9*frame['lens'])
        frame['aim']=frame['eye']-frame['normal']*frame['distance']
        return frame,event
    def read(self,k):
        self.ask(k)
        return self.wait()
def test(tag):
    t=time.perf_counter()
    with Connection(tag)as c:
        events=[]
        for i in [0,1,4,62,442,2512,5569,6119,5]+list(range(2132,2160)):
            camera,data=c.read(i);events.append(data)
            if i==1:log('Sample',i,[(k,o.digest())for k,o in c.sources.items()])
        log('Errors',np.max(np.array([d['error']for d in events]),axis=0),'ms mean',np.mean([e['total']for e in events])*1000,'Blender',np.mean([e['blender']for e in events])*1000)
        (ROOT/'evidence'/(tag+'-relay.json')).write_text(json.dumps(events,indent=1),'utf8')
    log('Test completed',round(time.perf_counter()-t,3))
if __name__=='__main__':test(sys.argv[1])
