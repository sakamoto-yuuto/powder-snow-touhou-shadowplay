"""CPU benchmark for sparse RGBA lyric plates. No file I/O except HANDOFF."""
import sys
import numpy as np
import skia as sk

def skia_table():
    axis=np.arange(256,dtype=np.uint8)
    v=np.empty((256,256,4),np.uint8)
    v[:,:,3]=axis[:,None]
    v[:,:,:3]=np.minimum(axis[None,:],axis[:,None])[:,:,None]
    c=sk.Canvas(v,colorType=sk.kRGBA_8888_ColorType,alphaType=sk.kPremul_AlphaType)
    return c.toarray(colorType=sk.kRGBA_8888_ColorType,alphaType=sk.kUnpremul_AlphaType)[:,:,0].copy()

def straight_in_place(p,lut):
    """Convert a finished contiguous premultiplied RGBA8 plate, after drawing.
    Valid premultiplied pixels with A=0 have zero R,G,B. Clear before drawing again.
    """
    assert p.dtype==np.uint8 and p.flags.c_contiguous and p.shape[-1]==4 and sys.byteorder=='little'
    q=p.view(np.uint32).reshape(-1)
    i=np.flatnonzero((q>0xFFFFFF)&(q<0xFF000000))
    rgba=p.reshape(-1,4)
    t=rgba[i]
    t[:,:3]=lut[t[:,3:4],t[:,:3]]
    rgba[i]=t
    return p

if __name__=='__main__':
    import time
    from bench import log,sn
    lut=skia_table()
    for sz in (1920,3840):
        p=np.zeros((sz*9//16,sz,4),np.uint8)
        c=sk.Canvas(p,colorType=sk.kRGBA_8888_ColorType,alphaType=sk.kPremul_AlphaType)
        c.scale(sz/1920,sz/1920)
        durations=[]
        for start in (133.9,149.45,182.7,255.7,306.02,30.0):
            for j in range(2):
                c.clear(0)
                sn.draw(c,start+j/60)
                tic=time.perf_counter()
                ref=c.toarray(colorType=sk.kRGBA_8888_ColorType,alphaType=sk.kUnpremul_AlphaType)
                mid=time.perf_counter()
                straight_in_place(p,lut)
                end=time.perf_counter()
                assert np.array_equal(ref,p)
                durations.append([(mid-tic)*1000,(end-mid)*1000])
        med=np.median(durations,axis=0)
        log(f'straight.py {sz} 12/12 exact. Median ms Skia {med[0]:.3f}, sparse LUT {med[1]:.3f} (in place).')
