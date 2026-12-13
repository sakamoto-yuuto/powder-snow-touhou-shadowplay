"""Read back the native geometric crystal, measure distance to the actual driven palm."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from interlock import bpy,np,BASE,emit,hands,mesh_eval,tree,json
from crystal import gem
def main():
    stage=Path(bpy.data.filepath).stem
    scene=bpy.context.scene
    pick=hands(scene)
    jewel=next(o for o in scene.objects if o.get('section')=='jewel')
    frames=np.load(BASE/'score'/(stage+'.npz'))['camera_jewel']
    co,tri,_=gem()
    dg=bpy.context.evaluated_depsgraph_get()
    report={};error=0.;hits=[]
    emit(stage,'verifying',jewel.name,'real world meshes')
    for role,a,b,rest,rest2 in [('Y',890,1052,980,1015),('R',3916,4079,3943,3967)]:
        table={};dist=[];near=[];closest=[]
        for k in range(a,b):
            if frames[k,12]<.003:continue
            scene.frame_set(k+1)
            act=mesh_eval([jewel],dg,table)
            check=frames[k,:3]+frames[k,12]*(co@frames[k,3:12].reshape(3,3))
            error=max(error,float(np.max(np.linalg.norm(act[0]-check,axis=1))))
            hand=mesh_eval(pick[role],dg,table)
            lo=np.linalg.norm(np.maximum(0.,np.maximum(act[2]-hand[3],hand[2]-act[3])))
            if lo>2.5:
                dist.append((k,'AABB',float(lo)))
                continue
            cast=tree(hand);ice=tree(act)
            pairs=cast.overlap(ice)
            if pairs:hits.append([role,k,len(pairs)])
            # Vertex-to-hand, including the crown and rims.
            d=0. if pairs else min(cast.find_nearest(pt)[3] for pt in act[0].tolist())
            dist.append((k,'mesh',float(d)));closest.append((d,k))
            if rest<=k<=rest2:near.append(d)
        minimum,index=min(closest)
        summary=dict(first=a,last=b-1,contact=[rest,rest2],frames=len(dist),minimum=minimum,when=index,rest=[min(near),max(near)],tests=dist)
        report[role]=summary
        emit(stage,role,len(dist),'frames nearest',round(minimum,5),'cm @',index,'held',np.array(summary['rest']).round(4).tolist(),'overlaps',len(hits))
    report.update(tag=stage,intersections=hits,native_projection_cm=error,method='AABB > 2.5 cm or triangle overlap plus crystal vertices to hand BVH in cm. Index starts at zero.')
    (BASE/'evidence'/(stage+'-jewel.json')).write_text(json.dumps(report,indent=1),'utf8')
    emit(stage,'Crystal pose error cm',error,'overlaps',len(hits))
    assert error<.001
    assert not hits,hits[:3]
if __name__=='__main__':main()
