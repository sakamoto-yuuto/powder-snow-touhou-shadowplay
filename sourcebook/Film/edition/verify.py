"""Independently reopen editable actions and validate their stage transforms, visibility and skinning."""
import bpy
from tracks import *
def take_bag(obj):
    ad=obj.animation_data
    if ad is None or ad.action is None:return {}
    strip=ad.action.layers[0].strips[0]
    return {(c.data_path,c.array_index):c for c in strip.channelbag(ad.action_slot).fcurves}
def sample_curve(fc,f):
    kp=fc.keyframe_points
    co=np.empty((len(kp),2),'f4');kp.foreach_get('co',co.ravel())
    mode=np.empty(len(kp),'i4');kp.foreach_get('interpolation',mode)
    assert np.all((mode==0)|(mode==1)) and np.all(np.diff(co[:,0])>0)
    i=np.searchsorted(co[:,0],f,'right')-1
    i=np.clip(i,0,len(kp)-1)
    return np.where(mode[i]==0,co[i,1],np.interp(f,co[:,0],co[:,1]))
def read(bag,obj,path,f):
    raw=np.asarray(getattr(obj,path))
    key=obj.path_from_id(path) if hasattr(obj,'bone') else path
    if (key,0) not in bag:return np.tile(raw,(len(f),1))
    return np.stack([sample_curve(bag[key,j],f) for j in range(len(raw))],1)
def read_transform(ob,f):
    bag=take_bag(ob)
    p=read(bag,ob,'location',f)
    q=read(bag,ob,'rotation_quaternion',f)
    sc=read(bag,ob,'scale',f)
    m=np.tile(np.eye(4),(len(f),1,1))
    m[:,:3,3]=p;m[:,:3,:3]=qmat(q)*sc[:,None]
    return m
def trajectory(obj,f,stop=None):
    m=np.tile(np.eye(4),(len(f),1,1))
    while obj and obj!=stop:
        m=read_transform(obj,f)@m
        obj=obj.parent
    return m
def ver_vis(ob,f):
    bag=take_bag(ob)
    t=np.arange(END)
    expected=np.ones(END,bool);expected[f]=False
    for key in ('hide_render','hide_viewport'):
        v=sample_curve(bag[key,0],t)
        assert np.array_equal(v.astype(bool),expected),(key,ob.name)
def xform(mat,verts):return verts@mat[:3,:3].T+mat[:3,3]
def select_geometry(src,tag):
    # Sample every mesh. Extra samples cover seat panels, fingertips and the silhouette.
    with np.load(src['geo'],allow_pickle=False) as z:
        spec=[];ids=[]; n=0
        offsets=z['vert_offsets'] if tag!='T' else [0,len(z['verts'])]
        seat=set(z['seat_meshes']) if tag=='S' else set()
        for name,a,b in zip(src['meshes'],offsets,offsets[1:]):
            k=min(int(b-a),1024 if name in seat or tag=='T' else 27)
            j=np.linspace(0,int(b-a)-1,k).astype('i')
            spec.append((name,a,b,j))
            ids.extend(j+a)
            if name in seat:
                key=bpy.data.objects[name].data.shape_keys.key_blocks['Piano • Seat']
                assert key.name=='Piano • Seat'
                n+=1
        assert n==(7 if tag=='S' else 0)
        return spec,z['verts'][ids],z['ids'][ids],z['weights'][ids],z['seat_delta'][ids] if tag=='S' else None
def original(d,src,i,geo):
    R=src['rest'].astype(float)
    local=np.tile(np.eye(4),(58,1,1));local[:,:3,:3]=qmat(d['q'][i])
    local[0,:3,3]=d['l'][i]
    P=R@local@np.linalg.inv(R)
    for j,k in enumerate(src['parents']):
        if k>=0:P[j]=P[k]@P[j]
    spec,v,ix,w,delta=geo
    if delta is not None:v=v-delta*(1-d['seat'][i])
    p=np.zeros_like(v,dtype='f8')
    for r in range(4):
        M=P[ix[:,r]]
        p+=w[:,r,None]*(np.einsum('ijk,ik->ij',M[:,:3,:3],v)+M[:,:3,3])
    return xform(d['world'][i],p),P@R
def check_state(tag,visible,used,mesh,arm,mic):
    for ob in [*mesh,arm]:
        if (bool(ob.hide_viewport)!=not_visible(visible) or bool(ob.hide_render)!=not_visible(visible)):
            raise AssertionError((tag,ob.name,'visibility',visible,ob.hide_render,ob.hide_viewport))
    if mic:
        assert bool(mic.hide_viewport)==not_visible(used) and bool(mic.hide_render)==not_visible(used)
def not_visible(v):return not bool(v)
def single(path,tag,d,src,report):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert sc.frame_start==0 and sc.frame_end==END-1 and sc.render.fps==FPS
    assert not bpy.data.libraries
    arm=bpy.data.objects[tag+'.Rig'];mesh=list(arm.children);mic=bpy.data.objects.get(tag+'.Mic')
    assert len(mesh)==len(src['meshes'])
    f=d['f'];m=d['show']
    ver_vis(arm,f);ver_vis(mesh[0],f)
    assert all(o.animation_data.action==mesh[0].animation_data.action for o in mesh)
    if mic:ver_vis(mic,f[m])
    assert bool(mic)==bool(m.any())
    bag=take_bag(arm)
    qerr=0.
    for j,n in enumerate(src['bone_names']):
        bone=arm.pose.bones[n]
        q=read(bag,bone,'rotation_quaternion',f)
        qerr=max(qerr,float(distance(d['q'][:,j],q,True).max()))
    pe=float(distance(d['l'],read(bag,arm.pose.bones['root'],'location',f)).max())
    world=trajectory(arm.parent,f)
    we=float(np.max(np.abs(world-d['world'])))
    me=float(np.max(np.abs(trajectory(mic.parent,f[m],arm.parent)-d['mic'][m]))) if mic else 0.
    print('action errors',tag,qerr,pe,we,me,flush=True)
    assert qerr<TOL['bone']+1.e-6 and pe<TOL['position']+1.e-4
    assert we<.003 and me<.003,(tag,we,me)
    geo=select_geometry(src,tag)
    tested=set(np.linspace(0,len(f)-1,min(len(f),9)).round().astype('i').tolist())
    if mic:
        idx=np.flatnonzero(m)
        tested.update([int(idx[0]),int(idx[-1])])
    if tag=='T' and len(f)>83:tested.add(83)
    seat_error=0.
    if tag=='S':
        keys=[o.data.shape_keys for o in mesh if o.data.shape_keys and 'Piano • Seat' in o.data.shape_keys.key_blocks]
        assert len(keys)==7
        for key in keys:
            path=key.key_blocks['Piano • Seat'].path_from_id('value')
            pred=sample_curve(take_bag(key)[path,0],f)
            seat_error=max(seat_error,float(np.max(abs(pred-d['seat']))))
        assert seat_error<TOL['seat']+1.e-6
        for amount in (.0,.24,.5,.77,1.):tested.add(int(np.argmin(abs(d['seat']-amount))))
    tested=sorted(tested)
    absent=np.setdiff1d(np.arange(END),f)
    hidden=absent[np.linspace(0,len(absent)-1,min(len(absent),3)).astype('i')].tolist()
    for t in hidden:
        sc.frame_set(t)
        check_state(tag,False,False,mesh,arm,mic)
    mx=bone_error=mic_error=0.
    for i in tested:
        sc.frame_set(int(f[i]));dg=bpy.context.evaluated_depsgraph_get()
        check_state(tag,True,m[i],mesh,arm,mic)
        exact,mat=original(d,src,i,geo)
        chunks=[]
        for name,a,b,j in geo[0]:
            o=bpy.data.objects[name].evaluated_get(dg)
            p=np.empty((b-a,3),'f4');o.data.vertices.foreach_get('co',p.ravel())
            chunks.append(xform(np.array(o.matrix_world),p[j]))
        observed=np.concatenate(chunks)
        mx=max(mx,float(np.linalg.norm(exact-observed,axis=1).max()))
        eo=arm.evaluated_get(dg)
        pred=np.array([eo.pose.bones[n].matrix for n in src['bone_names']])
        bone_error=max(bone_error,float(np.linalg.norm((pred-mat)[:,:3,3],axis=1).max()))
        if m[i]:
            pts=np.array([[0,0,10.95],[0,0,-8.6],[0,0,0]])
            actual=xform(np.array(mic.evaluated_get(dg).matrix_world),pts)
            desired=xform(d['world'][i]@d['mic'][i],pts)
            mic_error=max(mic_error,float(np.linalg.norm(actual-desired,axis=1).max()))
    print('geometry errors',tag,mx,bone_error,mic_error,flush=True)
    assert mx<.15 and bone_error<.10 and mic_error<.03,(tag,mx,bone_error,mic_error)
    return dict(seat_error=seat_error,sampled_frames=len(tested),absent_samples=len(hidden),vertices_per_frame=len(geo[1]),bone_rad=qerr,
        root_cm=pe,world_element=we,mic_element=me,skin_cm=mx,joint_cm=bone_error,mic_cm=mic_error)
