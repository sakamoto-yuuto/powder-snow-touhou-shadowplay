"""Run only when the PICTURE edit changes. No title, lyrics, dialogue, translation or audio."""
from unit import *
import argparse
from types import SimpleNamespace
def shoot(ed,a,b,file):
    w,h,n,v=props(ed)
    os.environ['PS_NOSPEECH']='1'
    import show
    # Display carries the brief opening title even for the historical mono edition.
    # Bypass that particular optical pass as well as the regular caption switches.
    def only_image(self,screen,*args,**kwargs):
        return show.settled(self.g,screen,kwargs.get('out'))
    show.Display.show=only_image
    if ed=='Live' and a<6000 and b>5400:
        # The printed running order is a story prop. The original HD negative was filmed
        # before the change to straight RGBA compositing. Preserve its exact edge
        # appearance in this negative only. Today's transparent type always uses ink.py.
        import gpu
        class HDProgram(show.Film):
            def __init__(self,g,*args,**kwargs):
                super().__init__(g,*args,**kwargs)
                body=gpu.source('print.frag')
                assert body.count('vec3 color=text.rgb;')==1
                g.shaders['print']=gpu.screenprogram(g.ctx,body.replace('vec3 color=text.rgb;','vec3 color=text.rgb/max(a,.0001);'))
        show.Film=HDProgram
    if v=='F':
        from telecast import Telecast
        class Bare(Telecast):
            def __init__(self,*a,**kw):
                super().__init__(*a,**kw)
                self.subtitles=False
        show.Film=Bare
    journal('negative gpu',ed,a,b,'title off, dialogue off, lyric off, audio off, stage props on')
    show.encode(SimpleNamespace(start=a,end=b,width=w,fps=60,samples=4,crf=7,threads=(9 if w>1920 else 8),
                mono=False,roll=None,replace=False,out=str(file),preset='fast',mute=True,clean=True,cuts=False))
    journal('negative ready',file)
def build(ed):
    w,h,n,v=props(ed)
    dir=CACHE/ed/'negative'
    dir.mkdir(parents=True,exist_ok=True)
    dst=output(ed,'plate')
    dst.parent.mkdir(parents=True,exist_ok=True)
    if existing(dst,frames=n,width=w):
        journal('negative retained',dst)
        return
    parts=[]
    t0=time.monotonic()
    for i,a in enumerate(range(0,n,1800)):
        b=min(n,a+1800)
        f=dir/f'R{i:02d}.mp4'
        if not existing(f,start=a,end=b):
            space(dir,4)
            start=time.monotonic()
            launch('negative.py',['--take',ed,a,b,f],f.with_suffix('.log'))
            quickvideo(f,w,b-a,'yuv420p')
            record(f,start=a,end=b,width=w)
            journal(ed,'negative',i,a,b,round((b-a)/(time.monotonic()-start),2),'fps',f.stat().st_size,'bytes',f)
        parts.append(f)
    space(dir,2.9+sum(p.stat().st_size for p in parts)/1e9)
    new=dir/'joined.mp4'
    joined(parts,new,ed+' | POWDER SNOW · Picture only')
    check=quickvideo(new,w,n,'yuv420p')
    run('ffmpeg','-v','error','-xerror','-nostdin','-i',new,'-map','0:v:0','-f','null','-')
    rolls=[json.loads(dbfile(p).read_text('utf8'))for p in parts]
    os.replace(new,dst)
    record(dst,frames=n,width=w,stream=check,rolls=rolls)
    journal(ed,'negative validated',dst,sha(dst),dst.stat().st_size,'bytes',round(time.monotonic()-t0,3),'seconds')
    clear_known(dir,[p for p in parts]+[dbfile(p)for p in parts])
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('edit',choices=(*EDITIONS,'all'),nargs='?',default='all')
    ap.add_argument('--take',nargs=4)
    o=ap.parse_args()
    if o.take:
        ed,a,b,f=o.take
        shoot(ed,int(a),int(b),Path(f))
    else:
        journal('batch negative',o.edit,'root',ASSETS,'resume by replaying this command, keep all .log files')
        for ed in EDITIONS if o.edit=='all'else [o.edit]:build(ed)
        journal('negative batch complete',o.edit)
