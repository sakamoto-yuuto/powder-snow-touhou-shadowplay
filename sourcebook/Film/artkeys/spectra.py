from probe import *
from infer import live,sp
sr=22050
wave=np.frombuffer(sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1','-i',str(live),'-map','0:a:0','-ar',str(sr),'-ac','1','-f','f32le','-']),dtype='<f4')
def tones(ti,width=.11):
    count=round(width*sr)
    i=round(ti*sr)
    area=wave[i:i+count]
    win=np.hanning(len(area))
    spec=np.abs(rfft(area*win,16384))*2/win.sum()
    peaks=find_peaks(spec)[0]
    peaks=peaks[(peaks>=25)&(peaks<3100)]
    return sorted([(69+12*np.log2(j*sr/16384/440),spec[j]) for j in peaks],key=lambda pair:-pair[1])
def printpeaks(a,b,th=.105,detail=False):
    for ti,val,*_ in np.loadtxt(here.parent/'music/keys.log'):
        if not (a<=ti<b and val>=th):continue
        before=tones(ti-.12)
        after=tones(ti)
        diff=[(round(m,1),v-max([y for x,y in before if abs(m-x)<.50] or [0])) for m,v in after]
        dur=sorted([(m,v) for m,v in diff if v>0.0025],key=lambda x:-x[1])
        f=int(ti*hz)
        oc=o[:,f-4:f+6].max((0,1));nc=n[:,f:f+12].max((0,1))
        cand=sorted([j for j in np.where((oc>.55)&(nc>.28))[0]],key=lambda x:-oc[x]*nc[x])
        if detail:
            print(f'{ti:6.3f} {val:4.2f}',*(f'{m:4.1f}/{round(v*1000)}' for m,v in dur[:8]),'|',*(f'{m+21}={int(oc[m]*nc[m]*100):02}' for m in cand[:7]))
        else:print(f'{ti:6.3f}'," ".join(str(round(m)) for m,v in dur[:5]),'|',*(m+21 for m in cand[:6]))
if __name__=='__main__':printpeaks(float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else .105,len(sys.argv)>4)
