from source import *
sys.path.insert(0,str(film/'performance'))
import transfer as raw
@lru_cache(None)
def state(name):
    d=raw.normalize(name)
    z=np.load(film/'performance'/'clips'/(name+'.npz'))['Y_sole_cm']
    d.floor=z
    d.knee={}
    d.pitch={}
    for k in '.L','.R':
        p=d.r['thigh'+k];b=d.r['shin'+k];f=d.r['foot'+k]
        d.knee[k]=np.rad2deg(np.arccos(np.clip(dot(p[:,:,2],b[:,:,2]),-1,1)))
        d.pitch[k]=np.rad2deg(np.arcsin(np.clip(f[:,2,1],-1,1)))
    return d
def events(d,j):
    z=d.floor[:,j]
    return [(a,b-1) for a,b in np.flatnonzero(np.diff(np.r_[False,z>.28,False])).reshape(-1,2) if b-a>12]
if __name__=='__main__':
    log(f'PID {os.getpid()} python motion.py，读取原始 ACCAD BVH 的髋、膝、足尖相位。')
    for name in ['walk','arrive','stride','settle']:
        d=state(name)
        print(name,'leg',d.leg,'hip distance',norm(d.hip[-1]-d.hip[0]))
        for j,k in enumerate(('.L','.R')):
            for a,b in events(d,j):
                p=d.ankle[k][a:b+1];h=d.hip[a:b+1]
                print(k,a,b,'travel',round(p[0,1]-p[-1,1],1),'pos rel',np.round((p-h)[[0,-1],1],1),'knee',np.rint([d.knee[k][a],d.knee[k][a:b].max(),d.knee[k][b]]),'pitch',np.rint([d.pitch[k][a],d.pitch[k][a:b].max(),d.pitch[k][b]]))
        if name=='walk':
            for i in range(98,152,3):
                k='.R'
                print(i,'hip',d.hip[i].round(1),'rel ankle',(d.ankle[k][i]-d.hip[i]).round(1),'thigh',np.round(d.r['thigh'+k][i,:,2],2),'knee',d.knee[k][i].round(1),'pitch',d.pitch[k][i].round(1),'q',fk.rotvec(d.r['pelvis'][i]).round(1))
    log('motion.log 已记录原摄实测。下一步选择连续主步，并重新求支撑下足踝与膝。')
