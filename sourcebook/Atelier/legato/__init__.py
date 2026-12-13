"""Head-space depth and lateral response of Yuki's waist-length hair.

The shot supplies time integration and keyframes. These shape keys implement
the spatial response only, with no Python callbacks or driver namespace.
"""
from math import isfinite

import bpy
import numpy as np


def _fields(base):
    # Every layer shares one rest-space field. Overlapping panels therefore
    # move together even though their guide curves have different knot counts.
    h = np.clip((141.75 - base[:, 2])/39.19, 0., 1.)
    edge = np.clip((np.abs(base[:, 0])-5.6)/4.6, 0., 1.)
    edge = edge*edge*(3.-2.*edge)
    arc = h*h*(1.24-.24*h)
    lateral = np.zeros_like(base)
    lateral[:, 0] = 2.83*arc*(1.-.077*edge)
    retreat = np.zeros_like(base)
    retreat[:, 1] = 2.14*arc*(1.-.107*edge)
    retreat[:, 2] = .111*arc*h
    # Glide above the sloping wings of the sash. Along the narrower lower
    # torso, the lower side moving towards centre also needs room behind it.
    lift = np.zeros_like(base)
    lift[:, 1] = (.835+.537*np.exp(-((base[:,2]-116.24)/5.86)**2))*arc
    lift[:, 2] = 1.216*arc*h*h
    yield 'Legato.Side', lateral, 'side', 'min(1,max(-1,v))'
    yield 'Legato.Back', retreat, 'back', 'min(1,max(0,v))'
    # Round the direction change through zero. The normalised expression is
    # 0 at neutral, 1 at either limit, and continuous in slope at the centre.
    yield 'Legato.Arc', lift, 'side', 'min(1,(sqrt(v*v+0.0025)-0.05)*1.05124922)'


def _mount(o,ctrl):
    basis = o.shape_key_add(name='Rest',from_mix=False)
    data = np.empty((len(basis.data),3),dtype=np.float32)
    basis.data.foreach_get('co',data.ravel())
    for keyname,delta,prop,expr in _fields(data):
        key = o.shape_key_add(name=keyname,from_mix=False)
        key.relative_key = basis
        key.data.foreach_set('co',(data+delta).ravel())
        key.slider_min = -1. if keyname=='Legato.Side' else 0.
        key.slider_max = 1.
        driver = key.driver_add('value').driver
        driver.type = 'SCRIPTED'
        v = driver.variables.new()
        v.name='v'
        v.type='SINGLE_PROP'
        v.targets[0].id = ctrl
        v.targets[0].data_path = '["'+prop+'"]'
        driver.expression = expr


def attach(role,objects,armature):
    """Return the one new Empty for Y, or None for another role.

    Call after orchestra.attach. The original assembly list is not extended.
    An already mounted rig returns its existing controller and pose.
    """
    if role=='R':
        return None
    if role!='Y' or armature.type!='ARMATURE' or armature.get('role')!=role or not armature.get('atelier_body'):
        raise ValueError('Expected a Yuki orchestra rig')
    active=next((q for q in armature.children if q.get('section')=='legato'),None)
    if active is not None:
        return active
    locks=[q for q in objects if q.type=='MESH' and q.get('hair_zone')=='Back']
    if not locks or any(q.parent!=armature or q.parent_bone!='head' for q in locks):
        raise ValueError('Bind Yuki back hair to head via orchestra.attach first')
    if any(q.data.shape_keys or q.data.users!=1 for q in locks):
        raise ValueError('Expected unique, unkeyed back hair meshes')
    ctrl=bpy.data.objects.new('Y.Legato',None)
    armature.users_collection[0].objects.link(ctrl)
    ctrl.parent=armature
    ctrl.location=(0.,16.8,118.)
    ctrl.empty_display_type='CIRCLE'
    ctrl.empty_display_size=1.18
    ctrl.show_in_front=True
    ctrl.hide_render=True
    ctrl['legato']=True
    ctrl['section']='legato'
    ctrl['role']=role
    for name,low,description in (
        ('side',-1.,'Hair sweep in head coordinates, positive toward +X'),
        ('back',0.,'Hair lift away from the back, toward +Y')):
        ctrl[name]=0.
        ctrl.id_properties_ui(name).update(min=low,max=1.,soft_min=low,soft_max=1.,
                                           default=0.,description=description)
    for q in locks:
        _mount(q,ctrl)
    ctrl.update_tag()
    return ctrl


def settle(ctrl,side,back):
    """Set absolute controller values. The caller updates the graph or inserts keys."""
    if ctrl is None:
        return None
    s,b=float(side),float(back)
    if not isfinite(s) or not isfinite(b):
        raise ValueError('Expected finite side and back values')
    ctrl['side']=max(-1.,min(1.,s))
    ctrl['back']=max(0.,min(1.,b))
    ctrl.update_tag()
    return ctrl
