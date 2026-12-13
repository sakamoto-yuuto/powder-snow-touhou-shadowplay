"""Check seek stability, per-pixel source identity, and the 42-frame UtVideo clip."""
from bench import BASE,HERE,command,log,decode,sp,json
import hashlib
def pull(src,n=None):
    args=command([*(['-ss',f'{n/60:.8f}'] if n is not None else []),'-i',str(src),'-an',*(['-frames:v','1'] if n is not None else []),'-c:v','rawvideo','-threads','1','-pix_fmt','rgba','-f','framemd5','pipe:1'])
    return [x.split(',')[-1].strip() for x in sp.check_output(args,text=True).splitlines() if x and not x.startswith('#')]
for sz,n,seek in [(1920,60,[0,1,9,23,29,30,31,49,53,59]),(3840,24,[0,1,3,7,9,14,19,22,23])]:
    ref=pull(BASE/f'png-{sz}.mov')
    assert len(ref)==n
    for fmt in ('rle','png'):
        src=BASE/f'{fmt}-{sz}.mov'
        if fmt!='png': assert pull(src)==ref
        err=[x for x in seek if pull(src,x)!=[ref[x]]]
        log(f'{src} decoded 1:1 vs PNG. Input -ss jump indices={seek}, mismatches={err}.')
        assert not err
ut=BASE/'utvideo-1920.avi'
hashes=pull(ut)
assert len(hashes)==42 and hashes==pull(BASE/'png-1920.mov')[:42]
log(f'{ut} {len(hashes)} frames match PNG exactly, projected 450s size = {round(ut.stat().st_size*27000/len(hashes)/1e9,3)} GB. Done.')
