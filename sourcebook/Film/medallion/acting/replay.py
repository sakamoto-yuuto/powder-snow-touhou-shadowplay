"""Read the delivered comparison from disk and check every frame."""
from pathlib import Path
import cv2,numpy as np,sys,os,hashlib
from clearance import log
here=Path(__file__).resolve().parent
cv2.setNumThreads(1)
name=sys.argv[1] if len(sys.argv)>1 else "Q4"
video=here/(name+"-compare.mp4")
log(f"本机 CPU PID {os.getpid()} {sys.executable} {' '.join(sys.argv)} 逐帧解码 {video}。")
cap=cv2.VideoCapture(str(video),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
assert cap.isOpened() and cap.get(cv2.CAP_PROP_FPS)==30.
times=(12,41,81,104,137,166,208,230,241,256,274,310,328,345,365,384)
key=[];count=0;last=None
while True:
    ok,frame=cap.read()
    if not ok:break
    assert frame.shape==(504,896,3)
    row=frame.reshape(2,252,2,448,3)
    assert (np.std(row,axis=(1,3,4))>6).all(),count
    if last is not None:assert np.any(last!=frame),count
    last=frame
    if count in times:key.append(cv2.resize(frame,(448,252),interpolation=cv2.INTER_AREA))
    count+=1
cap.release()
assert count==395 and len(key)==16
out=np.vstack([np.hstack(key[i:i+4]) for i in range(0,len(key),4)])
assert cv2.imwrite(str(here/(name+"-decoded.jpg")),out,[cv2.IMWRITE_JPEG_QUALITY,92])
digest=hashlib.sha256(video.read_bytes()).hexdigest()
log(f"PID {os.getpid()} 解码 {video} 成功，共{count}帧，16 帧另存 {name}-decoded.jpg。SHA256={digest}。")
print(count,digest)
