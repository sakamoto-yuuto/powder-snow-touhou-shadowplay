from common import *
def frac_peak(z):
    i=np.argmax(z)
    if 0<i<len(z)-1: return i+.5*(z[i-1]-z[i+1])/(z[i-1]-2*z[i]+z[i+1])
    return float(i)
def nor(x,y):return float(np.sum(x*y)/np.sqrt(np.sum(x*x)*np.sum(y*y)))
def stats(t0):
    t=t0-4;d=9
    ex=midside(match_e(t,d));fx=midside(F[round(t*R):round((t+d)*R)])
    for k in range(2):
        e=ex[:,k]; f=fx[:,k]
        print('Mid' if k==0 else 'Side',t0)
        for a in np.arange(t0-2,t0+2,.25):
            u=slice(round((a-t)*R),round((a-t+.25)*R))
            x,y=f[u],e[u]
            c=sg.correlate(x,y,mode='full',method='fft')
            m=len(x)-1
            frac=frac_peak(c[m-50:m+51])-50.
            print(f'{a:.3f}  lag {frac:>5.2f} samples  corr {nor(x,y):>6.3f} dB gain {db(rms(x)/rms(y)):>6.2f} dB{db(rms(x)):>6.1f}')
        pars=dict(fs=R,nperseg=2048,noverlap=1536)
        hz,tt,X=sg.stft(f,**pars);Y=sg.stft(e,**pars)[2]
        valid=(tt<3.8)|(tt>4.9)
        for fl,fr in zip([30,100,250,500,1000,2000,4000,6000,8000,10000,12000,15000],[100,250,500,1000,2000,4000,6000,8000,10000,12000,15000,18000]):
            i=(hz>=fl)&(hz<fr); x=X[i][:,valid];y=Y[i][:,valid]
            h=np.sum(x*y.conj())/np.sum(abs(y)**2)
            print(f'{fl:>5} {fr:>5} corr {abs(h)*rms(abs(y))/rms(abs(x)):.3f} angle {np.angle(h):.2f} gain {db(abs(h)):.2f}  Fpow {db(rms(abs(x))):.2f}')
if __name__=='__main__':
    for t0 in (167.4,374.34): stats(t0)
    note('局部中置/侧声道时移、增益、相干性复核完成，见 alignment.txt。下一步做局部匹配修复。')
