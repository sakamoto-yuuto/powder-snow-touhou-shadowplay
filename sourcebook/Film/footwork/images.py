"""Diagnostic film strips. Full mesh, exact skin matrices and GPU auxiliary inputs."""
from selftest import *
def render(mesh,poses,center,w=336,h=220,span=100,az=0.,el=9.):
    center=np.asarray(center)
    right=rz(az)@X;forward=rz(az)@Y*np.cos(np.deg2rad(el))-Z*np.sin(np.deg2rad(el));up=np.cross(right,forward)
    scale=h*2/span
    cam=np.column_stack([scale*right,-scale*up,forward]).astype('f4')
    shift=(np.array([w,h,450.])-center@cam).astype('f4')
    img=np.full((2*h,2*w,3),(241,243,245),np.uint8)
    depth=np.full((2*h,2*w),20000.,dtype='f4')
    layer=np.zeros_like(depth,dtype='u2')
    color=[(241,243,245)]
    for tag,(m,aux) in poses.items():
        for key,a in mesh[tag].items():
            v=evaluate(a,m,aux).v
            proj=v@cam+shift
            rgb=np.array([45,36,32] if tag=='Y' else [93,65,36])
            if key=='mic':rgb=[42,126,214]
            elif key=='hand.L':rgb=[73,72,201] if tag=='Y' else [138,124,56]
            elif key=='hand.R':rgb=[111,81,56] if tag=='Y' else [164,112,52]
            elif key.startswith('arm'):rgb+=12
            elif key=='hair':rgb-=11
            k=np.full(len(a.tri),len(color),dtype='u2')
            color.append(rgb)
            lib.zbuffer(len(a.tri),2*w,2*h,ar(a.tri),ar(proj),ar(k),ar(depth),ar(layer),0)
    img=np.asarray(color,dtype='u1')[layer]
    far=cv2.dilate(depth,np.ones((3,3),np.uint8))
    img[(far-depth>3.8)&(far<5000.)]=(228,232,234)
    return cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA)
def assemble(tiles,cols,file):
    h,w,_=tiles[0][1].shape
    board=np.full((((len(tiles)+cols-1)//cols)*(h+20),cols*w,3),(42,34,32),np.uint8)
    for k,(label,img) in enumerate(tiles):
        x=k%cols*w;y=k//cols*(h+20)
        board[y+20:y+20+h,x:x+w]=img
        cv2.putText(board,label,(x+5,y+14),cv2.FONT_HERSHEY_SIMPLEX,.40,(217,227,236),1,cv2.LINE_AA)
    cv2.imwrite(str(ROOT/file),board,[cv2.IMWRITE_JPEG_QUALITY,91])
    note(f'{file} 共 {len(tiles)} 格，三角网格及着色器口型和风，局部诊断配色。')
def main():
    note(f'PID {os.getpid()} python images.py > images.log，CPU 1，渲染前后对照及实装唱姿。')
    mesh={k:dict(chunks(k)) for k in 'YR'}
    Y0,Yaux=read('Y');_,Y1,_=active('Y')
    RR,Raux=read('R')
    tiles=[]
    for row in [[302.25,302.65,303.483,308.62],[309.13,309.28,310.85,312.1167]]:
        for label,MY in [('original',Y0),('relay',Y1)]:
            for t in row:
                j=round(t*60)-first
                tile=render(mesh,{'Y':(MY[j],Yaux[j]),'R':(RR[j],Raux[j])},[0,-87,129],w=312,h=202,span=89,az=5,el=7)
                tiles.append((f'{t:.3f}   {label}',tile))
    assemble(tiles,4,'comparison.jpg')
    tiles=[]
    for t in [251.25,253.2,295.43,297.9,301.8,302.7,309.88,311.36,315.9,327.8,329.3,331.53,334.5,337.5,362.85,372.5,377.21,379.53,380.35,381.17,382.48,384.3,389.52,446.87]:
        j=round(t*60)-first
        center=(Y1[j,0,:,3]+RR[j,0,:,3])*.5;center[2]=83.
        if t==251.25:el=18;az=22
        elif t==380.35:el=46;az=-13
        else:el=6;az=0
        width=333;h=202
        tile=render(mesh,{'Y':(Y1[j],Yaux[j]),'R':(RR[j],Raux[j])},center,w=width,h=h,span=183.,az=az,el=el)
        tiles.append((f'{t:.3f}',tile))
    assemble(tiles,4,'sing.jpg')
if __name__=='__main__':main()
