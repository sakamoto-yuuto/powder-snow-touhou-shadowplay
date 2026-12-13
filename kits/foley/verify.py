"""Verify decoded PCM data, recompute headroom and report useful alignment times."""
from studio import SR, db, rms, log, n
from pathlib import Path
import argparse
from scipy import signal as sg
from scipy.io import wavfile
import numpy as np
import json, hashlib, sys, wave

def measure(root,compare=False):
    if not __debug__:raise RuntimeError('Do not use python -O for quality checks.')
    ROOT=Path(root).resolve(strict=True)
    cues=json.loads((ROOT/'cues.json').read_text('utf-8'))
    assert len(cues)==14
    expected=[c['path'] for c in cues.values()]+['audition.wav']
    assert set(expected)=={p.name for p in ROOT.glob('*.wav')}
    if not all(Path(f).name==f and (ROOT/f).resolve().parent==ROOT for f in expected):
        raise ValueError('Only local files are permitted')
    report=[]
    for file in expected:
        f=ROOT/file
        with wave.open(str(f)) as fp:
            assert (fp.getframerate(),fp.getsampwidth(),fp.getnchannels(),fp.getcomptype())==(SR,2,2,'NONE')
        sr,samples=wavfile.read(f)
        x=samples.astype(float)/32768
        assert x.shape[1]==2 and np.all(np.isfinite(x))
        peak=db(abs(x).max())
        truepeak=db(abs(sg.resample_poly(x,4,1,axis=0,window=('kaiser',9.0))).max())
        dc=np.max(abs(x.mean(axis=0)))
        mono=x.mean(axis=1)
        monoloss=db(rms(mono)/rms(x))
        edges=np.max(abs(x[[0,-1]]))
        total=len(x)/SR
        assert -7<=peak<=-4 and truepeak < -3.4 and dc<.001 and monoloss>-.55
        assert edges==0 and np.max(abs(x[:,0]-x[:,1]))>.001
        if f.stem in cues:
            c=cues[f.stem]
            t=c['transient']
            assert 0<=t<total and abs(total-c['duration'])<1/SR
            assert abs(db(abs(x[n(t-.007):n(t+.025)]).max())-peak)<14
            assert abs(np.argmax(abs(x).max(axis=1))/SR-c['peak_at'])<1/SR
        else:
            assert total<=18
        # 5-ms rolling analysis and a compact, time-normalised waveform envelope
        frame=240
        bins=np.pad(mono,(0,(-len(mono))%frame)).reshape(-1,frame)
        power=np.sqrt(np.mean(bins**2,axis=1))
        max_at=(power.argmax()+.5)*frame/SR
        env=np.abs(np.pad(mono,(0,(-len(mono))%72)).reshape(72,-1)).max(axis=1)
        bars=' .:-=+*#%@'
        plot=''.join(bars[int(np.clip(np.rint(9+20*np.log10(w/max(env)+1.e-9)/5),0,9))] for w in env)
        report.append(dict(file=file,seconds=total,sample_db=round(peak,3),oversampled_4x_db=round(truepeak,3),
            dc_max=round(float(dc),8),mono_loss_db=round(monoloss,3),max_5ms_at=round(float(max_at),5),
            max_5ms_db=round(db(max(power)),2),rms_db=round(db(rms(x)),2),
            wave=plot,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    assert len({r['sha256'] for r in report})==len(report)
    for r in report:
        print(f"{r['file']:15s} {r['sample_db']:6.2f} {r['oversampled_4x_db']:6.2f} {r['max_5ms_at']:7.3f} {r['max_5ms_db']:6.2f} {r['mono_loss_db']:6.2f} [{r['wave']}]")
    path=ROOT/'checks.json'
    if compare:
        old=json.loads(path.read_text(encoding='utf8'))
        assert old==report, 'Audio or metrics changed'
    else:
        with path.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    msg=('完全可复现' if compare else '通过')
    log(f"verify.py {msg}，共 {len(report)} 个 PCM s16le WAV，4× 插值峰值最高 {max(r['oversampled_4x_db'] for r in report):.3f} dB，折叠单声道增益最小 {min(r['mono_loss_db'] for r in report):.3f} dB。结果在 checks.json。")

    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Verify a generated sound bank.')
    ap.add_argument('folder',type=Path)
    ap.add_argument('--compare',action='store_true',help='Check against existing checks.json without writing it')
    args=ap.parse_args()
    measure(args.folder,args.compare)
