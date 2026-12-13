"""Compare both decoded AAC timebases and assess short-window linearity."""
import os
for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
from pathlib import Path
from datetime import datetime,timezone,timedelta
import numpy as np, scipy.signal as sg, scipy.fft as fft
from scipy.io import wavfile
import subprocess as sp, sys, json, csv
ROOT=Path(__file__).resolve().parent
F=Path('inputs/telecast.flv')
D=Path('./render/song.m4a')
R=48000
def log(message):
    now=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')
    with open(ROOT/'HANDOFF.md','a',encoding='utf8') as out:
        out.write(f'{now} python PID{os.getpid()} {message}\n')
    print(message,flush=True)
def decode(path,duration=147):
    cmd=['ffmpeg','-threads','1','-filter_threads','1','-v','error','-nostdin','-i',str(path),
         '-t',str(duration),'-map','0:a:0','-ar',str(R),'-ac','2','-f','f32le','pipe:1']
    raw=sp.check_output(cmd)
    return np.frombuffer(raw,'<f4').reshape(-1,2)
def ms(x):
    return np.column_stack([x.mean(axis=1),.5*(x[:,0]-x[:,1])])
def db(x): return 20*np.log10(np.maximum(abs(x),1e-14))
def rms(x,axis=None): return np.sqrt(np.mean(x*x,axis=axis)+1e-21)
def corr(u,v): return np.mean(u*v)/(rms(u)*rms(v))
def stats(x):
    return np.round([*db(rms(x,axis=0)),corr(x[:,0]+x[:,1],x[:,0]-x[:,1])],3)
def match(u,v):
    # Locate F window u within D range v. Whiten only partially so that ambience does not dominate.
    L=fft.next_fast_len(len(v)+len(u)-1)
    U=fft.rfft(u,n=L)
    V=fft.rfft(v,n=L)
    cross=V*np.conj(U)
    filtered=cross/(np.abs(cross)+.00003*np.max(np.abs(cross))+1e-8)**.76
    a=fft.irfft(filtered,n=L)[:len(v)-len(u)+1]
    i=np.argmax(abs(a))
    s=corr(u,v[i:i+len(u)])
    return i,round(float(s),4),round(float(abs(a[i])/rms(a)),1)
def coarse():
    fx=ms(decode(F))
    dx=ms(decode(D))
    log(f'ffmpeg -threads 1 -t 147 -f f32le。F {fx.shape} / D {dx.shape}，M/S 电平 dB 及 LR 相关 {stats(fx[:118*R])} {stats(dx[:118*R])}。下一步每 4s 做 GCC 白化相关。')
    rows=[]
    for start in range(0,140,4):
        a=max(0,start-5)
        b=start+11
        row=[start,*np.round(db(rms(fx[start*R:(start+4)*R],axis=0)),1)]
        for ch in [0,1]:
            i,s,q=match(fx[start*R:(start+4)*R,ch],dx[a*R:b*R,ch])
            row.extend([(i+(a-start)*R),s,q])
        print(' '.join(str(t) for t in row))
        rows.append(row)
    with open(ROOT/'coarse.csv','w',newline='') as fd:
        w=csv.writer(fd)
        w.writerow(['F_s','F_mid_db','F_side_db','mid_D_minus_F_samples','mid_r','mid_peak_rms','side_D_minus_F_samples','side_r','side_peak_rms'])
        w.writerows(rows)
    log('本机 4 秒分窗 GCC 已输出 coarse.csv。下一步依各段时差对齐并试听。')
if __name__=='__main__': coarse()
