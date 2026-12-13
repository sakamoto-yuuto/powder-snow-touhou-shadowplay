"""Refine roll independently of camera azimuth. Maintain the moving frame line."""
from flytest import *
g=GPU(432,243,2)
cells=[]
for f in (1928,1942):
    for x,y,z,w,t in [(14,20,37,73,.12),(20,21,38,73,.12),(24,20,42,76,.12),(27,20,38,73,.1),
        (28,20,31,73,.10),(31,18,32,74,.11),(35,15,35,77,.16),(39,17,36,79,.2)]:
        def view(d):
            target=V(16.3,-3.1,76.3)
            return target,eyed(target+V(x,y,z),target,w,(.515,.392),up=(t,-t,1.))
        cells.append(label(render(g,f,view),f'{x}/{z}/{t}'))
cv.imwrite(str(BASE/'tilt2.jpg'),np.vstack([np.hstack(cells[k:k+4]) for k in range(0,16,4)]))
