from inspect_rig import *
import hashlib,json
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
v=data('edition/poses');o=data('out/previousHD/poses')
before=data('pad/fold/B');book=data('pad/leaves/fan')
old=data('pad/fold/sheet');sheet=data('pad/leaves/sheet')
res={'current':sha(root/'edition/poses.npz'),'previous':sha(root/'out/previousHD/poses.npz'),'shots':{}}
assert res['current']=='36632d763f71573885d47abf60c1fd8d12a87e6d6780939a780e971bffc85631'
for row in json.loads((here/'verified.json').read_text('utf8')):
    path=here/row['file']
    assert sha(path)==row['sha256']
    a,b=row['inclusive_first'],row['exclusive_end']
    obs=res['shots'][path.name]={}
    for w in row['actors']:
        left=np.searchsorted(o[w+'_f'],range(a,b));right=np.searchsorted(v[w+'_f'],range(a,b))
        diff={}
        for attr in ('f','q','l','world','cam','mic','voice','seat'):
            k=w+'_'+attr
            m=o[k][left];n=v[k][right]
            diff[attr]=float(np.max(np.abs(m-n)))
        obs[w]=diff
        print(path.name,w,diff)
        if w!='W':assert max(diff.values())==0.
        if w=='W':
            def pixels(roll,props,i,f):
                p=Pose('W',roll['W_q'][i],roll['W_l'][i])
                m=roll['W_cam'][i].astype(float)@roll['W_world'][i]
                q=np.einsum('ijk,ik->ij',p.skin[:,:3,:3],p.r.h)+p.skin[:,:3,3]
                pts=np.stack([*q[[8,9,15,16,27,28,29,30,31,32,43,44,45,46,47,48]],props['pen'][f,:3,3],props['paper'][f,:3,3]])
                t=pts@m[:,:3].T+m[:,3]
                return t[:,:2]/t[:,3:]*[960,-540]+[960,540]
            err=np.stack([np.linalg.norm(pixels(o,before,l,f)-pixels(v,book,r,f),axis=1) for f,l,r in zip(range(a,b),left,right)])
            obs['projection_px']={'hands_max':float(err[:,:-2].max()),'nib_max':float(err[:,-2].max()),'page_max':float(err[:,-1].max())}
            print(obs['projection_px'])
            for k in ['pen','paper','ink_end','show_pen','show_paper']:
                print('W',k,np.mean(before[k][a:b]==book[k][a:b]),np.max(np.abs(before[k][a:b].astype(float)-book[k][a:b])))
            print('edges',sheet['edges'],'mature ink',book['ink_end'][3604],before['ink_end'][3604])
            def triangles(s,n):return s['verts'][s['tris'][:n]]
            x,y=triangles(old,before['ink_end'][3604]),triangles(sheet,book['ink_end'][3604])
            print('ink same?',x.shape,y.shape,np.array_equal(x,y))
            obs['ink_mesh_equal']=bool(np.array_equal(x,y))
for f in [3763,3780,3793,3794,3830,3878,3879,3925,3945,3978,3996,4018,4035,4048,4072,4280,4296,4297,4346,4390,4400,4446]:
 i=np.searchsorted(v['W_f'],f)
 assert v['W_f'][i]==f
 m=v['W_cam'][i]
 p=Pose('W',v['W_q'][i],v['W_l'][i])
 pts=np.stack([p.pt(k) for k in [5,8,9,15,16]]+[book['pen'][f,:3,3]])
 d=pts@m[:,:3].T+m[:,3]
 print(f,'leaf',book['leaf'][f],'draw',book['ink_end'][f],'pen',book['show_pen'][f],'ortho',m[3,3]==1.,'head L_el L_wr R_el R_wr tip',np.round(d[:,:2]/d[:,3:]*[960,-540]+[960,540]).astype(int).tolist())
(here/'old-vs-four.json').write_text(json.dumps(res,indent=2),'utf8')
