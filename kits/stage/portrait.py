"""Expression study with a continuous mouth socket and cheek shading."""
import bpy
import numpy as np
from math import pi,tau,cos,sin,sqrt
from mathutils import Vector
from atelierkit import mat,skin,mesh,linear,oval,strand
from atlas import blend,soft,front
from surface import Skull
def add_channel(obj,name,value,lo=0.,hi=1.,hint=''):
    obj[name]=float(value)
    obj.id_properties_ui(name).update(min=lo,max=hi,soft_min=lo,soft_max=hi,default=float(value),description=hint)
def control(key,ctrl,names,expr):
    drv=key.driver_add('value').driver
    drv.type='SCRIPTED'
    for x,name in names.items():
        var=drv.variables.new();var.name=x;var.type='SINGLE_PROP'
        var.targets[0].id=ctrl;var.targets[0].data_path='["'+name+'"]'
    drv.expression=expr
def paint(ob,col):
    me=ob.data
    layer=me.color_attributes.new(name='Wash',type='FLOAT_COLOR',domain='POINT')
    c=np.ones((len(me.vertices),4),'f4')
    c[:,:3]=np.asarray(col,'f4')[:,:3]
    layer.data.foreach_set('color',c.ravel())
    me.color_attributes.active_color=layer
    return layer
def scalar(ob,col,name='Pressure'):
    a=ob.data.attributes.new(name=name,type='FLOAT',domain='POINT')
    a.data.foreach_set('value',np.asarray(col,dtype='f4'))
    return a
def cheeks(x,y,z):
    haze=np.exp(-((np.abs(x)-4.35)/1.87)**2-((z-146.18)/.843)**2)
    nose=np.exp(-(x/.73)**2-((z-145.15)/.78)**2)
    mouth=np.exp(-(x/1.36)**2-((z-142.79)/.434)**2)
    orbit=np.exp(-((np.abs(x)-3.64)/2.11)**2-((z-149.41)/.923)**2)
    lipshadow=np.exp(-(x/.56)**2-((z-142.34)/.119)**2)
    r=np.clip((-.15-y)/4.,0.,1.)
    g=r*(.139*haze+.084*nose+.094*mouth+.127*orbit+.106*lipshadow)
    return np.column_stack([1.+g*.026,1.-g,1.-g*.778])
def face(role,sockets=True):
    if sockets:
        import gaze
        offset=gaze.recess
    else:offset=None
    s=Skull(role,offset).model();poses=s.states()
    name=role+'.Face'
    ob=mesh(name+'.Oval',poses[0],s.faces,skin())
    m=ob.data
    ob['design']='Continuous orbital support and an inset mouth with independently recessed corners'
    for tag,color,k in [('Cupid','D29288','mouth'),('Lip','EAA699','mouth'),('Vale','663541','ink'),('Pearl','F5D2C8','ink'),('Reed','C96772','ink')]:
        m.materials.append(mat(name+'.'+tag,color,k))
    m.polygons.foreach_set('material_index',np.asarray(s.assign,dtype='i4'))
    scalar(ob,s.pressure)
    x,y,z=poses[0].T
    paint(ob,cheeks(x,y,z))
    for t,v in s.rings.items():ob.vertex_groups.new(name=t).add(v,1.,'REPLACE')
    ob.shape_key_add(name='Rest')
    holder=bpy.data.objects.new(role+'.Voice',None)
    bpy.context.collection.objects.link(holder)
    holder.empty_display_type='CIRCLE';holder.empty_display_size=1.167
    holder.location=(0,-9.71,139.28)
    holder.rotation_euler.x=pi*.5
    for k,label in [('Open','开口的幅度'),('Round','开口时从「あ」渐变到「う」'),('Smile','嘴角上扬的幅度')]:
        add_channel(holder,k,0.,hint=label)
    for i,(k,expr) in enumerate([('A','a*(1-r)'),('U','a*r'),('Smile','(1-a)*s')]):
        sk=ob.shape_key_add(name=k,from_mix=False)
        points=poses[i+1].astype('f4')
        sk.data.foreach_set('co',points.ravel())
        control(sk,holder,dict(a='Open',r='Round',s='Smile'),expr)
    import variation
    variation.rig(ob,holder,poses,role,control,add_channel)
    return ob
