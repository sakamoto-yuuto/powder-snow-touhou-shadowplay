"""Regression tests for the frame, quaternion and affine contract. Run in PowderStudio."""
import unittest,json
from tracks import *
class Tests(unittest.TestCase):
    def test_couture(self):
        folder=ROOT/'summer'/'couture'
        for t in 'GB':
            a=actor(t)
            self.assertEqual(a['file'],folder/'Summer.blend')
            self.assertEqual(a['geo'],folder/(t+'.npz'))
            self.assertEqual(len(a['bone_names']),58)
            with np.load(a['geo'],allow_pickle=False) as mesh:
                self.assertEqual(a['meshes'],mesh['mesh_names'].tolist())
                self.assertEqual(int(mesh['vert_offsets'][-1]),len(mesh['verts']))
                self.assertEqual(mesh['weights'].shape,(len(mesh['verts']),4))
                self.assertTrue(np.allclose(mesh['weights'].sum(axis=1),1.,atol=1.e-6))
                self.assertTrue(np.all(mesh['ids']<58))
                for k in ('bone_names','parents','rest','tails'):
                    self.assertTrue(np.array_equal(a[k],mesh[k]),(t,k))

    def test_wrap(self):
        f=np.arange(END,dtype='i')
        theta=np.sin(f*.017)*3.91
        q=np.stack((np.cos(theta),np.sin(theta),np.zeros(END),np.zeros(END)),axis=1)
        q[::13]*=-1;q[1::5]*=-1
        s=continuity(q);c=cutmask(f)
        k,loss=reduce_keys(f,s,c,TOL['bone'],True)
        pred=np.stack([np.interp(f,f[k],x[k]) for x in s.T],1)
        self.assertLessEqual(distance(q,pred,True).max(),TOL['bone']+1.e-9)
        self.assertTrue(np.isin(np.flatnonzero(c),k).all())
        self.assertEqual(len(reduce_keys(f,s,c,0.,True)[0]),END)
    def test_intervals(self):
        for x in [[],[0],[END-1],[55,67,68,END-1],list(range(END))]:
            f=np.array(x,dtype='i')
            start,value=visibility(f)
            ix=np.searchsorted(start,np.arange(END),'right')-1
            self.assertTrue(np.array_equal(value[ix]==0,np.isin(np.arange(END),f)))
    def test_matrices(self):
        m=np.tile(np.eye(4),(512,1,1))
        rng=np.random.default_rng(11)
        m[:,:3,:3]=qmat(rng.normal(size=(len(m),4)))
        m[:,:3,:3]*=rng.uniform(.2,1.6,size=(len(m),1,3))
        m[3::7,:,0]*=-1
        m[2::4,1,0]+=.25
        m[0,:3,:3]=0
        pos,u,s,v,dual=factor(m)
        self.assertTrue(dual)
        self.assertLess(float(abs(qmat(u)*s[:,None]@qmat(v)-m[:,:3,:3]).max()),1.e-8)
    def test_sample(self):
        folder=HERE/'sample'
        report=json.loads((folder/'edition.json').read_text(encoding='utf8'))
        self.assertEqual(sha(folder/'Overview.blend'),report['sha256'])
        self.assertEqual(sha(folder/'poses.npz'),report['poses_sha256'])
        for r in report['files']:
            self.assertEqual(sha(folder/r['file']),r['sha256'])
            src=actor(r['name'])
            self.assertEqual(r['assets'],asset_hashes(src))
            self.assertEqual(r['bones'],58)
            self.assertEqual(r['mesh_count'],len(src['meshes']))
            self.assertEqual(r['vertices'],sum(src['vertex_counts']))
            d=loadtake(folder/'poses.npz',r['name'])
            self.assertEqual(spans(d['f']),r['visible'])
            self.assertEqual(spans(d['f'][d['show']]),r['mic'])
            self.assertTrue(r['check']['skin_cm']<.01)
            self.assertTrue(r['check']['mic_cm']<.005)
            self.assertEqual(len(loadtake(folder/'empty.npz',r['name'])['f']),0)
if __name__=='__main__':unittest.main()
