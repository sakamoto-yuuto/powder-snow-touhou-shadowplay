"""Render and seal only the failed tail reel, respecting the original source guard."""
from twin import here,sources,drawing,probe,encode,sha,log
import os,json
blocks=here/'blocks'
target=blocks/'14.mp4'
record=target.with_suffix('.json')
temp=blocks/'14.next.mp4'
stage=blocks/'14.next.json'
if __name__=='__main__':
    for path in (target,record,temp,stage):
        if path.exists():raise FileExistsError(path)
    log('tail repair PID',os.getpid(),'Extras/compare/seal_tail.py', 'output repair.log')
    sources()
    st=drawing.stat()
    dt=encode(420,1872,temp,'15')
    after=drawing.stat()
    assert (st.st_size,st.st_mtime_ns)==(after.st_size,after.st_mtime_ns)
    item=dict(index=14,frame=25200,n=1872,cq='15',elapsed=dt,sha256=sha(temp))
    stage.write_text(json.dumps(item,indent=2),'utf8')
    temp.rename(target)
    stage.rename(record)
    assert sha(target)==item['sha256']
    log('compare sealed',14,target.name,item['sha256'],'next check absolute PTS at seams')
