from probe import *
z=norm(f)[:7].mean(axis=0)
dig=norm(c)[:7].mean(axis=0)
op=.48*dig+.2*bright+.45*z
def inspect(a,b):
    for i in pick(op,a,b,.072,1000):
        if op[i]<.09 and pulse[i]<.075: continue
        print(f'{t[i]:7.3f} {op[i]:4.2f} {pulse[i]:4.2f} {kick[i]:4.2f} {z[i]:4.2f} {energy[i]:4.1f}')
for a,b in [(0,75),(432.7,444)]: inspect(a,b)
