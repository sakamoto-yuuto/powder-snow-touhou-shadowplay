"""Measure the actual proof renders, and lay out the comparison boards."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
from statistics import median
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
roles='YR'
sizes=(0.,2.28,3.12,3.6)
font='local-fonts/msyh.ttc'
ink='#493C50'
matte='#FAF8F6'
def labels(im,w=360):
    draw=ImageDraw.Draw(im)
    for j,size in enumerate(sizes):
        txt='原始装配' if not size else '+'+format(size,'.2f')+' cm'
        draw.text(((j+.5)*w+8*j,24),txt,font=ImageFont.truetype(font,20),fill=ink,anchor='mm')
def panel(name,series,top,btm,w):
    h=round(w*(btm-top)/432)
    out=Image.new('RGB',(4*w+24,len(series)*(h+30)+47),matte)
    d=ImageDraw.Draw(out)
    labels(out,w)
    for i,(role,frame,row) in enumerate(series):
        src=Image.open(HERE/f'D{frame}-{role}.png')
        y=47+i*(h+30)
        for j in range(4):
            tile=src.crop((432*j,row*536+top,432*(j+1),row*536+btm))
            out.paste(tile.resize((w,h),Image.Resampling.LANCZOS),(j*(w+8),y))
        angle=([0,47,90,142] if frame==0 else [0,47 if role=='Y' else -47])[row]
        txt=('由绮' if role=='Y' else '理奈')+'   /   '+('中性' if frame==0 else 'F'+str(frame))+'   /   '+str(angle)+'°'
        d.text((w*2+12,y+h+13),txt,font=ImageFont.truetype(font,16),fill=ink,anchor='mm')
    out.save(HERE/(name+'.jpg'),quality=93,subsampling=0)

def metric():
    out={}
    for r in roles:
        a=Image.open(HERE/f'D0-{r}.png')
        out[r]=[]
        # Scale-consistent chin and pupil reference, median of four independent crest picks.
        for j,h in enumerate(sizes):
            eye=181
            xs=(170,184,233,251)
            chin=min(range(266,275),key=lambda t:a.getpixel((432*j+216,t))[1])
            expected=373-h*536./57.
            ys=[min(range(round(expected)-5,round(expected)+6),key=lambda t:a.getpixel((432*j+x,t))[1]) for x in xs]
            out[r].append(dict(height=h,eye=eye,chin=chin,x=xs,clavicle=ys,ratio=round((median(ys)-chin)/(chin-eye),4)))
    return out

def verify(tag):
    data=json.loads((HERE/(tag+'.json')).read_text())
    digest=hashlib.sha256((HERE/'__init__.py').read_bytes()).hexdigest()
    assert data['source']==digest
    rows=data['rows']
    base={(r['role'],r['frame']):r for r in rows if r['height']==0.}
    deviations=[]
    for r in rows:
        first=base[r['role'],r['frame']]
        if r['free']!=first['free'] or any(r['self'].values()):
            deviations.append(r)
    return dict(sha256=digest,samples=len(rows),baseline_actor_frames=len(base),narrow_checks=sum(r['checks'] for r in rows),
             heights=sorted({r['height'] for r in rows}),frames=sorted({r['frame'] for r in rows}),
             self=sum(sum(r['self'].values())for r in rows),changed_contacts=deviations,
             original_joins=sorted({n for r in base.values()for n in r['free']}))
if __name__=='__main__':
    panel('Neutral',[(r,0,k)for k in (0,2)for r in roles],123,473,340)
    panel('Oblique',[(r,0,k)for k in (1,3)for r in roles],130,480,340)
    panel('Onstage',[(r,f,1)for f in (4277,990,5602)for r in roles],144,500,298)
    report=dict(profiles=metric())
    if len(sys.argv)>1:
        report['motion']=verify(sys.argv[1])
        turn=json.loads((HERE/'turnD.json').read_text())
        assert turn['source']==report['motion']['sha256']
        checks=turn['rows']
        report['turn']=dict(count=len(checks),contact=sum(r['pairs'] for r in checks),
                            gap_frame=min((r['gap'],r['frame']) for r in checks))
        assert not report['turn']['contact'] and len(checks)==121
        assert not report['motion']['changed_contacts']
    (HERE/'measures.json').write_text(json.dumps(report,indent=1))
    print(json.dumps(report)[:1600])
