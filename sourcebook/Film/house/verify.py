"""Test the NPZ contract, mask routing, and actual depth occlusion on the preview rig."""
from proof import *
import hashlib

mesh=load('house/theatre.npz')
v,t,a,i=map(mesh.get,('verts','tris','value','part'))
assert v.shape==(len(v),3) and t.shape==(len(t),3)
assert a.shape==i.shape==(len(v),)
assert t.dtype=='u4' and v.dtype==a.dtype=='f4' and i.dtype=='i4'
assert np.isfinite(v).all() and np.all((0<=a)&(a<=1))
assert np.array_equal(np.unique(i),np.arange(16))
assert mesh['uv'].shape==(len(v),2) and (mesh['uv']==-1).all()
assert np.array_equal(mesh['inverse'],1-a)
assert t.max()<len(v)
for value in i,a:
    assert (value[t]==value[t[:,0:1]]).all()
tri=v[t]
area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
assert area.min()>.001
chairs=abs(v[(i>=8)&(i<=13),0]).min()
aisle=abs(v[(i>=7)&(i<=13),0]).min()
assert aisle>100 and chairs>110
assert abs(v[(i==2)|(i==3),0]).min()>415
assert v[(i==5)|(i==6),2].min()>415
# Also reject long triangles intersecting either playable volume.
for lo,hi in [([-370,-145,1],[280,225,245]),([-100,-1570,-25],[100,-410,190])]:
    assert not ((tri.max(axis=1)>=lo).all(1)&(tri.min(axis=1)<=hi).all(1)).any()
ranges=mesh['ranges']
assert ranges.shape==(16,3) and mesh['names'].shape==(16,)
stats=dict(sha256=hashlib.sha256((here/'theatre.npz').read_bytes()).hexdigest(),
    verts=len(v),triangles=len(t),min_area_cm2=float(area.min()),
    aisle_cm=float(aisle*2),chairs_cm=float(chairs*2),
    inks=np.unique(a).round(2).astype(float).round(2).tolist(),layers=[],actors={})
dev=GPU(864,486,4)
stats['renderer']=dev.ctx.info['GL_RENDERER']
# The extra blue component is only a sample counter, emitted by skinned geometry.
frag=source('mesh.frag')
new=frag.replace('frag=vec4(q,code.x/32.,0.,1.);','frag=vec4(q,code.x/32.,1.,1.);')
assert new!=frag
dev.person=dev.ctx.program(vertex_shader=source('mesh.vert'),fragment_shader=new)
def result():
    dev.end('check')
    return dev.target('check')[1].read(components=4,alignment=1)
def component(buf,n):
    return float(np.frombuffer(buf,'u1')[n::4].sum())/255.
def draw(c,mask=0,first=0,count=-1):
    dev.begin();dev.objdraw('theatre',c,127.,hide=int(mask),first=int(first),count=int(count))
    return result()
c=camera((0,-470,180),az=-8,el=-17,width=3150,dist=3650,far=8000)
assert component(draw(c,65535),3)==0.
for x,(k,n,j) in enumerate(ranges):
    assert k==x
    n1,j1=ranges[x+1,1:] if x<15 else (len(v),len(t))
    assert (i[n:n1]==k).all() and t[j:j1].min()>=n and t[j:j1].max()<n1
    bypart=draw(c,65535^(1<<int(k)))
    bytri=draw(c,first=j,count=j1-j)
    coverage=component(bypart,3)
    assert bypart==bytri and coverage>10,(k,coverage)
    stats['layers'].append(dict(part=x,name=str(mesh['names'][x]),first=int(j),count=int(j1-j),
        pixels=round(coverage,2),mask_same_as_range=True))
print('All 16 hard.vert masks match byte-for-byte. Full hide empty.')
for name in ('hall','reverse','vacant','crane','oculus','glance','bare','stalls','balcony'):
    target,az,el,width,dist,hide,cast=shots[name]
    c=camera(target,az=az,el=el,width=width,dist=dist)
    stats['actors'][name]={}
    total=0.
    for who in cast:
        if who=='p':continue
        dev.begin()
        actors_at(dev,who,c)
        isolated=component(result(),2)
        total+=isolated
        assert isolated>50
        dev.begin()
        dev.objdraw('theatre',c,127.,hide=mask(hide))
        actors_at(dev,who+('p' if 'p' in cast else ''),c)
        covered=component(result(),2)
        stats['actors'][name][who]=round(covered/isolated,6)
    if total>0:
        dev.begin()
        dev.objdraw('theatre',c,127.,hide=mask(hide))
        actors_at(dev,cast,c)
        together=component(result(),2)
        stats['actors'][name]['all']=round(together/total,6)
    print(name,stats['actors'][name])
assert dev.ctx.error=='GL_NO_ERROR'
assert all(ratio>.99 for shot in ('hall','reverse','vacant','crane','oculus','glance')
           for ratio in stats['actors'][shot].values())
print('Validated bounds, empty stage, aisle, shader layers, actor masks and camera data.')
(here/'verification.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
