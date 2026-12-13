"""Lightweight relative-library overview. Individual sources stay fully editable."""
import bpy,os,time
from tracks import *
from verify import check_state
from bake import scene,setup_view,save_candidate,record,dump
def combine(dest,reports,digest):
    sc=scene('POWDER SNOW  /  Performers')
    active=[r for r in reports if r['frames']]
    sc['poses_sha256']=digest
    if active:
        first=min(r['visible'][0][0] for r in active)
        opening=[r for r in active if r['visible'][0][0]==first]
        centre=np.mean([r['mid'] for r in opening],axis=0)
        span=max(r['span']+2*np.linalg.norm(r['mid']-centre) for r in opening)
    else:first=0;centre=np.array([0,0,76.]);span=270
    tmp=dest/'Overview.new.blend'
    save_candidate(tmp)
    for r in active:
        loc=dest/r['file']
        with bpy.data.libraries.load(str(loc),link=True,relative=True) as (src,target):
            assert r['group'] in src.collections
            target.collections=[r['group']]
        col=target.collections[0]
        sc.collection.children.link(col)
        print('linked',loc,col.library.filepath,flush=True)
    for row in (ROOT/'cuts'/'film.txt').read_text('utf-8-sig').splitlines():
        if not row.strip():continue
        when,name,*_=row.split()
        sc.timeline_markers.new(name[:56],frame=round(float(when)*FPS))
    setup_view(sc,first,centre,span)
    tmp=dest/'Overview.new.blend'
    save_candidate(tmp)
    record(f'生成总览候选 {tmp}，链接 {len(active)} 套角色，下一步核对原生可见性。')
    bpy.ops.wm.open_mainfile(filepath=str(tmp),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert len(bpy.data.libraries)==len(active)
    assert all(lib.filepath.startswith('//') and not lib.is_missing for lib in bpy.data.libraries)
    appearance=np.zeros((len(active),END),bool)
    props=np.zeros_like(appearance)
    cases={0,END-1,first}
    objs=[]
    for j,r in enumerate(active):
        tag=r['name']
        for a,b in r['visible']:appearance[j,a:b+1]=True
        for a,b in r['mic']:props[j,a:b+1]=True
        a,b=r['visible'][0]
        cases.update([a,(a+b)//2,min(END-1,b+1)])
        if r['mic']:
            a,b=r['mic'][0]
            cases.update([a,min(END-1,b+1)])
        arm=bpy.data.objects[tag+'.Rig']
        mesh=list(arm.children)
        assert len(mesh)==r['mesh_count']
        objs.append((tag,arm,mesh,bpy.data.objects.get(tag+'.Mic')))
    for f in sorted(cases):
        sc.frame_set(f)
        for j,(tag,arm,mesh,mic) in enumerate(objs):
            check_state(tag,appearance[j,f],props[j,f],mesh,arm,mic)
            assert bool(mesh[0].visible_get())==bool(appearance[j,f]),(f,tag,'visibility mismatch')
            if mic:assert bool(mic.visible_get())==bool(props[j,f]),(f,tag,'mic visibility mismatch')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dst=dest/'Overview.blend';os.replace(tmp,dst)
    summary={'sha256':sha(dst),'poses_sha256':digest,'fps':FPS,'frame_start':0,'frame_end':END-1,
        'crosscheck':sorted(cases),'files':[{k:v for k,v in r.items() if k not in ('tracks','mid','span')} for r in reports]}
    dump(dest/'edition.json',summary)
    record(f'总览 {dst} 重开成功，{len(cases)} 帧抽查视图显隐，{len(active)} 个本地相对链接。清单 {dest/"edition.json"}。')
