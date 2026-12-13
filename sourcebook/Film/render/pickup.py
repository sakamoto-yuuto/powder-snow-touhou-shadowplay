"""Isolated replacement reels. Never write to an existing release from this script."""
import os,sys,subprocess as sp, json, shutil
from press import ROOT,log,dest,evidence,Path
def main(mode,fan=False):
    assert mode in ('HD','UHD')
    os.environ['POWDER_QUARTO']='1'
    os.environ.pop('PS_NOSPEECH',None)
    width=dest[mode][-1]
    d=Path(('out/snap' if fan else 'out/pickups')+mode); d.mkdir(exist_ok=True)
    log('retake',mode,'four sheets + subtitle take PID',os.getpid(),'at',d)
    for i in ((2,) if fan else (2,1,0)):
        s=i*1800;e=s+1800
        out=d/f'{i:02d}.mp4';q=out.with_suffix('.npz');info=out.with_suffix('.json')
        if not out.exists():
            if shutil.disk_usage(d).free<2_500_000_000:raise OSError('Check free space')
            args=[str(ROOT/'render/SnowProjector.exe'),'-B','-u','look/show.py','--start',str(s),'--end',str(e),'--width',str(width),'--fps','60','--crf','13','--preset','fast','--threads','9' if mode=='UHD' else '8','--out',str(out),'--roll',str(q)]
            with open(out.with_suffix('.log'),'w',encoding='utf8') as f:
                with sp.Popen(args,stdout=f,stderr=sp.STDOUT) as p:
                    log(mode,'pickup',i,'PID',p.pid,' '.join(args),'log',f.name)
                    if p.wait():raise RuntimeError(f.name)
        r=evidence(out,q,s,e,width)
        if info.exists():assert r==json.loads(info.read_text('utf8'))
        else:info.write_text(json.dumps(r,indent=2),'utf8')
        log('retake verified',out,s,e,r['video'])
    log(mode,'retakes complete, see render/Adopt.ps1 for assembly')
if __name__=='__main__':main(sys.argv[1],'--fan' in sys.argv)
