from film import *
import hashlib
def sample():
 sheet=[];counts={}
 for i in range(len(score)-1):
  f=tmp/f'r{i:03}.mp4'
  if not f.exists():continue
  v=cv.VideoCapture(str(f));n=splits[i+1]-splits[i]
  assert v.get(7)==n and v.get(5)==60 and v.get(3)==1920 and v.get(4)==1080,i
  counts[i]=int(v.get(7))
  v.set(1,int(n*.61));ok,img=v.read();assert ok
  f=cv.resize(img,(256,144),interpolation=cv.INTER_AREA)
  cv.putText(f,str(i),(3,14),0,.46,(0,0,255),1,cv.LINE_AA)
  sheet.append(f)
  v.release()
 print(len(counts),sum(counts.values()),'missing',sorted(set(range(101))-set(counts)))
 while len(sheet)%48:sheet.append(sheet[0]*0)
 for j in range(0,len(sheet),48):
  cv.imwrite('qa%d.jpg'%j,np.vstack([np.hstack(sheet[i:i+6]) for i in range(j,j+48,6)]),[1,94])
def audioHash(path):
 return sub.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a','-c','copy','-f','hash','-']).decode().strip()
def verify():
 f=glob.glob('../*1080p60.mp4')[0]
 info=json.loads(sub.check_output(['ffprobe','-v','error','-show_streams','-of','json',f]))['streams']
 for s in info:print({k:s.get(k) for k in ['codec_name','width','height','r_frame_rate','nb_frames','duration','start_time','sample_rate','bit_rate','pix_fmt']},flush=True)
 assert int(info[0]['nb_frames'])==27072 and abs(float(info[0]['duration'])-451.2)<.001
 h=audioHash(f);print('aac packets',h,flush=True)
 assert h==audioHash(glob.glob('../*interlude*.flv')[0])
 proc=sub.Popen(['ffmpeg','-nostdin','-xerror','-loglevel','error','-threads','6','-i',f,'-map','0:v','-vf','scale=192:108:flags=fast_bilinear,format=gray','-fps_mode','passthrough','-f','rawvideo','pipe:1'],stdout=sub.PIPE)
 n=0;prior=None;levels=[];dif=[]
 while True:
  b=proc.stdout.read(192*108)
  if not b:break
  img=np.frombuffer(b,np.uint8);assert len(img)==192*108
  levels.append(img.mean())
  dif.append(0 if prior is None else cv.absdiff(img,prior).mean());prior=img;n+=1
 assert proc.wait()==0 and n==count,n
 print('decoded',n,'frames')
 for name,mask in [('still',np.array(dif)<.055),('low contrast',(np.array(levels)<.55)|(np.array(levels)>254.45))]:
  ch=np.flatnonzero(np.diff(np.r_[0,mask,0])).reshape(-1,2)
  print(name,'>0.4s',[(round(a/60,2),round(b/60,2)) for a,b in ch.tolist() if b-a>=24])
 np.savetxt('motion.csv',np.array([levels,dif]).T,fmt='%.4f',delimiter=',')
 pts=np.fromstring(sub.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts','-of','csv=p=0',f]).decode(),sep='\n')
 assert len(pts)==count
 delta=np.diff(np.sort(pts)); print('pts steps',delta.min(),delta.max())
 assert delta.min()>=999 and delta.max()<=1001
 print('OK')
if __name__=='__main__':
 if len(sys.argv)>1:verify()
 else:sample()
