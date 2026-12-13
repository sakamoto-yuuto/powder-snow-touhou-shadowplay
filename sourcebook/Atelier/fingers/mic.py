"""Five-digit performance sample for Atelier. Coordinates in the hand's S,U,V frame."""
import sys,os,bpy,json
from pathlib import Path
from math import sin,cos,pi,tau,radians,degrees,acos
from mathutils import Vector,Quaternion,Matrix
import numpy as np
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from probe import check,scan,log,ver
from fingers import build_side,rest_pose,suffix,solid
from fingers.pattern import frame,makepoint,D,centers,bases,lengths,Surface,thumbj
from atelierkit import mat
S,U,V=frame(1)
point=makepoint(1)
axes=np.array([S,U,V]).T
W=np.array(point(0,0,0))
rad=1.32
center=(7.64,-2.748)
open_center=(13.35,-6.3)
arch=[-2.35,-.65,.3,.85]


def prop():
    obj=bpy.data.objects.new('Vocal / grip origin',None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_size=.48
    def barrel(name,pairs,m,N=80,texture=False):
        h=Surface()
        loops=[]
        for j,(u,r) in enumerate(pairs):
            row=[]
            for k in range(N):
                a=tau*k/N
                rr=r+(.043*((k+j)%2) if texture else 0.)
                p=U*u+(S*cos(a)+V*sin(a))*rr
                row.append(h.add(p,{'mic':1},'mic'))
            if loops:h.bridge(loops[-1],row)
            loops.append(row)
        for row,(u,r) in [(loops[0],pairs[0]),(loops[-1],pairs[-1])]:
            h.cap(row,U*u,{'mic':1},'mic')
        ob=solid('Vocal.'+name,h,m)
        ob.parent=obj
        return ob
    dark=mat('Vocal.Grip','#26303D','satin')
    metal=mat('Vocal.Nickel','#9EB2C8','metal')
    screen=mat('Vocal.Mesh','#5B7287','metal')
    barrel('Handle',[(-5.9,1.44),(-5.56,1.44),(-5.2,rad),(6.8,rad),(10.2,1.15),(10.3,1.06)],dark)
    barrel('Ring',[(-6.20,1.39),(-6.12,1.52),(-5.89,1.55),(-5.77,1.49)],metal)
    barrel('Tail',[(9.68,1.17),(9.71,1.19),(9.84,1.19),(9.87,1.17)],metal)
    barrel('Capsule',[(-10.16+.087*k,2.27*max(.003,1-((-10.16+.087*k+7.80)/2.37)**2)**.5)
                         for k in range(49)],screen,88,True)
    barrel('Band',[(-8.18,2.27),(-8.11,2.335),(-7.79,2.34),(-7.70,2.302)],metal)
    return obj


def project(v):
    return (v-W)@axes


def range_points(hand):
    bpy.context.view_layer.update()
    dep=bpy.context.evaluated_depsgraph_get()
    me=hand.evaluated_get(dep).data
    x=np.empty(len(me.vertices)*3,np.float32)
    me.vertices.foreach_get('co',x)
    return project(x.reshape(-1,3))


def mask(hand):
    arm=hand.parent
    arm.data.pose_position='REST'
    pts=range_points(hand)
    me=hand.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    dig=np.empty(len(pts),np.int32)
    me.attributes['digit'].data.foreach_get('value',dig)
    arm.data.pose_position='POSE'
    # Integer attributes at subdivided webs must be reassigned by the rest-frame lane.
    lane=np.argmin(abs(pts[:,1,None]-np.array(centers)),axis=1)
    is_thumb=(pts[:,1]<-3.00)&(pts[:,2]<-.71)
    dig=np.where(is_thumb,5,np.where(pts[:,0]>np.array(bases)[lane]+.52,lane+1,0))
    sets=[]
    for i in range(4):
        t=pts[:,0]-bases[i]
        labels=np.searchsorted(np.cumsum(lengths[i][:2]),t)
        sets.append([(dig==i+1)&(labels==j) for j in range(3)])
    return sets,dig


def rot(b,a,spread=0):
    b.rotation_quaternion=Quaternion((0,0,1),radians(-spread))@Quaternion((1,0,0),radians(a))


def oppose(rig,targets):
    # Each target is a unit-direction reference in the parent's posed frame;
    # solve from the current head to a target expressed in fixed hand space.
    for i,v in enumerate(targets):
        b=rig.pose.bones[f'thumb.{i+1:02}.L']
        b.rotation_quaternion=Quaternion()
        bpy.context.view_layer.update()
        goal=point(*v)-b.head
        q=b.matrix.to_quaternion()
        b.rotation_quaternion=(q.inverted()@((b.tail-b.head).rotation_difference(goal))@q).normalized()
    bpy.context.view_layer.update()


def clearance(pos,ctr):
    return np.hypot(pos[:,0]-ctr[0],pos[:,2]-ctr[1])-rad


def distance_table(o,groups,dig,ctr):
    x=range_points(o)
    d=clearance(x,ctr)
    return [round(d[dig==j].min()*10,3) for j in range(6)],np.array([[d[a].min()*10 for a in g] for g in groups]).round(3)


def close(arm,o,sets,digit):
    for i,name in enumerate(D):
        rot(arm.pose.bones['arch.'+name+'.L'],arch[i])
        for j in range(3):rot(arm.pose.bones[f'{name}.{j+1:02}.L'],0)
    oppose(arm,[(5.72,-3.67,-3.27),(6.22,-3.56,-5.44),(7.72,-2.83,-5.66)])
    curls=np.zeros((4,3))
    for j in range(3):
        lo=np.zeros(4); hi=np.array([85.,106.,78.])[j]*np.ones(4)
        for rep in range(15):
            mid=(lo+hi)*.5
            for i,name in enumerate(D):
                rot(arm.pose.bones[f'{name}.{j+1:02}.L'],mid[i])
            d=clearance(range_points(o),center)
            free=np.array([d[sets[i][j]].min()>[.063,.067,.043][j] for i in range(4)])
            lo=np.where(free,mid,lo)
            hi=np.where(free,hi,mid)
        curls[:,j]=lo
    log(('angles',curls.round(3),'distances mm',distance_table(o,sets,digit,center)))
    return curls


def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    rig=build_side('Y',1)
    hand=next(o for o in rig.children if o.get('part')=='hand')
    mic=prop()
    mic.location=point(center[0],0,center[1])
    sets,dig=mask(hand)
    return rig,hand,mic,sets,dig


if __name__=='__main__':
    log(('mic PID',os.getpid(),ver))
    rig,hand,mic,sets,dig=init()
    close(rig,hand,sets,dig)
    check(rig,ver,list(mic.children))
    for name in ['index.03.L','thumb.01.L','thumb.02.L','thumb.03.L']:
        b=rig.pose.bones[name]
        log((name,'tail',project(np.array(b.tail)).round(3)))
    p=range_points(hand)
    for j in range(6):
        d=clearance(p,center)
        n=np.where(dig==j)[0][d[dig==j].argmin()]
        log((j,'min position',p[n].round(3),'mm',round(d[n]*10,3)))
