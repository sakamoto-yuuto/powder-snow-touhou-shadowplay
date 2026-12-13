from capture_src import *
from gather import log
from scipy.signal import find_peaks
import os
def getstats(c):
 r,h,l,f,s=read(c)
 x=np.arange(len(h))/f
 yaw=np.unwrap(np.arctan2(r['chest'][:,1,0],r['chest'][:,0,0]))*180/np.pi
 hr=(s['rwrist'] if '_' in c else s['RightHand'])[:,2]
 hl=(s['lwrist'] if '_' in c else s['LeftHand'])[:,2]
 pa=np.degrees(Rot.from_matrix(r['pelvis']).as_euler('xyz'))
 paxis=r['pelvis'][:,:,0]
 print(c,'len %.2f'%x[-1],'yaw sweep', np.min(yaw-yaw[0]).round(),np.max(yaw-yaw[0]).round(),'initial %.2f'%yaw[0], 'hip', np.round(h[0],2), 'leg',round(l,1))
 for k,a in [('pitch',r['pelvis']),('head',r['head'])]:
    fwd=-a[:,:,1]
    tilt=np.degrees(-np.arcsin(fwd[:,2]))
    print(k,np.percentile(tilt,[10,50,90]).round(0))
 for k,v,lim in [('u',yaw,75),('d',-yaw,75),('L',hl,20),('R',hr,20),('dL',-hl,20),('dR',-hr,20),('hip',h[:,2],9)]:
    j=find_peaks(v,prominence=lim,distance=f*.28)[0]
    if len(j):print(k,list(zip(x[j].round(2).tolist(),v[j].round().astype(int).tolist())))
 for side in ['L','R']:
    foot=r['foot.'+side]
    ankle=s[side.lower()+'tibia'] if '_' in c else s['LeftFoot' if side=='L' else 'RightFoot']
    low=np.where(ankle[:,2]<np.percentile(ankle[:,2],8)+2)[0]
    print(side,'ankle',np.percentile(ankle[:,2],[1,50,98]).round(0), 'sole tilt',np.percentile(np.degrees(np.arcsin(foot[low,2,:2])),[50],axis=0).round(1))
if __name__=='__main__':
 log(f'PID {os.getpid()} python source_metrics.py > source_metrics.log 关节统计，无 GPU。')
 for c in '20_09 21_09 20_10 21_10 15_07 05_11 05_07 05_19 05_12 05_02 49_13 49_18 49_04 137_22 23_03 80_46 B03 B02 B08 B15 C05 C02 A04'.split():getstats(c)
 log('source_metrics.log 已生成原始动捕极值、足部高程、转身范围，下一步裁切。')
