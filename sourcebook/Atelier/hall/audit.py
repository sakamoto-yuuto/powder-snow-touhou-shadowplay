"""Camera-corridor bounds and projected trim/lamp distances, in centimetres."""
from pathlib import Path
import sys,os,json,hashlib
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
sys.dont_write_bytecode=True
import directions as d

def intervals(eye,boxes,centre,half_extent):
    """Overlap of two axis-aligned boxes at a common parameter in [0,1].
    The first box sweeps from any camera +/-4 cm to a box around one whole singer.
    The second box encloses a batch of stage triangles. A miss proves separation.
    """
    start=np.zeros((len(eye),len(boxes)))
    stop=1.+start
    for j in range(3):
        for sign in (-1.,1.):
            # A moving lower corner must lie below the opposing fixed upper limit.
            x=sign*eye[:,j,None]-4.
            y=sign*centre[j]-half_extent[j]
            limit=sign*boxes[None,:,int(sign>0),j]
            delta=y-x
            with np.errstate(divide='ignore',invalid='ignore'):
                t=(limit-x)/delta
            start=np.maximum(start,np.where(delta<0,t,np.where((delta==0)&(x>limit),2.,0.)))
            stop=np.minimum(stop,np.where(delta>0,t,1.))
    return start<=stop

def clearance(tri,eye,centre,half_extent):
    """Conservative 3D corridor vs spatially grouped triangle boxes."""
    lower=np.minimum(eye.min(0)-4.,centre-half_extent)
    upper=np.maximum(eye.max(0)+4.,centre+half_extent)
    tri=tri[(tri.min(1)<=upper).all(1)&(tri.max(1)>=lower).all(1)]
    ntri=len(tri)
    report={}
    for size in (95,28,8,0):
        if not len(tri):break
        if size:
            grid=np.floor(tri.mean(1)/size).astype('i')
            code=(grid[:,0]+1000)*4000000+(grid[:,1]+1000)*2000+grid[:,2]+1000
            labels,index=np.unique(code,return_inverse=True)
            index=index.ravel()
            lo=np.full((len(labels),3),np.inf)
            hi=np.full((len(labels),3),-np.inf)
            np.minimum.at(lo,index,tri.min(1))
            np.maximum.at(hi,index,tri.max(1))
            boxes=np.stack((lo,hi),1)
        else:
            boxes=np.stack((tri.min(1),tri.max(1)),1)
            index=np.arange(len(tri))
        hits=np.zeros(len(boxes),bool)
        frames=np.zeros(len(eye),bool)
        for left in range(0,len(boxes),64):
            sl=slice(left,left+64)
            candidate=intervals(eye,boxes[sl],centre,half_extent)
            hits[sl]=candidate.any(0)
            frames|=candidate.any(1)
        tri=tri[hits[index]]
        report[str(size)]=[int(len(boxes)),int(len(tri)),int(frames.sum())]
    return {'broad_phase':int(ntri),'boxes_triangles_frames':report,
            'candidate_frames':np.flatnonzero(frames).tolist() if ntri else []}

def closest_xy(tri,xy):
    v=tri[:,:,:2]-xy
    u=np.roll(v,1,axis=1)-v
    t=-np.sum(u*v,axis=2)/np.maximum(np.sum(u*u,axis=2),1.e-20)
    p=v+np.clip(t,0.,1.)[:,:,None]*u
    inside=v[:,:,0]*u[:,:,1]-v[:,:,1]*u[:,:,0]
    if ((inside>0.).all(1)|(inside<0.).all(1)).any():return 0.
    return float(np.min(np.sqrt(np.sum(p*p,axis=2))))

def screen(cam,head,fixtures,rail):
    """Project visible centres to the normal plane through the nominal eye line."""
    eye,right,up,fwd,height=cam
    headv=head-eye
    def dot(v,w):return np.sum(v*w,axis=-1)
    depth=dot(headv,fwd)
    horiz=dot(headv,right)
    vert=dot(headv,up)
    visible=(np.abs(horiz)<height*depth*d.A/2.+21.) & (np.abs(vert)<height*depth/2.+21.)
    report={}
    def project(pts,start):
        rel=pts[None,:,:]-eye[start,None,:]
        div=dot(rel,fwd[start,None,:])
        factor=depth[start,None]/np.maximum(.0001,div)
        x=dot(rel,right[start,None,:])*factor-horiz[start,None]
        y=dot(rel,up[start,None,:])*factor-vert[start,None]
        return div,factor,x,y
    for name,points in [('fixtures',fixtures),('step_inlays',rail)]:
        per=np.full(len(eye),1.e20)
        which=np.zeros(len(eye),int)
        inside=np.full(len(eye),1.e20)
        for a in range(0,len(eye),160):
            start=slice(a,a+160)
            div,factor,x,y=project(points[:,:3],start)
            if name=='fixtures':
                delta=np.hypot(x,y)-factor*points[:,3]
                delta[div<1.]=np.inf
                margin=factor*points[:,3]
            else:
                # The four gold inlays are chains of straight 3D line segments.
                div2,_,x2,y2=project(points[:,3:],start)
                u=x2-x
                v=y2-y
                t=np.clip(-(x*u+y*v)/np.maximum(1.e-8,u*u+v*v),0.,1.)
                x,y=x+t*u,y+t*v
                delta=np.hypot(x,y)
                margin=.5
                delta[(div<1.)|(div2<1.)]=np.inf
            per[start]=delta.min(1)
            which[start]=delta.argmin(1)
            half=height[start,None]*depth[start,None]*.5
            seen=(np.abs(x+horiz[start,None])<=half*d.A+margin)&(np.abs(y+vert[start,None])<=half+margin)
            inside[start]=np.where(seen,delta,np.inf).min(1)
        per[~visible]=np.inf
        inside[(np.abs(horiz)>height*depth*d.A*.5)|(np.abs(vert)>height*depth*.5)]=np.inf
        i=int(np.argmin(per))
        report[name]={'minimum_projected_cm':round(float(per[i]),3),'frame':i,
          'index':int(which[i]),'point':points[which[i]].tolist(),
          'minimum_in_frame_cm':round(float(inside.min()),3),'frame_in_frame':int(inside.argmin()),
          'frames_below_16cm':int((per<16.).sum()),'frames_below_22cm':int((per<22.).sum()),
          'by_cut':{str(c.i):round(float(per[c.i:c.last].min()),3) for c in d.CUTS
                    if np.any(per[c.i:c.last]<28.)}}
    return report

def run():
    output=HERE/'audit.json'
    if '--six' in sys.argv:
        degrees=float(sys.argv[sys.argv.index('--six')+1])
        d.CUTS[5].e=(degrees,d.CUTS[5].e[1])
        output=HERE/("audit-six-"+str(degrees)+".json")
    meta=json.loads((HERE/'measure.json').read_text())
    with np.load(HERE/'House.npz',allow_pickle=False) as scene:
        assert scene.files==['v','f']
        v=scene['v']
        f=scene['f']
    assert v.shape[1:]==(12,) and v.dtype==np.float32
    assert f.shape[1:]==(3,) and f.dtype==np.uint32
    assert hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()==meta['sha256_vf']
    clips=[d.camera_at(k) for k in range(d.FRAMES)]
    eye,right,up,normal=[np.asarray([c[key] for c in clips]) for key in ('eye','right','up','normal')]
    ratio=np.array([c['height']/c['distance'] for c in clips])
    camera=(eye,right,up,-normal,ratio)
    tri=v[f,:3].astype('d')
    # Extract the actual lower gold bead edge. Deduplicate colour seam vertices.
    row=(v[:,11]==3)&(np.abs((v[:,2]-.0)%14.-10.49)<.005)
    rail=[]
    for z in np.unique(v[row,2]):
        line=np.unique(v[row&(v[:,2]==z),:3],axis=0)
        line=line[np.argsort(np.arctan2(line[:,0],line[:,1]+325.))]
        assert len(line)==173
        rail.extend(np.hstack((line[:-1],line[1:])))
    r={'source':meta['sha256_vf'],'camera_sha256':hashlib.sha256(Path(d.__file__).read_bytes()).hexdigest(),
       'count':len(clips),'cuts':len(d.CUTS),'cam_6_degrees':d.CUTS[5].e,
       'bounds':{'actors_half_cm':[42.,44.,91.],'eye_half_cm':4.},
       'eye_min':eye.min(0).tolist(),'eye_max':eye.max(0).tolist()}
    for role,(x,y,scale,angle) in d.BLOCK.items():
        a=np.deg2rad(angle)
        head=np.array([x+3.8*scale*np.sin(a),y-3.8*scale*np.cos(a),149.8*scale])
        sight=clearance(tri,eye,np.array([x,y,91.]),np.array([42.,44.,91.]))
        r[role]={'clearance_cm':round(closest_xy(tri,[x,y]),3),'sight':sight,
             'eye_line':screen(camera,head,np.asarray(meta['fixtures']),np.array(rail))}
        print(role,json.dumps(r[role])[:1800],flush=True)
    output.write_text(json.dumps(r,indent=1))
    assert all(r[role]['clearance_cm']>100. for role in 'YR')
    assert not any(r[role]['sight']['candidate_frames'] for role in 'YR')

if __name__=='__main__':
    run()
