from alignment import *
def read(name):
    r,y=wavfile.read(ROOT/(name+'.wav'))
    assert r==R
    if y.ndim==2: y=y.mean(1)
    if y.dtype==np.int16:y=y.astype('f')/32768
    return y[:R*118]
def met():
    files=['source','mild','clean']
    if (ROOT/'dialogue.wav').is_file(): files.append('dialogue')
    x=np.stack([read(n) for n in files],axis=1)
    print('peaks',db(abs(x).max(axis=0)))
    levels=db(rms(x.reshape(-1,R//2,len(files)),1))
    difference=levels[:,0:1]-levels
    r=np.c_[np.arange(len(levels))*.5,levels,difference[:,1:]]
    np.savetxt(ROOT/'rms.tsv',r,fmt='%.3f',delimiter='\t',header='t '+str(files)+' residual attenuations')
    for s in [0,4,8,16,25,34,45,54,58,62,66,70,74,78,82,86,90,94,98,102,106,110,114]:
        q=r[s*2:s*2+8,:]
        print('t',s)
        print('F   ',np.round(q[:,1],1))
        print('new ',np.round(q[:,len(files)],1))
        print('att ',np.round(q[:,-1],1))
    log('meter.py 已输出 rms.tsv 逐 0.5 秒响度差，下一步样本试听评估。')
if __name__=='__main__': met()
