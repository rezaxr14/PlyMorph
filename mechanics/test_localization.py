import unittest
from localization import states, np

class DamageMaps(unittest.TestCase):
    def test_area_and_irreversibility(self):
        for level in (1,2,4):
            vertices, rows, maps = states(level)
            # Independent polygon area from the shoelace formula.
            x,y = vertices.transpose(2,0,1)
            area = abs((x*np.roll(y,-1,axis=1)-y*np.roll(x,-1,axis=1)).sum(axis=1))/2
            last = np.zeros(len(area),dtype=int)
            for key in sorted(rows,key=lambda k: rows[k]['state']):
                current = maps[key]
                np.testing.assert_array_equal(current & last,last)
                for mode,bits in [('fiber',1),('interfiber',2),('union',3)]:
                    metrics = rows[key][mode]
                    self.assertAlmostEqual(metrics['area_mm2'],area[(current & bits)>0].sum())
                    self.assertAlmostEqual(metrics['area_mm2'],metrics['central_mm2']+metrics['ends_mm2'])
                last = current
            self.assertLess(rows['before_drop']['state'],rows['first_drop']['state'])
            self.assertLessEqual(rows['first_drop']['state'],rows['settled_drop']['state'])
