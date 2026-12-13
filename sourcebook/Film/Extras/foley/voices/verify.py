from alignment import *
from report import convert
import wave,hashlib

def main():
    summary=json.loads((ROOT/'tv_alignment.json').read_text('utf8'))
    scans=np.loadtxt(ROOT/'tv_scan.tsv')
    assert len(scans)==892 and np.allclose(np.diff(scans[:,0]),.5)
    assert [x['id'] for x in summary['sung_lines']]==list(range(1,39))
    assert len(summary['vocalises'])==5
    assert [x['score_bar_1based'] for x in summary['score_bars'] if x['f_downbeat'] is None]==[146,147]
    n=summary['segments'][1]
    assert len(summary['overlays'])==32
    for row in summary['sung_lines']+summary['vocalises']:
        for col in ('start','end'):
            assert abs(convert(row['f_'+col],n['clock'])-row['e_'+col])<.000002
    for pair in zip(summary['sections'],summary['sections'][1:]):
        assert pair[0]['f_end']==pair[1]['f_start']
    matched=scans[(scans[:,0]>=130.5)&(scans[:,0]<=428.0)]
    drift=matched[:,4]-n['clock']['intercept_s']-n['clock']['drift']*matched[:,0]
    after=scans[scans[:,0]>=429]
    assert len(matched)==596 and np.max(abs(drift))<.00055
    assert np.max(abs(after[:,[2,5]]))<.14
    print('anchor median+maximum |ms|',np.median(abs(drift))*1000,max(abs(drift))*1000)
    print('after 429 max absolute whitened r',np.max(abs(after[:,[2,5]])))
    print('interval, first frame, exclusive end frame, |min, max error| ms')
    for s in summary['segments'][:2]:
        start,stop=round(s['f_start']*60),round(s['f_end']*60)
        errs=[(s['add_frames_at_60fps']/60+t-convert(t,s['clock']))*1000 for t in [s['f_start'],s['f_end']]]
        print(s['f_start'],start,stop,errs)
    from tv import audio
    x=(np.load(ROOT/'tv_12k.npy',mmap_mode='r') if (ROOT/'tv_12k.npy').exists() else audio(F,12000))[427*12000:446*12000]
    bands=[]
    for f1,f2 in [(90,500),(500,1400),(1400,2800),(3200,5500)]:
        y=sg.sosfilt(sg.butter(4,[f1,f2],btype='band',fs=12000,output='sos'),x[:,0])
        bands.append(db(rms(y.reshape(-1,600),1)))
    p=np.stack(bands).T
    np.savetxt(ROOT/'tail_levels.tsv',np.c_[427+np.arange(len(p))*.05,p],fmt='%.3f',delimiter='\t',header='F_t 90-500 500-1400 1400-2800 3200-5500 Hz dB RMS')
    r,c=wavfile.read(ROOT/'clean.wav')
    assert r==R and c.shape==(118*R,) and c.dtype==np.int16
    excerpts=[(4.95,6.6,1),(62.05,63.93,8),(74.11,75.99,7),(81.24,84.41,0),(104.74,107.53,0)]
    parts=[]
    for a,b,g in excerpts:
        y=c[round(a*R):round(b*R)].astype(float)*10**(g/20)
        y[:720]*=np.linspace(0,1,720)
        y[-720:]*=np.linspace(1,0,720)
        parts.extend([y,np.zeros(round(.28*R))])
    packed=np.concatenate(parts)
    print('audition duration peak', len(packed)/R,db(max(abs(packed))/32768))
    assert max(abs(packed))<32767
    wavfile.write(ROOT/'dialogue_preview.wav',R,packed.astype('<i2'))
    print('json sha256',hashlib.sha256((ROOT/'tv_alignment.json').read_bytes()).hexdigest())
    log('python -B verify.py 核准逐句时间、曲式连续性、两版 596 个时差、末端排除与前奏单轨规格。已生成 dialogue_preview.wav、tail_levels.tsv。')
if __name__=='__main__': main()
