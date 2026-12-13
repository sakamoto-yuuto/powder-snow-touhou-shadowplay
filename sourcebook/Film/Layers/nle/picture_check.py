"""Compare the exact Shotcut engine output with independently decoded source plates."""
from __future__ import annotations
import argparse,hashlib,json,subprocess as sp
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from project import STUDIO,HERE,PROJECT,CACHE,SETS,media_files,mark,measure,project
from engine import OUT,render
FF=['ffmpeg','-hide_banner','-nostdin','-v','error','-filter_threads','1','-filter_complex_threads','1']
def inspect_project(folder,name,sample=False):
    dimensions=measure(folder,name,sample)
    path=folder/PROJECT
    raw=path.read_bytes()
    assert raw==project(name,*dimensions),f'Unexpected project contents in {path}'
    xml=ET.fromstring(raw)
    refs=[e.text for e in xml.findall('chain/property[@name="resource"]')]
    assert refs==media_files(name)*2
    assert [e.get('producer') for e in xml.findall('tractor/track')]==['background','playlist0','playlist1','playlist2']
    assert [e.text for e in xml.findall('playlist/property[@name="shotcut:name"]')]==['V1 Picture','V2 Type','A1 Sound']
    return {'file':str(path),'project_sha256':hashlib.sha256(raw).hexdigest(),'shape':dimensions}
def pixels(source,frame,width,height,overlay=None):
    args=[*FF,'-threads','2','-ss',f'{frame/60:.9f}','-i',str(source)]
    if overlay:
        args+=['-threads','2','-ss',f'{frame/60:.9f}','-i',str(overlay),'-filter_complex',
               '[0:v]format=rgba[bg];[1:v]format=rgba[fg];[bg][fg]overlay=format=rgb:alpha=straight']
    raw=sp.check_output([*args,'-an','-pix_fmt','rgba','-frames:v','1','-threads','1','-f','rawvideo','-'])
    return np.frombuffer(raw,np.uint8).reshape(height,width,4)
def metrics(folder,mov,width,height,src_frame,render_frame=0):
    picture,typ=folder/'01-Picture.mp4',folder/'02-Type.mov'
    got=pixels(mov,render_frame,width,height)
    wanted=pixels(picture,src_frame,width,height,typ)
    fg=pixels(typ,src_frame,width,height)
    alpha=fg[:,:,3]
    err=np.abs(got[:,:,:3].astype(np.int16)-wanted[:,:,:3]).max(axis=2)
    r={'frame':src_frame,'opaque':int(np.count_nonzero(alpha==255)),'edge':int(np.count_nonzero((alpha>0)&(alpha<255))),
       'max':int(err.max()),'mean_max_channel':round(float(err.mean()),4),'above_4':int(np.count_nonzero(err>4)),
       'ink_max':int(err[alpha==255].max(initial=0)),'edge_max':int(err[(alpha>0)&(alpha<255)].max(initial=0)),
       'output_alpha_min':int(got[:,:,3].min()),'clip':str(mov)}
    return r
def main(name,sample=False):
    folder=(CACHE/'迁移 测试' if sample else STUDIO)/name
    result=inspect_project(folder,name,sample)
    w,h,n,_=result['shape']
    if sample:points=[0,5,n//2+1,n-1]
    elif name=='TV':points=[0,97,1002,6235,10049,14881,18917,22463,24891,n-1]
    else:points=[0,97,1555,3937,6143,8041,11229,19753,20217,n-1]
    label=('sample-' if sample else 'master-')+name
    dest=HERE/(label+'-picture.json')
    result['checks']=[]
    for point in points:
        if sample:
            mov=OUT/('moved-'+name+'.mov')
            out_frame=point
        else:
            first=min(point,n-2)
            mov=render(folder/PROJECT,f'{label}-{point:05d}',first,first+1)
            out_frame=point-first
            meta=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames','-of','json',str(mov)]))['streams'][0]
            assert (meta['width'],meta['height'],meta['avg_frame_rate'],int(meta['nb_frames']))==(w,h,'60/1',2),meta
        item=metrics(folder,mov,w,h,point,out_frame)
        result['checks'].append(item)
        dest.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
        mark(f'{label} image {item}')
    passed=all(c['max']<=5 and c['output_alpha_min']==255 for c in result['checks'])
    mark(f'{label} picture {len(points)} checks threshold result {passed}. See {dest}.')
    if not passed:raise RuntimeError('Inspect discrepancies before handoff')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='+',choices=SETS)
    p.add_argument('--sample',action='store_true')
    a=p.parse_args()
    for name in a.names:main(name,a.sample)
