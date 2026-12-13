from alignment import *
def unpack():
    if not (ROOT/'source.wav').exists(): wavfile.write(ROOT/'source.wav',R,decode(F,120))
    if not (ROOT/'reference.wav').exists(): wavfile.write(ROOT/'reference.wav',R,decode(D,127))
    return [ms(wavfile.read(ROOT/file)[1]) for file in ('source.wav','reference.wav')]
def detail():
    f,d=unpack()
    f=f[:120*R]
    # Track both timing hypotheses; use equal channels to determine where the piano switches in.
    beats=[]
    for s in np.arange(0,119.76,.125):
        t=round(s*R)
        dur=12000
        if s<5:
            i,j,q=match(f[t:t+dur,1],d[t+88000:t+dur+128000,1])
            print(s,np.round(db(rms(f[t:t+dur],0)),1),i+88000,j,q)
        row=[s+.125]
        for k in [0,1]:
            i,j,q=match(f[t:t+dur,k],d[t+89900:t+dur+90250,k])
            row.extend([i+89900,j,q])
        beats.append(row)
    beats=np.array(beats)
    np.savetxt(ROOT/'timing.tsv',beats,fmt='%.5f',delimiter='\t',header='time  midLag midR midQ sideLag sideR sideQ')
    for s in np.arange(0,118,4):
        a=round(s*R)
        b=round((s+4)*R)
        drift=int(round(90022+.63*(s+2)))
        fc=f[a:b]
        dc=d[a+drift:a+drift+len(fc)]
        taps=np.linalg.lstsq(dc,fc,rcond=None)[0]
        pred=np.dot(dc,taps)
        ratio=db(rms(fc-pred,axis=0)/rms(fc,axis=0))
        print(s, 'F rms',np.round(db(rms(fc,0)),1),'D rms',np.round(db(rms(dc,0)),1),'gain MS matrix',np.round(taps.ravel(),2),'residual dB',np.round(ratio,1))
    log('已写 timing.tsv 核对每 125 ms 中侧轨时差。下一步拟合局部时长变化与自适应频谱。')
if __name__=='__main__': detail()
