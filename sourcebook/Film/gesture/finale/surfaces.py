"""Measure projected skinned hand surfaces and the grille, entirely in 3D."""
from score import *
import contact
from cradle import sdf
from insert import prepare
from scipy.spatial import cKDTree
def project_many(c,v):
    z=v@c[:,:3].T+c[:,3]
    return (z[:,:2]/z[:,3,None]*[.5,-.5]+.5)*[1920.,1080.]
def analyse(w):
    mesh=contact.chunks(w)
    hand=mesh['hand.L']
    ids=hand.ids[np.arange(len(hand.ids)),hand.w.argmax(1)]
    tips=[np.flatnonzero(ids==i) for i in range(29,42,3)]
    actual=np.isin(ids,np.r_[9,27:42])
    hold=[];reach=[];follow=[]
    mic_norm=[]
    for f in range(22006,22566):
        t=f/60
        p=cast.sing(t,w)
        assert np.abs((p.world@p.mic)-(p.world@p.skin[16]@data('grip/'+w)['mic'])).max()<.000005
        m,u=contact.skin(p)
        if f<22369:
            mic_norm.append(np.linalg.norm(at(p.mic,[0.,0.,10.95])-p.lip()))
        if 368.42<=t<=368.90:
            hv=contact.d.evaluate(hand,m,u).v[actual]
            inv=np.linalg.inv(p.world@p.mic)
            hold.append(sdf(hv@inv[:3,:3].T+inv[:3,3]).min())
        if 370.15<=t<=371.9:
            c=lens(t)
            hv=contact.d.evaluate(hand,m,u).v
            xy=project_many(c,hv)
            ranges=xy[actual]
            bodyright=-np.inf
            for part in ['face','hair','torso','arm.R','hand.R','mic']:
                v=contact.d.evaluate(mesh[part],m,u).v
                pts=project_many(c,v)
                bodyright=max(bodyright,pts[pts[:,1]<.656*1080,0].max(initial=-np.inf))
            dist=[float(cKDTree(xy[i]).query(xy[j])[0].min()) for i,j in zip(tips[:-1],tips[1:])]
            border=(.811+.137*step(368.8,372.93,t))*1080-np.linalg.norm(ranges-[960,.726*1080],axis=1).max()
            reach.append([*ranges.min(0),*ranges.max(0),ranges[:,0].min()-bodyright,border,*dist])
        if 22369<=f<22566:
            k=byname['vocalise']
            s=(f-k.start)/(k.duration-1);v=ease(s);a=arc(s)
            c=camera((0.,-115.,127),-23.+48.*v,7.-4.*a,271.+184.*s,(.493,.45),395.+141*s,-3.7+6*v)
            hv=contact.d.evaluate(hand,m,u).v[actual]
            xy=project_many(c,hv)
            radius=np.linalg.norm((xy/[1920.,1080.]-[.491,.921])*[aspect,1.],axis=1).max()
            trial=np.linalg.norm((xy/[1920.,1080.]-[.554-.063*v,.914+.007*v])*[aspect,1.],axis=1).max()
            follow.append([t,radius,.66+.39*v,radius-(.66+.39*v),(.867+.183*v-trial)*1080])
    a=arr(reach);b=arr(follow)
    print(w,'f 22209–22314',len(a),'samples XYxy,arm gap,disk gap,distal phalanx vertex gaps @ 1080')
    print('min',a.min(0).round(2),'max',a.max(0).round(2))
    print('Support surface gap cm',min(hold),max(hold),'mouth to grille',min(mic_norm),max(mic_norm))
    print('Dark disc',b[::20].round(3),'max',b[:,1].max(),flush=True)
    return dict(samples=len(a),support_gap_mm=[round(min(hold)*10.,3),round(max(hold)*10.,3)],
                singing_grille_to_lip_cm=np.round([min(mic_norm),max(mic_norm)],3).tolist(),
                hand_rect_px=np.round([*a.min(0)[:2],*a.max(0)[2:4]],3).tolist(),
                torso_clearance_px=round(a[:,4].min(),3),disc_clearance_px=round(a[:,5].min(),3),
                adjacent_distal_vertex_px=a[:,6:].min(0).round(3).tolist(),
                new_inverse_disk_clearance_px=round(b[:,4].min(),3),vocalise_disc_estimate=b[::10].round(3).tolist())
if __name__=='__main__':
    log('python -B gesture/finale/surfaces.py CPU1 单线程，输出 surfaces.json。')
    prepare()
    result={}
    for w in 'YR':
        result[w]=analyse(w)
        log('已测 '+w+' 麦和投影范围。')
    (DIR/'surfaces.json').write_text(json.dumps(result,indent=2))
    log('surfaces.json 生成，无后台。下步根据建议复拍 vocalise 负片亮度。')
