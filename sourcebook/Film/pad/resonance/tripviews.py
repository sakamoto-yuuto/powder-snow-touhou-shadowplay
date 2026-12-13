"""Print real three-dimensional views of the new marker hold. The held paper is the parent's two-column mesh."""
from griprender import *
from cameras import camera_args as original_camera

def override(view):
    if view is None:return original_camera
    def camera(q,k,world):
        page=q['paper'][k];pen=q['pen'][k]
        up=axis(page,2)
        z=unit(rot(page)@unit(view))
        u=unit(np.cross(up,z));v=np.cross(z,u)
        ctr=points(pen)+axis(pen,2)*4.85
        r=np.column_stack((u,v,z))
        return (rot(world)@r,xform(world,ctr),22.,np.array([.49,.49]),0.,2187.,6500.)
    return camera
def plates(g,film,name,times,views):
    q=integrated(dict(np.load(here/'Qgrip.npz')));inspect(q)
    w,h=400,225
    sheet=Image.new('RGB',(w*len(views),(h+22)*len(times)),'#202020')
    ink=ImageDraw.Draw(sheet)
    for col,(title,d) in enumerate(views):
        cast.camera_args=override(d)
        for row,tt in enumerate(times):
            im=frame(g,film,round(tt*60)).resize((w,h),Image.Resampling.LANCZOS)
            sheet.paste(im,(w*col,(h+22)*row))
            ink.text((w*col+5,(h+22)*row+h+3),f'{title}   {tt:.3f} s',fill='#eeeeee')
    cast.camera_args=original_camera
    sheet.save(here/(name+'.jpg'),quality=95)
    log(f'{name}.jpg 三维镜头复核，共{len(times)*len(views)}张，下一步检查。')
def compare(g,film,name):
    q=integrated(dict(np.load(here/'Qgrip.npz')))
    a=dict(np.load(here.parent/'fold/A.npz'))
    w,h=416,234
    rows=[[55.92,56.57],[57.7,58.8],[68.49,69.66],[73.12,73.42]]
    sheet=Image.new('RGB',(w*4,(h+22)*4),'#202020')
    ink=ImageDraw.Draw(sheet)
    for row,times in enumerate(rows):
        for i,tt in enumerate(times):
            for j,(title,m) in enumerate([('Before',a),('Tripod',q)]):
                inspect(m)
                im=frame(g,film,round(tt*60)).resize((w,h),Image.Resampling.LANCZOS)
                col=i*2+j
                sheet.paste(im,(w*col,(h+22)*row))
                ink.text((w*col+5,(h+22)*row+h+3),f'{title}   {tt:.3f} s',fill='#eeeeee')
    sheet.save(here/(name+'.jpg'),quality=95)
    log(f'{name}.jpg 同页布局下原腕对照真实三指握笔16幅。下一步视频。')
if __name__=='__main__':
    startlog();g=GPU(800,450,2);film=show.Film(g)
    shots=[('Production',None),('Low left',[-1.,-.31,-.21]),('Over paper',[.21,-.75,1.2]),('Thumb web',[-.58,-.49,-1.06])]
    plates(g,film,'multi',[56.62,57.7,58.86,68.5,69.92],shots)
    compare(g,film,'grip_before_after')
    log('tripviews.py 结束。下一步核验手腕和笔尖贴合。')
