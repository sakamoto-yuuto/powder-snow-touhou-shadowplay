from checkhands import *
def sample(g,n,times):
    z=read('gesture/'+n)
    print(n,'columns: t, layer, UV bounds in px/4, bottom in letters-x, left within letters-y, UVx/y anchor')
    for time in times:
        k=round(time*60)-int(z['start_frame'])
        for who,key in [(str(z['who']),'')]+([('T','t')] if 'tq' in z else []):
            p=Pose(who,z[key+'q'][k],z[key+'loc'][k])
            m=z[key+'cam'][k]
            mask=tiles(g,p,m)
            y,x=np.where(mask)
            band=(x>=38)&(x<=441)
            col=(y>=28)&(y<=213)
            print(f'{time:7.3f} {who} {[int(v) for v in (x.min(),y.min(),x.max(),y.max())]} '
                  f'{y[band].max() if band.any() else -1:3d} {x[col].min() if col.any() else -1:3d} '
                  f'{np.round(z["point"][k]*[480,270],1)}')
if __name__=='__main__':
    start()
    g=GPU(480,270,1)
    for n in sys.argv[1:] or names:
        c=byname[n]
        sample(g,n,np.linspace(c.a,c.b-1/60.,9))
    log('逐段取景测量完成，结果见当前轮 profiles 日志。下一步调节字框安全边。')
