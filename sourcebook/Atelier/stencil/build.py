"""Probe one Blender-native CC operator per unique TrialStage control topology."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import *
ARGS=sys.argv[sys.argv.index('--')+1:]
STORE=HERE/'data'
STORE.mkdir(exist_ok=True)
manifest=HERE/('pilot.json' if 'pilot' in ARGS else 'manifest.json')


def color(me,radius=3):
    faces=array(me.loops,'vertex_index').tolist()
    width=array(me.polygons,'loop_total')
    offset=np.cumsum(width).tolist()
    adj=[set([i]) for i in range(len(me.vertices))]
    begin=0
    for end in offset:
        corners=faces[begin:end]
        for i in corners:adj[i].update(corners)
        begin=end
    # A cofacial conflict radius of three covers bicubic CC stencils.
    # Unit probes and a separate arbitrary-coordinate check test this assumption.
    adjacent=[list(a) for a in adj]
    two=[set().union(*(adj[j] for j in nb)) for nb in adjacent]
    order=sorted(range(len(adj)),key=lambda i:-len(two[i]))
    used=[0]*len(adj)
    result=np.empty(len(adj),dtype='i4')
    for i in order:
        mask=0
        nearby=set().union(*(two[j] for j in adjacent[i]))
        if radius==4:
            nearby=set().union(*(two[j] for j in two[i]))
        for j in nearby:mask|=used[j]
        free=(mask+1)&~mask
        result[i]=free.bit_length()-1
        used[i]=free
    return result


def apply_csr(W,x):
    ptr,idx,w=W
    return np.add.reduceat(x[idx].astype('f8')*w[:,None],ptr[:-1],axis=0)


ROUNDING=8*np.finfo(np.float32).eps


def calculate(witness,sub,radius,normalize=True):
    raw=witness.data
    cfg=settings(sub)
    for attr,val in cfg.items():setattr(witness.modifiers[0],attr,val)
    n=len(raw.vertices)
    rows=n+len(raw.edges)+len(raw.polygons)
    colors=color(raw,radius)
    log('basis',n,rows,radius,int(colors.max())+1)
    dg=graph()
    def evaluate(v):
        raw.vertices.foreach_set('co',v.ravel())
        raw.update()
        bpy.context.view_layer.update()
        out=points(witness.evaluated_get(dg).data)
        assert len(out)==rows and np.isfinite(out).all()
        return out
    cloud=np.zeros((n,3),'f4')
    rr=[];cc=[];ww=[];quant_err=0.
    for k in range(int(colors.max())+1):
        chosen=np.flatnonzero(colors==k)
        cloud.fill(0)
        cloud[chosen,0]=1.
        cloud[chosen,1]=chosen%256
        cloud[chosen,2]=chosen//256
        xyz=evaluate(cloud)
        select=np.flatnonzero(xyz[:,0]!=0).astype('i4')
        hit=xyz[select]
        code=hit[:,1:]/hit[:,:1]
        nearest=np.rint(code).astype('i4')
        error=float(np.max(abs(code-nearest)))
        quant_err=max(quant_err,error)
        if error>.01:raise ValueError(('code collision',k,error))
        ids=nearest[:,0]+256*nearest[:,1]
        if not np.all(colors[ids]==k):raise ValueError(('color mismatch',k))
        rr.append(select)
        cc.append(ids)
        ww.append(hit[:,0].copy())
    r=np.concatenate(rr)
    c=np.concatenate(cc)
    w=np.concatenate(ww)
    perm=np.lexsort((c,r))
    counts=np.bincount(r,minlength=rows)
    assert counts.min()>0 and counts.max()<=65535
    ptr=np.empty(rows+1,dtype='i4')
    ptr[0]=0
    np.cumsum(counts,out=ptr[1:])
    result=(ptr,c[perm],w[perm])
    # Restore affine sums within ordinary fp32 roundoff. For unusual poles
    # preserve the measured response of Blender's actual limit evaluator.
    affine=np.add.reduceat(result[2].astype('f8'),ptr[:-1])
    bias=float(np.max(abs(affine-1)))
    if bias>2e-5:raise ValueError(('row sum',bias))
    rare=np.abs(affine-1)>ROUNDING
    if normalize:
        result[2][:]=(result[2]/np.repeat(np.where(rare,1.,affine),counts)).astype('f4')
    rng=np.random.default_rng(278164)
    cloud=rng.uniform(-1.,1.,(n,3)).astype('f4')
    random=apply_csr(result,cloud)-evaluate(cloud)
    err=float(abs(random).max())
    if err>2.e-5:raise ValueError(('random check',err))
    return result,dict(ncols=n,nrows=rows,nnz=int(ptr[-1]),max_row=int(counts.max()),
                       min_weight=float(w.min()),colors=int(colors.max())+1,radius=radius,
                       decode_error=quant_err,sum_error=bias,random_error=err,
                       retained_rows=int(rare.sum()))


def bake(ob,sub,dg,token):
    copy=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
    assert token==signature(copy,sub)
    obj=bpy.data.objects.new('Stencil.probe',copy)
    bpy.context.scene.collection.objects.link(obj)
    obj.modifiers.new('Isolated CC','SUBSURF')
    try:
        try:
            W,stats=calculate(obj,sub,3)
        except ValueError as issue:
            log('retry wider',ob.name,issue)
            W,stats=calculate(obj,sub,4)
        path=STORE/(token[:16]+('.pole.npz' if stats['retained_rows'] else '.npz'))
        ptr,idx,w=W
        if 'recheck' in ARGS:
            from read import load
            expected=load(ob.name)
            assert all(np.array_equal(x,y) for x,y in zip(expected,W)),ob.name
        else:
            partial=path.with_suffix('.part')
            with partial.open('wb') as stream:
                np.savez_compressed(stream,count=np.diff(ptr).astype('u2'),step=np.diff(idx,prepend=np.int32(0)),weights=w)
            partial.replace(path)
        stats.update(signature=token,file=path.relative_to(HERE).as_posix())
        log('baked',ob.name,stats['nnz'],stats['max_row'],stats['decode_error'],stats['random_error'])
        return stats
    finally:
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.meshes.remove(copy)
        graph()


def main():
    sc,mods=scene()
    dg=mode(mods,False)
    data={'objects':{},'skipped':{},'source':Path(bpy.data.filepath).name,
          'bytes':Path(bpy.data.filepath).stat().st_size,'blender':bpy.app.version_string}
    if 'resume' in ARGS and manifest.exists():data=json.loads(manifest.read_bytes())
    cache={entry['signature']:entry for entry in data['objects'].values() if (HERE/entry['file']).exists()
           and ('retained_rows' in entry or entry['sum_error']<=ROUNDING)}
    for ob,sub in mods.items():
        if 'pilot' in ARGS and ob.name not in ('Y.M.Puff.L','Y.Port.Yoke','Y.Hand.L','R.M.Lily.Bodice'):continue
        me=ob.evaluated_get(dg).data
        token=signature(me,sub)
        if token not in cache:
            try:cache[token]=bake(ob,sub,dg,token)
            except ValueError as err:
                data['skipped'][ob.name]=str(err)
                log('skip',ob.name,str(err))
                continue
        cache[token].setdefault('retained_rows',0)
        data['objects'][ob.name]=cache[token]
        data['skipped'].pop(ob.name,None)
    log('summary',len(data['objects']),len(cache),data['skipped'])
    if 'pilot' not in ARGS:assert len(data['objects'])==len(mods) and not data['skipped']
    if 'recheck' in ARGS:
        assert len(cache)==35 and len(mods)==64
        log('identical CSR controls and weights across',len(cache),'operators')
    else:
        tmp=manifest.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,indent=1),encoding='utf8')
        tmp.replace(manifest)

if __name__=='__main__':main()
