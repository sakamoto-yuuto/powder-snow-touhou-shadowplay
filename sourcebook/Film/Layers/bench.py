"""Interleaved render AB/BA with identical frames, MSAA, camera, readback and shader cache."""
from unit import *
import statistics as st
import numpy as np,show,windowwords
from types import SimpleNamespace
def bench():
    g=show.GPU(1920,1080,4);f=show.Film(g)
    full=f.output.show
    def none(pic,*args,**kw):return show.settled(g,pic,kw.get('out'))
    sample=[('dialogue',8.25),('dialogue',15.18),('untitled',32.1),('dialogue',53.15),('paper',64.36),
        ('dialogue',86.12),('untitled',107.45),('lyric',135.03),('lyric',148.18),('lyric',186.4),
        ('lyric',240.78),('lyric',330.48),('lyric',366.435),('untitled',416.32)]
    out=[];n=26
    def runshot(mode,nums):
        os.environ['PS_NOSPEECH']='0' if mode=='letters' else'1'
        f.output.show=full if mode=='letters'else none
        g.ctx.finish()
        t0=time.perf_counter();sign=0
        for i in nums:
            f.frame(i,True,mode=='letters')
            buf=g.fetch()
            sign+=buf[211]
        g.ctx.finish()
        return (time.perf_counter()-t0)*1000/len(nums)
    for i,(label,t)in enumerate(sample):
        centre=round(t*60);seq=list(range(centre-n//2,centre+n//2))
        runshot('letters',seq[:3]+seq[-2:])
        runshot('bare',seq[:2])
        block=['bare','letters','letters','bare','letters','bare','bare','letters']
        if i%2:block=block[2:]+block[:2]
        row={'bare':[],'letters':[],'scene':label,'start':seq[0],'length':n}
        for mode in block:row[mode].append(round(runshot(mode,seq),5))
        for mode in ['bare','letters']:row[mode+'Median']=st.median(row[mode])
        row['speedup']=round(row['lettersMedian']/row['bareMedian'],4)
        out.append(row);journal('A/B',i,seq[0],label,round(row['bareMedian'],2),round(row['lettersMedian'],2),row['speedup'])
        write(HERE/'ab-work.json',out)
    stats={}
    for label in ['dialogue','paper','lyric','untitled','all','type']:
        cases=[q for q in out if label==q['scene']or label=='all'or(label=='type'and q['scene']!='untitled')]
        d={k:float(np.mean([q[k+'Median']for q in cases]))for k in ['bare','letters']}
        stats[label]=dict(bare_fps=round(1000/d['bare'],2),with_type_fps=round(1000/d['letters'],2),speedup=round(d['letters']/d['bare'],4),
             time_saving=round(1.-d['bare']/d['letters'],4),measured_frames=len(cases)*8*n)
    write(HERE/'speed.json',dict(when=time.strftime('%Y-%m-%d %H:%M:%S %z'),gpu=g.ctx.info['GL_RENDERER'],test='1920x1080@60, GL 4xMSAA + RGBA readback, warm, interleaved AB/BA; no H264 or sound, 4 iterations each per camera',results=stats,samples=out))
    journal('A/B done',stats)
if __name__=='__main__':bench()
