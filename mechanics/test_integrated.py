import unittest
import numpy as np
from integrated import IntegratedCoupon
from progressive_pilot import pilot
from membrane import solve

class IntegratedTests(unittest.TestCase):
    def test_first_and_peak(self):
        args=pilot()
        model=IntegratedCoupon(*args)
        r=model.run()
        self.assertEqual(r['status'],'drop')
        self.assertAlmostEqual(r['first_N'],solve(*args)['linear_fpf_N'])
        self.assertEqual(len(model.iterations),r['updates']+1)
        ref=IntegratedCoupon(*args).run(steps=8000)
        self.assertLess(abs(r['peak_N']/ref['peak_N']-1),.002)

    def test_branch_independence(self):
        m=IntegratedCoupon(*pilot())
        flags=np.zeros((len(m.e),4),bool)
        flags[:,2]=True
        sig=np.zeros((len(m.e),2),bool)
        k,s,_=m.equilibrium(flags,sig)
        self.assertTrue(np.any(m.branch[0]!=m.branch[3]))
        m.branch[:]=False
        other,t,_=m.equilibrium(flags,~sig)
        self.assertAlmostEqual(k/other,1,places=10)
        np.testing.assert_allclose(s,t,rtol=1e-8,atol=1e-7)

if __name__=='__main__': unittest.main()
