def overlap(A,B):
    if not len(A[1]) or not len(B[1]):return 0
    a,b=A[0],B[0]
    lo=np.maximum(a.min(0),b.min(0))-.01
    hi=np.minimum(a.max(0),b.max(0))+.01
    if np.any(lo>hi):return 0
    def box(obj):
        p,f=obj[:2];close=np.all((p>=lo)&(p<=hi),axis=1)
        # Keep crossing triangles conservatively by broadening the box.
        tri=p[f];take=f[np.all(tri.min(1)<hi,axis=1)&np.all(tri.max(1)>lo,axis=1)]
        if len(take)==0:return None
        pts,tris=np.unique(take.ravel(),return_inverse=True)
        return tree(p[pts],tris.reshape(-1,3))
    x=box(A);y=box(B)
    return len(x.overlap(y)) if x and y else 0
def paper(hand):
    p,f=hand[:2]
    near=(np.abs(p[:,1])<1.2)&(np.linalg.norm(p[:,[0,2]],axis=1)<9.)
    face=f[near[f].any(1)]
    if not len(face):return 0
    v,t=np.unique(face.ravel(),return_inverse=True)
    hits=tree(p[v],t.reshape(-1,3)).overlap(disk)
    if hits and 'where' in sys.argv:
        fids=np.array(hits)[:,0]
        points=p[face[fids].ravel()]
        print('overlap geometry',np.unique(hand[2][face[fids].ravel()]).tolist(),points.mean(0).round(4),
              np.percentile(points[:,1],[0,100]).round(4),'radius',np.percentile(np.linalg.norm(points[:,[0,2]],axis=1),[0,100]).round(4))
    return len(hits)
def between(hand,joint):
    p,f,ids=hand
    group=(ids[f]-joint)//3
    trees=[]
    for j in range(5):
        face=f[(group==j).all(1)]
        v,t=np.unique(face.ravel(),return_inverse=True)
        trees.append(tree(p[v],t.reshape(-1,3)))
    return [(j+1,k+1,len(hits)) for j in range(5) for k in range(j) if (hits:=trees[j].overlap(trees[k]))]
