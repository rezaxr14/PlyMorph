import unittest
from pathlib import Path
import numpy as np
from design import mesh,laminate,ANGLES,evaluate
from membrane import solve,gradients

class DesignTests(unittest.TestCase):
    def test_mirror(self):
        v,c=mesh(12,9,4)
        counts=np.zeros((5,36,20),int)
        counts[2,10:26,2:18]=1
        p=laminate(v,c,counts,16)
        self.assertEqual(p.sum(1).max(),20)
        self.assertEqual(p.sum(1).min(),16)
        signs=np.array([[1,1],[-1,1],[-1,-1],[1,-1]])
        nodes,ids=np.unique((signs[:,None,:]*v).reshape(-1,2),axis=0,return_inverse=True)
        cells=np.vstack([block[c[:,::-1] if j%2 else c] for j,block in enumerate(ids.reshape(4,-1))])
        for load in (0,.25,.5,1):
            small=solve(v,c,ANGLES,p,load,quarter=True)
            full=solve(nodes,cells,ANGLES,np.tile(p,(4,1)),load)
            for key in ('stiffness_N_mm','linear_fpf_N','linear_fiber_N','gauge_fpf_N'):
                self.assertAlmostEqual(small[key]/full[key],1,places=8)
        counts[0,0,0]=1
        with self.assertRaises(ValueError): laminate(v,c,counts,16)

    def test_shapes(self):
        shapes=np.load(Path(__file__).parents[1]/'recovery/reproduced/candidates_v1.npz')['hole']
        for a,b,n in np.unique(shapes,axis=0):
            v,c=mesh(int(a),int(b),int(n))
            for r in [-1,1]:
                for s in [-1,1]: gradients(v[c],r,s)
            np.testing.assert_allclose((v[:41,0]/a)**n+(v[:41,1]/b)**n,1,atol=2e-6)

if __name__=='__main__': unittest.main()
