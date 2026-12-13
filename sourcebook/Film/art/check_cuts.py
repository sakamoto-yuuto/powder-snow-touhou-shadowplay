"""Camera extremes, CPU draw path, opacity and deterministic stepping."""
import skia, numpy as np
from pathlib import Path
import winter
from math import sin

base=Path(__file__).resolve().parent/"proofs"
def proof():
    info=skia.ImageInfo.Make(640,360,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType)
    target=skia.Surface.MakeRaster(info)
    c=target.getCanvas();c.scale(1/3,1/3)
    shots=[
        ("platform",.237),("platform_empty",0.),("rails",.413),("carriage",.629),
        ("street",.11),("phone",.41),("roofs",.73),("bridge",.412),
        ("bridge_empty",0.),("ward",.3),("window",.17),("memory",.718),("avenue",.25),
        ("records",.5),("showcase",.5)]
    for start in range(0,len(shots),4):
        part=shots[start:start+4]
        sheet=skia.Surface(1920,360*len(part));d=sheet.getCanvas()
        for j,(scene,u) in enumerate(part):
            poses=[(u,0.,1.),(.36,-1.,1.),(.73,1.,1.31)]
            identical=None
            for i,(v,pan,zoom) in enumerate(poses+[poses[0]]):
                stamp=9.25+v*13.793
                c.clear(skia.ColorRED)
                before=c.getTotalMatrix().get9()
                winter.draw(c,scene,v,stamp,pan,zoom)
                assert before==c.getTotalMatrix().get9()
                image=target.makeImageSnapshot()
                rgba=image.toarray()
                assert np.all(rgba[:,:,3]==255),scene
                assert np.all(rgba[:,:,0]==rgba[:,:,1]) and np.all(rgba[:,:,0]==rgba[:,:,2]),scene
                if scene in ('records','showcase'):
                    q=np.array(winter.screen_quad(scene,v,pan,zoom))/3
                    for f in np.linspace(.012,.988,24):
                        for g in np.linspace(.016,.984,10):
                            x,y=((q[0]*(1-f)+q[1]*f)*(1-g)+(q[3]*(1-f)+q[2]*f)*g)
                            if 0<x<640 and 0<y<360:
                                assert rgba[int(y),int(x),0]>=248,(scene,x,y)
                if i==0:identical=rgba.copy()
                if i==3:assert np.array_equal(identical,rgba),scene
                else:d.drawImage(image,i*640,j*360)
                del image
            print('OK',scene,flush=True)
        sheet.makeImageSnapshot().save(str(base/f"cut_sheet_{start//4+1}.png"),skia.kPNG)

if __name__=="__main__":proof()
