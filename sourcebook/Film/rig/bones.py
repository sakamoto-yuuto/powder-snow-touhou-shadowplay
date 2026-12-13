"""Frame definitions for the measured V18 joint centres. X right, -Y front, Z high."""
from pathlib import Path
import math,sys
import bpy, numpy as np
from mathutils import Vector
sys.dont_write_bytecode=True
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home.parents[1]/'src'))
import fit, hands
digits=['thumb','index','middle','ring','little']
params=[(1.5,10.21,-.91,-3.64,-.36,1.78),(7.46,8.07,-2.47,-.67,.06,1.06),
        (7.60,8.80,-.77,-.095,.26,1.51),(7.40,8.25,.94,.18,.21,1.80),
        (6.93,6.70,2.45,.71,-.07,1.78)]
def finger(r,side,j,t):
    # Digit centre lines sampled from the pattern used to make this hand.
    d,l,u,du,b,c=params[j]
    if j==0:
        a=u+du*(1-(1-t)**2)+.19*max(0,(t-.79)/.21)
        h=b-c*(1-(1-t)**1.4)+.12*max(0,(t-.66)/.34)
    else:
        c*=1+.07*side-.08*(r=='R')
        a=u+du*t-.06*t*t
        h=b+.21*math.sin(math.pi*t)-c*(.27*t+1.32*max(0,t-.42)+.53*max(0,t-.73))
    p=hands.point(side,d+l*t,a,h)
    return fit.pose(fit.adjust([p],'hands',r=='R'),'hands',r=='R','')[0].copy()

def spec(r):
    y=r=='Y'
    defs={}
    def add(name,parent,h,t,x=(1,0,0)):
        defs[name]=(parent,Vector(h),Vector(t),Vector(x))
    add('root',None,(0,0,0),(0,12,0))
    add('pelvis','root',(0,.55,88),(0,-.3,99))
    add('spine','pelvis',(0,-.3,99),(0,-.65,113))
    add('chest','spine',(0,-.65,113),(0,1.85,132.3))
    add('neck','chest',(0,1.85,132.3),(0,1.85,141.3))
    add('head','neck',(0,1.85,141.3),(0,1.85,159.8))
    for s,side in ((1,'.L'),(-1,'.R')):
        shoulder=(s*11.4,1.80,128.70) if y else (s*11.60,1.85,128.30)
        elbow=(s*17.10,2.12,106.0) if y else (s*17.12,2.43,104.0)
        wrist=(s*26.85,-1.36,86.20) if y else (s*27.38,-3.78,84.25)
        add('clav'+side,'chest',(s*1.45,.0,129.35),shoulder,(0,-s,0))
        add('upper_arm'+side,'clav'+side,shoulder,elbow)
        add('forearm'+side,'upper_arm'+side,elbow,wrist)
        add('hand'+side,'forearm'+side,wrist,tuple((finger(r,s,2,.07)+finger(r,s,3,.07))/2))
        hip=(s*(7.4 if y else 7.55),.50,87.4)
        knee=(s*4.23,-.60,50) if y else (s*4.24,.52,50)
        ankle=(s*3.76,1.25,10.65) if y else (s*3.65,2.65,10.65)
        add('thigh'+side,'pelvis',hip,knee)
        add('shin'+side,'thigh'+side,knee,ankle)
        add('foot'+side,'shin'+side,ankle,(s*3.85,-12.8 if y else -9.80,2.20))
    hair=([(0,9.80,144),(0,11,134),(0,12.45,124),(0,12.65,114),(0,12.75,105)] if y else
          [(0,12.6,157),(0,14.6,147),(0,15,137),(0,14.55,127),(0,13.2,117)])
    for i in range(4):add(f'hair.{i+1:02}',f'hair.{i:02}' if i else 'head',hair[i],hair[i+1])
    add('skirt.01','pelvis',(0,-.35,98),(0,-.35,82))
    add('skirt.02','skirt.01',(0,-.35,82),(0,-.35,65))
    for s,side in ((1,'.L'),(-1,'.R')):
        add('ear'+side,'head',(s*6.33,1.4,144.11) if y else (s*6.51,1.66,144.65),
            (s*6.33,1.4,141.48) if y else (s*6.51,1.52,140.58))
        for j,d in enumerate(digits):
            knots=[.23,.49,.739,1.] if not j else [.08,.443,.724,1.]
            pts=[finger(r,s,j,t) for t in knots]
            for k in range(3):
                # Positive local X curls fingers toward their own palm.
                bend=Vector((.08*s,.995,.03) if j==0 else (-.84*s,.54,.0))
                axis=(Vector(pts[k+1])-Vector(pts[k])).cross(bend).normalized()
                add(f'{d}.{k+1:02}'+side,'hand'+side if k==0 else f'{d}.{k:02}'+side,
                    pts[k],pts[k+1],axis)
    return defs

def make_rig(r,collection,parent=None):
    a=bpy.data.armatures.new(r+'.Skeleton')
    ob=bpy.data.objects.new(r+'.Rig',a)
    collection.objects.link(ob)
    ob.parent=parent
    ob.show_in_front=True
    a.display_type='STICK'
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    defs=spec(r)
    bpy.ops.object.mode_set(mode='EDIT')
    for n,(p,h,t,x) in defs.items():
        b=a.edit_bones.new(n)
        b.head=h
        b.tail=t
        b.align_roll(x.cross(t-h).normalized())
        if p:b.parent=a.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    groups=['01   Body','02   Arms','03   Legs','04   Hands','05   Hair & earrings','06   Skirt']
    colls=[a.collections.new(n) for n in groups]
    for b in a.bones:
        i=(4 if b.name.startswith(('hair','ear')) else 5 if b.name.startswith('skirt') else
            3 if b.name.split('.')[0] in digits else 2 if b.name.startswith(('thigh','shin','foot')) else
            1 if b.name.startswith(('clav','upper_arm','forearm','hand')) else 0)
        colls[i].assign(b)
        b.color.palette=['THEME04','THEME03','THEME02','THEME13','THEME10','THEME09'][i]
        assert b.matrix_local.col[0].xyz.dot(defs[b.name][-1].normalized())>.75,(b.name,b.matrix_local,defs[b.name][-1])
    ob.select_set(False)
    return ob

def arrays(r,ob):
    names=list(spec(r))
    bones=[ob.data.bones[n] for n in names]
    return dict(bone_names=np.array(names),
        parents=np.array([names.index(b.parent.name) if b.parent else -1 for b in bones],'i4'),
        rest=np.array([b.matrix_local for b in bones],'f4'),tails=np.array([b.tail_local for b in bones],'f4'))
if __name__=='__main__':
    for r in 'YR':
        arm=make_rig(r,bpy.context.scene.collection)
        out=arrays(r,arm)
        np.savez(home/f'{r}.rest.npz',**out)
        for n,m,t in zip(out['bone_names'],out['rest'],out['tails']):print(r,n,m[:3,3].round(3),t.round(3))
