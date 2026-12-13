from tv import *
FS=12000
def load():
    return [np.load(ROOT/(tag+'_whitened.npy'),mmap_mode='r') for tag in ('tv','live')]

def profile(a,b,dt,shift,win=0.08):
    # Local direct zero-mean-normalised cross-correlation over predicted offset +- 1.5 ms.
    # Prefix-sum sliding windows permit independent 10 ms measurements of musical edges.
    F12,D12=load()
    t=np.arange(a,b,dt)
    start=np.rint((t-win*.5)*FS).astype(int)
    stop=start+round(win*FS)
    S=start[0]
    L=stop[-1]
    U=F12[S:L].astype(float)
    def summands(x):
        z=np.vstack((np.zeros((1,2)),np.cumsum(x,0)))
        return z[stop-S]-z[start-S]
    A=summands(U**2)
    off=round(FS*shift)
    lags=np.arange(off-18,off+19)
    results=[]
    for lag in lags:
        V=D12[S+lag:L+lag].astype(float)
        Q=summands(U*V)
        B=summands(V**2)
        results.append(Q/np.sqrt(A*B+1.e-20))
    rs=np.array(results)
    pack=np.maximum(abs(rs).max(axis=0),0)
    com=np.mean(abs(rs),axis=2)
    idx=com.argmax(axis=0)
    return np.c_[t,lags[idx]/FS,com.max(axis=0),pack]
def edges():
    for tag,arr in [('entry',[(1.87715,128.0,130.8),(1.8615,128.0,130.8)]),
                    ('exit',[(1.86532,427.5,430.0)])]:
        data=np.column_stack([profile(a,b,.01,d,.08) for d,a,b in arr])
        np.savetxt(ROOT/f'{tag}.tsv',data,fmt='%.6f',delimiter='\t',header='F_t DminusF avg peak_M peak_S (per hypothesis)')
        print(tag)
        for row in data[::5]:print(' '.join(f'{i:.3f}' for i in row))
    meta=json.loads((ROOT/'../../../music/score.json').read_text(encoding='utf8'))
    print(list(meta.keys()))
    print(str(meta.get('downbeats'))[-480:])
    log('edges.py。entry.tsv 与 exit.tsv 用 80ms 中侧窗，每10ms搜索两路假设。下一步在降相干和持续空白位置确认切入/切出。')
if __name__=='__main__':edges()
