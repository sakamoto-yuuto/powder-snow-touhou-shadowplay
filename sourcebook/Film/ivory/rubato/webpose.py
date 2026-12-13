"""Local web-space pose search. Save only pose matrices for the Blender test."""
from focus import *
import io,contextlib
F=np.array([7425])
A=Z['q'][F].copy()
T=Z['tips'][F].copy()
samples=[]
matrices=[]
def sample(x,y,a,dx,dy,dz,turn):
    Z['q'][F]=A;Z['tips'][F]=T
    slide(36,F,np.array([[x,y,0.]]),np.array([float(a)]))
    manual(39,F,np.array([[dx,dy,dz]]),np.array([float(turn)]))
    P=book.FK(F)
    if check(P,F)[0,0]>.002:return
    q0=unit(A[0,36:42].astype(float))
    q1=unit(Z['q'][F][0,36:42].astype(float))
    d=np.degrees(2*np.arccos(np.clip(np.abs(dot(q0,q1)),0,1)))
    matrix=P[0].astype('f')
    samples.append([norm(d)+6*norm(np.array([x,y,dx,dy,dz])),x,y,a,dx,dy,dz,turn,*d])
    matrices.append(matrix)
with contextlib.redirect_stdout(io.StringIO()):
    for x,y,a in ((.31,1.28,0),(.36,.93,-6),(.22,1.24,-2),(.09,1.5,0),(.51,.80,-6),
                  (.42,1.16,0),(.34,.82,-8),(.54,.72,-6),(.26,1.39,3),(.01,1.65,0),
                  (.2,1.68,5),(.12,1.75,7),(.55,.5,-10)):
        for dx,dy,dz in ((0,0,0),(.8,0,.4),(1.3,0.,.34),(.5,.5,.7),(.8,.43,.1),(.8,.85,.14),
                         (.8,1.45,.6),(.3,1.0,.5),(1.7,-.8,1.),(1.5,-.3,.2),(2.,0.,.6),(1.7,.6,.74)):
            for turn in (0,-8,8,-16,16,-25):
                sample(x,y,a,dx,dy,dz,turn)
print('viable poses',len(matrices))
np.savez(BASE/'webtemp.npz',options=np.array(samples),poses=np.array(matrices))
