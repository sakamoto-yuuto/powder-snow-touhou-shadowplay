"""Compare every decoded frame with the source camera and track coordinates."""
import cv2,json,subprocess as sp,hashlib
from fractions import Fraction
from types import SimpleNamespace
from inspect_rig import data,here,root,np,mark
from core import project
from quarto_lens import centred,comeaway
from reelone import folio_camera
from quarto_rig import ranges

def coords(cam,p):
    return project(cam,p)*np.array([1920.,1080.])
def camera(f):
    t=f/60.; d=SimpleNamespace(t=t,f=f)
    if 3794<=f<3946:return centred(d,2)
    if 4297<=f<4599:return centred(d,4) if t<73.77 else comeaway(d)
    return folio_camera(t)
def sha(p):
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def verify():
    cv2.setNumThreads(1)
    take=data('pad/leaves/fan')
    poses=data('edition/poses')
    info={'poses_sha':sha(root/'edition/poses.npz'),'fan_sha':sha(root/'pad/leaves/fan.npz'),'shots':{}}
    assert info['poses_sha']=='36632d763f71573885d47abf60c1fd8d12a87e6d6780939a780e971bffc85631'
    for name in ('pen4','turn','note2','note4'):
        start,end=ranges[name]
        path=here/f'rig-{name}.mp4'
        q=json.loads(sp.check_output(['ffprobe','-v','error','-threads','2','-show_frames','-show_entries',
            'frame=pts:stream=codec_type,width,height,r_frame_rate,avg_frame_rate,codec_name,time_base,nb_frames,pix_fmt,color_space','-of','json',str(path)]))
        v,=q['streams']
        assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['color_space'])==('h264',1920,1080,'yuv420p','bt709')
        assert v['avg_frame_rate']==v['r_frame_rate']=='60/1'
        assert len(q['frames'])==int(v['nb_frames'])==end-start
        assert all(Fraction(v['time_base'])*p['pts']==Fraction(i,60) for i,p in enumerate(q['frames']))
        movie=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
        assert movie.isOpened()
        radii=[]
        expect=0;camera_error=[];quat_error=[]
        for f in range(start,end):
            ok,frame=movie.read()
            assert ok and frame.shape==(1080,1920,3)
            i=np.searchsorted(poses['W_f'],f)
            assert poses['W_f'][i]==f
            c=camera(f)
            m=poses['W_cam'][i]
            assert np.array_equal(c.astype('f4'),m),(f,c-m)
            np.testing.assert_allclose(poses['W_l'][i],take['loc'][f],atol=1e-5)
            q1=poses['W_q'][i].astype('f8')
            q2=take['q'][f].astype('f8')
            q1/=np.linalg.norm(q1,axis=1)[:,None];q2/=np.linalg.norm(q2,axis=1)[:,None]
            quat_error.append(np.max(2.*np.arccos(np.clip(np.abs((q1*q2).sum(axis=1)),0.,1.))))
            wp=poses['W_world'][i].astype(float)
            tip=take['pen'][f,:3,3]
            pt=coords(c@wp,tip)
            camera_error.append(np.linalg.norm(pt-coords(m@wp,tip)))
            if 4297<=f<4309 or min(*pt,1920-pt[0],1080-pt[1])<15:continue
            expect+=1
            x,y=np.rint(pt).astype(int)
            b,g,r=cv2.split(frame[y-13:y+13,x-13:x+13].astype('i2'))
            yy,xx=np.where((g-r>37)&(b-r>28)&(g>100))
            if len(xx)<6:continue
            # A free least-squares circle fit avoids bias from center-dot occlusion or AA.
            xx=xx+x-12.5;yy=yy+y-12.5
            dx,dy=xx-x,yy-y
            cf=np.linalg.lstsq(np.column_stack([2*dx,2*dy,np.ones_like(dx)]),dx*dx+dy*dy,rcond=None)[0]
            radii.append(float(np.linalg.norm([x+cf[0]-pt[0],y+cf[1]-pt[1]])))
        assert not movie.read()[0];movie.release()
        stats=dict(file=path.name,inclusive_first=start,inclusive_last=end-1,frames=end-start,
            bytes=path.stat().st_size,sha=sha(path),decoded_CFR60=True,source_projection_equals_float32_camera=True,
            max_reprojection_px=max(camera_error),max_quat_error_rad=max(quat_error),visible_nibs=expect,
            ring_fits=len(radii),ring_fit_median_px=float(np.median(radii)),ring_fit_p95_px=float(np.percentile(radii,95)),
            ring_fit_max_px=max(radii))
        info['shots'][name]=stats
        mark(f'{path.name} 逐帧复核 {stats}。下一步核余片。')
        assert max(camera_error)<.1 and max(quat_error)<.0001 and len(radii)>=.97*expect and stats['ring_fit_p95_px']<1.
    (here/'verified-four.json').write_text(json.dumps(info,indent=2),'utf8')
if __name__=='__main__':verify()
