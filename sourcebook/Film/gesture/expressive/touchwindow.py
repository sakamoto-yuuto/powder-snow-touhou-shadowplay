"""Render a one-to-one 1080p pixel window around the fingertip contact for all 692 pair frames."""
from checkhands import *
from scipy.ndimage import binary_erosion
def crop(cam,x,y,w,h):
    m=cam.astype(float).copy()
    m[0]=m[0]*(1920/w)+m[3]*((1920-2*x)/w-1)
    m[1]=m[1]*(1080/h)+m[3]*(1-(1080-2*y)/h)
    return m
def span(g,n):
    c=byname[n];z=read('gesture/'+n)
    result=[];overlaps=[];half=[]
    for i in range(c.duration):
        f=i+c.start
        pos=z['point'][i]*[1920,1080]
        x=int(round(pos[0]-g.w/2));y=int(round(pos[1]-g.h/2))
        masks=[];edges=[];layers=[];samples=[]
        for who,key in [(str(z["who"]),""),("T","t")]:
            p=Pose(who,z[key+"q"][i],z[key+"loc"][i])
            m=crop(z[key+"cam"][i],x,y,g.w,g.h)
            a=tiles(g,p,m)
            layers.append((p,m))
            alpha=np.frombuffer(g.target('actor')[1].read(components=4,alignment=1),'u1').reshape(g.h,g.w,4)[::-1,:,3]
            samples.append(np.rint(alpha.astype(float)/255.*4.).astype('i2'))
            masks.append(a);edges.append(np.column_stack(np.where(a&(~binary_erosion(a)))))
        overlap=int((masks[0]&masks[1]).sum())
        # Two separately composited half-covered pixels both quantize to 128.
        # Render their union into the same multisample target to detect actual shared samples.
        if overlap:half.append([f,overlap])
        if ((samples[0]>0)&(samples[1]>0)).any():
            g.begin()
            for p,m in layers:g.draw(p,m)
            g.end('union')
            raw=np.frombuffer(g.target('union')[1].read(components=4,alignment=1),'u1').reshape(g.h,g.w,4)[::-1,:,3]
            union=np.rint(raw.astype(float)/255.*4.).astype('i2')
            duplicated=int((samples[0]+samples[1]-union).sum())
            if duplicated:overlaps.append([f,duplicated])
        if min(len(edge) for edge in edges):
            gap=cKDTree(edges[1]).query(edges[0],k=1)[0].min()-1.
            result.append([f,max(0.,round(float(gap),3))])
    out=dict(frames=c.duration,visible=len(result),min_gap=min(r[1] for r in result),overlap_frames=overlaps,half_covered_pixels=half,
             subpixel_frames=sum(r[1]<1. for r in result),within_two_px=sum(r[1]<=2. for r in result),touch=[r for r in result if r[1]<1.])
    print(n,{k:v for k,v in out.items() if k!='touch'},flush=True)
    log(f'{n} 1080p等比 4xMSAA 接触窗口检查完成，{c.duration}帧，{len(overlaps)}帧边缘重复，{out["subpixel_frames"]}帧间距不足一像素。下一步核结论。')
    return out
if __name__=='__main__':
    start()
    g=GPU(480,312,4)
    report={n:span(g,n) for n in ['shared','fingers','drop']}
    (here/'contact.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    log('contact.json 写入，无常驻进程，下一步复验整合数据。')
