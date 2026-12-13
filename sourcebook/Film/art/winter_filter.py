"""Optional native path. Use only our own buffer for mutable pixels."""
from ctypes import CDLL,c_double,c_int,c_void_p,create_string_buffer
from pathlib import Path
from threading import local
from os import environ
import skia

try:
    if environ.get('WINTER_SKIA_ONLY'):raise OSError
    _lib=CDLL(str(Path(__file__).with_name('winter_cpu.dll')))
    _lib.prepare.restype=c_void_p
    _lib.prepare.argtypes=c_void_p,c_int,c_int
    _lib.release.restype=None
    _lib.release.argtypes=c_void_p,
    _lib.compose.restype=None
    _lib.compose.argtypes=c_void_p,c_void_p,c_int,c_int,c_double,c_double,c_double,c_double
except (OSError,AttributeError):
    _lib=None

class Filter:
    def __init__(self,pixels,w,h):
        self.handle=_lib.prepare(pixels,w,h)
        if not self.handle:raise MemoryError('plate')
    def __del__(self):
        if self.handle:_lib.release(self.handle)

active=local()
def staging(c):
    info=c.imageInfo();m=c.getTotalMatrix()
    w=info.width();h=info.height()
    if (_lib is None or not c.isClipRect() or c.getDeviceClipBounds()!=skia.IRect.MakeWH(w,h)
            or info.colorType() not in (skia.kRGBA_8888_ColorType,skia.kBGRA_8888_ColorType)
            or not m.isScaleTranslate() or m.getTranslateX()!=0 or m.getTranslateY()!=0
            or abs(m.getScaleX()*1920-w)>.01 or abs(m.getScaleY()*1080-h)>.01):
        return None
    key=(w,h,info.colorType())
    if getattr(active,'key',None)!=key:
        active.data=create_string_buffer(w*h*4)
        active.surface=skia.Surface.MakeRasterDirect(info,active.data,w*4)
        active.info=info;active.key=key
        active.w=w;active.h=h
        active.canvas=active.surface.getCanvas()
        active.canvas.setMatrix(m)
    return active.canvas

def submit(c):
    return c.writePixels(active.info,active.data,active.w*4)

def filtered(c):
    return c is getattr(active,'canvas',None)

def bake(draw,w,h):
    a=create_string_buffer(w*h*4)
    s=skia.Surface.MakeRasterDirect(skia.ImageInfo.MakeN32Premul(w,h),a,w*4)
    draw(s.getCanvas())
    return Filter(a,w,h)

def apply(c,im,x,y,res):
    m=c.getTotalMatrix()
    x0,y0=m.mapXY(x,y)
    _lib.compose(im.handle,active.data,active.w,active.h,
                 x0,y0,m.getScaleX()/res,m.getScaleY()/res)


try:
    if _lib is None:raise OSError
    _cloth=CDLL(str(Path(__file__).with_name('winter_fabric.dll')))
    _cloth.ribbon.restype=None
    _cloth.ribbon.argtypes=(c_void_p,c_int,c_int,c_void_p,c_int,c_int,c_int,
                            c_double,c_double,c_double,c_double,c_int,c_int,c_int,c_int)
except (OSError,AttributeError):
    _cloth=None

def ribbon(c,points,tone,opacity):
    if _cloth is None or not filtered(c):return False
    m=c.getTotalMatrix()
    if not m.isScaleTranslate() or not c.isClipRect():return False
    data=(c_double*(len(points)*2))(*(val for pt in points for val in pt))
    bounds=tuple(c.getDeviceClipBounds())
    _cloth.ribbon(active.data,active.w,active.h,data,len(points),tone,opacity,
                  m.getTranslateX(),m.getTranslateY(),m.getScaleX(),m.getScaleY(),*bounds)
    return True
