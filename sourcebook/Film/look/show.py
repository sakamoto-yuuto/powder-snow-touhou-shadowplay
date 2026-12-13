"""Film entry. Edits are frame-accurate, no GPU readback until the final RGBA plate."""
from reelfour import *
from bisect import bisect_right
from time import perf_counter
from datetime import datetime
import subprocess as sp
import os,sys,argparse,traceback,hashlib
from contextlib import nullcontext
from pathlib import Path

# Distances are frames from the cut. The actual visual seam goes through the beat.
TRANS={'flash':(1,10),'track':(2,13),'slat':(3,12),'tilt':(4,12),'shear':(5,10),'door':(6,14),'ink':(7,14),'hinge':(8,10),'crack':(9,9),'flake':(10,14),'glass':(11,12),'shade':(12,13),'match':(13,9)}
EDIT={
 'pad':(0,0),'disagree':(0,0),'flag':(0,0),'paperback':(0,0),'nib':(0,0),'palmfold':(0,0),
 'first':(0,0),'street':(14,17),'emptylight':(14,16),'tear':(15,21),'rtease':(15,15),'aperture':(0,0),'piano':(0,0),'grand':(5,12),'return':(0,0),'hall':(6,12),'ystart':(0,0),
 'hit1':(0,0),'hit2':(0,0),'hit3':(0,0),'hit4':(0,0),'breathe':(0,0),'catch':(13,11),'window':(3,11),
 'names':(0,0),'micmatch':(0,0),'hear':(9,8),'fold':(7,13),'together':(3,11),'switch':(1,8),'night':(5,11),
 'twoheels':(0,0),'exchange':(5,7),'crossing':(12,8),'pass':(7,9),'childhood':(0,0),'leaf':(0,0),'kids':(0,0),'shortbob':(0,0),
 'award':(0,0),'shadow':(0,0),'throw':(0,0),'counter':(17,22),'mirror':(12,12),'coda':(0,0),'gone':(16,20),'fingers':(0,0),'drop':(0,0)}
def transit(k):return EDIT.get(k.name,TRANS.get(k.entry,(0,0)))
def shoot(g,k,f):
    d=Unit(g,k,f)
    if k.i<25:out=act1(d)
    elif k.i<64:out=act2(d)
    elif k.i<104:out=act3(d)
    else:out=act4(d)
    if out is None:raise RuntimeError('no plate for '+k.name)
    return out
# Type direction is a lighting cue, not a per-pixel automatic key.
# A few cues deliberately straddle a half-black plane and reverse ink at the seam.
DARK=set('yside tear lookup emptylight hear board rentry rphrase glance together listener held rfirst rcarry rtease reachr shadowt ystep union under noon polyphony highturn flare pass rquiet wish'.split())
AUTO=set('remember one gone fingers drop answer dream firstwarm'.split())
PUSH={'yside':.38,'catch':.235,'which':.11,'stop':.14,'keysroad':.85,'emptylight':.42,'hear':.26,'board':.87,'rentry':.42,'rphrase':.32,'glance':.22,
 'together':.22,'fold':.52,'listener':.63,'firstwarm':.0,'micmatch':.13,'held':.85,'relay':.68,'rfirst':.25,'rtease':.21,'rrecall':.24,'reachr':.68,
 'storyr':.68,'shared':.14,'shadowt':.23,'rsolo':.38,'union':.63,'night':.79,'under':.34,'noon':.74,'polyphony':.58,'highturn':.731,
 'flare':.39,'counter':.74,'pass':.75,'repeat':.13,'yquiet':.23,'rquiet':.19,'mirror':.15,'last':.39}
BOX={
 'ystart':{0:(1282,67,1862,871)},
 'yside':{1:(102,96,566,957)},
 'catch':{2:(183,665,1647,1003)},
 'keysroad':{8:(87,95,645,965)},
 'hear':{8:(80,105,479,960),9:(1083,352,1829,861)},
 'board':{10:(1260,129,1820,943)},'rentry':{10:(1133,97,1746,963)},
 'rphrase':{10:(1199,99,1838,962)},
 'together':{11:(261,763,1659,1041)},
 'fold':{12:(550,75,962,923)},
 'listener':{12:(1353,104,1822,964)},
 'firstwarm':{13:(59,189,697,852)},'micmatch':{13:(91,155,795,921)},
 'held':{15:(273,687,1648,1010)},
 'relay':{15:(273,687,1648,1010)},
 'rfirst':{16:(120,83,623,853)},
 'manreply':{19:(1296,100,1863,980)},'reachr':{19:(1296,100,1863,980)},
 'storyr':{20:(1072,31,1905,493)},
 'answer':{21:(1062,44,1832,460),22:(58,560,804,1032)},
 'rsolo':{23:(98,127,672,982)},
 'ystep':{23:(126,122,657,968)},'union':{23:(64,71,527,926)},
 'dream':{24:(230,32,1690,426)},'night':{24:(230,32,1690,426)},
 'under':{25:(1320,87,1846,929)},'noon':{25:(1320,87,1846,929)},
 'gone':{27:(611,241,1309,867)},
 'polyphony':{28:(66,584,760,964),29:(1262,61,1826,853)},
 'highturn':{29:(1243,74,1838,921)},
 'flare':{30:(228,39,1692,408)},'counter':{30:(228,39,1692,408)},
 'pass':{31:(94,111,605,956)},'repeat':{31:(119,108,647,955)},
 'rquiet':{33:(1260,99,1819,945)},'yquiet':{34:(76,173,690,852)},
 'mirror':{35:(793,94,1127,974)},
 'last':{37:(257,652,1663,1007)}
}
def typography(n,t):
    light=-1. if n in AUTO else float(n in DARK)
    base=PUSH.get(n,0.)
    box=BOX.get(n)
    if n=='relay':light=1.
    if n=='counter':light=-1.;base=.12
    if n=='fold':light=0.
    if 148.17<t<148.76 or 320.13<t<320.73:light=-1.
    if n=='last':
        light=1.
        z=step(368.78,371.22,t)
        box={37:tuple(mix((252,744,1668,1041),(138,728,1782,1050),z))}
        base=.16+.29*z
    return light,.81,base,box
class Film:
    def __init__(self,g,record=None):
        self.g=g
        self.output=Display(g)
        self.record=record
    def frame(self,f,edit=True,text=True):
        k=cueof(f);g=self.g
        if self.record:
            self.record.f=f
            g.record=self.record
        try:frame=shoot(g,k,f)
        finally:g.record=None
        if edit:
            for b in (k.i,k.i+1):
                if b==0 or b>=len(cues):continue
                c=cues[b];a=cues[b-1]
                code,r=transit(c)
                if r==0:continue
                delta=f-c.start
                if not (-r<=delta<=r):continue
                # Let both sides continue performing inside the overlap. A's last pose must never freeze over B.
                if delta<0:
                    first=settled(g,frame,'first')
                    last=shoot(g,c,f)
                else:
                    last=settled(g,frame,'last')
                    first=shoot(g,a,f)
                progress=clamp(.5+.5*delta/r)
                frame=plate(g,'edit',dict(before=first,after=last,subject=g.target('counter_mask')[0] if code==17 else None),'cross',f/FPS,progress,dict(code=code,w=progress,direction=float(c.i%2),origin={'tear':(.52,.255),'rtease':(.336,.41),'gone':(.482,.615),'counter':(.52,.54)}.get(c.name,(.5,.5))))
                break
        if pages4 and 6.5<f/FPS<88.23 and os.environ.get('PS_NOSPEECH')!='1':
            from windowwords import active,composite
            if active(f/FPS):
                composite(g,frame,f/FPS)
                return
        if text or k.name in ('beam','first','listing'):self.output.show(frame,f/FPS,*typography(k.name,f/FPS))
        else:settled(g,frame,None)
    def art(self,f,out):
        from portal import save
        self.frame(f)
        save(self.g,out)
class Roll:
    """Real poses on the master cut, omitting mirrors, background monitors and duplicate trails."""
    def __init__(self):self.f=None;self.A={k:{} for k in actors}
    def __call__(self,p,cam):
        if self.f in self.A[p.who]:return
        self.A[p.who][self.f]=(f32(p.q()),f32(p.l),f32(p.world),f32(p.mic) if p.mic is not None else np.zeros((4,4),'f4'),float(getattr(p,'seat',1.)),f32(cam),(p.jaw,p.round,p.smile))
    def save(self,file):
        vals={}
        for who,D in self.A.items():
            F=sorted(D)
            vals[who+'_f']=np.asarray(F,'i4')
            for i,(name,shape) in enumerate([('q',(58,4)),('l',(3,)),('world',(4,4)),('mic',(4,4)),('seat',()),('cam',(4,4)),('voice',(3,))]):
                vals[who+'_'+name]=np.asarray([D[x][i] for x in F],'f4').reshape((len(F),*shape))
        tmp=Path(str(file)+'.tmp.npz')
        np.savez_compressed(tmp,**vals);os.replace(tmp,file)
        print({w:len(D) for w,D in self.A.items()},file,flush=True)
def message(*s,log=None):
    txt=datetime.now().astimezone().isoformat(timespec='seconds')+'  '+' '.join(map(str,s))
    print(txt,flush=True)
    if log:
        with open(log,'a',encoding='utf8') as f:print(txt,file=f)
def encode(args):
    start=perf_counter()
    name=Path(args.out)
    name.parent.mkdir(parents=True,exist_ok=True)
    if name.exists() and not args.replace:raise FileExistsError(name)
    temp=name.with_name(name.stem+'.working.mp4')
    F0,F1=args.start,args.end
    assert 0<=F0<F1<=27072 and FPS%args.fps==0
    skip=FPS//args.fps
    assert F0%skip==0 and (F1-F0)%skip==0
    span=range(F0,F1,skip)
    w=args.width;h=w*9//16
    assert w%32==0
    lg=ROOT/'HANDOFF.md'
    message('开始实拍',name,'fps',args.fps,'f',F0,F1,'size',w,h,'pid',os.getpid(),'temp',temp,log=lg)
    g=GPU(w,h,args.samples)
    rec=Roll() if args.roll else None
    film=Film(g,rec)
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','rgba','-video_size',f'{w}x{h}','-framerate',str(args.fps),'-i','pipe:']
    if F0==0 and F1==END and not args.mute:
        cmd+=['-i',str(ROOT/'render/song.m4a'),'-map','0:v','-map','1:a:0','-c:a','copy']
    else:cmd+=['-map','0:v','-an']
    cmd+=['-vf','vflip,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p'+(',hue=s=0' if getattr(args,'mono',False) else ''),
      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
      '-c:v','libx264','-preset',args.preset,'-crf',str(args.crf),'-threads',str(args.threads),'-tune','animation','-max_muxing_queue_size','2000',
      '-g',str(2*args.fps),'-metadata','title=POWDER SNOW  影絵   |   迟到的回答'+('   ·   无歌词 / 黑白' if args.clean and getattr(args,'mono',False) else ''),'-metadata','comment=Live Ver.  ·  Morikawa Yuki & Ogata Rina',
      '-movflags','+faststart',str(temp)]
    enc=sp.Popen(cmd,stdin=sp.PIPE,bufsize=1048576*9)
    message('FFmpeg',enc.pid,'output',temp,log=lg)
    index=None
    try:
        for j,f in enumerate(span):
            c=cueof(f)
            if c.i!=index:
                message(c.i,c.name,round(f/FPS,2),f'{j/len(span):.2%}',round(perf_counter()-start,1),'s',round(j/(perf_counter()-start),1),'fps',log=(lg if c.i in [0,10,25,41,64,85,104,112,126] else None))
                index=c.i
            film.frame(f,not args.cuts,not args.clean)
            enc.stdin.write(g.fetch())
    except BaseException:
        message('拍摄中止',f,c.name,log=lg)
        raise
    finally:
        enc.stdin.close()
        rc=enc.wait()
    if rc:raise RuntimeError('ffmpeg error '+str(rc))
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames,duration','-of','json',str(temp)]))
    video=info['streams'][0]
    assert int(video['nb_frames'])==len(span)
    if args.roll:rec.save(args.roll)
    os.replace(temp,name)
    message('渲染完成',name,'frames',len(span),'size',name.stat().st_size,'elapsed',round(perf_counter()-start,1),'s',log=lg)
    print(info,flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for k,default in [('width',960),('fps',30),('samples',4),('start',0),('end',END),('crf',15),('threads',6)]:
        parser.add_argument('--'+k,type=int,default=default)
    for k in ['replace','mute','cuts','clean','mono']:parser.add_argument('--'+k,action='store_true')
    parser.add_argument('--out',type=str,required=True)
    parser.add_argument('--roll',type=str)
    parser.add_argument('--preset',default='veryfast')
    encode(parser.parse_args())
