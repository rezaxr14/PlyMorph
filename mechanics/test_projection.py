import unittest
import numpy as np
from projection import project

class ProjectionChecks(unittest.TestCase):
    def test_random(self):
        rng=np.random.default_rng(14)
        for i in range(100):
            hole=(rng.integers(6,21),rng.integers(6,15),rng.integers(2,7))
            base=[12,16][i%2]
            budget=[5,10,15,20][i%4]
            scores=rng.normal(1,2,(5,36,20))
            args=hole,base,budget
            c=project(scores,*args)
            np.testing.assert_array_equal(c,project(c,*args))
            np.testing.assert_array_equal(c,c[:,::-1,::-1])
            np.testing.assert_array_equal(c,c[:,::-1])
            q=c.sum(0).astype(int)
            a,b,n=hole
            self.assertLessEqual(4*6.25*q.sum()*100/(base*(10000-4*a*b)),budget)
            self.assertLessEqual(q.max(),2)
            x,y=np.ogrid[-17.5:18,-9.5:10]
            self.assertFalse(q[(abs(x)*2.5/a)**n+(abs(y)*2.5/b)**n<1].any())
            self.assertTrue((q==q[::2,::2].repeat(2,0).repeat(2,1)).all())
            for j in (0,1):
                self.assertLessEqual(np.abs(np.diff(q[::2,::2],axis=j)).max(),1)

    def test_second_layer(self):
        z=np.zeros((5,36,20))
        z[2]=2
        c=project(z,budget=100)
        self.assertTrue((c[2]==2).any())
        self.assertFalse(project(z,budget=0).any())
        with self.assertRaises(ValueError): project(z+np.nan)
