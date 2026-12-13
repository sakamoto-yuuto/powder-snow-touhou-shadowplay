"""Alternative hand/arm performance for W. All sync and object-space positions are centimetres."""
from pathlib import Path
import os,sys
from datetime import datetime
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
sys.path.insert(0,str(here.parents[1]/'look'))
import act
from act import *
from functools import lru_cache
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as smooth
source=dict(np.load(here.parent/'Q.npz',allow_pickle=False))
D=dict(np.load(here.parents[1]/'costume/W.npz',allow_pickle=False))
def log(text):
    with (here/'HANDOFF.md').open('a',encoding='utf8') as f:print(datetime.now().astimezone().isoformat(),text,file=f)
def startlog():
    log(f'本机 PID {os.getpid()} {sys.executable} -B {" ".join(sys.argv)}。最多2 CPU，预演用 Intel 离屏，端口无。等待结束。')
def matrix(q):
    return Rot.from_quat(q.reshape(-1,4),scalar_first=True).as_matrix().reshape(q.shape[:-1]+(3,3))
def rots(M):
    q=Rot.from_matrix(M.reshape(-1,3,3)).as_quat(scalar_first=True).reshape(M.shape[:-2]+(4,))
    return q*np.cumprod(np.r_[np.ones((1,58)),np.where(np.sum(q[1:]*q[:-1],axis=2)<0,-1.,1.)],axis=0)[...,None]
def meshidx(name):
    i=D['mesh_names'].tolist().index(name)
    return np.arange(*D['vert_offsets'][i:i+2])
@lru_cache(None)
def cache(name):
    ii=meshidx(name)
    v=D['verts'][ii].astype('f8')
    w=D['weights'][ii].astype('f8')
    ids=D['ids'][ii].astype('i4')
    major=ids[np.arange(len(ids)),w.argmax(1)]
    bones=np.unique(ids[w>0])
    out=np.zeros((len(v),len(bones)*4),'f8')
    vv=np.column_stack((v,np.ones(len(v))))
    for j in range(4):
        bi=np.clip(np.searchsorted(bones,ids[:,j]),0,len(bones)-1)
        out[np.arange(len(v))[:,None],bi[:,None]*4+np.arange(4)]+=vv*w[:,j:j+1]
    return out,bones,major
def skinmesh(name,G):
    a,bones,major=cache(name)
    v=G[...,bones,:3,:].swapaxes(-1,-2).reshape(G.shape[:-3]+(-1,3))
    return a@v,major
def points(A):return A[...,:3,3]
def rot(A):return A[...,:3,:3]
def axis(A,i=1):return A[...,:3,i]
def at(time):return round(time*60)-start
def coord(G,j):
    return G[...,j,:,:]@M[j]
def localaxis(G,j):
    return axis(coord(G,j))
def off(v,n):
    return v-n*np.sum(v*n,axis=-1,keepdims=True)
def angle(a,b):
    return np.degrees(np.arccos(np.clip(np.sum(unit(a)*unit(b),axis=-1),-1,1)))
def minbend(G,goal,aim,j):
    shoulder=points(coord(G,j-2))
    a=norm(T[j-2]-M[j-2,:3,3]); b=norm(T[j-1]-M[j-1,:3,3])
    vec=goal-shoulder;d=norm(vec)
    cos=(b*b+d*d-a*a)/(2*b*d)
    span=np.degrees(np.arccos(np.clip(cos,-1,1)))
    return abs(angle(vec,aim)-span)
def one(q):
    R=matrix(q['q'][start:end+1]);G=fk(R,q['loc'][start:end+1]);return R,G
def report(q):
    R,G=one(q)
    for j in (9,16):
        E=points(coord(G,j-1));w=coord(G,j)
        true=angle(points(w)-E,axis(w))
        minimum=minbend(G,points(w),axis(w),j)
        whole=np.degrees(np.arccos(np.clip((np.trace(R[:,j],axis1=1,axis2=2)-1.)*.5,-1.,1.)))
        print('arm',j,'time,bend/min,full,elbow,wrist,axis')
        for time in (47.6,55.23,55.62,56.,57.34,58.71,59.9,60.63,61.,61.85,62.43,64.7,66.32,67.2,69.45,70.48,71.24,72.6,73.25,73.73,74.75,81.7,82.2,86.6,87.5,88.9,90.55):
            i=at(time)
            print(time,*np.round([true[i],minimum[i],whole[i]],1),np.round(E[i],1),np.round(points(w)[i],1),np.round(axis(w)[i],2))
    print('Wrist asset-space throat markers')
    for time in (86.83,87.25,87.5,88.3,89.7,90.51):
        i=at(time)
        h,bone=skinmesh('W.Hand.L',G[i]);b,_=skinmesh('W.Bandage | Gauze',G[i])
        inner=(bone>=27)&(bone<=41)
        dd,ix=cKDTree(b).query(h[inner])
        hp=xform(np.linalg.inv(G[i,4]),h[inner])
        print(time,'nearest',round(dd.min(),3),hp[dd.argmin()].round(2),'tip',xform(np.linalg.inv(G[i,4])@G[i,32],T[32]).round(2),'cross y',round(hp[hp[:,2]>=135,1].max(),2) if any(hp[:,2]>=135) else '-')
if __name__=='__main__':
    startlog();report(source)
    log('原始骨骼和按喉接触诊断完成，下一步调整双手目标。')
