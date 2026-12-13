"""CPU views of the evaluated Blender mesh. Requires the accompanying raster.cpp."""
from pathlib import Path
import os,sys,ctypes as c
from math import sin,cos,radians
import numpy as np
from PIL import Image,ImageDraw,ImageFont
base=Path(__file__).resolve().parent
dll=c.CDLL(str(base/'raster.dll'))
draw=dll.raster
draw.argtypes=[c.c_int]*3+[c.c_void_p]*5+[c.c_int,c.c_float]
draw.restype=None

def unit(v):
    return v/np.linalg.norm(v)

def pic(data,angle,pitch=0,clay=False,span=22.,origin=(27.6,-2.5,79.),size=(345,595),dist=50):
    W,H=size[0]*2,size[1]*2
    a=radians(angle)
    p=radians(pitch)
    x=np.array((cos(a),sin(a),0))
    z=np.array((sin(a)*cos(p),-cos(a)*cos(p),sin(p)))
    y=np.cross(x,z)
    cam=np.stack([x,y,z]).T
    q=(data['v']-np.asarray(origin))@cam
    q[:,:2]*=dist/(dist-q[:,2:])
    scale=H/span
    q=q*scale+[W*.5,H*.5,0.]
    norm=data['n']@cam
    rows=[np.ascontiguousarray(data['tri'],dtype='i4')]+[np.ascontiguousarray(x,dtype='f4') for x in (q,norm,data['rgb'])]
    out=np.full((H,W,3),[231,234,237] if clay else [252,249,245],np.uint8)
    draw(W,H,len(rows[0]),*(a.ctypes.data for a in rows+[out]),int(not clay),scale)
    return Image.fromarray(out).resize(size,Image.Resampling.LANCZOS)

def sheet(ver):
    image=Image.new('RGB',(1380,1190),'white')
    for j,name in enumerate(('YL','RL')):
        data=dict(np.load(base/(ver+name+'.npz')))
        for i,angle in enumerate([0,65,-120,119]):
            img=pic(data,angle,[0,0,5,-18][i],i in (2,3))
            image.paste(img,(i*345,j*595))
    image.save(base/(ver+'.png'))

if __name__=='__main__':
    print('PID',os.getpid(),sys.argv[1])
    sheet(sys.argv[1])
