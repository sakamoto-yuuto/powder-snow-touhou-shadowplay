"""Key and save the standalone performance. Does not touch the character files."""
import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mic import *

def ease(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)))
    return t*t*t*(10+t*(-15+6*t))


def pose_copy(arm):
    return {b.name:b.rotation_quaternion.copy() for b in arm.pose.bones}


def take():
    rig,hand,mic,sets,dig=init()
    sc=bpy.context.scene
    log(('take',os.getpid(),ver))
    sc.render.fps=60
    sc.frame_start=0
    sc.frame_end=216
    for t,n in [(0,'Rest'),(21,'Open palm'),(47,'Handle arrives'),(78,'Grip'),(108,'Lift'),(138,'Release'),(169,'Handle leaves'),(195,'Hand relaxes'),(216,'Rest')]:
        sc.timeline_markers.new(n,frame=t)
    rest=pose_copy(rig)
    oppose(rig,[(4.38,-4.36,-3.60),(4.11,-4.62,-5.88),(4.46,-4.42,-8.15)])
    for i,name in enumerate(D):
        rot(rig.pose.bones['arch.'+name+'.L'],[-.6,-.5,.5,1.2][i])
        for j in range(3):
            rot(rig.pose.bones[f'{name}.{j+1:02}.L'],[1.,6.,4.][j],[-3.,-.8,1.5,4.2][i] if not j else 0.)
    openq=pose_copy(rig)
    close(rig,hand,sets,dig)
    closed=pose_copy(rig)
    lift=bpy.data.objects.new('Lift / common space',None)
    bpy.context.collection.objects.link(lift)
    lift.empty_display_size=.60
    lift.rotation_mode='QUATERNION'
    rig.parent=lift
    mic.parent=lift
    for t in range(217):
        u=min(t,216-t)
        a=ease(1,21,u)
        for b in rig.pose.bones:
            lag=4 if '.03.' in b.name else 1.5 if '.02.' in b.name else 0.
            if b.name.startswith('thumb'):lag+=4
            q=rest[b.name].slerp(openq[b.name],a)
            q=q.slerp(closed[b.name],ease(45+lag,78,u))
            b.rotation_mode='QUATERNION'
            b.rotation_quaternion=q
            b.keyframe_insert('rotation_quaternion',frame=t,group=b.name)
        c=Vector(open_center).lerp(Vector(center),ease(18,47,u))
        mic.location=point(c.x,0,c.y)
        mic.keyframe_insert('location',frame=t,group='Approach')
        r=ease(78,105,u)
        tilt=Quaternion(S,radians(12*r))
        lift.rotation_quaternion=tilt
        lift.location=Vector(W)-tilt@Vector(W)+Vector((.0,-1.34*r,3.18*r))
        for key in ['location','rotation_quaternion']:lift.keyframe_insert(key,frame=t)
    for obj,action in [(rig,'Hold / five digits'),(mic,'Approach'),(lift,'Lift')]:
        a=obj.animation_data.action
        a.name=action
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:key.interpolation='LINEAR'
    sc.frame_set(78)
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.shading.color_type='MATERIAL'
                view.overlay.show_overlays=False
                view.region_3d.view_location=Vector((26.4,-2.6,79.))
                view.region_3d.view_distance=40.
                view.region_3d.view_rotation=Vector((-.60,1.,.54)).to_track_quat('-Z','Y')
                view.region_3d.view_perspective='ORTHO'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(base/(ver+'.blend')),compress=True)
    log(('saved',ver))


if __name__=='__main__':take()
