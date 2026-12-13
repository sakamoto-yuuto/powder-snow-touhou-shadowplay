"""Lighting trials on the main integrated cut. Scene meshes are unchanged."""
from score import *
import show, reelfour
import subprocess as sp
old=reelfour.company
def compare(d,*args,**kwargs):
    if d.n=='vocalise' and level>0:
        v=d.v
        if level==1:
            art=dict(at=(.554-.063*v,.844+.007*v),args=(.867+.183*v,23.,.19,.19))
        if level==2:
            art=dict(at=(.512-.021*v,.851),args=(.925+.125*v,23.,.19,.19))
        kwargs['pool'].update(art)
    return old(d,*args,**kwargs)
if __name__=='__main__':
    import inspect
    assert 'gesture/finale/duet' in inspect.getsource(cast.sing)
    reelfour.company=compare
    log('inverse.py 反白布光 A/B 仅当前进程，原片主线已绑定 duet.npz。')
    film=show.Film(show.GPU(768,432,4))
    for level in (0,1,2):
        for f in (22369,22402,22438):
            film.art(f,DIR/f'white{level}{f}.png')
    log('反白9帧 white* 已完成，无后台。下步对照。')
