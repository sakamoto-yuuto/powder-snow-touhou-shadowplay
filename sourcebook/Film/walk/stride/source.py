from common import *
for sl in ['intro','lane','snow','idle']:
 g=model();a=capture(sl);time=a.t
 sc=(norm(g.d['thigh.L'])+norm(g.d['shin.L']))/a.leg
 h=(a.hip-a.hip[0])*sc
 m=support.upper(g,a);support.lower(g,a,m)
 print(sl,sc,h.min(0),h.max(0),a.leg,a.hip[0])
 arr=[np.arange(len(h)),*h.T]
 for s in ('.L','.R'):
    A=(a.ankle[s]-a.hip[0])*sc
    sh,th=a.r['shin'+s],a.r['thigh'+s]
    k=np.rad2deg(np.arccos(dot(sh[:,:,2],th[:,:,2])))
    foot=a.r['foot'+s]
    fw=ang(foot)
    for kx,x in [('knee',k),('pitch',fw[:,0]),('up',ang(m['upper_arm'+s])[:,0]),('footYaw',fw[:,2]),('pelvis',yaw(m['pelvis'])),('chest',yaw(m['chest']))]:print(s,kx,np.percentile(x,[0,5,50,95,100]).round(1))
    arr.extend([*A.T,k,fw[:,0],fw[:,2]])
 arr.extend([yaw(m['pelvis']),yaw(m['chest'])])
 print('   f   hx   hy   hz   lx   ly   lz   lk   lp   lf   rx   ry   rz   rk   rp   rf   hy   cy')
 for row in np.column_stack(arr)[::6]:print(''.join('%5.0f'%x for x in row))
