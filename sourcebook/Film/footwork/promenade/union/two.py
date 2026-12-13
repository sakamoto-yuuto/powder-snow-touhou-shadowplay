"""Bypass the timeline generator: only the two airborne ankle curves and the weight trajectory change."""
import sys
from pathlib import Path
FOLDER=Path(__file__).resolve().parent
sys.path.insert(0,str(FOLDER.parent))
from archive import *
if Path(sys.argv[0]).name=='mainline.py':sys.path.insert(0,str(FILM/'look'))
from measure import *
A=round(297.3*60);B=round(299.65*60)+1
S=slice(A,B)
U=T[S]
events=[(297.81,298.28),(298.74,299.18)]
def release():
    return dict(np.load(HERE/'Y.npz',allow_pickle=False))
def pulse(a,t,b):
    x=np.where(U<t,(U-t)/(t-a),(U-t)/(b-t))
    return (1.-np.clip(x,-1.,1.)**2)**3
def patch(lift=1.548,damp=.656,weight=1.):
    base=release()
    m={k:v.copy() for k,v in base.items()}
    pos=m['loc'][S];feet=m['ankle_world_cm'][S]
    W=m['world'][S,:3,:3].astype(float)
    sway=-1.16*pulse(297.405,297.802,298.439)+.553*pulse(298.30,298.677,299.16)
    sway-=.53*pulse(297.85,298.138,298.417)
    sway+=.282*pulse(298.705,299.071,299.379)
    # Pressure changes in the line of travel. Both superior iliac spines remain linked to the sung phrase.
    delta=np.zeros((len(U),3))
    delta[:,0]=weight*sway
    delta[:,1]=-.208*pulse(297.485,297.803,298.377)-.168*pulse(298.445,298.785,299.25)
    delta[:,2]=-damp*(pulse(298.112,298.36,298.692)+.936*pulse(298.978,299.247,299.591))
    delta[:,2]-=.138*pulse(297.45,297.728,297.98)
    delta[:,2]-=.456*pulse(298.435,298.728,298.941)
    pos+=mv(tr(W),delta)
    for j,(a,b) in enumerate(events):
        f=np.clip((U-a)/(b-a),0.,1.)
        phase=f+.013*np.sin(np.pi*f)
        arc=np.sin(np.pi*phase)**2.02
        feet[:,j,2]+=lift*arc*(1.-j*.045)
        # Heel draws slightly towards the audience only after toe release.
        feet[:,j,:2]-=W[:,:2,1]*((.48-.22*j)*arc**2*ramp(arc,.116,.42))[:,None]
    changed=np.zeros(N,bool)
    changed[S]=(norm(delta)>1e-7)|(norm(feet-base['ankle_world_cm'][S]).max(1)>1e-7)
    anchor_blend('Y',m,changed)
    return m
def analyze(m):
    a=fk('Y',m);r=rig('Y');beg=A-3;end=B+2
    ranges['Y']=[(beg/60,end/60)];strikes=safecontacts(a)
    shoe=shoes('Y');contact=[];allz=[]
    for j,k in enumerate((12,19)):
        v=shoe[j]['hull'];mat=a.m[k][beg:end]
        foot=a.h[k][beg:end]
        height=mat[:,2]@v.T+foot[:,2,None]
        z=height.min(1)
        low=v[height.argmin(1)]
        vxy=norm((mv(np.diff(mat,axis=0),.5*(low[1:]+low[:-1]))+np.diff(foot,axis=0))[:,:2])*60
        in_contact=(z[:-1]<.25)&(z[1:]<.25)
        contact.append(float(vxy[in_contact].max()));allz.append(z)
    floor=np.stack(allz,axis=1)
    root=a.h[1][S];rel=root[:,:2]-root[:1,:2]
    q=m['q'][beg:end].astype(float)
    speed=2*np.rad2deg(np.arccos(np.clip(dot(q[:-1],q[1:])/norm(q[:-1])/norm(q[1:]),-1.,1.)))*60.
    errors=norm(np.stack([a.h[12][S],a.h[19][S]],axis=1)-m['ankle_world_cm'][S])
    out=dict(shoe_overlaps=strikes,sole_error_cm=float(abs(floor.min(1)).max()),ankle_error_cm=float(errors.max()),loaded_speed_cm_s=max(contact),joint_speed=float(speed.max()),root_peak_speed_cm_s=float(norm(np.gradient(root,axis=0)*60).max()),root_peak_accel_cm_s2=float(norm(np.diff(root,n=2,axis=0)*3600).max()),steps=[])
    for j,(u,v) in enumerate(events):
        fl=(U>=u)&(U<=v)
        f=np.flatnonzero(fl);k=12 if j==0 else 19
        t,s=(10,11) if j==0 else (17,18)
        kneeflex=np.rad2deg(np.arccos(np.clip(dot(unit(a.h[k][S]-a.h[s][S]),unit(a.h[s][S]-a.h[t][S])),-1.,1.)))
        amp=a.h[k][S][:,2]-a.h[k][A,2]
        landing=(U>=v)&(U<v+.145)
        down=float(root[fl,2].max()-root[landing,2].min())
        entry=int(np.argmin(abs(U-u)))
        out['steps'].append(dict(side='LR'[j],launch=u,land=v,lift_cm=float(amp[fl].max()),clearance_cm=float(floor[A-beg:B-beg,j][fl].max()),root_drop_cm=down,knee_swing_deg=float(kneeflex[fl].max()),peak_knee_load_deg=float(kneeflex[landing].max()),support_side_offset_cm=float(root[entry,0]-a.h[19 if j==0 else 12][S][entry,0]),vertical_travel_cm=float(np.ptp(root[fl,2]))))
    return out
def stage():
    log(f'PID {os.getpid()} python union/two.py，原动作与候选的踝弧、膝角、负重、足部刚体接触和全身加速度。')
    versions={'base':release(),'lean':patch(1.38,.54,.78),'breath':patch(),'accent':patch(1.88,.75,1.18)}
    results={}
    for name,m in versions.items():
        report=analyze(m)
        results[name]=report
        print(name,json.dumps(report))
        if name!='base':
            np.savez_compressed(FOLDER/(name+'.npz'),start=np.int32(A),stop=np.int32(B),fps=np.int32(60),q=m['q'][S],loc=m['loc'][S],ankle_world_cm=m['ankle_world_cm'][S])
    (FOLDER/'compare.json').write_text(json.dumps(results,indent=1))
    log('union/compare.json 与 lean、breath、accent 三组短段已写，下一步实拍摄像机。')
if __name__=='__main__':stage()
