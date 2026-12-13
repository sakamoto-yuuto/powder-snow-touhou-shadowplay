"""Four-weight linear skinning for the captured garments and continuous V18 bodies."""
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components,dijkstra
home=Path(__file__).resolve().parent
digits=['thumb','index','middle','ring','little']
def ramp(s,e,a):
    t=np.clip((a-s)/(e-s),0,1)
    return t*t*(3-2*t)
def norm(p):return np.linalg.norm(p,axis=-1)
def unit(x):return x/norm(x)

def solve(r):
    with np.load(home/f'{r}.base.npz') as f:
        data=dict(f)
    names=list(data['bone_names'])
    idb={n:k for k,n in enumerate(names)}
    pt={n:m[:3,3] for n,m in zip(names,data['rest'])}
    end={n:t for n,t in zip(names,data['tails'])}
    yuki=(r=='Y')
    spine,neck,head=pt['spine'][2],pt['neck'][2],pt['head'][2]
    ids=np.zeros((len(data['verts']),4),np.uint16)
    ws=np.zeros_like(ids,dtype='f4')
    def wrist_factor(p,side):
        w=pt['hand'+side]
        axis=unit(unit(end['hand'+side]-w)+unit(w-pt['forearm'+side]))
        return ramp(-3.20,3.20,(p-w)@axis)
    def fingers(p,f,side,put):
        # Find the five islands below the webs. Distances walk on the surface,
        # so fingertips that are less than 1 mm apart never cross-influence.
        a,b=f.ravel(),np.roll(f,1,axis=1).ravel()
        G=csr_matrix((norm(p[a]-p[b]),(a,b)),shape=(len(p),)*2)
        h=pt['hand'+side][2]-p[:,2]
        tip=np.where(h>9.62)[0]
        _,lab=connected_components(G[tip][:,tip],directed=False)
        groups=[tip[lab==k] for k in np.flatnonzero(np.bincount(lab)>50)]
        assert len(groups)==5,(len(groups),r,side)
        tip_centers=np.array([p[q].mean(0) for q in groups])
        logits=[]
        used=set()
        for j,d in enumerate(digits):
            b1,b2,b3=[d+'.0'+str(x)+side for x in (1,2,3)]
            i=np.argmin(norm(tip_centers-(pt[b3]+end[b3])*.5))
            assert i not in used
            used.add(i)
            geo=dijkstra(G,directed=False,indices=groups[i],min_only=True)
            # Above the web, distance to each metacarpal separates the thumb
            # mound from the long fingers before flexion begins.
            origin=pt[b1]
            axis=unit(pt[b2]-origin)
            along=np.clip((p-origin)@axis,-1.25,2.1)
            radial=norm(p-origin-along[:,None]*axis)
            bias=1.25*ramp(9.45,5.1,h)*np.minimum(radial,5)
            logits.append(-3.10*(geo+bias))
        logits=np.stack(logits)
        logits=np.exp(np.clip(logits-logits.max(axis=0),-50,0))
        assert np.isfinite(logits).all()
        share=logits/logits.sum(axis=0)
        w=wrist_factor(p,side)
        put('forearm'+side,1-w)
        total=np.zeros(len(p))
        for j,d in enumerate(digits):
            bn=[d+'.0'+str(x)+side for x in (1,2,3)]
            A,B,C=[pt[k] for k in bn]
            D=end[bn[2]]
            depth=(p-A)@unit(B-A)
            base=ramp(-1.72,1.55,depth) if j else ramp(-1.62,1.75,depth)
            if not j:
                radial=norm(p-A-depth[:,None]*unit(B-A))
                base*=1-(1-ramp(2.52,1.03,radial))*ramp(7.55,5.72,h)
            mask=w*base*share[j]
            total+=mask
            mid=ramp(-.88,.88,(p-B)@unit(C-A))
            tip=ramp(-.66,.66,(p-C)@unit(D-B))
            for n,x in zip(bn,(1-mid,mid*(1-tip),mid*tip)):put(n,mask*x)
        put('hand'+side,np.maximum(w-total,0))
    def bind(i,name,part,p,f):
        x,y,z=p.T
        u=abs(x)
        side='.L' if x.mean()>0 else '.R'
        weights={}
        def put(n,v):
            if np.any(v>1e-6):weights[n]=weights.get(n,0)+v
        def rigid(n):put(n,np.ones(len(p),dtype='f4'))
        def torso(mask):
            # Tailoring, piping, skin and the dress share this exact
            # height field across every panel boundary.
            lo=ramp(spine-7.4,spine+7.4,z)
            hi=ramp(105.6,118.8,z)
            up=ramp(neck-2.25,neck+4.38,z)*ramp(6.8,3.5,u)
            skull=ramp(head-4.05,head+1.15,z)
            clav=ramp(4.,10.75,u)*ramp(115.6,129.2,z)
            put('head',mask*skull)
            put('neck',mask*(1-skull)*up)
            rem=mask*(1-skull)*(1-up)
            for s,suf in [(1,'.L'),(-1,'.R')]:
                put('clav'+suf,rem*clav*(x*s>0))
            rem=rem*(1-clav)
            put('chest',rem*hi)
            put('spine',rem*(1-hi)*lo)
            put('pelvis',rem*(1-hi)*(1-lo))
        def shoulder():
            # The axilla is a shared row of the trunk and both upper arms.
            # Under it the two rings are separate, even when less than
            # half a millimetre apart. Fade through the shared row.
            join=123.20 if yuki else 122.20
            split=9.415 if yuki else 9.635
            outer=u-.16*abs(y-1.95)
            cap=ramp(8.0,13.0,outer)*ramp(134.9,125.3,z)
            band=ramp(join-4.0,join+.05,z)
            return (1-band)*(u>split)+band*cap
        if part==1:
            drop=('Amber seat','Gold finial','Golden halo','Honey pearl','Pearl glow','Pendant cap','Wing',
                  'Crescent','Lunar gold','Moon','Pearl crown','Pearl pin','Silver seed')
            rigid('ear'+side if name.split(' · ')[-1].startswith(drop) else 'head')
        elif part==2:
            arm=shoulder()
            torso(1-arm)
            for s,suf in [(1,'.L'),(-1,'.R')]:
                A,B,C=[pt[n+suf] for n in ['upper_arm','forearm','hand']]
                ab=unit(B-A);bc=unit(C-B)
                bend=ramp(-5.0,5.0,(p-B)@unit(ab+bc))
                hand=wrist_factor(p,suf)
                mask=arm*(x*s>0)
                put('upper_arm'+suf,mask*(1-bend))
                put('forearm'+suf,mask*bend*(1-hand))
                put('hand'+suf,mask*bend*hand)
        elif part==3:
            if 'Mantle |' in name or 'Ponytail |' in name:
                bones=['head']+[f'hair.{j:02}' for j in range(1,5)]
                prev=1.
                for i,b in enumerate(bones[1:]):
                    h=pt[b][2]
                    k=ramp(h+6.,h-6.,z)
                    if i==0 and not yuki:k*=ramp(7.,11.65,y)
                    put(bones[i],prev*(1-k))
                    prev=prev*k
                put(bones[-1],prev)
            else:rigid('head')
        elif part==4:
            if 'Lantern sleeve' in name:
                # Maintain the puff silhouette. Keep its slanted lower
                # opening fixed to the matching bicep band and piping.
                a=.56+.44*ramp(132.7,122.45,z)
                put('upper_arm'+side,a)
                put('clav'+side,1-a)
            elif 'Bicep band' in name or 'Sleeve piping' in name:
                rigid('upper_arm'+side)
            elif any(k in name for k in ['skirt','Skirt','flounce','petticoat','Crinoline','pleats','Petal rolled seam']):
                a=ramp(97.8,85.5,z); b=ramp(88.,75.,z)
                # Same field on each visible fold, lining and hem.
                torso(1-a)
                put('skirt.01',a*(1-b))
                put('skirt.02',a*b)
            else:torso(1.)
        elif part==5:
            if '.Nail.' in name:
                d=name.rsplit('.',1)[1].lower()
                A,B,C=[pt[d+f'.0{j}'+side] for j in (1,2,3)]
                D=end[d+'.03'+side]
                k=ramp(-.66,.66,(p-C)@unit(D-B))
                put(d+'.02'+side,1-k)
                put(d+'.03'+side,k)
            elif '.Cuff.' in name:
                a=wrist_factor(p,side)
                put('forearm'+side,1-a)
                put('hand'+side,a)
            else:fingers(p,f,side,put)
        elif part==6:
            if name.endswith('Leg and instep'):
                A,B,C=[pt[n+side] for n in ['thigh','shin','foot']]
                knee=ramp(-6.8,6.8,(p-B)@unit(C-A))
                ankle=ramp(15.45,9.85 if yuki else 10.65,z)
                put('thigh'+side,1-knee)
                put('shin'+side,knee*(1-ankle))
                put('foot'+side,knee*ankle)
            else:rigid('foot'+side)
        assert weights,name
        wid=np.array([idb[n] for n in weights],'u2')
        mat=np.stack(list(weights.values()),axis=1)
        assert np.max(np.abs(mat.sum(axis=1)-1))<.0001,name
        ix=np.argsort(-mat,axis=1,kind='stable')[:,:4]
        top=np.take_along_axis(mat,ix,axis=1)
        top[top<.00005]=0
        top/=top.sum(axis=1,keepdims=True)
        return np.where(top>0,wid[ix],0),top
    for i,(n,c) in enumerate(zip(data['mesh_names'],data['mesh_parts'])):
        a,b=data['vert_offsets'][i:i+2]
        e,g=data['tri_offsets'][i:i+2]
        vi,vw=bind(i,n,c,data['verts'][a:b].astype('f8'),data['tris'][e:g].astype('i')-a)
        ids[a:b,:vi.shape[1]]=vi
        ws[a:b,:vw.shape[1]]=vw
    assert np.isfinite(ws).all() and ws.min()>=0 and abs(ws.sum(axis=1)-1).max()<1e-6
    counts=np.bincount(ids[ws>0],minlength=len(names))
    print(r,'weights',np.bincount((ws>0).sum(1)),flush=True)
    print(dict(zip(names,map(int,counts))),flush=True)
    assert counts[1:].min()>0
    data.update(ids=ids,weights=ws)
    np.savez(home/f'{r}.stage.npz',**data)
    (home/f'{r}.stage.npz').replace(home/f'{r}.npz')
if __name__=='__main__':
    for r in 'YR':solve(r)
