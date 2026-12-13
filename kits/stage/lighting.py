"""Sample a lighting cue at an integer camera frame."""
from math import sin, cos, exp
import numpy as np
from directions import START, ease

def unit(x):
    q=np.asarray(x,'f4')
    return q/np.linalg.norm(q)

def lamps(i):
    t=START+i/60.
    def walk(a,b):return ease((t-a)/(b-a))
    def rising(a,b,c,d):return walk(a,b)*(1.-walk(c,d))
    def hit(x,w):return exp(-((t-x)/w)**2)
    # Softboxes on the faces remain physically steady through the refrains.
    chorus=.64*rising(0.79,2.26,5.85,7.17)+.72*rising(12.51,15.35,17.54,19.11)
    chorus+=.98*rising(20.43,23.01,31.84,35.95)+.55*rising(38.46,41.35,42.96,44.89)
    chorus+=.68*rising(56.35,59.35,61.35,62.55)+.995*rising(66.46,67.82,70.93,73.79)
    chorus+=.77*rising(79.35,82.45,85.45,87.22)+.87*rising(87.91,90.22,91.79,94.83)
    # Alternating rose/blue pools. A broad follow spot joins the two singers twice.
    mix=.32+.109*sin((t+4.65)*.44)
    mix+=.47*rising(4.97,7.06,8.48,10.05)-.27*rising(9.57,10.32,11.8,13.07)
    mix+=.23*rising(12.35,13.35,14.35,15.47)+.44*rising(20.35,22.95,24.74,26.96)
    mix+=.56*rising(37.35,38.99,42.15,44.04)-.41*rising(44.14,46.28,49.6,50.94)
    mix+=.76*rising(50.25,52.25,54.61,55.88)+.713*rising(56.35,57.76,61.09,62.7)
    mix+=.32*rising(66.48,68.81,71.89,73.65)+.625*rising(76.05,77.3,80.95,84.77)
    mix+=.374*rising(86.96,89.25,92.03,95.03)
    warm=max(.02,min(.99,mix))
    pair=.84*rising(0.68,1.8,5.85,7.82)+.86*rising(18.81,20.96,22.35,24.66)
    pair+=.75*rising(30.67,31.86,33.56,35.76)+.59*rising(42.26,43.55,44.75,45.78)
    pair+=.31*rising(56.34,57.94,60.35,62.11)+rising(66.37,67.57,71.65,74.2)
    pair+=.847*rising(82.46,84.07,84.69,87.23)+rising(87.62,90.94,91.79,95.81)
    pair+=.61*rising(96.21,97.61,98.41,98.75)
    burst=hit(1.63,.321)+.735*hit(20.81,.5)+.53*hit(31.48,.321)+.392*hit(42.84,.31)
    burst+=.992*hit(67.3,.592)+.77*hit(84.13,.69)+hit(90.92,.643)
    dawn=walk(0.48,1.605)
    shut=walk(98.396,98.837)
    opening=walk(0.0,0.275)
    dim=1.-walk(99.62,101.54)
    intensity=.81+.082*sin(.531*t+2.0345173205103)+.13*chorus+.13*hit(1.66,.358)+.14*hit(90.96,.576)
    intensity*=.18+.82*walk(0.14,1.57)
    intensity*=1.-.7*walk(95.58,100.66)
    key=unit((-.428+.113*sin(t*.167+6.0592528497429),-.83,.649+.08*cos(t*.226+4.8890469282041)))
    return dict(fill=intensity,cue=chorus,warmth=warm,opening=opening,dim=dim,sun=key,
                solo=(warm-.5)*2.,pair=min(1.,pair),burst=burst,dawn=dawn,shut=shut)
