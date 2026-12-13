"""Read-only 60 Hz take. Use after free_hand() in cast.sing(), before hair()."""
from core import data, rots, fnum
def apply(p,t):
    m=data('gesture/finale/duet')
    j=fnum(t)-int(m['start'])
    if 0<=j<len(m['q']):
        i=0 if p.who=='Y' else 1
        p.B[m['bone'],:3,:3]=rots(m['q'][j,i])
        p.refresh()
        p.mic=p.skin[16]@data('grip/'+p.who)['mic']
    return p

def prepare():
    """Install only in the isolated preview process if cast.py has no hook."""
    import cast, inspect
    if 'gesture/finale/duet' in inspect.getsource(cast.sing):
        return
    original=cast.free_hand
    def performance(p,t):
        original(p,t)
        if 366.5<=t<376.1:apply(p,t)
        return p
    cast.free_hand=performance
