import cv2 as c,numpy as np,os,sys,glob,json,time,onnxruntime as rt
from pathlib import Path
c.setNumThreads(2)
folder=Path(os.environ['TEMP'])/'PowderStudio'
cuts=json.load(open('cuts.json'))
os.makedirs('plates',exist_ok=True)
def getmodel(dev):
 opt=rt.SessionOptions()
 opt.intra_op_num_threads=4
 opt.enable_mem_pattern=False
 print('loading',dev,flush=True)
 s=rt.InferenceSession(str(folder/'isnetis.onnx'),opt,providers=[('DmlExecutionProvider',{'device_id':dev})] if dev>=0 else ['CPUExecutionProvider'])
 print('loaded',s.get_providers(),flush=True)
 return s
def mask(im,s):
 h,w=im.shape[:2];u=round(h*1024/w)
 block=np.zeros((1024,1024,3),np.uint8)
 y=(1024-u)//2
 block[y:y+u]=c.resize(im,(1024,u),interpolation=c.INTER_AREA)
 x=np.ascontiguousarray(block[:,:,::-1].transpose(2,0,1)[None],dtype=np.float32)/255
 m=s.run(None,{'img':x})[0][0,0,y:y+u]
 return c.resize(np.uint8(np.clip(m*255,0,255)),(w,h),interpolation=c.INTER_LINEAR)
def source():
 v=c.VideoCapture(glob.glob('../*interlude*flv')[0])
 return v
if __name__=='__main__':
 dev=int(sys.argv[1]);s=getmodel(dev); v=source()
 for j in list(map(int,sys.argv[2:])) or range(len(cuts)-1):
  t=time.time()
  if os.path.exists('plates/%d.png'%j):continue
  n=(cuts[j]+cuts[j+1])//2
  v.set(1,n);ok,im=v.read()
  if not ok:continue
  m=mask(im[:615],s)
  c.imwrite('plates/%d.jpg'%j,im[:615],[1,96])
  c.imwrite('plates/%d.png'%j,m)
  print(j,n,round(m.mean(),2),round(time.time()-t,3),flush=True)
