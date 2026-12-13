"""Decode the untouched source next to the MLT output and verify f32 stereo exactly."""
from __future__ import annotations
import argparse,hashlib,json,subprocess as sp
from pathlib import Path
import numpy as np
from project import STUDIO,HERE,PROJECT,CACHE,SETS,media_files,mark
from engine import OUT,render
from picture_check import inspect_project
def decode(path):
    return sp.Popen(['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(path),
                     '-map','0:a:0','-vn','-ac','2','-ar','48000','-c:a','pcm_f32le','-f','f32le','-'],stdout=sp.PIPE)
def compare(source,output,frames):
    totals=[0,0];err=tail_peak=0.;different=0
    refhash=hashlib.sha256();outhash=hashlib.sha256()
    with decode(source) as a,decode(output) as b:
        while True:
            raw=a.stdout.read(48000*8)
            mixed=b.stdout.read(48000*8)
            if not raw and not mixed:break
            totals[0]+=len(raw)//8;totals[1]+=len(mixed)//8
            if len(raw)>len(mixed):raise RuntimeError('Unexpected early audio end')
            refhash.update(raw);outhash.update(mixed[:len(raw)])
            src=np.frombuffer(raw,dtype='<f4')
            out=np.frombuffer(mixed,dtype='<f4')
            delta=np.abs(out[:len(src)]-src)
            err=max(err,float(delta.max(initial=0)))
            different+=int(np.count_nonzero(delta))
            tail_peak=max(tail_peak,float(np.abs(out[len(src):]).max(initial=0)))
        assert a.wait()==0 and b.wait()==0
    return {'source':str(source),'render':str(output),'source_samples_per_channel':totals[0],
            'output_samples_per_channel':totals[1],'expected_samples_per_channel':frames*800,
            'padding_samples':totals[1]-totals[0],'padding_peak':tail_peak,'max_abs_delta':err,
            'different_channel_values':different,'source_f32_sha256':refhash.hexdigest(),
            'render_source_part_f32_sha256':outhash.hexdigest()}
def aac_clock_report(source,output):
    """Find how much MLT advances audio when the AAC packet PTS grid is uneven."""
    def read(path):
        with decode(path) as p:
            buf=p.stdout.read()
            assert p.wait()==0
            return np.frombuffer(buf,dtype='<f4').reshape(-1,2)
    src=read(source);mixed=read(output)
    # Align in the original integer sample domain. Do not resample or rewrite any source.
    advance=pos=0
    skips=[]
    while pos+advance<len(src):
        end=min(pos+48000,len(src)-advance)
        a=src[pos+advance:end+advance]
        b=mixed[pos:end]
        different=np.flatnonzero(np.any(a!=b,axis=1))
        if not different.size:
            pos=end
            continue
        pos+=int(different[0])
        look=min(256,len(src)-pos-advance-100)
        if look<1:break
        for step in range(1,101):
            if np.array_equal(src[pos+advance+step:pos+advance+step+look],mixed[pos:pos+look]):
                advance+=step
                skips.append(dict(first_detectable_output_sample=pos,more_samples_advanced=step,total_samples_advanced=advance))
                break
        else:
            raise RuntimeError(f'Unexpected non-alignment at {pos}, advance={advance}')
    tail=mixed[pos:]
    return dict(pts_adjustments=skips,max_advance_samples=advance,max_advance_ms=round(1000*advance/48000,6),
                max_advance_frames=round(advance/800,6),output_samples_aligned=pos,source_samples_accounted=pos+advance,
                source_samples_unaccounted=len(src)-pos-advance,tail_peak=float(np.abs(tail).max(initial=0)))
def main(name,sample=False,reuse=False):
    folder=(CACHE/'迁移 测试' if sample else STUDIO)/name
    data=inspect_project(folder,name,sample)
    label=('sample-' if sample else 'master-')+name
    if sample:out=OUT/('moved-'+name+'.mov')
    elif reuse:out=OUT/(name+'-all-audio.wav')
    else:out=render(folder/PROJECT,name+'-all-audio',onlyaudio=True)
    data.update(compare(folder/media_files(name)[2],out,data['shape'][2]))
    data['pass']=bool(data['expected_samples_per_channel']==data['output_samples_per_channel'] and
                      data['padding_peak']==0 and data['max_abs_delta']==0 and 0<=data['padding_samples']<1800)
    if not data['pass'] and name!='TV' and not sample:
        clock=aac_clock_report(folder/media_files(name)[2],out)
        data['aac_clock']=clock
        data['pass']=bool(data['expected_samples_per_channel']==data['output_samples_per_channel'] and
                          clock['tail_peak']==0 and clock['source_samples_unaccounted']==0 and
                          clock['max_advance_frames']<=0.11 and 0<=data['padding_samples']<1800)
    dest=HERE/(label+'-sound.json')
    dest.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    mark(f'{label} audio {data}. See {dest}.')
    if not data['pass']:raise RuntimeError('Inspect soundtrack errors')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='+',choices=SETS)
    p.add_argument('--sample',action='store_true')
    p.add_argument('--reuse',action='store_true')
    a=p.parse_args()
    for name in a.names:main(name,a.sample,a.reuse)
