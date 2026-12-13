"""Numerical evidence and isolated body previews. Does not draw to the show."""
from checks import *
import images,cv2
from proof import ar,lib
cv2.setNumThreads(1)
def camera(t,wide=False):
    f=round(t*60);k=core.cueof(f)
    u=core.clamp((f-k.start)/max(1,k.duration-1));v=core.ease(u);a=core.arc(u)
    if k.name=='last':
        b=core.step(368.23,370.78,t) if wide else 1.
        # Preserve both heads, arms, and the step until well after the second landing.
        return core.camera((0.,-109.,87+39*b),7.-21.*v+(1.-b)*12.,3.+8.*u+(1.-b)*5.,387.-76.*b-37.*v,(.496,.495-.103*b),451.,1.1*a)
    return core.camera((0.,-115.,127),-23.+48.*v,7.-4.*a,271.+184.*u,(.493,.45),395.+141*u,-3.7+6*v)
def grid(tiles,w,h,cols,name):
    out=np.full(((len(tiles)+cols-1)//cols*(h+20),cols*w,3),(37,29,25),dtype='u1')
    for i,(t,img) in enumerate(tiles):
        x=i%cols*w;y=i//cols*(h+20)
        out[y+20:y+20+h,x:x+w]=img
        cv2.putText(out,t,(x+5,y+15),cv2.FONT_HERSHEY_SIMPLEX,.43,(220,220,222),1,cv2.LINE_AA)
    cv2.imwrite(str(HERE/(name+'.jpg')),out,[cv2.IMWRITE_JPEG_QUALITY,93])
    log(f'{name}.jpg 已生成 {len(tiles)} 格，其时间与原片一致。')
def frame(mesh,poses,cam,w,h):
    layer=np.zeros((2*h,2*w),'u2')
    depth=np.full((2*h,2*w),100000.,dtype='f4')
    for i,tag in enumerate('YR'):
        m,aux=poses[tag]
        for key,a in mesh[tag].items():
            p=evaluate(a,m,aux).v
            clip=p@cam[:,:3].T+cam[:,3]
            proj=np.empty_like(p)
            proj[:,0]=(clip[:,0]/clip[:,3]+1)*w
            proj[:,1]=(1-clip[:,1]/clip[:,3])*h
            proj[:,2]=clip[:,3]
            k=np.full(len(a.tri),1+i+2*int(key=='mic'),dtype='u2')
            lib.zbuffer(len(a.tri),2*w,2*h,ar(a.tri),ar(proj),ar(k),ar(depth),ar(layer),1)
    img=np.array([[236,240,245],[36,31,35],[93,72,45],[66,100,151],[66,100,151]],dtype='u1')[layer]
    far=cv2.dilate(depth,np.ones((3,3),np.uint8))
    img[(far-depth>3.8)&(far<5000.)]=(228,232,234)
    return cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA)
def run():
    log(f'PID {os.getpid()} python preview.py，CPU 2，读取验证过的局部实装位姿缓存。')
    with np.load(HERE/'poses.npz') as seq:sk=dict(seq)
    def at(t,who='YR'):
        j=round(t*60)-start
        return {k:(sk[k+'0'][j],sk[k+'1'][j]) for k in who}
    mesh={k:dict(chunks(k)) for k in 'YR'}
    cells=[]
    for k in 'YR':
        lead=TIMES[k]['launch'];back=TIMES[k]['release']
        sample=[lead-.17,lead+.01,lead+.16,lead+.32,lead+.47,lead+.63,lead+.82,369.36,371.52,back+.18,back+.41,back+.77]
        for t in sample:
            w,h=168,224
            az=-64 if k=='Y' else 64
            center=[-46 if k=='Y' else 46,-130,43]
            img=images.render(mesh,at(t,k),center,w,h,96.,az=az,el=4.)
            cells.append((f'{k}   {t:.2f}',img))
    grid(cells,w,h,6,'heels')
    cells=[]
    for t in [366.78,367.02,367.21,367.47,367.65,367.99,368.3,369.4,370.5,371.2,372.02,372.8,373.03,373.35,373.67,374.3]:
        w,h=320,180
        img=frame(mesh,at(t),camera(t),w,h)
        cells.append((f'{t:.2f}  camera',img))
    grid(cells,w,h,4,'last')
    cells=[]
    for t in [366.80,367.1,367.34,367.60,367.86,368.14,368.68,369.33,370.04]:
        w,h=400,225
        cells.append((f'{t:.2f}  open',frame(mesh,at(t),camera(t,True),w,h)))
    grid(cells,w,h,3,'open')
if __name__=='__main__':run()
