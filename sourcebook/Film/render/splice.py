"""Publish a new candidate without touching any previous files. Run after pickup.py."""
import sys, os, json
import numpy as np
import subprocess as sp
from press import ROOT, log, dest, sha, evidence, Path, probe

def assemble(mode,fan=False):
    name,face,width=dest[mode]
    assert mode in ('HD','UHD')
    reels=Path('out/reels'+mode)
    picks=Path('out/pickups'+mode)
    new=Path('out/snap'+mode) if fan else picks
    old=Path('out')/(name+'.mp4')
    target=Path('out')/(name+('-Snap.mp4' if fan else '-Pick.mp4'))
    assert not target.exists()
    log('Splice',mode,'PID',os.getpid(),'staging',target)
    table={};files=[]
    for i in range(15):
        source=new if i<3 else reels
        if fan and i<2:source=reels if mode=='HD' else picks
        v=source/f'{i:02d}.mp4'; q=v.with_suffix('.npz')
        rec=evidence(v,q,i*1800,(27072 if i==14 else (i+1)*1800),width)
        assert rec==json.loads(v.with_suffix('.json').read_text('utf-8-sig'))
        files.append(v)
        with np.load(q,allow_pickle=False) as m:
            for k in m.files:table.setdefault(k,[]).append(m[k])
    arrays={k:np.concatenate(v,axis=0) for k,v in table.items()}
    assert len(arrays)==56
    poses=new/(face+'.npz')
    np.savez_compressed(poses,**arrays)
    changed=[]
    with np.load('edition/'+face+'.npz',allow_pickle=False) as m:
        for k,a in arrays.items():
            b=m[k];key=k[0]+'_f';ta=arrays[key];tb=m[key]
            assert len(ta)==len(a) and np.all(np.diff(ta)>0) and np.all(np.isfinite(a))
            if not np.array_equal(a,b):
                changed.append(k)
                assert k[0] in 'WT',k
                ia=(ta<3312)|(ta>(5194 if fan else 4810));ib=(tb<3312)|(tb>(5194 if fan else 4810))
                assert np.array_equal(a[ia],b[ib]),k
    log(mode,'new rolls',poses,sha(poses),'changed within sheet scene',changed)
    if mode=='UHD':assert sha(poses)==sha('edition/poses.npz')
    index=new/'mix.ffconcat'
    index.write_text('ffconcat version 1.0\n'+''.join("file '"+p.resolve().as_posix()+"'\n" for p in files),encoding='ascii')
    tmp=target.with_suffix('.assembling.mp4')
    sp.run(['ffmpeg','-y','-nostdin','-v','error','-xerror','-f','concat','-safe','0','-i',str(index),'-i','render/song.m4a','-map','0:v','-map','1:a:0','-c','copy','-metadata','title=POWDER SNOW  影絵   |   迟到的回答','-metadata','comment=Live Ver.  ·  Morikawa Yuki & Ogata Rina','-movflags','+faststart',str(tmp)],check=True)
    v,a=probe(tmp)
    assert int(v['nb_frames'])==27072 and float(v['duration'])==451.2 and a['codec_name']=='aac'
    os.replace(tmp,target)
    log(mode,'assembled',target,'validation next')
    sp.run([sys.executable,'-B','-u','qa/release.py',str(target),'60',str(width)],check=True)
    log(mode,'valid candidate, ready for Adopt.ps1',target)
if __name__=='__main__':assemble(sys.argv[1],'--fan' in sys.argv)
