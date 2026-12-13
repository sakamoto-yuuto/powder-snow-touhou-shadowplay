"""A/B against the direct optical for the same animation poses, no compression in either path."""
from ink import *
import cv2
cv2.setNumThreads(1)
def verify(ed,seconds):
    w,h,n,v=props(ed)
    path=HERE/('ab'+ed);path.mkdir(exist_ok=True)
    writer=Typesetter(ed,None)
    # Both renderers must own their current GL context. Generate the direct plates in a separate pass.
    import gc
    del writer;gc.collect()
    g=show.GPU(w,h,4)
    sys.path.insert(0,str(ROOT/'Dialogue'))
    from stills import printgrid
    film=show.Film(g)if v=='E'else telecast.Telecast(g)
    hold=film.output.show
    camera=[]
    for s in seconds:
        f=round(s*60)
        os.environ['PS_NOSPEECH']='1'
        film.output.show=lambda scr,*args,**kwargs:show.settled(g,scr,kwargs.get('out'))
        film.subtitles=False
        film.frame(f,True,False)
        clean=np.frombuffer(g.fetch(),np.uint8).reshape(h,w,4)[::-1,:,:3].copy()
        os.environ['PS_NOSPEECH']='1'if v=='F'else '0'
        film.output.show=hold;film.subtitles=True;film.frame(f,True,True)
        composed=np.frombuffer(g.fetch(),np.uint8).reshape(h,w,4)[::-1,:,:3].copy()
        mask=np.dot(clean[::6,::6].astype('f4'),np.array([.2126,.7152,.0722],'f4'))
        camera.append((s,f,cv2.imencode('.png',clean,[16,1])[1],cv2.imencode('.png',composed,[16,1])[1]))
    journal(ed,'reference prepared',len(camera))
    writer=Typesetter(ed,None)
    readings=[];black=[];white=[];pairs=[]
    bg=np.zeros((270,480,3),dtype='u1')
    ix=np.indices((270,480));bg[:]=np.where((ix[0]//10+ix[1]//10)%2,149,96)[:,:,None]
    for s,f,a,b in camera:
        clean=cv2.imdecode(a,1)
        orig=cv2.imdecode(b,1)
        def luma(f):
            k=cv2.transform(clean,np.asarray([[.2126*219/255,.7152*219/255,.0722*219/255,16]],'f4'))
            return k.tobytes()
        writer.reader.gray=luma
        alpha=np.frombuffer(writer.frame(f),'u1').reshape(h,w,4)
        A=alpha[:,:,3:].astype('f4')*(1./255.)
        mixed=np.round(alpha[:,:,:3]*A+clean*(1.-A)).astype('u1')
        err=cv2.absdiff(orig,mixed)
        cov=float(A.mean())
        a0=float(np.count_nonzero(A)/A.size)
        avg=float(err.mean())
        loud=int(np.any(err>4,axis=-1).sum())
        readings.append([s,f,writer.count,round(cov,5),round(a0,5),round(avg,7),int(err.max()),loud])
        label=f'{f:05d}'
        main=path/(label+'.jpg')
        cv2.imwrite(str(main),cv2.resize(mixed[:,:,::-1],(800,450),interpolation=cv2.INTER_AREA),[1,94])
        board=np.repeat(np.repeat(bg,4,axis=0),4,axis=1)
        rgb=np.round(alpha[:,:,:3]*A+board*(1.-A)).astype('u1')
        overlay=path/(label+'-matte.jpg')
        cv2.imwrite(str(overlay),cv2.resize(rgb[:,:,::-1],(800,450),interpolation=cv2.INTER_AREA),[1,94])
        pairs.extend([main,overlay])
        if avg>.001:cv2.imwrite(str(path/(label+'-diff.png')),np.minimum(err.astype('i4')*12,255).astype('u1'))
    report={'columns':['sec','frame','layers','meanAlpha','fraction','mae','max','badPixels_over4'],'data':readings}
    write(path/'compare.json',report)
    printgrid(pairs,path/'both.jpg',4,335)
    journal(ed,'direct vs split',len(readings),'max',max(r[6]for r in readings),'maxMae',max(r[5]for r in readings),'worst',max(readings,key=lambda r:r[5]),'two layers',sum(r[2]==2 for r in readings))
    assert max(r[5]for r in readings)<.12
if __name__=='__main__':
    a=[0.,.48,1.8,4.,10.,15.36,22.95,27.22,39.,43.14,48.,50.1,52.76,61.62,74.04,80.1,83.56,86.81,137.63,147.3,180.98,195.66,221.28,260.37,330.2,354.77,368.53,401.5]
    b=[.3,2.,5.95,8.76,21.22,25.7,29.15,36.2,45.22,55.2,64.26,81.54,82.25,83.13,96.1,99.85,106.77,115.94,133.5,145.2,175.,217.,231.,233.,235.6,237.45,246.84,248.13,261.14,293.09,304.,330.,367.5,406.38,410.65,419.22,429.,440.]
    key=sys.argv[1];verify(key,a if key=='Live'else b)
