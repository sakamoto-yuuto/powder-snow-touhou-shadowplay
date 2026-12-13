"""Preview the new grip in the currently staged two-column notebook sequence."""
from preview import *
def integrated(q):
    m=dict(np.load(here.parent/'fold/A.npz'))
    a=np.arange(54*60,75*60)
    j=[14,15,16,*range(43,58)]
    m['q'][np.ix_(a,j)]=q['q'][np.ix_(a,j)]
    m['pen']=q['pen'];m['focus'][:,[3,5]]=q['focus'][:,[3,5]]
    return m
def inspect(q):
    cast.notebook=reelone.notebook=lambda:q
    reelone.penpaper=cast.penpaper
rows=[[55.25,55.57,55.72,55.97],[56.12,56.32,56.57,56.72],[57.16,57.56,58.33,59.87],[60.54,61.15,62.3,64.47],[66.78,67.42,68.46,69.66],[70.38,72.68,73.12,73.3],[73.42,73.59,73.86,74.1]]
if __name__=='__main__':
    startlog();q=integrated(dict(np.load(here/(sys.argv[1]+'.npz'))))
    inspect(q);g=GPU(704,396,2);film=show.Film(g)
    grid(g,film,sys.argv[2],rows)
    log('新版同页预演已结束，无遗留进程。')
