"""Local test harness for the MIT quad-retopology tools. Read the production heads only."""
from pathlib import Path
import sys, math, json, datetime
import bpy,bmesh,numpy as np
base=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(base/'quad-retopology'/'scripts'))
import blender_io as bio,retopo_loops as loops,retopo_metrics as metrics,retopo_optimize as opt,retopo_views as views
from mathutils.bvhtree import BVHTree
run=sys.argv[sys.argv.index('--')+1:]
qa=base/'retopo_work'/'qa'/run[0]
qa.mkdir(parents=True,exist_ok=True)
def record(text):
 print(text,flush=True)
 with (base.parents[1]/'HANDOFF.md').open('a',encoding='utf-8') as fh:
  fh.write(datetime.datetime.now().astimezone().isoformat()+' '+str(qa)+' '+text+'\n')
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(base.parents[1]/'Powder Snow.blend'), link=False) as (db,subset):
 subset.meshes=[nm for nm in db.meshes if 'orbital cavities' in nm]
assert len(subset.meshes)==2
summary={}
def groups(o,idrows):
 for key,ids in idrows.items():
  bio.set_vertex_group(o,key,list(map(int,ids)))
def assess(o,model,kind,role,k):
 p=str(qa/(role+'_'+kind))
 rep=loops.run(o.name,groups=['LOOP_*'],borders=True,out=p+'-loops')
 assert rep['passed'] and len(rep['borders'])==2,rep['problems']
 r=metrics.run(o.name,model.name,out=p,subd=1,samples=23000,qa_object=True)
 b=bmesh.new();b.from_mesh(o.data);b.faces.ensure_lookup_table()
 tree=BVHTree.FromBMesh(b)
 count=sum(1 for a,c in tree.overlap(tree) if a<c and not set(b.faces[a].verts)&set(b.faces[c].verts))
 b.free()
 q=r['quads']['regular'];e=r['edge_flow']
 out=dict(faces=r['topology']['faces'],ring=k,bands=12,aspect=q['aspect_p95'],spacing=e['spacing_ratio_p95'],hf=e['hf_residual_p95_deg'],overlaps=count,
          subd=r['surface_subd'].get('forward_vertices'),failed=[v['gate'] for v in r['gates'] if v['pass'] is False])
 if o != model:
  proj=bio.SurfaceProjector(model);V,F,_=bio.object_arrays(o,evaluated=False)
  centers=np.array([V[f].mean(axis=0) for f in F])
  _,ds,_=proj.nearest(np.vstack((V,centers)))
  out.update(p95_mm=float(np.percentile(ds*10,95)),max_mm=float(max(ds*10)))
 if count:raise AssertionError((o.name,'self-intersections',count))
 summary[o.name]=out
 record(f"{o.name} faces={out['faces']}, ratio95={out['aspect']:.2f}, hf95={out['hf']:.3f}, self={count}, failed={len(out['failed'])}")
 (qa/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False,default=float),encoding='utf-8')
for me in sorted(subset.meshes,key=lambda m:m.name,reverse=True):
 role=me.name.split()[0]
 ob=bpy.data.objects.new(role+'_Head',me)
 bpy.context.collection.objects.link(ob)
 n=sum(1 for p in me.polygons if len(p.vertices)==3)//2
 count=len(me.vertices)
 start=count-2*(40*n+1)
 assert start>28000 and 150<n<340,(me.name,start,count,n)
 def row(side,i):
  return np.arange(n)+start+side*(40*n+1)+i*n
 for side,letter in enumerate('LR'):
  groups(ob,{'LOOP_'+letter+'_'+name:row(side,i) for i,name in [(31,'Rim'),(29,'Support'),(24,'Socket')]})
 report=loops.run(ob.name,groups=['LOOP_*'],borders=True,out=str(qa/(role+'_head_loops')))
 assert report['passed'] and not report['borders']
 record(f"{role} 完整头雕 {len(report['groups'])} 环，每圈 {n} 边，追环通过。")
 for group in ob.vertex_groups:
  assert report['groups'][group.name]['size']==n
 raw=np.array([[me.vertices[int(a)].co[:] for a in row(0,i)] for i in range(19,32)])
 offset=(raw[-1].min(axis=0)+raw[-1].max(axis=0))/2
 raw-=offset
 top=raw[-1]
 loc1,loc2=np.argmin(top[:,0]),np.argmax(top[:,0])
 assert loc1!=loc2
 def band(key,arr):
  m=arr.shape[1]
  f=[]
  for j in range(12):
   for i in range(m):
    a=j*m+i;c=j*m+(i+1)%m;f.append((a,c,c+m,a+m))
  o=bio.create_mesh_object(role+'_'+key,arr.reshape(-1,3),f)
  groups(o,{'LOOP_Rim':range(12*m,13*m),'LOOP_Support':range(10*m,11*m),'LOOP_Socket':range(5*m,6*m),'LOCK':list(range(m))+list(range(12*m,13*m)),
            'RG_Lids':range(m,12*m)})
  return o
 model=band('Original',raw)
 assess(model,model,'Original',role,n)
 def resample(row,a,c,number):
  xyz=row[np.arange(a,c+(n if c<=a else 0)+1)%n]
  distances=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xyz,axis=0),axis=1))]
  assert np.all(np.diff(distances)>0)
  d=np.arange(number)*distances[-1]/number
  return np.column_stack([np.interp(d,distances,coord) for coord in xyz.T])
 k={'it01':128,'it02':116,'it03':144,'it05':150}.get(run[0],152)
 V=np.array([np.vstack((resample(x,loc2,loc1,k//2),resample(x,loc1,loc2,k//2))) for x in raw])
 uniform=band('Uniform',V)
 assess(uniform,model,'Uniform',role,k)
 if run[0]!='it01':
  # Equalise the two *directions* of the quad grid. Slide on each
  # original closed contour first. The lid itself remains the reference.
  paths=[np.vstack((row[loc2:],row[:loc2+1])) for row in raw]
  arc=np.array([np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))] for path in paths])
  circum=arc[:,-1:]
  topdist=arc[:,(loc1-loc2)%n,None]
  D=np.arange(k)[None,:]/k
  S=np.minimum(D*2,1)*topdist+np.maximum(0,D*2-1)*(circum-topdist)
  for step in range(150 if run[0]=='it02' else (650 if run[0]=='it05' else 330)):
   T=np.roll(V,-1,1)-np.roll(V,1,1)
   T/=np.linalg.norm(T,axis=2)[:,:,None]
   jump=V[1:]-V[:-1]
   dr=np.sum((T[1:]+T[:-1])*.5*jump,axis=2)
   delta=np.r_[dr,np.zeros((1,k))]-np.r_[np.zeros((1,k)),dr]
   # Redistribute where a perpendicular would collapse adjacent edges.
   dif=np.roll(S,-1,1)-S
   dif[:,-1:]+=circum
   delta+=(.24 if run[0]=='it02' else (.109 if run[0]=='it05' else .287))*(dif-np.roll(dif,1,1))
   delta[-1]=0
   assert dif.min()>0, (step,dif.min())
   S+=.165*np.clip(delta,-.24*np.roll(dif,1,1),.24*dif)
   for rowno in range(len(V)-1):
    for c in range(3):V[rowno,:,c]=np.interp(S[rowno]%circum[rowno,0],arc[rowno],paths[rowno][:,c])
  if run[0]!='it02':
   # The four angular points on the outer seam must be sampled exactly.
   for corner in (0,52,n//2,n//2+52):
    ar=arc[0,(corner-loc2)%n]
    diff=(ar-S[0]+.5*circum[0,0])%circum[0,0]-.5*circum[0,0]
    at=np.argmin(abs(diff));offset=diff[at]
    index=np.minimum(abs(np.arange(k)-at),k-abs(np.arange(k)-at))
    S[0]+=offset*np.exp(-(index/3.1)**2)
   for c in range(3):V[0,:,c]=np.interp(S[0]%circum[0,0],arc[0],paths[0][:,c])
 fair=band('Fair',V)
 opt.run(fair.name,model.name,iters=20 if run[0]=='it01' else (42 if run[0]=='it05' else 32),label='eye',regions=['RG_Lids'],boundary='pin',weights=None if run[0]=='it01' else ({'quad':1.45,'curve':.91,'spacing':.435} if run[0]=='it05' else {'quad':1.05,'curve':.96,'spacing':.52}),log=str(qa/(role+'_sliding.json')))
 assess(fair,model,'Fair',role,k)
 for o in [ob,model,uniform,fair]:
  o.hide_set(True)
 if 'wire' in run:
  for o in [model,fair]:
   views.run(o.name,str(qa/o.name),views=['front'],modes=['wire','subd','heat:flow_hf_deg'],res=1040,wire_scale=.073)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(qa/'Study.blend'),compress=True)
record('完成测试，Study.blend 和 summary.json 已写入。')
