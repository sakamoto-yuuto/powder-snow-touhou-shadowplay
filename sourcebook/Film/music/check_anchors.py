from base import *
from scipy.ndimage import gaussian_filter1d as sm
from scipy.signal import find_peaks
s=read(dst/'syllables.json')
env=np.load(dst/'speech.npz')
tv=env['time']
fh=sm(env['hf'],3)
amp=sm(env['voice'],3)
p=np.load(dst/'mouth.npz')
t=np.arange(27072)/60
print('N',sum(len(r['syllables']) for r in s))
for key in p.files:
    z=p[key]
    dif=np.abs(np.diff(z))
    print(key,'fast',[(round(float(t[i]),3),round(float(dif[i]),3)) for i in np.argsort(-dif)[:10]])
for a,b in [(135.87,137.57),(138.88,139.32),(141.9,143.50),(145.31,146.00),(148.12,148.72),(149.60,149.94),(153.54,154.36),(159.21,160),(164.74,165.74),(168.32,168.54),(171.85,172.46),(176.95,178.43),(180.84,181.15),(183.65,183.96),(191.46,192.37),(194.16,195.20),(197.14,197.30),(201.89,203.55),(208.09,208.52),(209.57,209.98),(213.51,214.49),(220.1,220.34),(222.20,222.58)]:
    mask=(tv>=a+.03)&(tv<=b-.04)
    j=np.argmax(fh[mask])
    print(f'{a:.2f}–{b:.2f}', 'HF peak',round(float(tv[mask][j]),3),'dB',round(20*np.log10(float(fh[mask][j])),1),'voice dB',round(20*np.log10(float(amp[mask][j])),1))
for a,b in [(131.91,132.20),(137.4,137.8),(155.68,155.85),(197.20,197.40),(200.2,201.00),(226.8,227.58),(323.7,324.15),(324.7,325.45),(344.62,344.85),(362.19,362.40),(368.95,370),(379.7,382.5),(392.2,394.0)]:
    mask=(t>=a)&(t<b)
    avg=[round(float(p[key][mask].mean()),2) for key in p.files]
    print(a,b,avg)
