"""Timing aid for 18 lines, no source files changed. Run python -B scope.py from any directory."""
from pathlib import Path
import subprocess,sys
from datetime import datetime
import numpy as np
from scipy import signal as sg
from scipy.io import wavfile
from scipy.ndimage import median_filter,gaussian_filter
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent
FILM=ROOT.parents[1]
F=Path('inputs/telecast.flv')
E=FILM/'render/song.m4a'
R=24000
font=ImageFont.truetype("local-fonts/CascadiaMono.ttf",16)
def note(message):
    with (ROOT/'HANDOFF.md').open('a',encoding='utf-8') as f:
        print(datetime.now().astimezone().isoformat(),message,file=f)
def decode(path,t,d,channels=2):
    cmd=['ffmpeg','-nostdin','-v','error','-i',str(path),'-ss',str(t),'-t',str(d),'-ac',str(channels),'-ar',str(R),'-f','f32le','-']
    return np.frombuffer(subprocess.check_output(cmd),'<f4').reshape((-1,channels))[:d*R]
def reject(t,d):
    if t<121:
        return decode(FILM/'Extras/foley/voices/clean.wav',t,d,1).ravel()
    x=decode(F,t,d)
    y=decode(E,t*1.000012645007+1.859902495,d)
    X=np.array([x.mean(1),(x[:,0]-x[:,1])*.5])
    Y=np.array([y.mean(1),(y[:,0]-y[:,1])*.5])
    k=dict(fs=R,nperseg=1200,noverlap=1080)
    freq,times,X=sg.stft(X,**k)
    Y=sg.stft(Y,**k)[2]
    level=np.abs(X[1,10:160]).sum(0)/(np.abs(Y[1,10:160]).sum(0)+1e-7)
    level=gaussian_filter(np.clip(median_filter(level,17),.01,1.45),5)
    Y*=level
    X,Y=X[0],Y[0]
    # Use a smooth spectral mask to attenuate frequencies dominated by the song.
    px=gaussian_filter(np.abs(X),(1,1))
    py=gaussian_filter(np.abs(Y),(1,1))
    floor=.000008
    mask=np.clip(1.-(py/(px+floor))**1.5,.04,1.)**1.4
    out=sg.istft(X*mask,**k)[1]
    return out[:d*R]
def image(t,values,rows):
    w=1500
    h=216
    im=Image.new('RGB',(w,len(rows)*h))
    pen=ImageDraw.Draw(im,'RGBA')
    for i,start in enumerate(rows):
        z=values[(start-t)*R:(start-t+5)*R]
        fr,ts,A=sg.stft(z,fs=R,nperseg=720,noverlap=640,nfft=1200)
        band=(np.geomspace(8500,100,180)/20).round().astype(int)
        a=np.abs(A[band,:w])
        b=np.clip((20*np.log10(a+1.e-9)+85)/52,0,1)
        rgb=np.stack((b**.9,b**1.8,b**.65*.49),axis=2)
        im.paste(Image.fromarray(np.uint8(rgb*255)),(0,i*h+27))
        for j in range(50):
            x0=j*30
            if j%5==0: pen.text((x0+3,i*h+3),f'{start+j/10:.1f}',font=font,fill='white')
            pen.line((x0,i*h+25,x0,i*h+207),fill=(30,225,255,152 if j%5==0 else 64))
    im.save(ROOT/f'scope-{t}.png')
for t,d,rows in [(93,25,[93,98,103,105,113]),(228,38,[229,233,245,258]),(402,21,[404,409,415,417])]:
    a=reject(t,d)
    image(t,a,rows)
    if '--listen' in sys.argv: wavfile.write(ROOT/f'listen-{t}.wav',R,np.int16(np.clip(a,-1,1)*32767))
    note(f'scope-{t}.png {len(rows)} 行谱图完成，各行 5 秒每小格 100ms。下一步核对声尾/停顿。')
