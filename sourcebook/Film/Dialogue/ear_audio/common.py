from pathlib import Path
import numpy as np, os, json
from scipy import signal as sg
from scipy.ndimage import uniform_filter1d, gaussian_filter, median_filter
from datetime import datetime
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent
TMP=Path(os.environ['TEMP'])/'PowderStudio'/'ear_audio'
R=48000
F=np.memmap(TMP/'F.f32',dtype='<f4',mode='r').reshape(-1,2)
E=np.memmap(TMP/'E.f32',dtype='<f4',mode='r').reshape(-1,2)
def note(s):
    print(s,flush=True)
    with (ROOT/'HANDOFF.md').open('a',encoding='utf-8') as f: print(datetime.now().astimezone().isoformat(),s,file=f)
def db(x):return 20.*np.log10(np.maximum(1.e-10,x))
def rms(y,axis=None):return np.sqrt(np.mean(y*y,axis=axis))
def midside(x):return np.stack((.5*(x[:,0]+x[:,1]),.5*(x[:,0]-x[:,1])),axis=1)
def ef(t): return 1.000012645007*t+1.859902495
def match_e(t,d):
    n=int(round(d*R))
    base=round(t*R)
    xx=np.arange(base,base+n)
    ix=ef(xx/R)*R
    ind=np.floor(ix).astype('int')
    h=(ix-ind)[:,None]
    return np.float32(E[ind]*(1-h)+E[ind+1]*h)
