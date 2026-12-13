"""Candidate changes applied in memory only. Frozen reel files are never written."""
import inspect
def adjust(one,duets,three):
    old=inspect.getsource(one.intro)
    intro=old.replace('176.+5*v,-6.-3*a,482+48*u','170.-6.*v,-8.-3.*a,475+41*u')
    intro=intro.replace('117.+19*v,-2.-11.*u,79.+32.*v,(.46,.52)','117.+19*v,-2.-11.*u,102.+18.*v,(.49,.54)')
    intro=intro.replace('V(1.98,-500.,.0)','V(3.4,-494.,.0)')
    exec(intro,one.__dict__)
    orig=inspect.getsource(duets.reflection)
    start=orig.index("        b=d.art('avenue'")
    end=orig.index("        with extra",start)
    lane=orig[:start]+"""        # Follow the same snow and lamppost layer as the grounded shoe.
        travel=clamp(-f.l[1]/241.)
        pan=-.28-1.11*travel
        lens=1.+.064*v
        b=d.art('avenue',pan=pan,zoom=lens,trim=(1,-.387,1,.84))
        centre=(.5+(.104-76.*pan/1920.)*lens,.5+.348*lens)
        c=camera((0.,-120.,0.),92.,-5.,589./lens,centre,762.)
"""+orig[end:]
    exec(lane,duets.__dict__)
def shadow(text):
    return text.replace("(0.,7.-36.*v,84),-72.-22*v,-1.,411.-61*v,(.744-.021*u,.516)","(0.,-11.-4.*v,84),-78.-10*v,-1.,414.-24*v,(.702+.012*u,.518)")
