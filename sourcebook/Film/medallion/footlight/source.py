from pathlib import Path
import numpy as np,sys,os,datetime,json,hashlib,cv2
here=Path(__file__).resolve().parent
home=here.parent
film=home.parent
sys.path.insert(0,str(home))
import fk
from fk import T,N,Rot,mv,norm,unit,dot,mat,quat,blend,tr,ease,rx,ry,rz,xyz,at,mix,X,Y,Z,I
from scipy.interpolate import PchipInterpolator,CubicSpline
from scipy.ndimage import gaussian_filter1d as gf
from functools import lru_cache
from types import SimpleNamespace
cv2.setNumThreads(1)
def log(line):
    with (here/'HANDOFF.md').open('a',encoding='utf8') as f:print(datetime.datetime.now().astimezone().isoformat(),line,file=f)
    print(line,flush=True)
def digest(file):return hashlib.sha256(Path(file).read_bytes()).hexdigest()
orig=home/'acting'/'Q3.npz'
@lru_cache(None)
def Q():
    with np.load(orig) as z:return {k:z[k] for k in ['g','g_loc']}
@lru_cache(None)
def human(a='G'):
    return fk.Rig(a)
@lru_cache(None)
def geo():
    return fk.read('summer/couture/G.npz')
def calc(m):
    a=fk.Rig('G');a.q=mat(m['g']);a.loc=m['g_loc'].copy().astype(float);a.solve(20)
    return a
def ind(t):return round((t-406)*60)
def stage(cells,cols,name):
    h,w=cells[0][1].shape[:2]
    img=np.full(((len(cells)+cols-1)//cols*(h+18),cols*w,3),(36,31,26),dtype='u1')
    for j,(label,x) in enumerate(cells):
        u=j%cols*w;v=j//cols*(h+18)
        img[v+18:v+18+h,u:u+w]=x
        cv2.putText(img,label,(u+5,v+13),cv2.FONT_HERSHEY_SIMPLEX,.42,(239,233,228),1,cv2.LINE_AA)
    cv2.imwrite(str(here/(name+'.jpg')),img,[cv2.IMWRITE_JPEG_QUALITY,93])
    log(f'{name}.jpg 共 {len(cells)} 格。')
def prior():
    log(f'PID {os.getpid()} python source.py，本机 1 线程。只读 Cut03 和 Q3。')
    v=cv2.VideoCapture(str(film/'out'/'Cut03.mp4'),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    fps=v.get(cv2.CAP_PROP_FPS);v.set(cv2.CAP_PROP_POS_FRAMES,round(413.26*fps))
    cells=[]
    for t in np.linspace(413.33,419.25,32):
        while v.get(cv2.CAP_PROP_POS_FRAMES)<round(t*fps):assert v.grab()
        ok,img=v.read();assert ok
        cells.append((f'{t:.3f}',cv2.resize(img,(320,180),interpolation=cv2.INTER_AREA)))
    stage(cells,4,'prior')
    v.release()
    g=calc(Q());m=geo()
    print('shape',Q()['g'].shape)
    for j in [0,1,10,11,12,17,18,19,24,25]:
        print(j,g.names[j],g.H[j].round(3),round(g.length[j],3),g.R[j].round(3).tolist())
    for j,name in enumerate(m['mesh_names']):
        if not any(x in name.lower() for x in ['legs','shoe','sock','slip','dress','skirt']):continue
        sl=slice(*m['vert_offsets'][j:j+2]);vv=m['verts'][sl]
        print(j,name,len(vv),vv.min(0).round(2),vv.max(0).round(2),np.unique(m['ids'][sl][m['weights'][sl]>.001]))
    for k in [409.51,410.95,411.99,412.85,413.2,416.8,419.5,420.1]:
        i=ind(k);print(k,'root',g.loc[i].round(3),'ankles',g.pos[i,[12,19]].round(3).tolist(),'pelvis',fk.rotvec(g.q[i,1]).round(2))
    log('Q3 与 Cut03 读取完成，下一步依据实际腿长、衣摆和支撑鞋轮廓选动捕窗口。')
if __name__=='__main__':prior()
