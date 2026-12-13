"""Isolated, read-only comparison against the current cast and phrasing modules."""
from archive import *
sys.path.insert(0,str(FILM/'look'))
from checks import *
def main():
    assert Path(core.__file__).parent==Path(cast.__file__).parent==FILM/'look'
    assert digest(FILM/'qa'/'motion-base'/'mesh.vert')==digest(FILM/'look'/'mesh.vert')
    log(f'PID {os.getpid()} mainline.py 单线程。读取 look/cast.py {digest(FILM/"look"/"cast.py")} 和 phrasing.py {digest(FILM/"look"/"phrasing.py")}。')
    for tag in 'YR':
        with np.load(HERE/(tag+'.npz')) as f:
            m=cast.feet(tag)
            for k in ['q','loc','world']:assert np.array_equal(f[k],m[k]),(tag,k)
    ranges['R']=[(192.65,209.25),(244.,255.25),(291.25,317.1),(323.75,345.1),(360.2,390.)]
    stamp={key:digest(FILM/'look'/(key+'.py')) for key in ('cast','phrasing')}
    scan(live=True)
    path=HERE/'mainline.json'
    obj=json.loads(path.read_text())
    for key,val in stamp.items():
        obj[key+'_on_exit']=obj[key]
        obj[key]=val
    path.write_text(json.dumps(obj,indent=1))
def stills():
    log(f'PID {os.getpid()} mainline.py --proof，CPU 1，实装主线上身与下身对照。')
    cells=[]
    for t in [193.333,194.15,195.03,196.31,247.25,247.90,251.8,252.38,293.48,298.93,302.7,307.33,309.88,311.36,325.88,326.56,327.14,335.36,336.6,340.1,367.3,367.9,379.8,380.55,381.5,382.48,385.3,389.66]:
        if t<251:
            tags='R';center=None;az=52.
        else:
            tags='YR';center=None;az=0 if t<360 else 22
        cells.append((f'{t:7.3f}',shoot(tags,t,center,az,280,186,187)))
    grid(cells,4,'mainline')
if __name__=='__main__':stills() if '--proof' in sys.argv else main()
