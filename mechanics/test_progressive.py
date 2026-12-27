from progressive import Coupon,damaged_q
import numpy as np
import unittest
from membrane import solve,Q

class Damage(unittest.TestCase):
    def setUp(self):
        self.nodes=np.array([[-100,-25],[100,-25],[100,25],[-100,25]],float)
        self.conn=np.array([[0,1,2,3]])

    def test_branch(self):
        f=np.array([[True,False,False,True]])
        tension=damaged_q(f,np.array([[True,True]]))[0]
        compression=damaged_q(f,np.array([[False,False]]))[0]
        self.assertLess(tension[0,0],Q[0,0]/900)
        self.assertGreater(compression[0,0],.99*Q[0,0])
        self.assertAlmostEqual(compression[2,2],.0002*Q[2,2])

    def test_reference(self):
        coupon=Coupon(self.nodes,self.conn,[0],np.array([[8]]))
        result=coupon.run(limit=5)
        self.assertEqual(result['status'],'drop')
        self.assertAlmostEqual(result['fiber_N'],2330*50)
        self.assertEqual(result['peak_N'],result['fiber_N'])
        fixed=coupon.run(limit=5,steps=2000)
        self.assertGreaterEqual(len(fixed['history']),1000)
        self.assertLess(abs(fixed['peak_N']/result['peak_N']-1),.002)
        self.assertIsNone(coupon.run(limit=.1)['peak_N'])

    def test_cascade(self):
        grid=np.array([[x,y] for y in [-25,0,25] for x in [-100,0,100]],float)
        cells=np.array([[i,i+1,i+4,i+3] for i in [0,1,3,4]])
        args=(grid,cells,[-45,0,45],np.full((4,3),4))
        linear=solve(*args)
        event=Coupon(*args).run(limit=6)
        fixed=Coupon(*args).run(limit=6,steps=4000)
        self.assertAlmostEqual(event['first_N'],linear['linear_fpf_N'])
        self.assertEqual(event['status'],'drop')
        self.assertGreater(event['updates'],1)
        self.assertLess(abs(fixed['peak_N']/event['peak_N']-1),.003)
        self.assertTrue(np.all(np.diff(event['history'],axis=0)[:,[0,2]]>=0))

if __name__=='__main__': unittest.main()
