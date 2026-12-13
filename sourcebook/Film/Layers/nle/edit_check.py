"""Non-destructive fixture edits. Test track switches, a V2 overwrite and A1 replacement."""
from copy import deepcopy
import json,shutil
from xml.etree import ElementTree as ET
import numpy as np
from engine import OUT,render
from project import PROJECT,CACHE,HERE,mark
from picture_check import pixels
from sound_check import decode
from fixtures import ff
D=CACHE/'迁移 测试'/'Live'
P=D/PROJECT
ORIGINAL=OUT/'moved-Live.mov'
def v(path,n):
    return pixels(path,n,1920,1080)
def a(path):
    with decode(path) as proc:
        x=np.frombuffer(proc.stdout.read(),dtype='<f4').reshape(-1,2)
        assert proc.wait()==0
        return x
def test_switches():
    expected=a(ORIGINAL)[12000:14400]
    ref=v(ORIGINAL,15)
    report={}
    for ix,h,stem in ((0,None,'at15'),(2,'video','no-type'),(3,'both','no-sound'),(1,'video','no-picture')):
        src=ET.parse(P)
        tmp=P
        if h:
            src.findall('tractor/track')[ix].set('hide',h)
            tmp=D/(stem+'.mlt')
            src.write(tmp,encoding='utf-8',xml_declaration=True)
        mov=render(tmp,stem,15,17)
        img=v(mov,0)
        desired=v(D/'02-Type.mov',15) if ix==1 else (v(D/'01-Picture.mp4',15) if ix==2 else ref)
        delta=np.abs(img.astype(np.int16)-desired)
        snd=a(mov)
        assert np.array_equal(snd,np.zeros_like(expected) if ix==3 else expected)
        assert delta.max() <= (3 if ix==2 else 0)
        report[stem]=dict(image_delta_max=int(delta.max()),image_delta_mean=float(delta.mean()),sound_peak=float(np.abs(snd).max()))
    mark('Fixture switch tests passed '+str(report))
    return report
def patch():
    # Use a different ten-frame excerpt of the same animated lyric to stand in for a corrected line.
    movie=D/'patch-10-20.mov'
    if not movie.exists():
        ff('-ss','0.550000000','-i',D/'02-Type.mov','-frames:v','10','-an','-c:v','qtrle','-g','30','-pix_fmt','argb','-video_track_timescale','60000',movie)
    doc=ET.parse(P)
    root=doc.getroot()
    pl=root.find("playlist[@id='playlist1']")
    extra=deepcopy(root.find("chain[@id='clip1']"))
    extra.set('id','patch');extra.set('out','9')
    for k,val in [('resource',movie.name),('length','10'),('shotcut:caption',movie.name)]:
        extra.find(f"property[@name='{k}']").text=val
    root.insert(list(root).index(pl),extra)
    pl.remove(pl.find('entry'))
    for clip,first,last in [('clip1',0,9),('patch',0,9),('clip1',20,59)]:
        ET.SubElement(pl,'entry',producer=clip,**{'in':str(first),'out':str(last)})
    tmp=D/'patch.mlt'
    doc.write(tmp,encoding='utf-8',xml_declaration=True)
    out=render(tmp,'patch-edited')
    assert np.array_equal(a(out),a(ORIGINAL))
    record={}
    for idx in (9,10,15,19,20):
        actual=v(out,idx)
        old=v(ORIGINAL,idx)
        if 10<=idx<20:
            fg=v(movie,idx-10)
            bg=v(D/'01-Picture.mp4',idx)
            alpha=fg[:,:,3:4].astype(np.uint16)
            wanted=((fg[:,:,:3]*alpha+bg[:,:,:3]*(255-alpha)+127)//255).astype(np.uint8)
            assert np.count_nonzero(actual!=old)>1000
        else:wanted=old[:,:,:3]
        delta=np.abs(actual[:,:,:3].astype(np.int16)-wanted)
        assert delta.max()<=(3 if 10<=idx<20 else 0)
        record[idx]=dict(max=int(delta.max()),changed_channels=int(np.count_nonzero(actual!=old)))
    mark('Patch [10,20) overwrite exact boundaries, audio unchanged '+str(record))
    return record
def sound_swap():
    doc=ET.parse(P)
    other=D/'another-sound.wav'
    if not other.exists():shutil.copyfile(D.parent/'TV'/'03-Sound.wav',other)
    c=doc.find("chain[@id='clip2']")
    for k,val in [('resource',other.name),('length','60'),('shotcut:caption',other.name)]:
        c.find(f"property[@name='{k}']").text=val
    c.set('out','59')
    doc.find("playlist[@id='playlist2']/entry").set('out','59')
    tmp=D/'sound-swap.mlt'
    doc.write(tmp,encoding='utf-8',xml_declaration=True)
    mov=render(tmp,'swapped-sound')
    expected=a(other)
    got=a(mov)
    assert np.array_equal(expected,got[:len(expected)]) and not got[len(expected):].any()
    for t in [0,15,59]:assert np.array_equal(v(mov,t),v(ORIGINAL,t))
    mark('Replacement A1 verified all samples and original image at 0,15,59.')
    return dict(source_samples=len(expected),silent_pad=len(got)-len(expected),image_matches=[0,15,59])
if __name__=='__main__':
    data={'switches':test_switches(),'patch':patch(),'sound_swap':sound_swap()}
    (HERE/'edits.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    mark('Edit checks passed. See Layers/nle/edits.json.')
