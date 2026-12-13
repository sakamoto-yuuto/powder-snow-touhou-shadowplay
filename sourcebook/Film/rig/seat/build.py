"""Y-only basis correction. Each panel, piping and flounce retains its source topology."""
import json,numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as R
from pose import source,setup,fk,meshes,skin,home
def ramp(a,b,v):
    t=np.clip((v-a)/(b-a),0,1)
    return t*t*(3-2*t)
def curve(z,knots):
    x,y=np.asarray(knots).T
    return PchipInterpolator(x,y)(np.clip(z,x[0],x[-1]))
def panels(name):
    return any(k in name for k in ['skirt','Skirt','flounce','petticoat','Crinoline','Petal rolled seam'])
def dress(p,root,name):
    if 'Inner skirt facing' in name:
        from facing import facing
        return facing(p,root)
    x,y,z=p.T
    forward=ramp(6.,-12.2,y)
    back=ramp(1.,16.,y)
    lower=ramp(99.,83.,z)
    # Smooth folds share a single spatial field including the narrow welts.
    X=x*(1+.076*ramp(99.,91.,z)*ramp(76.,87.,z)) + 2.1*forward*ramp(97.,71.,z)
    Y=y-forward*curve(z,[(64,21.3),(70,22.65),(75,21.55),(80,19.9),(84,16.8),(90,9.),(95,1.85),(98.7,0.)])
    Y+=back*curve(z,[(64,4.9),(70,1.8),(75,-1.5),(80,-2.45),(86,-1.8),(97,0.)])
    Z=z+forward*curve(z,[(64,1.6),(70,2.3),(75,3.9),(80,4.9),(84,5.1),(90,4.45),(95,2.3),(98.45,0.)])
    # The train spreads where it meets the seat, then falls off the two edges.
    edge=ramp(17.,26.,np.abs(x))*ramp(80,64,z)
    X+=np.sign(x)*3.9*edge
    yw=Y+root[1]
    zw=Z+root[2]
    support=ramp(10.,26.2,yw)
    fold=48.895+.164*(zw-38.5)+np.logaddexp(0,(zw-51.45)*1.35)/1.35
    Z+=support*np.maximum(0,fold-zw) - .076*np.maximum(0.,yw-63.55)**2
    return np.column_stack([X,Y,Z])
def export():
    d=source()
    root,basis,joints=setup(d)
    m=fk(d,basis)
    start=d['verts'].copy()
    changed=[]
    for name,sl,t in meshes(d,4):
        if not panels(name):continue
        d['verts'][sl]=dress(start[sl].astype('f8'),root,name)
        changed.append(name)
        p=skin(d,m,sl)
        print(name,sl.stop-sl.start,p.min(0).round(3),p.max(0).round(3))
    assert len(changed)==7,changed
    delta=d['verts']-start
    d['seat_delta']=delta
    d['seat_basis']=basis.astype('f4')
    d['seat_root']=root.astype('f4')
    d['seat_meshes']=np.array(changed)
    d['seat_quat_wxyz']=np.roll(R.from_matrix(basis[:,:3,:3]).as_quat(),1,axis=1).astype('f4')
    np.savez(home/'Y_seat.npz',**d)
    info={'root':root.tolist(),'joints':{k:v.tolist() for k,v in joints.items()},
          'quat_wxyz':{k:v.tolist() for k,v in zip(d['bone_names'],d['seat_quat_wxyz']) if abs(v[0]-1)>.0000001},
          'basis_local':{k:v.tolist() for k,v in zip(d['bone_names'],basis) if not np.allclose(v,np.eye(4))}}
    (home/'Y_seat.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    print('modified vertices',np.count_nonzero(np.max(abs(delta),axis=1)),flush=True)
if __name__=='__main__':export()
