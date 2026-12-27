import unittest
import numpy as np
from nsga import rank,optimize,expand,project

class Evolution(unittest.TestCase):
    def test_rank(self):
        r,d=rank([[0,3],[1,2],[2,1],[3,0],[3,3],[4,4],[0,3]])
        np.testing.assert_array_equal(r,[0,0,0,0,1,2,0])
        self.assertTrue(np.isinf(d[3]))
        self.assertAlmostEqual(d[1],4/3)
        with self.assertRaises(ValueError): rank([[np.nan,0]])

    def test_repeat(self):
        a=optimize(731,12,4)
        b=optimize(731,12,4)
        np.testing.assert_array_equal(a['blocks'],b['blocks'])
        self.assertEqual(len({m.tobytes() for m in a['blocks']}),12)
        for m in a['blocks']:
            np.testing.assert_array_equal(project(expand(m)),expand(m))
        self.assertTrue((a['responses'][a['parents'],2]<=15).all())
