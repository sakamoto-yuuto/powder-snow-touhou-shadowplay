from common import *
bygroup=np.array([[167.400,167.593417,167.787833],[374.340,374.5335,374.727833]])
def align(first=.004,last=.092):
    n0,n1=round(first*R),round(last*R)
    yy=sg.sosfiltfilt(sg.butter(3,[380,5500],fs=R,btype='bandpass',output='sos'),F[160*R:380*R].mean(1))
    q=yy[round((bygroup[0,0]-160)*R)+n0:round((bygroup[0,0]-160)*R)+n1]
    res=[]
    for t in bygroup.flat:
        p=round((t-160)*R)
        y=yy[p+n0-12:p+n1+12]
        corr=sg.correlate(y,q,mode='valid')
        i=corr.argmax()
        frac=0 if i==0 or i==len(corr)-1 else .5*(corr[i-1]-corr[i+1])/(corr[i-1]-2*corr[i]+corr[i+1])
        k=round(t*R)+i-12+frac
        res.append(k)
        print(f'{t:.8f} -> {k:.3f}  {k/R:.8f} corr {corr.max()/np.linalg.norm(q)/np.linalg.norm(y[i:i+len(q)]):.3f}')
    return np.array(res)
def gather(pos,pad1,pad2,X=F):
    from scipy.ndimage import map_coordinates
    mid=[];side=[]
    for p in pos:
        pp=round(p)
        yy=midside(X[pp+pad1-200:pp+pad2+200])
        times=np.arange(pad2-pad1)+200+p-pp
        mid.append(map_coordinates(yy[:,0],[times],order=5))
        side.append(map_coordinates(yy[:,1],[times],order=5))
    return np.array(mid),np.array(side)
def diagnostic(z,pad1):
    for lo,hi in [(180,1400),(1400,9000)]:
        x=sg.sosfiltfilt(sg.butter(4,[lo,hi],fs=R,btype='bandpass',output='sos'),z,axis=-1)
        print('band',lo,hi)
        for j in range(-30,160,5):
            y=x[:,round(j*.001*R)-pad1:round((j+5)*.001*R)-pad1]
            cc=np.corrcoef(y); cv=cc[np.triu_indices(6,1)]
            print(f'{j:>3}  {cv.mean():+.3f} ±{cv.std():.3f}   {db(rms(y.mean(0))):>5.1f}   '+" ".join(f'{db(rms(i)):>4.1f}' for i in y))
if __name__=='__main__':
    p=align()
    z,side=gather(p,-2400,8640)
    diagnostic(z,-2400)
    np.save(TMP/'positions.npy',p)
    note('六次敲击亚样本对齐与 5ms 分段相干性检测完成，见 footprint.txt。下一步限定准确边界。')
