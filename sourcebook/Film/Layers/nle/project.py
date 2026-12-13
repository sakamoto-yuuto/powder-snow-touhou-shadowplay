"""Write native Shotcut multitrack projects using only the three adjacent media.
Run with --sample for the isolated cache or --publish Live TV Live-UHD for ready sets.
Never overwrites an existing project or touches the media.
"""
from __future__ import annotations
import argparse,json,math,os,subprocess as sp,xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent
CACHE=Path(os.environ['TEMP'])/'PowderStudio'/'nle'
STUDIO=Path('workspace')
SETS={'Live':(1920,1080,27072),'TV':(1920,1080,26790),'Live-UHD':(3840,2160,27072)}
PROJECT='Powder-Snow.mlt'
def mark(text):
    with (HERE/'HANDOFF.md').open('a',encoding='utf8') as f:
        f.write(f'\n- {datetime.now().astimezone().isoformat(timespec="seconds")} PID {os.getpid()} {text}\n')
    print(text,flush=True)
def media_files(name):
    return ['01-Picture.mp4','02-Type.mov','03-Sound.wav' if name=='TV' else '03-Sound.m4a']
def stream(path):
    fields='codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,duration,nb_frames,sample_rate,channels,start_time,color_space'
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream='+fields,'-of','json',str(path)]))
    if len(info['streams'])!=1:
        raise ValueError(f'Expected one stream in {path}')
    return info['streams'][0]
def measure(folder,name,sample=False):
    width,height,n=SETS[name]
    if sample:n=60 if width==1920 else 24
    base,alpha,sound=[stream(folder/path) for path in media_files(name)]
    for source in (base,alpha):
        if not(source['codec_type']=='video' and (source['width'],source['height'])==(width,height)
               and Fraction(source['avg_frame_rate'])==60 and int(source['nb_frames'])==n
               and Decimal(source.get('start_time','0'))==0):
            raise ValueError(f'{folder}: unexpected geometry or timing {source}')
    if base['codec_name']!='h264' or (alpha['codec_name'],alpha['pix_fmt']) not in {('qtrle','argb'),('png','rgba')}:
        raise ValueError(f'{folder}: media type mismatch {base} {alpha}')
    if sound['codec_name']!=('pcm_f32le' if name=='TV' else 'aac') or int(sound['sample_rate'])!=48000 or sound['channels']!=2:
        raise ValueError(f'{folder}: unexpected audio {sound}')
    duration=Decimal(sound['duration'])
    if abs(duration-Decimal(n)/60)>Decimal('0.035') or abs(Decimal(sound.get('start_time','0')))>Decimal('0.001'):
        raise ValueError(f'{folder}: audio timing mismatch {sound}')
    audio_n=min(n,math.ceil(duration*60))
    return width,height,n,audio_n
def prop(parent,key,value):
    ET.SubElement(parent,'property',name=key).text=str(value)
def project(name,width,height,frames,audio_frames):
    last=str(frames-1)
    root=ET.Element('mlt',LC_NUMERIC='C',version='7.43.0',title='Shotcut version 26.11.15',producer='main_bin')
    ET.SubElement(root,'profile',description=('HD 1080p' if width==1920 else 'UHD 2160p')+' 60 fps',
                  width=str(width),height=str(height),progressive='1',sample_aspect_num='1',sample_aspect_den='1',
                  display_aspect_num='16',display_aspect_den='9',frame_rate_num='60',frame_rate_den='1',colorspace='709')
    resources=media_files(name)
    lengths=[frames,frames,audio_frames]
    names=['V1 Picture','V2 Type','A1 Sound']
    # Keep the source bin and timeline producers independent for subsequent edits.
    def chain(i,prefix):
        cid=prefix+str(i)
        c=ET.SubElement(root,'chain',id=cid,out=str(lengths[i]-1))
        prop(c,'length',lengths[i])
        prop(c,'eof','pause')
        prop(c,'resource',resources[i])
        prop(c,'mlt_service','avformat-novalidate')
        prop(c,'audio_index',0 if i==2 else -1)
        prop(c,'video_index',-1 if i==2 else 0)
        prop(c,'shotcut:caption',resources[i])
        return cid
    def entry(p,cid,n):
        ET.SubElement(p,'entry',producer=cid,**{'in':'0','out':str(n-1)})
    ids=[chain(i,'source') for i in range(3)]
    binlist=ET.SubElement(root,'playlist',id='main_bin')
    prop(binlist,'xml_retain',1)
    for i,cid in enumerate(ids):entry(binlist,cid,lengths[i])
    black=ET.SubElement(root,'producer',id='black',**{'in':'0','out':last})
    for k,v in [('length',frames),('eof','pause'),('resource',0),('mlt_service','color'),('mlt_image_format','rgba'),('set.test_audio',0)]:
        prop(black,k,v)
    entry(ET.SubElement(root,'playlist',id='background'),'black',frames)
    for i in range(3):
        cid=chain(i,'clip')
        p=ET.SubElement(root,'playlist',id='playlist'+str(i))
        prop(p,'shotcut:audio' if i==2 else 'shotcut:video',1)
        prop(p,'shotcut:name',names[i])
        entry(p,cid,lengths[i])
    tr=ET.SubElement(root,'tractor',id='tractor0',**{'in':'0','out':last})
    for k,v in [('shotcut',1),('shotcut:projectAudioChannels',2),('shotcut:colorTransfer','sdr'),
                ('shotcut:trackHeight',64),('shotcut:scaleFactor','0.045')]:
        prop(tr,k,v)
    ET.SubElement(tr,'track',producer='background')
    for i in range(3):
        ET.SubElement(tr,'track',producer='playlist'+str(i),**({'hide':'video'} if i==2 else {}))
    def transition(a,b,service,extra):
        t=ET.SubElement(tr,'transition',id='transition'+str(len(tr.findall('transition'))))
        for k,v in [('a_track',a),('b_track',b),('mlt_service',service),*extra]:prop(t,k,v)
    for i in range(1,4):
        transition(0,i,'mix',[('always_active',1),('sum',1)])
        if i<=2:
            transition(i-1,i,'qtblend',[('disable',1 if i==1 else 0),('threads',0)])
    ET.indent(root,space='  ')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)+b'\n'
def create(name,sample=False):
    folder=(CACHE/'fixtures' if sample else STUDIO)/name
    sizes=measure(folder,name,sample)
    data=project(name,*sizes)
    target=folder/PROJECT
    if target.exists() and target.read_bytes()==data:
        mark(f'Unchanged {target} {sizes}.')
    else:
        with target.open('wb' if sample else 'xb') as f:
            f.write(data)
        mark(f'Created {target} {sizes}. Next verify with Shotcut melt.exe.')
    return target
if __name__=='__main__':
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--sample',action='store_true')
    group.add_argument('--publish',nargs='+',choices=SETS)
    args=p.parse_args()
    for name in (SETS if args.sample else args.publish):create(name,args.sample)
