"""Optional camera proofs only. Compile view.cpp first. House.npz needs none of this."""
from pathlib import Path
import sys,ctypes as C,os,json,math,hashlib
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'
import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
sys.dont_write_bytecode=True
import directions as d
render=C.CDLL(str(HERE/'view.dll')).stage
render.argtypes=[C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p,C.c_int,
                 C.c_void_p,C.c_void_p,C.c_void_p]
render.restype=None
CACHE=Path(os.environ.get('TEMP','.'))/'PowderStudio'/'atelier'/'mesh'


def actor(role,prefix='DuetA'):
    path=CACHE/(prefix+'-'+role+'.npz')
    if not path.is_file():
        return None
    f=np.load(path,allow_pickle=False)
    mesh=f['v'].copy()
    palette=json.loads(str(f['metadata']))['materials']
    c=np.array([p['base'] for p in palette])
    emissive=np.array([p['tone'] in ('ink','eye','glow') for p in palette])
    idx=mesh[:,10].astype(int)
    mesh[:,6:9]=np.clip(c[idx]*mesh[:,6:9],0.,1.)**(1./2.22)
    mesh[:,9]=emissive[idx]
    mesh[:,10:]=[0.,6.]
    x,y,scale,angle=d.BLOCK[role]
    a=math.radians(angle)
    m=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
    mesh[:,:2]=mesh[:,:2]@m
    mesh[:,:3]=mesh[:,:3]*scale+[x,y,0]
    mesh[:,3:5]=mesh[:,3:5]@m
    return np.ascontiguousarray(mesh),np.ascontiguousarray(f['f'])


def view(cam,width,layers):
    w=width
    h=round(w*9/16)
    matrix=np.ascontiguousarray(d.projection(cam))
    eye=np.asarray(cam['eye'],'f')
    z=np.full((h,w),1/4999.9,'f')
    image=np.full((h,w,3),[12,17,34],dtype='u1')
    ids=np.full((h,w),255,dtype='u1')
    for v,f in layers:
        render(w,h,matrix.ctypes.data,eye.ctypes.data,v.ctypes.data,len(v),f.ctypes.data,len(f),
               image.ctypes.data,z.ctypes.data,ids.ctypes.data)
    return Image.fromarray(image),ids


def wide(eye,aim,height):
    dvec=np.array(eye,float)-np.array(aim,float)
    r=np.linalg.norm(dvec)
    n=dvec/r
    right=np.cross([0,0,1],n)
    right/=np.linalg.norm(right)
    return dict(eye=np.array(eye,float),normal=n,right=right,up=np.cross(n,right),
                distance=r,height=height)


def main():
    label=sys.argv[1] if len(sys.argv)>1 else 'Views'
    if '--six' in sys.argv:
        d.CUTS[5].e=(float(sys.argv[sys.argv.index('--six')+1]),d.CUTS[5].e[1])
    stage=np.load(HERE/'House.npz')
    layers=[(stage['v'],stage['f'])]
    if '--empty' not in sys.argv:
        for role in 'YR':
            body=actor(role)
            if body is not None:layers.append(body)
    print('Layers',[(len(v),len(f)) for v,f in layers],flush=True)
    shots=[0,204,407,535,724,1017,1117,1709,1728,1841,2079,2342,2799,3128,4017,4572,
           4775,4866,5001,6119]
    if '--all' in sys.argv:
        shots=[(c.i+c.last-1)//2 for c in d.CUTS]
    cards=Image.new('RGB',(4*428+10,math.ceil(len(shots)/4)*258+9),'#131622')
    draw=ImageDraw.Draw(cards)
    font=ImageFont.truetype('local-fonts/msyh.ttc',12)
    counters={'mesh':hashlib.sha256(layers[0][0].tobytes()+layers[0][1].tobytes()).hexdigest(),
              'camera_source':hashlib.sha256(Path(d.__file__).read_bytes()).hexdigest(),
              'six_degrees':d.CUTS[5].e, 'actor_layers':len(layers)-1}
    for j,k in enumerate(shots):
        cam=d.camera_at(k)
        frame,ids=view(cam,896,layers)
        x=10+j%4*428
        y=9+j//4*258
        cards.paste(frame.resize((418,235),Image.Resampling.LANCZOS),(x,y))
        draw.text((x,y+236),f"{k:04d}    {cam['label']}    {round(cam['az'])}°",font=font,fill='#C4C9DD')
        counters[k]=dict((str(i),round(float(np.mean(ids==i)),5)) for i in [0,1,2,3,4,5,6,255])
    cards.save(HERE/(label+'.png'))
    if '--all' not in sys.argv:
        for key,cam in [('house',wide((52,-674,195),(0,160,117),498.)),
                        ('grand',wide((-66,-245,151),(-273,208,86),259.)),
                        ('lamps',wide((-106,-123,69),(-170,-203,10),52.)),
                        ('wing',wide((155,-188,208),(635,189,155),383.)),
                        ('auditorium',wide((0,166,154),(0,-1440,254),636.)),
                        ('keyboard',wide((-473,4,163),(-332,143,80),125.)),
                        ('overlook',d.camera_at(1017)),('reverse',d.camera_at(1789)),('final',d.camera_at(6119)),
                        ('sweep',d.camera_at(4775)),('duet',d.camera_at(0))]:
            layers_here=layers[:1] if key in {'grand','wing','lamps','auditorium','keyboard'} else layers
            frame,ids=view(cam,2304,layers_here)
            frame.resize((1280,720),Image.Resampling.LANCZOS).save(HERE/f'{label}-{key}.png')
    (HERE/(label+'-coverage.json')).write_text(json.dumps(counters,indent=1))
    print(label,'ok',len(shots),flush=True)


if __name__=='__main__':
    main()
