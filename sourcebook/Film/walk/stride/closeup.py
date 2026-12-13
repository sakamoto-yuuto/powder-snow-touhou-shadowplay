from common import *
def proof(out):
    parts=[]
    for sl,indices,side,angle,scale in [('intro',[73,316,469,521,564,580],1,21,51),('lane',[8,48,72,136,213,314],1,75,37),('snow',[0,9,16,26,38,55],-1,-57,39),('shadowt',[15,61,77,102,123,151],-1,-77,38)]:
        p=Study(sl,out);g=model();tiles=[]
        for j in indices:
            v=p.vertices(j)
            i=9 if side>0 else 16
            centre=p.h[j,i].copy()+p.m[j,i]@g.d[g.names[i]]*.8
            if sl=='intro':centre[2]+=13
            if sl=='intro':angle=23+yaw(p.m[:,2])[j]
            right=rz(angle)@X;fwd=rz(angle)@Y;a=v-centre
            pts=np.column_stack([244.+490./scale*(a@right),245.-490./scale*a[:,2],250.+a@fwd])
            z,l=depth(pts,488,490)
            image=np.full((*z.shape,3),(245,247,245),np.uint8)
            image[z<9000]=(25,26,30)
            for i,col in [(25,(122,94,0)),(41,(78,87,170)),(164,(192,177,87)),(170,(108,138,213)),(137,(197,175,130)),(146,(197,175,130))]:
                hi=i+(16 if i in (25,41) else 6 if i in (164,170) else 2)
                image[(l>=i)&(l<hi)]=col
            zfar=cv2.dilate(z,np.ones((3,3),np.uint8));image[(zfar-z>.7)&(zfar<9000)]=(198,203,207)
            image=cv2.resize(image,(244,245),interpolation=cv2.INTER_AREA)
            label=np.full((22,244,3),47,np.uint8);cv2.putText(label,sl+' '+str(j),(9,16),cv2.FONT_HERSHEY_SIMPLEX,.44,(235,235,235),1,cv2.LINE_AA)
            tiles.append(np.vstack([label,image]))
        parts.append(np.hstack(tiles))
    cv2.imwrite(str(out/'sleeve.jpg'),np.vstack(parts),[cv2.IMWRITE_JPEG_QUALITY,96])
    log(f'{out.name}/sleeve.jpg 已生成，24 幅掌腕检查。')
if __name__=='__main__':proof(HERE/sys.argv[1])
