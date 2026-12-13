"""Sparse title overrides in an isolated process. Source plates and the score never change on disk."""
from unit import *
from ink import aria, cut, Typesetter
from copy import deepcopy
from functools import lru_cache
from bisect import bisect_left
import math,unicodedata,re
import cv2, numpy as np
import snowtype as st
cv2.setNumThreads(2)
ORIGINAL={k:deepcopy(v)for k,v in aria.score.items()}
LYRICS=deepcopy(st.LINES)
SING={'Y':'森川由绮','R':'绪方理奈','B':'合唱'}
class InputError(ValueError):pass
def check(ok,why):
    if not ok:raise InputError(why)
def edition(ed):
    check(type(ed)is str and ed in EDITIONS,'请选择音乐版、TV 版或音乐版 4K。')
    return ed
@lru_cache(None)
def timeline(ed):
    w,h,n,edition_id=props(edition(ed))
    plain=[f/60. for f in range(n)]
    song=plain if edition_id=='E' else [cut.songframe(i)/60. for i in range(n)]
    assert all(a<=b for a,b in zip(song,song[1:]))
    cues=[]
    for k,r in ORIGINAL.items():
        if k[0]==edition_id:
            cues.append(dict(id=k,type='speech',speaker=r['speaker'],ja=r['ja'],zh=r['zh'],accent=r['accent'],
              start=bisect_left(plain,r['in']),end=bisect_left(plain,r['out']),vertical=r['layout']=='v'))
    for i,r in enumerate(LYRICS):
        x,y,q,z=st.BOXES[i]
        cues.append(dict(id=f'L{i+1:02d}',type='lyric',speaker=SING[r['singer']],ja=r['jp'],zh=r['zh'],accent='',
            start=bisect_left(song,r['start']),end=bisect_left(song,r['end']),vertical=z-y>q-x,
            lyricRule='words' if r['jp'][0].isascii() else 'slots'))
    assert len(cues)==(49 if edition_id=='E'else 74)
    assert all(0<=q['start']<q['end']<=n for q in cues)
    return {c['id']:c for c in sorted(cues,key=lambda r:r['start'])}
def project(ed):
    w,h,n,_=props(edition(ed))
    ready=all(output(ed,t).is_file() and dbfile(output(ed,t)).is_file() for t in ['type','plate','sound'])
    return dict(edition=ed,width=w,height=h,frames=n,fps=60,ready=ready,cues=list(timeline(ed).values()))
def legal(s):
    return type(s)is str and not any(unicodedata.category(c)in('Cc','Cs','Zl','Zp','Cf')for c in s)
def lyric_copy(cue,s):
    k=cue['id'];src=cue['ja']
    check(legal(s) and s and len(s)<=48,k+' 原文需写成一行，最多 48 字。')
    if cue['lyricRule']=='words':
        n=len(src.split(' '))
        check(len(s.split(' '))==n and all(re.fullmatch("[A-Za-z]+(?:['-][A-Za-z]+)*",w)for w in s.split(' ')),
              f'{k} 请保留原来的 {n} 个英文词，词间用一个半角空格。')
    else:
        n=len(src.replace(' ',''))
        check(list(map(len,s.split(' ')))==list(map(len,src.split(' '))),f'{k} 请保留 {n} 个日文字位及原文中的空格位置。')
        check(all(c in ' 々〇、。「」『』…！？・〜' or 0x3041<=ord(c)<=0x3096 or 'ァ'<=c<='ヿ' or 0x3400<=ord(c)<=0x9fff or 0xf900<=ord(c)<=0xfaff for c in s),k+' 这里使用全角假名、汉字和日文标点。')
def validate(ed,d):
    cues=timeline(ed);changes={}
    check(type(d)is dict and len(d)<=len(cues),'草稿格式异常，请重新打开工程。')
    for k,u in d.items():
        check(k in cues and type(u)is dict,'草稿与当前版本不匹配。')
        cue=cues[k];speech=cue['type']=='speech'
        defaults={'zh':cue['zh'],'ja':cue['ja']}
        if speech:defaults.update(accent=cue['accent'],dx=0,dy=0,scale=1.)
        check(u.keys()<=defaults.keys(),k+' 只允许改动面板中的可编辑字段。')
        z=defaults|u
        check(legal(z['zh']) and z['zh'].strip() and len(z['zh'])<=36,k+' 中文请写成一行，限 1–36 字。')
        if speech:
            check(legal(z['ja']) and all(p.strip()for p in z['ja'].split('|'))and z['ja'].count('|')<4 and len(z['ja'].replace('|',''))<=38,k+' 日文最多 38 字、4 段，分行用 |。')
            check(legal(z['accent']) and len(z['accent'])<=10,k+' 强调字最多 10 个。')
            check(type(z['dx'])is int and abs(z['dx'])<=600 and type(z['dy'])is int and abs(z['dy'])<=420,k+' 位移应为整数，水平 ±600 内，纵向 ±420 内。')
            check(type(z['scale'])in (float,int) and .75<=z['scale']<=1.2,k+' 缩放应在 75% 至 120% 之间。')
        else:lyric_copy(cue,z['ja'])
        diff={j:v for j,v in u.items() if defaults[j]!=v}
        if diff:changes[k]=diff
    return changes
def reset():
    for k,v in ORIGINAL.items():
        aria.score[k].clear();aria.score[k].update(v)
    for i,v in enumerate(LYRICS):
        st.LINES[i].clear();st.LINES[i].update(v)
    aria.build.cache_clear();st._build.cache_clear()
def apply(ed,updates):
    # One graphics thread per process. Roll back a partially applied invalid draft immediately.
    changes=validate(ed,updates)
    reset()
    try:
        for k,fields in changes.items():
            if k[0]=='L':
                i=int(k[1:])-1
                if 'zh'in fields:st.LINES[i].update(zh=fields['zh'],edited_zh=LYRICS[i]['zh'])
                if 'ja'in fields:st.LINES[i].update(jp=fields['ja'],edited_jp=LYRICS[i]['jp'])
                st._build(i)
            else:
                r=aria.score[k];r.update(fields)
                r['custom_zh']='zh'in fields
                for t in (r['in'],(r['in']+r['out'])/2,r['out']-1.e-6):
                    x,y,q,h=aria.box(k,t)
                    check(min(x,y,1920-q,1080-h)>-1e-6,k+' 文字框会移出画面。请缩小或朝画面中心移动。')
                aria.build(k)
        return changes
    except Exception as e:
        reset()
        if isinstance(e,InputError):raise
        if isinstance(e,ValueError) and 'missing glyph' in str(e):
            raise InputError(k+' 字库里找不到 '+str(e).split('missing glyph')[-1]+'，请换一个字。')from e
        if k.startswith('L'):raise InputError(k+' 请缩短译文或换用更短的英文单词，以保留原来的字位。')from e
        raise InputError(k+' 原来的版面放不下这句。请精简文字或用 | 调整日文分段。')from e
def prepare(body,export=False):
    check(type(body)is dict,'请求格式不正确。')
    ed=edition(body.get('edition'));pr=project(ed)
    check(pr['ready'],'本版本还在输出素材，请稍后再试。')
    if export:
        key=body.get('id');kind=body.get('kind')
        check(type(key)is str and key in timeline(ed),'请选择一句对白或歌词。')
        check(kind in ('preview','patch','full'),'请选择预览、补丁或整片导出。')
    else:
        i=body.get('frame')
        check(type(i)is int and 0<=i<pr['frames'],'请检查所选帧。')
        check(body.get('mode')in ('mix','matte','plate'),'请选择画面模式。')
    return ed,validate(ed,body.get('edits',{}))
@lru_cache(maxsize=2)
def base_rgb(ed,f):
    w,h,n,_=props(ed)
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-ss',f'{f/60:.9f}','-i',str(output(ed,'plate')),
         '-an','-frames:v','1','-filter_threads','2','-vf','scale=iw:ih:in_color_matrix=bt709:in_range=tv:out_range=full:flags=bilinear+accurate_rnd+full_chroma_int',
         '-pix_fmt','rgb24','-f','rawvideo','-']
    return np.frombuffer(sp.check_output(cmd,timeout=30),'u1').reshape(h,w,3)
def checker(w,h):
    x=np.arange(w,dtype=np.uint16)//(w//60)
    y=np.arange(h,dtype=np.uint16)//(w//60)
    return np.repeat((((x[None,:]+y[:,None])%2)*33+108).astype('u1')[:,:,None],3,axis=2)
def over(under,image):
    alpha=image[:,:,3:4].astype(np.uint16)
    return ((image[:,:,:3]*alpha+under*(255-alpha)+127)//255).astype('u1')
class Viewer:
    def __init__(self):
        self.writer=None;self.spec=None
    def close(self):
        if self.writer:
            self.writer.reader.finish()
            self.writer.ctx.release()
            self.writer=None
        base_rgb.cache_clear();self.spec=None
    def update(self,ed,updates):
        if self.spec!=(ed,updates):
            self.spec=None
            apply(ed,updates);self.spec=(ed,updates)
    def still(self,body):
        ed,updates=prepare(body)
        w,h,n,_=props(ed)
        f=body['frame'];mode=body['mode']
        self.update(ed,updates)
        if mode=='plate':rgb=base_rgb(ed,f)
        else:
            if self.writer is None or self.writer.ed!=ed:
                if self.writer:self.close()
                self.writer=Typesetter(ed,output(ed,'plate'))
                self.spec=(ed,updates)
            try:
                buf=self.writer.frame(f)
                ink=np.frombuffer(buf,np.uint8).reshape(h,w,4)
            finally:
                # A luma pipe must not pin the file between requests.
                self.writer.reader.finish()
            rgb=over(checker(w,h)if mode=='matte'else base_rgb(ed,f),ink)
        success,png=cv2.imencode('.png',cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_PNG_COMPRESSION,1])
        assert success
        return png.tobytes()
