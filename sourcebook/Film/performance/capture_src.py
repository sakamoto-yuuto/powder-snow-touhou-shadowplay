"""Read selected original ACCAD BVH and CMU ASF/AMC, preserving captured joint orientations."""
from pathlib import Path
from zipfile import ZipFile
import re
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.ndimage import gaussian_filter1d
P = Path(__file__).resolve().parent
G = np.array([[1,0,0],[0,0,-1],[0,1,0.]])
I = np.eye(3)
X,Y,Z = I
def norm(x):
    return np.linalg.norm(x,axis=-1)
def dot(a,b):
    return np.sum(a*b,axis=-1)
def unit(x):
    return x/np.maximum(1e-10,norm(x))[...,None]
def mv(m,v):
    return (m@v[...,None])[...,0]
def tr(m):
    return m.swapaxes(-2,-1)
def euler(seq,q):
    if len(seq)==1 and np.ndim(q)==1:q=np.asarray(q)[:,None]
    return Rot.from_euler(seq,q,degrees=True).as_matrix()
def smooth(x,s):
    return gaussian_filter1d(x,s,axis=0,mode='nearest') if s>0 else x
def frame(x,z):
    z=unit(z)
    y=unit(np.cross(z,x))
    return np.stack([np.cross(y,z),y,z],axis=-1)
def orient(a,b):
    u,v=unit(a),unit(b)
    a,b=np.broadcast_arrays(u,v)
    q=np.concatenate((np.cross(a,b),(1+dot(a,b))[...,None]),axis=-1)
    return Rot.from_quat(q).as_matrix()
def matclean(x,s):
    a=smooth(x,s)
    return frame(a[...,0],a[...,2])
def arm0(d,axis):
    return frame(-axis,-d)

def read_asf(code):
    f=(P/'raw'/(code.split('_')[0]+'.asf')).read_text()
    data,hie=f.split(':hierarchy')
    parents={}
    for line in hie.splitlines():
        s=line.split()
        if len(s)>1:
            for child in s[1:]:parents[child]=s[0]
    dof={}; lengths={}; axes={}; dirs={}
    for chunk in data.split(':bonedata')[1].split('begin')[1:]:
        props={t[0]:t[1:] for line in chunk.strip().splitlines() if (t:=line.split())}
        n=props['name'][0]
        assert props['axis'][3]=='XYZ'
        dof[n]=''.join(t[-1] for t in props.get('dof',[]))
        lengths[n]=float(props['length'][0])*(2.54/.45)
        axes[n]=euler('xyz',np.array(props['axis'][:3],float))
        dirs[n]=unit(np.array(props['direction'],float))
    a=(P/'raw'/(code+'.amc')).read_text()
    # Split only joint lines. Frame numbers and version headers carry no joint channels.
    rows={}
    for line in a.splitlines():
        if line and line[0].isalpha():
            key,*vals=line.split()
            rows.setdefault(key,[]).append(vals)
    vals={k:np.asarray(v,float) for k,v in rows.items()}
    m={'root':G@euler('xyz',vals['root'][:,3:])}
    p={'root':(vals['root'][:,:3]@G.T)*(2.54/.45)}
    for n,par in parents.items():
        c=axes[n]
        if not dof[n]:
            m[n]=m[par]
        else:
            assert len(vals[n])==len(m['root'])
            m[n]=m[par]@c@euler(dof[n],vals[n])@c.T
        p[n]=p[par]+(m[n]@dirs[n])*lengths[n]
    r={'pelvis':m['root']@G.T,'spine':m['upperback']@G.T,'chest':m['thorax']@G.T,
        'neck':m['upperneck']@G.T,'head':m['head']@G.T}
    for side in 'lr':
        s='.'+side.upper()
        for joint,name in zip(['femur','tibia','foot'],['thigh','shin','foot']):
            r[name+s]=m[side+joint]@axes[side+'femur']@G.T
        r['clav'+s]=m[side+'clavicle']@G.T
        base=arm0(dirs[side+'humerus'],axes[side+'radius'][:,0])
        for joint,name in zip(['humerus','radius','wrist','hand'],['upper_arm','forearm','wrist','hand']):
            r[name+s]=m[side+joint]@base
    hip=(p['lhipjoint']+p['rhipjoint'])/2
    leg=(lengths['lfemur']+lengths['ltibia']+lengths['rfemur']+lengths['rtibia'])/2
    return r,hip,leg,60 if code in ('80_46','33_01') else 120,p

def read_bvh(code):
    style=code in ('PFW','PID')
    male=code.startswith('M')
    order='YXZ' if style else 'ZXY'
    if style:
        t=(P/'raw'/('HandsInPockets_'+code[1:]+'.bvh')).read_text(encoding='ascii')
        for side in ('Left','Right'):
            for a,b in [('Shoulder','Arm'),('Collar','Shoulder'),('Elbow','ForeArm'),('Wrist','Hand'),('Hip','UpLeg'),('Knee','Leg'),('Ankle','Foot'),('Toe','ToeBase')]:
                t=t.replace(side+a,side+b)
        t=t.replace('Chest4','Spine1').replace('Chest2','Spine')
    else:
        label='Male1' if male else 'Female1'
        with ZipFile(P/'raw'/(label+'_bvh.zip')) as z:
            n=next(n for n in z.namelist() if n.startswith(label+'_'+(code[1:] if male else code)+'_') and (('T2' in n)==(code=='B02')))
            t=z.read(n).decode('ascii')
    t=t.replace(chr(13),'')
    hierarchy,motion=t.split('MOTION')
    parent={}; offsets={};stack=[]
    for line in hierarchy.splitlines():
        line=line.split()
        if not line:continue
        if line[0] in ('ROOT','JOINT','End'):
            name=line[1] if line[0]!='End' else stack[-1]+'End'
            parent[name]=stack[-1] if stack else None
            stack.append(name)
        elif line[0]=='OFFSET':offsets[name]=np.asarray(line[1:],float)
        elif line[0]=='CHANNELS':assert line[-3:]==[a+'rotation' for a in order]
        elif line[0]=='}':stack.pop()
    lines=motion.strip().splitlines()
    fps=int(round(1/float(lines[1].split()[-1])))
    a=np.fromstring(' '.join(lines[2:]),sep=' ').reshape(int(lines[0].split()[-1]),-1)
    p={};m={};j=3
    for b,par in parent.items():
        if b.endswith('End'):
            m[b]=m[par]
        else:
            m[b]=(G if not par else m[par])@euler(order,a[:,j:j+3]);j+=3
        p[b]=a[:,:3]@G.T if not par else p[par]+m[par]@offsets[b]
    assert j==a.shape[1]
    r={b:m[t]@G.T for b,t in zip(['pelvis','spine','chest','neck','head'],['Hips','Spine','Spine1','Neck','Head'])}
    if male:
        hip=(p['LeftUpLeg']+p['RightUpLeg'])/2
        line=p['LeftUpLeg']-p['RightUpLeg']
        shoulder=p['LeftArm']-p['RightArm']
        r['pelvis']=m['Hips']
        r['spine']=frame(line+shoulder,p['Spine1']-p['Spine'])
        r['chest']=frame(shoulder,p['Neck']-p['Spine1'])
        r['neck']=frame(shoulder,p['Head']-p['Neck'])
        # Calibrate the nonstandard Male 1 head frame on its actual stand capture.
        if code=='MA1':
            r['head']=m['Head']
        else:
            ref=read_bvh('MA1')[0]
            refmat=Rot.from_matrix(tr(ref['head'])@ref['chest']).mean().as_matrix()
            r['head']=m['Head']@refmat
            neutral=frame(ref['pelvis']@(offsets['LeftUpLeg']-offsets['RightUpLeg']), np.broadcast_to(Z,(len(ref['pelvis']),3)))
            r['pelvis']=m['Hips']@Rot.from_matrix(tr(ref['pelvis'])@neutral).mean().as_matrix()
    for side in ['Left','Right']:
        s='.'+side[0]
        for joint,name in zip(['UpLeg','Leg','Foot','Shoulder'],['thigh','shin','foot','clav']):
            r[name+s]=m[side+joint]@G.T
        if male:
            r['clav'+s]=r['chest']
            # Use the observed segment axes of the male skeleton, which is not
            # delivered with the same neutral orientations as the female skeleton.
            for out,joint,nextjoint in [('thigh','UpLeg','Leg'),('shin','Leg','Foot')]:
                ray=p[side+joint]-p[side+nextjoint]
                r[out+s]=frame(.75*r['pelvis'][:,:,0]+.25*r['foot'+s][:,:,0],ray)
        arm=m[side+'Arm'];fore=m[side+'ForeArm']
        d0=unit(offsets[side+'ForeArm']);d1=unit(offsets[side+'Hand'])
        # Estimate the hinge from the source, not the target clothing.
        axis=np.cross(d0,(tr(arm)@fore)@d1)
        hinge=unit((axis*norm(axis)[:,None]).sum(axis=0))
        base=arm0(d0,hinge)
        base1=arm0(d1,hinge)
        r['upper_arm'+s]=arm@base
        r['forearm'+s]=fore@base1
        r['wrist'+s]=fore@base1
        r['hand'+s]=m[side+'Hand']@base1
    hip=(p['LeftUpLeg']+p['RightUpLeg'])/2
    leg=sum(norm(offsets[b]) for b in ('LeftLeg','LeftFoot'))
    return r,hip,leg,fps,p
def read(code):
    return read_asf(code) if '_' in code else read_bvh(code)

def summarize(code):
    r,h,l,f,p=read(code)
    ix=np.arange(len(h))
    print(code,len(h),f,round((len(h)-1)/f,2),'hip-z',np.percentile(h[:,2],[1,50,99]).round(1),'leg',round(l,1))
    for k in ['pelvis','chest','head','upper_arm.L','forearm.L','foot.L','foot.R']:
        a=r[k]
        if 'foot' in k:
            v=p[k[-1].lower()+'tibia'] if '_' in code else p['LeftFoot' if '.L' in k else 'RightFoot']
            ix=np.where(v[:,2]<v[:,2].min()+1.65)[0]
        print(k,'E',np.percentile(Rot.from_matrix(a[ix]).as_euler('xyz',degrees=True),[50],axis=0).round(1)[0],
                'Delta', np.percentile(np.rad2deg(Rot.from_matrix(tr(a[:-1])@a[1:]).magnitude())*f,[50,98,100]).round(1))
    for k in p:
        if any(k.endswith(s) for s in ['tibia','foot','toes','Foot','ToeBase','ToeBaseEnd']):
            print(k,np.percentile(p[k][:,2],[1,30,50,90]).round(1))
if __name__=='__main__':
    import sys
    for code in sys.argv[1:]:summarize(code)
