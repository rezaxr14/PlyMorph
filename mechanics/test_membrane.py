import unittest
import numpy as np
from membrane import solve,indices,transform,Q,gradients
from benchmark import benchmark,read,ROOT
import json

class Checks(unittest.TestCase):
    def test_uniaxial_limits(self):
        ff,fi=indices(np.array([[2330,0,0],[-1500,0,0],[0,47,0],[0,-235,0],[0,0,79]]))
        np.testing.assert_allclose(ff,[1,1,0,0,0])
        np.testing.assert_allclose(fi,[0,0,1,1,1])

    def test_rotation(self):
        np.testing.assert_allclose(transform([90])[0]@[1,2,3],[2,1,-3])
        np.testing.assert_allclose(transform([45])[0]@[1,0,0],[.5,.5,-1])

    def test_strip(self):
        nodes=np.array([[-100,-25],[100,-25],[100,25],[-100,25]],float)
        verts=nodes[None]
        B,det=gradients(verts,0,0)
        np.testing.assert_allclose(B[0]@nodes.ravel(),[1,1,0],atol=1e-14)
        self.assertAlmostEqual(det[0],2500)
        with self.assertRaises(ValueError): gradients(verts[:,::-1],0,0)
        grid=np.array([[x,y] for y in [-25,0,25] for x in [-100,0,100]],float)
        conn=np.array([[i,i+1,i+4,i+3] for i in [0,1,3,4]])
        # Lateral restraint increases the axial stiffness.
        self.assertGreater(solve(grid,conn,[0],np.full((4,1),8))['stiffness_N_mm'],130000*50/200)

    def test_abaqus_grip_onset(self):
        for case in ['single_thick','overlap']:
            n,c,*_=read(ROOT/case/'model.inp')
            frames=json.loads((ROOT.parents[3]/'coverage'/case/'coverage.json').read_text())
            first=next(f for f in frames if f['all_points']['matrix'])
            labels=first['all_points']['matrix']
            centers=n[c[np.array(labels)-1]].mean(axis=1)
            self.assertEqual(len(labels),4)
            self.assertTrue((abs(centers[:,0])>98).all())
            self.assertTrue((abs(centers[:,1])>24).all())

    def test_archived_initial_slopes(self):
        for case,row in benchmark().items():
            self.assertLess(abs(row['error_pct']),1.5,case)
            self.assertEqual(row['mode'],'matrix')

if __name__=='__main__': unittest.main()
