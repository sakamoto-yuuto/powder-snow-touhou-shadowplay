"""Final checks on the real rendered cut, timing and numerical evidence."""
from pathlib import Path
import cv2 as cv,numpy as np,ast
cv.setNumThreads(2)
here=Path(__file__).resolve().parent
cap=cv.VideoCapture(str(here/'exchange.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
birth=25990
count=0;edge=[];free=[]
while True:
    ok,img=cap.read()
    if not ok:break
    f=birth+count;count+=1
    assert img.shape==(432,768,3) and img.std()>30.
    if 26012<=f<26080:
        # Isolate the opaque hands. Blue lettering is retained in the video.
        mask=(img.max(2)<35).astype('uint8')
        n,labels,stats,centers=cv.connectedComponentsWithStats(mask,8)
        areas=[tuple(map(int,row)) for row in stats[1:] if row[4]>1100 and row[1]>=2 and row[1]+row[3]<430 and row[0]>2 and row[0]+row[2]<766]
        if areas:free.append((f,areas))
        edge.append([mask[-4:,:384].sum(),mask[-4:,384:].sum(),mask[:4,:384].sum(),mask[:4,384:].sum()])
assert count==127 and cap.get(cv.CAP_PROP_FPS)==60.
cap.release()
edge=np.array(edge)
print('movie',count,'insert',len(edge),'min visible seal by quadrant',edge.min(0),'floating regions',free[:5])
assert not free and len(edge)==68 and np.all(edge[:,:2]>50)
a=np.loadtxt(here/'pad_all.csv',skiprows=1,delimiter=',')
marks=[a[a[:,j]<.5,0][0] for j in range(1,7)]
held=a[(a[:,0]>=434.15)&(a[:,0]<=440.60),1:]
print('thumb, index, middle first contact s / left then right',marks)
print('held frames / nearest triangle mm',len(held),held.min(),held.max())
assert max(marks)<434.4 and marks[1]<marks[0] and marks[4]<marks[3] and held.max()<.3
stats=next(line[7:] for line in (here/'deliver.log').read_text('utf8').splitlines() if line.startswith('report '))
assert set(ast.literal_eval(stats).values())=={0}
print('Q4 deliver intersections',stats)
for p in here.glob('*.py'):ast.parse(p.read_text('utf-8-sig'))
print('scripts parse OK')
