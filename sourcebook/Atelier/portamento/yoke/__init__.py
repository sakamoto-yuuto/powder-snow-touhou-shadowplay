"""Optional clavicle and shoulder adjustment for one unbound Atelier assembly.
All coordinates are local centimetres. The unmodified wrist and lower body are excluded.
"""
import math
import numpy as np

KEY='Yoke.Height.cm'
SOURCE='_YokeOriginalZ'
BASIS='_YokeCreatedBasis'

def _smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def _field(role,xyz,name=""):
    """One continuous vertical displacement for the shoulder girdle and its garments."""
    x,y,z=xyz.astype(np.float64).T
    a=np.abs(x)
    side=_smooth((a-7.0)/5.0)
    rear=_smooth((y-.15)/4.65)
    # Keep the lower chest and waist, and both glove welt loops, in their fitted places.
    lower=_smooth((z-105.6)/19.9)
    cap=_smooth((z-(117.28 if role=='R' else 118.96))/(10.75 if role=='R' else 9.35))
    rise=lower*(1.-side)+cap*side
    # Ease into the rounded upper arm. The rear plane carries less lift than the clavicle.
    contour=(1.-.205*_smooth((a-6.25)/8.75)-.405*_smooth((a-12.)/7.1))
    if role=='Y':
        # Long hair swings close to the upper scapula during the final turn.
        # Leave the deep rear plane close to rest and blend it into the cap.
        rear=_smooth((y+.60)/5.62)
        contour*=1.-rear*(.692-.19*_smooth((a-9.75)/5.25))
    else:
        contour*=1.-rear*(.17+.18*_smooth((a-5.8)/5.8))
    # Compress the neck gradually, while retaining the original seat of the jaw.
    # A constant-rate middle avoids sharp turns at the sternomastoid. The end
    # intervals match the original cage tangent at both the jaw and the clavicle.
    span=9.88
    edge=1.52
    u=np.clip(z-128.60,0.,span)
    compressed=np.where(u<edge,u*u/(2.*edge),u-.5*edge)
    compressed=np.where(u>span-edge,span-edge-(span-u)**2/(2.*edge),compressed)
    top=1.-compressed/(span-edge)
    # Where the gathered sleeve rotates forward, keep the hidden facing down inside it.
    if role=='Y' and '.Tulle.Basque' in name:
        contour*=1.-.84*_smooth((a-8.40)/2.74)*_smooth((z-121.4)/5.55)
    return rise*contour*top

def _targets(role,assembly):
    for ob in assembly:
        if ob.type!='MESH' or not ob.name.startswith(role+'.'):
            continue
        n=ob.name
        if ob.get('section')=='portamento':
            if any(t in n for t in ('.Port.Yoke','.Port.Clavicle.','.Port.Blade.')):
                yield ob,False
        if ob.get('section')=='minuet':
            if '.Brooch.' in n or '.Tack.' in n:
                yield ob,True
            elif '.Tulle.Basque' in n or '.Lily.Bodice' in n or ('.Puff.' in n and '.Puff.Cuff.' not in n):
                yield ob,False

def _coords(data):
    a=np.empty((len(data),3),'f')
    data.foreach_get('co',a.ravel())
    return a

def _release(ob):
    me=ob.data
    if me.shape_keys and KEY in me.shape_keys.key_blocks:
        ob.shape_key_remove(me.shape_keys.key_blocks[KEY])
        if BASIS in me and len(me.shape_keys.key_blocks)==1:
            ob.shape_key_remove(me.shape_keys.key_blocks[0])
        if BASIS in me:del me[BASIS]
    if SOURCE in me:
        a=_coords(me.vertices)
        a[:,2]=np.asarray(me[SOURCE],dtype='f')
        me.vertices.foreach_set('co',a.ravel())
        del me[SOURCE]
        me.update()

def restore(role,assembly):
    """Remove the added channel and restore exact original Z on rigid panels."""
    for ob,_ in _targets(role,assembly):
        _release(ob)

def attach(role,assembly,height=2.28,*,basis=False):
    """Use before orchestra.attach(). Repeated calls set an absolute height in cm.
    Rigid details use direct coordinates to keep relay's dynamic/static partition.
    With basis=True all affected meshes use direct coordinates and FK is reweighted.
    """
    height=float(height)
    if role not in ('Y','R') or not math.isfinite(height) or not 0.<=height<=4.2:
        raise ValueError('Expected Y or R and an absolute lift in [0, 4.2] cm')
    targets=list(_targets(role,assembly))
    if not targets:raise ValueError('No Portamento or Minuet upper-body parts')
    for ob,rigid in targets:
        me=ob.data
        if (basis or rigid) and me.shape_keys and KEY not in me.shape_keys.key_blocks:
            raise ValueError('Direct edit requires an unkeyed upper body: '+ob.name)
    for ob,rigid in targets:
        me=ob.data
        if height==0.:
            _release(ob)
            continue
        if rigid or basis:
            if me.shape_keys:_release(ob)
            a=_coords(me.vertices)
            if SOURCE not in me:
                me[SOURCE]=a[:,2].astype(float).tolist()
            a[:,2]=np.asarray(me[SOURCE],dtype='f')
            a[:,2]+=height*_field(role,a,ob.name)
            me.vertices.foreach_set('co',a.ravel())
            me.update()
        else:
            if SOURCE in me:_release(ob)
            if not me.shape_keys:
                ob.shape_key_add(name='Basis',from_mix=False)
                me[BASIS]=True
            key=me.shape_keys.key_blocks.get(KEY)
            if key is None:
                key=ob.shape_key_add(name=KEY,from_mix=False)
                key.slider_min=0.
                key.slider_max=4.2
                a=_coords(me.vertices)
                a[:,2]+=_field(role,a,ob.name)
                key.data.foreach_set('co',a.ravel())
            key.value=height
            me.update()
    return tuple(ob for ob,_ in targets)
