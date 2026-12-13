"""Inside of the skirt. Refit the existing ten-ring facing so it covers both thighs."""
import numpy as np
def facing(p,root):
    assert p.shape==(1920,3)
    angles=np.arange(96)*np.pi/48
    # Keep a broad cross-section over the two knees, arching up to meet the inner waist.
    rings=np.array([
        # width, front, back, anterior, side, posterior heights
        [21.40,-1.6,58.6,47.0,49.62,49.82],
        [21.18,-1.3,58.2,47.8,50.18,50.21],
        [20.80,-.25,57.6,52.9,53.6,51.3],
        [20.20,3.8,56.1,56.7,56.2,54.1],
        [19.30,10.0,55.1,60.6,60.0,57.5],
        [18.75,14.8,54.0,62.4,63.0,61.2],
        [18.00,19.0,53.0,64.7,65.0,65.0],
        [16.00,24.0,51.0,66.5,67.,67.],
        [12.50,31.0,49.5,69.55,70.6,70.6],
        [2.30,39.5,44.1,71.8,71.8,71.8]])
    c,s=np.cos(angles),np.sin(angles)
    field=[]
    for wall in (0,1):
        for j,(w,f,b,h,side,rear) in enumerate(rings):
            scale=1.-j/9
            t=.24*wall
            w-=t*(.34+.66*scale) + 2.6*max(0.,1.-j/6)
            f+=2.95*max(0.,1.-j/7)
            b-=1.45*max(0.,1.-j/6)
            f+=t*scale
            b-=t*scale
            x=(w*np.sign(s)*abs(s)**.81 + (1+c)*(.28+.79*scale))
            y=(f+b)*.5-(b-f)*.5*np.sign(c)*abs(c)**.73
            z=side+np.maximum(c,0)**1.6*(h-side)+np.maximum(-c,0)**1.6*(rear-side)-t*(1-.73*scale)
            field.append(np.stack((x,y,z),axis=1)-root)
    return np.vstack(field)
