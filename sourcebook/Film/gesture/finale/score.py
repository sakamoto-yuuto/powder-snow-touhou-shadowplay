"""Performance generator for the two singing leads at the end of Powder Snow.
No images are involved. All targets are in the rig's centimetres.
Run as a standalone process, since it installs a local version of the scores.
"""
import sys, os, datetime
from pathlib import Path
DIR=Path(__file__).resolve().parent
ROOT=DIR.parents[1]
sys.path[:0]=[str(ROOT/'look'),str(ROOT/'performance/phrasing')]
if hasattr(os, 'add_dll_directory'):
    h=os.add_dll_directory('tool-bin')
from core import *
import cast, phrasing as ph
def log(msg):
    with open(DIR/'HANDOFF.md','a',encoding='utf-8') as stream:
        print('-',datetime.datetime.now().astimezone().isoformat(timespec='seconds'),os.getpid(),msg,file=stream)
F0=21990
F1=22566
# Proximal and distal release, thumb and little finger deliberately offset.
SHAPES={
 'traceY':(-20,6,4,  -5,3,0,14, -3,4,0,5,  -1,5,2,-3, 4,7,4,-12),
 'reachY':(-24,8,2,  -4,2,0,14, -2,3,1,5,  -1,3,2,-4,  3,4,3,-12),
 'reachR':(-23,8,4,  -4,3,1,15, -2,3,0,5,  0,2,2,-4,  1,4,2,-13),
 'traceR':(-19,12,6, -1,5,2,14,  2,4,1,4,  4,6,3,-4,  7,9,3,-11),
}
# Wrist, elbow pole, rotation, flexion, deviation, shoulder raise / forward reach.
MARKS={
 'y_start':((13,-29,119),(23,-10,107),-16, 4, 2, 5, 9,'tender'),
 'y_low':  ((23,-36,115),(24,-16,105),-31,-9, 3, 7,12,'traceY'),
 'y_open': ((34,-38,122),(26,-18,112),-57,-6, 1, 9,12,'traceY'),
 'y_arc':  ((37,-38,126),(27,-19,114),-67, 7, 2,10,14,'reachY'),
 'y_hold': ((38,-36,125),(27,-18,114),-58,10, 0, 9,11,'traceY'),
 'y_echo': ((37,-34,123),(27,-15,112),-55, 4,-1, 7,11,'traceY'),
 'y_lower':((28,-33,118),(24,-13,109),-42,-5,-3, 5,10,'offer'),
 'y_rise': ((29,-35,129),(27,-18,110),-54, 1, 2, 8,11,'traceY'),
 'y_peak': ((32,-33,144),(31,-18,116),-42,-7,-1,10,10,'reachY'),
 'r_start':((14,-29,121),(23,-11,106),-18, 5, 3, 4, 8,'start'),
 'r_low':  ((23,-35,119),(25,-17,107),-34,-10, 0, 7,12,'traceR'),
 'r_open': ((26,-44,124),(26,-19,109),-59,-3, 4, 8,13,'traceR'),
 'r_arc':  ((27,-45,128),(28,-21,114),-69, 8, 4,10,14,'reachR'),
 'r_hold': ((26,-44,130),(27,-19,116),-60,13, 1,10,11,'traceR'),
 'r_echo': ((25,-41,132),(27,-16,115),-52, 6, 2, 8, 9,'traceR'),
 'r_lift': ((25,-35,141),(32,-16,115),-39, 2,-1, 9, 8,'reachR'),
}
SEQ_Y=[
 (366.63,'take'),(367.49,'join','tender',.93),(368.53,'join','tender',1.),
 (369.01,'join','quiet',.88),(369.45,'y_start','quiet',.26),
 (369.70,'y_low'),(370.26,'y_open'),(370.89,'y_arc'),
 (371.42,'y_hold'),(372.10,'y_echo'),(372.94,'y_lower'),
 (373.53,'y_lower','start'),(374.25,'y_rise'),(375.08,'y_peak'),
]
SEQ_R=[
 (366.95,'palm','leaf'),(367.65,'r_start','tender',.18),
 (368.39,'join','quiet',.96),(368.94,'join','tender',.94),
 (369.36,'r_start','tender',.3),(369.58,'r_low'),(370.07,'r_open'),
 (370.62,'r_arc'),(371.37,'r_hold','reachR'),(371.94,'r_echo'),(372.63,'r_lift'),
 (373.28,'star','reachR'),
]
def keyframes(steps,new,lo,hi):
    steps[:]=sorted([k for k in steps if k[0]<lo or k[0]>hi]+new)
def modified():
    ph.SHAPE.update(SHAPES)
    ph.MARK.update(MARKS)
    keyframes(ph.Y,SEQ_Y,366.55,375.64)
    keyframes(ph.R,SEQ_R,366.53,373.46)
    ph.cuesheet.cache_clear()
# The singers move into the light from different starting directions.
# Extra rotation on top of the existing breath, extending only through the downbeat.
YAW={
'Y':[(366.77,0,0,0),(367.88,4,3,-2),(368.9,15,15,1),(369.4,12,2,3),
     (370.31,7,-5,-1),(371.54,1,-10,-2),(372.9,-3,-5,0),(374.55,-2,0,1.5),(375.9,0,0,0)],
'R':[(366.77,0,0,0),(367.80,-5,-5,-1),(368.81,-1,-8,1),(369.31,2,-4,3),
     (370.06,9,-6,-1),(371.24,12,-7,-2),(372.36,3,-1,0),(373.56,0,0,0)],
}
stock_mic=cast.holdmic
stock_hand=cast.free_hand
def grip(p,t,gain,out=0.):
    z,face,pitch=play(t,*YAW[p.who])
    p.add(2,.36*pitch,.32*z).add(3,.64*pitch,.68*z)
    p.add(4,-.11*pitch,.36*(face-z)).add(5,-.19*pitch,.64*(face-z))
    stock_mic(p,t,gain,out)
    # Keep the grille near the lips while turning the handle towards the floor.
    envelope=gate(t,366.64,368.42,373.58,375.82)
    if envelope>0:
        M=p.mic
        new_tip=p.lip()+(1.-.205*envelope)*(at(M,[0,0,10.95])-p.lip())
        k=unit(np.cross(M[:3,2],V(0,0,1)))
        rate=play(t,(367.10,8.),(368.45,10.),(369.50,13.),(370.65,15.),(371.28,12.),(372.45,16.),(373.62,14.),(375.12,10.))
        R=ph.axisrot(k,envelope*rate*(.51 if p.who=='R' else .64))
        Q=R@p.skin[16,:3,:3]
        W=new_tip+R@(p.pt(16)-at(M,[0,0,10.95]))
        S=p.pt(14)
        follow=ph.axisrot(unit(W-S),envelope*(13. if p.who=='R' else 8.))
        p.ik(-1,W,S+follow@(p.pt(15)-S)).refresh()
        p.griproll=ph.wrist(p,-1,Q,.69)
        p.mic=p.skin[16]@cast.microphone(p.who)[1]
        p.refresh()
    return p
def support_hand(p,t):
    if p.who=='R':
        ph.data=lambda name:data('gesture/finale/support') if name=='performance/phrasing/support' else data(name)
    try:stock_hand(p,t)
    finally:ph.data=data
    r=p.who=='R'
    u=gate(t,369.30 if r else 369.36,369.89 if r else 369.99,373.78 if r else 375.2,374.79 if r else 375.92)
    if u>0.:
        params=play(t,*(PALM[p.who]))
        turn,flex,deviation=params
        # Derive the palm normal from the elbow plane and a forward-open arc.
        # World up determines supination, independent of the camera.
        F=unit(p.pt(9)-p.pt(8))
        A=p.skin[9,:3,:3]
        H=ph.unitHand(p.who)
        target=Rz(-12 if not r else -23)@V(0,-1,0)
        base=ph.normal_to(F,target)
        N=ph.axisrot(F,turn)@base
        side=unit(np.cross(N,F))
        fw=unit(F+math.tan(rad(flex))*N+math.tan(rad(deviation))*side)
        orient=ph.palmFrame(fw,N)@H.T
        old=quat(A); desired=rots(qmix(old,quat(orient),u))
        p.ik(1,p.pt(9),p.pt(8)).refresh()
        twist=ph.wrist(p,1,desired)
        p.marks=(twist,p.marks[1])
        p.refresh()
    return p
PALM={
 'Y':[(369.44,-30,-13,2),(370.15,-23,-28,0),(370.76,-19,-25,2),(371.35,-12,-24,3),(371.98,-11,-23,2),(372.78,-30,-13,3),(373.83,-20,-12,1),(374.69,-11,-23,4),(375.72,-19,-16,3)],
 'R':[(369.35,-26,-11,1),(370.06,-18,-30,3),(370.78,-7,-28,3),(371.39,0,-32,1),(371.94,6,-28,4),(372.75,2,-20,4),(373.69,-4,-18,1),(374.8,-11,-9,1)]
}
def make():
    modified()
    cast.holdmic=grip
    cast.free_hand=support_hand
def lens(t):
    g=step(368.8,372.93,t)
    return camera((9.,-122.,131.),-7.+11.*g,-2.+4.*g,224.-17.*g,(.505,.370),335.-47.*g,.8-1.8*g)
if __name__=='__main__':
    make()
    print('Generated pose targets:',len(ph.Y),len(ph.R))
