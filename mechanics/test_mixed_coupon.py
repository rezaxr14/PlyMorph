import unittest
from mixed_coupon import np,trial,Q,G,Mixed,coupon

class MixedTests(unittest.TestCase):
    def test_onset_limits(self):
        for mode,ray,limit in [
            (0,[2330.,0,0],2*Q[0,0]*81.5/2330**2),
            (1,[-1500.,0,0],2*Q[0,0]*106.3/1500**2),
            (2,[0,47.,0],2*Q[1,1]*.277/47**2),
            (3,[0,-235.,0],2*Q[1,1]*.5/235**2),
            (2,[0,0,79.],2*G*.788/79**2)]:
            s = np.array([ray])
            zero = np.zeros((1,4))
            state = (zero,zero)
            _,bad = trial(s*1.1,np.array([limit*1.01]),state)
            self.assertEqual(bad['mode'],mode)
            self.assertAlmostEqual(bad['critical_mm'],limit)
            length = np.array([limit/2])
            updated,bad = trial(s*1.5,length,state)
            self.assertIsNone(bad)
            self.assertAlmostEqual(updated[0][0,mode],2/3)
            self.assertAlmostEqual(updated[1][0,mode],2)
            unloaded,_ = trial(s*.3,length,updated)
            np.testing.assert_array_equal(updated,unloaded)
            self.assertFalse(zero.any())

    def test_elastic(self):
        model = Mixed(*coupon(1,12))
        flags = np.zeros((len(model.e),4),bool)
        k,s = model.solve(flags.astype(float))
        ref,stress,_ = model.equilibrium(flags,np.ones((len(flags),2),bool))
        np.testing.assert_allclose(k,ref)
        np.testing.assert_allclose(s,stress,atol=1e-8)
