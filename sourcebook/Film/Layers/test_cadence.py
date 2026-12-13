"""Editorial QC on small linear timelines. No original material is opened by these tests."""
import unittest,numpy as np
from cadence import Watch,compare
def solid(x):return np.full((9,16),x,np.uint8)
class EditorialChecks(unittest.TestCase):
    def test_flash_and_short_hold(self):
        s=Watch()
        for i in [3,4,255,5,6,16,20,25,30,30,30,30,38]:s.push(solid(i))
        self.assertEqual([k[0]for k in s.flash],[2])
        self.assertEqual(s.finish(3)['holds'],[[8,11]])
        self.assertEqual(s.same,3)
    def test_cut_and_hold_at_end(self):
        s=Watch()
        for i in [1,5,6,255,251,250,245]+[243]*12:s.push(solid(i))
        self.assertFalse(s.flash)
        self.assertEqual(s.finish(6)['holds'],[[7,18]])
    def test_same_and_jump(self):
        a=[solid(v) for v in (10,10,40,30,56,60,65)]
        p=compare(iter(a),iter(a))
        self.assertEqual((p['count'],p['max'],p['different_neighbour']),(len(a),0,[]))
        q=compare(iter(a),iter(a[1:]+a[-1:]))
        self.assertEqual(q['different_neighbour'][0][0],1)
        with self.assertRaises(ValueError):compare(iter(a[:-1]),iter(a))
if __name__=='__main__':unittest.main()
