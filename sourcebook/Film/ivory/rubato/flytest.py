"""Test views for white octave passage at actual renderer projection."""
import review, shots
from review import *
def render(g,f,cam):
    shots.view=cam
    return paint(g,f)
def sample(g):
    cells=[]
    ranges=[(x,y,z,w) for x,y,z,w in [
        (0,25,31,64),(18,25,30,67),(28,26,26,68),(40,22,25,74),
        (0,19,51,65),(21,20,47,67),(28,12,51,66),(35,19,39,72),
        (-21,29,35,68),(-28,29,33,72),(-39,23,33,75),(-36,13,32,75),
        (-18,12,54,68),(-26,5,60,69),(-25,-8,56,68),(25,-12,40,68)]]
    for x,y,z,w in ranges:
        def view(d):
            t=V(16.,-3.6,76.7)
            return t,eyed(t+V(x,y,z),t,w,(.483,.518))
        cam=render(g,1942,view)
        cells.append(label(cam,f'{x}/{y}/{z}/{w}'))
    cv.imwrite(str(BASE/'angles.jpg'),np.vstack([np.hstack(cells[k:k+4]) for k in range(0,16,4)]))
if __name__=='__main__':
    g=GPU(432,243,2)
    sample(g)
