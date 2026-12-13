from matte import *
import pickle
os.makedirs('traces',exist_ok=True)
jobs={j:((cuts[j]+cuts[j+1])//2, max(cuts[j]+1,(cuts[j]+cuts[j+1])//2-83), min(cuts[j+1]-1,(cuts[j]+cuts[j+1])//2+84)) for j in [0,7,12,16,32,37,41,43,51,52,56,57,59,67,68,74,75,79,80,87,89,91,103,113,124,128,130,131,132,133,134,135,136,137,138,139,141,142,146,147,148,152,153,154,157,159,160,163,164,165,167,170,172,173]}
jobs.update({81:(6510,6442,6583),181:(6650,6604,6720),80:(6388,6340,6429),153:(11680,11666,11696),154:(12012,11990,12040),57:(3913,3897,3934),58:(3946,3937,3960),103:(7670,7592,7714),203:(7800,7737,7840),73:(5917,5913,5923),152:(11355,11335,11373),147:(11140,11117,11154)})
def paths(mask,mina,eps=.78):
 cs,_=c.findContours(mask,c.RETR_LIST,c.CHAIN_APPROX_SIMPLE)
 ps=[]
 for a in cs:
  if abs(c.contourArea(a))<mina:continue
  b=c.approxPolyDP(a,eps,True)[:,0].astype('f')
  if len(b)>2:ps.append(b)
 return ps
def adjust(j,m,im):
 if j==80:
  m[:,1050:]=0
 if j in (134,133):
  m[:,:258]=0
 if j in (73,103,203):m[:,875:]=0
 if j in (81,59,43,41,58,57):
  if j==81:m[:,1005:]=0
  if j==43:m[:,810:]=0
 if j==157:m[:,:196]=0
 if j==152:m[:,:335]=0
 return m
def getpaths(j,im,m):
 m=adjust(j,m.copy(),im)
 th={37:158,141:95,134:132,103:104,157:85,80:150,147:89,152:101,51:125,58:107}.get(j,119)
 m=c.GaussianBlur(m,(9,9),1.75)
 m=np.uint8(m>=th)*255
 m=c.morphologyEx(m,c.MORPH_CLOSE,c.getStructuringElement(c.MORPH_ELLIPSE,(9,9)))
 if j not in (37,41,43,56,80,131,132,141,142,146,147,152,157,16,163,164,134,133,173):
  n,l,s,_=c.connectedComponentsWithStats(m)
  if n>=2:m=np.uint8(l==(1+s[1:,4].argmax()))*255
 gray=c.cvtColor(im,c.COLOR_BGR2GRAY)
 # White cuts of earrings, eyes, curls and crystal lights
 inside=c.erode(m,c.getStructuringElement(c.MORPH_ELLIPSE,(13,13)))>0
 base=c.GaussianBlur(gray,(5,5),1.1)
 avg=c.blur(base,(33,33))
 v=base[inside]
 th=np.percentile(v,89) if len(v) else 0
 edge=c.subtract(avg,base)
 lines=np.uint8((edge>max(6,th*.072))&inside)*255
 shine=np.uint8((base>th)&inside)*255
 if j in (7,12,16,32,113,124,128,130,154,160,163,164,165,167):th2=th*.9
 else:th2=min(225,th*.945)
 light=np.uint8((base>th2)&inside)*255
 return [paths(m,380,1.2),paths(lines,55,.82),paths(light,145,1.05)]
def one(j,s,v):
 n,a,b=jobs[j]
 v.set(1,n);im=v.read()[1][:615]
 if j in [59,58,81,43,41,134]:m=mask(im[:,::-1],s)[:,::-1].copy()
 elif j in (37,152):m=mask(c.copyMakeBorder(im,80,0,180,180,c.BORDER_CONSTANT,value=(134,134,134)),s)[80:,180:-180]
 elif j==80:
  m=mask(im,s);m[:,618:]=np.maximum(m[:,618:],mask(im[:,::-1],s)[:,::-1][:,618:])
 else:m=mask(im,s)
 P=getpaths(j,im,m)
 if not P[0]:print('EMPTY',j,flush=True);return
 part=np.vstack([p for ps in P for p in ps])
 def small(f):return c.cvtColor(c.resize(f[:615],(640,308),interpolation=c.INTER_AREA),c.COLOR_BGR2GRAY)
 ref=small(im)
 flow=c.DISOpticalFlow_create(1)
 flow.setFinestScale(0)
 motions=[]
 v.set(1,a)
 for i in range(a,b):
  ok=v.grab()
  if not ok:break
  if (i-a)%3:continue
  img=small(v.retrieve()[1])
  if np.mean(c.absdiff(img,ref))>24: motions.append(np.zeros_like(part));continue
  f=flow.calc(ref,img,None)
  vec=c.remap(f,(part*.5).reshape(1,-1,2),None,c.INTER_LINEAR,borderMode=c.BORDER_REPLICATE)[0]*2
  motions.append(vec)
 X=np.array(motions,dtype='f')
 # Remove unstable flow outliers and stop anchor edges from lifting
 d=np.linalg.norm(X,axis=2)
 X*=np.minimum(1,82/(d[:,:,None]+.01))
 X[:,:,1]*=np.minimum(1,np.minimum(part[:,1],615-part[:,1])/70).clip(0,1)
 X[:,:,0]*=np.minimum(1,np.minimum(part[:,0],1279-part[:,0])/70).clip(0,1)
 print(j,n,len(X),part.shape,round(np.percentile(d,97),1),flush=True)
 pickle.dump((P,X.astype('f2')),open('traces/%d.pkl'%j,'wb'))
if __name__=='__main__':
 s=getmodel(1);v=source()
 for j in list(map(int,sys.argv[1:])) or jobs:
  one(j,s,v)
