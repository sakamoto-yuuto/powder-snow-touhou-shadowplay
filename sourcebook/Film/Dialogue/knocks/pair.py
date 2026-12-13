from locate import *
sr=48000
def raw(t, nsec=1, p=F):
    a=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(p),'-vn','-af',f'atrim=start_sample={round(t*sr)}:end_sample={round((t+nsec)*sr)}','-ar',str(sr),'-ac','2','-f','f32le','-'])
    return np.frombuffer(a,'<f4').reshape(-1,2)
def norm(a,b):
    return np.sum(a*b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-10)
def filt(x,lo=360,hi=3800):
    return signal.sosfiltfilt(signal.butter(5,[lo,hi],btype='bandpass',fs=sr,output='sos'),x,axis=0)
def first(x,y,t=.150,len_=.045):
    st=round(t*sr)
    w=round(len_*sr)
    l=round(.013*sr)
    q=signal.correlate(y[st-l:st+w+l],x[st:st+w],mode='valid')
    lag=np.argmax(q)-l
    return int(lag),round(float(norm(x[st:st+w],y[st+lag:st+lag+w])),4)
ta,tb=167.27,374.21
if __name__=='__main__':
    A=raw(ta);B=raw(tb)
    for x,y,kind in [(A.mean(1),B.mean(1),'mono'),(np.diff(A,axis=1).ravel(),np.diff(B,axis=1).ravel(),'side')]:
        for lo,hi in [(100,12000),(350,1200),(1200,3000),(3000,7000),(7000,12000)]:
            x1,y1=filt(x,lo,hi),filt(y,lo,hi)
            print(kind,lo,hi,[first(x1,y1,t) for t in [.146,.339,.533]])
    x,y=filt(A.mean(1)),filt(B.mean(1))
    lag=first(x,y)[0]
    print('offset(samples, seconds)',lag+round((tb-ta)*sr),round(tb-ta+lag/sr,8))
    for t in np.arange(.10,.67,.005):
        st=round(sr*t)
        n=round(.005*sr)
        a=x[st:st+n];b=y[st+lag:st+n+lag]
        cc=norm(a,b)
        if cc>.4: print(f'{ta+t:.4f} {tb+t+lag/sr:.4f} {cc:.3f} {np.std(a):.4f} {np.std(b):.4f}')
