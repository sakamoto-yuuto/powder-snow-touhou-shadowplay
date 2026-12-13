"""Render a single immutable draft. Inputs are an edition, cue ID and sparse changes, never file paths."""
from unit import *
from edit import prepare,apply,timeline,InputError,check
from ink import render
from assemble import dest,NAMES,compose,mux,audiofile,audiohash
from stitch import spans,splice
from types import SimpleNamespace
import argparse,tempfile,traceback
DELIVER=ASSETS/'Edits'
PREVIEWS=CACHE/'previews'
def clock(n):
    return f'{n//216000:02d}:{n//3600%60:02d}:{n//60%60:02d}:{n%60:02d}'
def srt_stamp(n):
    z=round(n*1000/60)
    return f'{z//3600000:02d}:{z//60000%60:02d}:{z//1000%60:02d},{z%1000:03d}'
def subtitles(ed,edits,a,b):
    # Copy cue timing from the same integer projection clock that produced the new pictures.
    rows=[]
    for k,c in timeline(ed).items():
        if c['start']>=b or c['end']<=a:continue
        z=c|edits.get(k,{})
        rows.append((max(a,c['start'])-a,min(b,c['end'])-a,z['ja'].replace('|','')+'\n'+z['zh']))
    edges=sorted({x for row in rows for x in row[:2]})
    result=[]
    for i,j in zip(edges,edges[1:]):
        texts=[z for s,e,z in rows if s<=i<e]
        if texts:result.append(str(len(result)+1)+'\n'+srt_stamp(i)+' --> '+srt_stamp(j)+'\n'+'\n'.join(texts)+'\n')
    return '\n'.join(result)
def baseline(ed):
    name=NAMES[ed]+'.mp4'
    for f in [dest(ed),ROOT/'out'/name]:
        if not f.is_file() or not dbfile(f).is_file():continue
        try:
            d=json.loads(dbfile(f).read_text('utf8'))
            if d['ink']!=json.loads(dbfile(output(ed,'type')).read_text('utf8'))['sha256']:continue
            if d['picture']!=json.loads(dbfile(output(ed,'plate')).read_text('utf8'))['sha256']:continue
            if d['width']!=props(ed)[0] or d['frames']!=props(ed)[2] or d['sha256']!=sha(f):continue
            return f
        except (KeyError,ValueError,FileNotFoundError):continue
    return None
def export(folder,body,report):
    ed,updates=prepare(body,True)
    apply(ed,updates)
    w,h,n,_=props(ed)
    cues=timeline(ed);k=body['id'];kind=body['kind']
    orig=output(ed,'type');picture=output(ed,'plate')
    source=output(ed,'sound');sound=audiofile(ed)
    check(picture.is_file()and orig.is_file()and source.is_file(),'缺少对应版本的源素材。')
    def progress(a,b,msg):
        report(a,msg)
        return lambda t:report(a+(b-a)*min(1,t),msg)
    def typeset(a,b,path,cb):
        render(SimpleNamespace(ed=ed,first=a,last=b,out=path,picture=picture,codec='animation',progress=cb))
    def metadata(a,b):
        info={'ed':ed,'cue':k if kind!='full'else 'all','fps':60,'start':a,'endExclusive':b,'timelineIn':clock(a),'timelineOutExclusive':clock(b),
              'width':w,'height':h,'frames':b-a,'source':{x:json.loads(dbfile(output(ed,x)).read_text('utf8'))['sha256']for x in ['plate','type','sound']}}
        write(folder/'timing.json',info)
        (folder/'Text.srt').write_text(subtitles(ed,updates,a,b),encoding='utf-8-sig',newline='\r\n')
    report(.01,'正在检查本次草稿和三轨素材')
    with tempfile.TemporaryDirectory(prefix='render-',dir=folder)as d:
        tmp=Path(d)
        if kind!='full':
            a,b=cues[k]['start'],cues[k]['end']
            if kind=='patch':
                out=folder/f'{ed}-{k}-{a:05d}-{b:05d}.mov'
                typeset(a,b,out,progress(.04,.96,'正在绘制本句透明字幕'))
                metadata(a,b)
                (folder/'位置.txt').write_text(f'{ed}  ·  {k}  ·  {w} × {h}  ·  60 帧每秒\n\n'
                 f'起点  {clock(a)}  第 {a} 帧（计入）\n末帧  {clock(b-1)}  第 {b-1} 帧（计入）\n右边界  {clock(b)}  第 {b} 帧（不计）\n长度  {b-a} 帧\n\n'
                 '按零起算，第一个画面是第 0 帧。MOV 含本区间的全部可见字幕和重叠歌词，无声音。\n'
                 '在 V2 字幕层切掉上述区间，将本文件原速放在起点。保留 V1 画面和 A1 声音。\n'
                 '素材为直通 Alpha，正常叠加。原字轨在替换区间内要停用，避免旧字叠印。\n'
                 'Text.srt 是本段单独的普通对白与歌词，起点归零，供核对。',encoding='utf-8-sig')
                journal('single type patch',ed,k,a,b,out)
                return '已导出本句透明 MOV、时间码和校对文本',None
            ink=tmp/'Preview.mov'
            typeset(a,b,ink,progress(.04,.45,'正在绘制这一句的字和动效'))
            video=tmp/'Preview.mp4'
            compose(picture,ink,a,b,video,ink_begin=a,preset='veryfast',crf=15,threads=4,progress=progress(.47,.88,'正在合成这一句的实际画面'))
            media=folder/'Preview.mp4'
            report(.91,'正在加入原声并核对时长')
            mux(video,source,media,k,a,b-a)
            return '本句动效预览已生成',media
        ranges=spans(n,[(cues[key]['start'],cues[key]['end'])for key in updates])
        total=sum(b-a for a,b in ranges)
        report(.022,'正在核对母带和可复用的镜头')
        if not sound.is_file():raise InputError('缺少成片用的原声音轨，请检查工程文件夹。')
        base=baseline(ed)
        original_gb=orig.stat().st_size/1e9
        need=round(3.2+original_gb*(1.11+min(1,total/n)*1.2)+(3.5 if w>1920 else 1.6)*2.4,1)
        if shutil.disk_usage(folder).free/1e9<need:raise InputError(f'整轨导出建议预留 {need} GB，可先导出单句透明补丁。')
        check(sha(orig)==json.loads(dbfile(orig).read_text('utf8'))['sha256'],'原始透明轨已经变更，请换回原件。')
        check(sha(picture)==json.loads(dbfile(picture).read_text('utf8'))['sha256'],'画面母带已经变更，需要重新检查字幕明暗。')
        type_out=folder/'02-Type.mov'
        video=tmp/'Print.mp4'
        final=folder/(NAMES[ed]+'-Edit.mp4')
        # A high-edit-coverage print is more economical as one pass.
        entirely_new=total>=n*.56 or len(ranges)>22
        new_ink=[];new_pix=[];inkproof=[];vidproof=[];processed=0
        if entirely_new:
            typeset(0,n,type_out,progress(.06,.47,'正在重绘整条字幕，保留三维净片'))
            base=None
        elif not ranges:
            report(.22,'当前没有改字，正在复制原始字幕')
            shutil.copyfile(orig,type_out)
        else:
            stop=.56 if base else .29
            for i,(a,b)in enumerate(ranges):
                label=f'正在更新第 {i+1} / {len(ranges)} 段  ·  {clock(a)}'
                s=.06+(stop-.06)*processed/total
                t=.06+(stop-.06)*(processed+b-a)/total
                u=s+.47*(t-s) if base else t
                title=tmp/f'Type{i:03d}.mov'
                typeset(a,b,title,progress(s,u,label))
                new_ink.append((a,b,title))
                if base:
                    pix=tmp/f'Print{i:03d}.mp4'
                    compose(picture,title,a,b,pix,ink_begin=a,threads=9 if w>1920 else 7,progress=progress(u,t,label))
                    new_pix.append((a,b,pix))
                processed+=b-a
            end=.76 if base else .47
            inkproof=splice(orig,new_ink,type_out,w,n,progress=progress(stop,end,'正在无损拼接新字轨'))
        if base:
            if new_pix:
                vidproof=splice(base,new_pix,video,w,n,progress=progress(.77,.91,'正在无损接回未修改的镜头'))
            else:video=base
        else:
            compose(picture,type_out,0,n,video,threads=9 if w>1920 else 7,progress=progress(.48,.91,'正在合成新字幕与现有画面'))
        report(.92,'正在原样封装声音')
        mux(video,sound,final,'校样 · '+ed)
        report(.96,'正在复核时码和写入校对文本')
        metadata(0,n)
        record(type_out,width=w,frames=n,changed=ranges,base=orig.name,pieces=inkproof)
        record(final,frames=n,width=w,ink=sha(type_out),audio=audiohash(final),changes=sorted(updates),pieces=vidproof,
               reusedVideoFrames=n-total if base else 0,rendered3dFrames=0)
        journal('edited full print',ed,folder,'new type frames',n if entirely_new else total,'new composite',total if base else n,'3D frames 0')
        return '已另存完整透明轨、合成影片和校对文本',final
def main(folder):
    folder=folder.resolve(strict=True)
    if folder.parent not in (DELIVER.resolve(),PREVIEWS.resolve()):raise InputError('工程输出目录无效。')
    def update(progress,note,state='working',media=None):
        record=dict(state=state,note=note,progress=round(max(0,min(1.,progress)),5),media=media.name if media else '',pid=os.getpid())
        try:write(folder/'progress.json',record)
        except PermissionError:
            # A transient noncritical progress report must never abort an encode.
            if state!='working':raise
    try:
        body=json.loads((folder/'edit.json').read_text('utf-8-sig'))
        note,media=export(folder,body,update)
        update(1.,note,'done',media)
    except Exception as e:
        why=str(e) if isinstance(e,InputError) else '导出中断，请查看本次文件夹里的运行记录。'
        if isinstance(e,OSError)and (e.errno==28 or 'free' in str(e)):why='磁盘可用空间不足，请先导出单句补丁。'
        update(0,why,'failed')
        traceback.print_exc()
        journal('export failed',folder,type(e).__name__)
        return 1
    return 0
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    sys.exit(main(p.parse_args().folder))
