"""Copy isolated audio without altering the two user's files. Prepare one shared mixdown per clock."""
from unit import *
import wave
from scipy.io import wavfile
import numpy as np
from scipy import signal
import argparse
def audiohash(p):
    return sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(p),'-map','0:a:0','-c:a','copy','-f','hash','-hash','SHA256','-']).decode().strip().split('=')[-1]
def audiofile(ed):
    return output(ed,'sound') if ed!='TV'else ASSETS/'TV'/'MP4'/'Sound-for-MP4.m4a'
def read_pcm(path):
    out=sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(path),'-map','0:a:0','-ar','48000','-ac','2','-f','f32le','-'])
    return np.frombuffer(out,'<f4').reshape(-1,2)
def install(ed):
    tv=ed=='TV'
    src=ROOT/('Dialogue/ear_audio/TV-repaired.wav'if tv else'render/song.m4a')
    w,h,n,v=props(ed)
    if tv:assert sha(src)=='656316a7e75fca1c17bb5960ca1db4d8ba0dc812c23e15beacc57e12b6d5d5f1'
    dst=output(ed,'sound')
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():
        shutil.copyfile(src,dst)
    assert sha(dst)==sha(src)
    s,=probe(dst)
    assert s['codec_type']=='audio' and s['channels']==2 and s['sample_rate']=='48000'
    assert abs(float(s['duration'])-n/60)<.03
    path=audiofile(ed)
    if tv:
        path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            temp=path.with_suffix('.stage.m4a')
            run('ffmpeg','-v','error','-y','-nostdin','-xerror','-i',dst,'-map','0:a:0','-vn','-ar','48000',
              '-c:a','aac','-b:a','320k','-aac_coder','twoloop','-movflags','+faststart',temp)
            os.replace(temp,path)
        s1,=probe(path)
        fs,y=wavfile.read(dst,mmap=True);assert fs==48000
        x=read_pcm(path)
        assert abs(len(y)-len(x))<=1024
        checks=[]
        for t in [4.8,23.23,51.7,82.,108.,166.98,230.985,246.03,260.22,316.,373.98,405.23,418.12,442.5]:
            i=int(48000*t);j=i+52800
            a=y[i:j,0];b=x[i:j,0]
            cc=signal.correlate(b,a,method='fft')/(np.linalg.norm(a)*np.linalg.norm(b))
            lag=int(cc.argmax()+1-len(a))
            checks.append([t,lag,round(float(cc.max()),7)])
        assert max(abs(z[1])for z in checks)==0 and min(z[2]for z in checks)>.985,checks
        record(path,input=sha(dst),audio=audiohash(path),stream=s1,test=checks)
        journal(ed,'mux AAC',sha(path),'vs restored wave',len(checks),'checks max lag 0 min corr',min(z[2]for z in checks))
    record(dst,stream=s,audio=audiohash(dst),movie_audio=audiohash(path),duration=float(s['duration']))
    journal(ed,'sound ready',dst,sha(dst),'movie audio',audiohash(path))
if __name__=='__main__':
    for ed in EDITIONS:install(ed)
