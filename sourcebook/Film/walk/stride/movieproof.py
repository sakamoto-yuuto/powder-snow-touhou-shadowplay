from common import *
def preview():
    v=cv2.VideoCapture(str(HERE/'stride.mp4'),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    times=[np.arange(367,547,9),np.arange(564,705,7)[:20],np.arange(723,823,5)]
    all_f={};
    for j in range(825):
        ok,img=v.read()
        assert ok
        if any(j in seq for seq in times):all_f[j]=img
    assert not v.read()[0]
    rows=[]
    for row,seq in enumerate(times):
        tiles=[]
        for j in seq:
            frame=all_f[j]
            if row==0:
                k=np.clip((j-365)*2,0,354);p=Study('lane',HERE) if j==seq[0] else p
                y=p.a['loc'][k,1]
                x0=int(768*(.615+.044*(-y/241)+(y+120)/574))
                x0=np.clip(x0,110,658)
                frame=frame[99:410,x0-110:x0+110]
            elif row==1:frame=frame[50:410,351:651]
            else:frame=frame[17:417,391:726]
            frame=cv2.resize(frame,(145,184),interpolation=cv2.INTER_AREA)
            caption=np.full((17,145,3),36,np.uint8);cv2.putText(caption,str(j),(6,13),cv2.FONT_HERSHEY_SIMPLEX,.4,(246,246,246),1,cv2.LINE_AA)
            tiles.append(np.vstack([caption,frame]))
        rows.append(np.vstack([np.hstack(tiles[:10]),np.hstack(tiles[10:])]))
    cv2.imwrite(str(HERE/'film-steps.jpg'),np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,93])
    log('stride.mp4 OpenCV 解码 825 帧成功，已生成 film-steps.jpg 60 幅实拍轨迹。')
if __name__=='__main__':preview()
