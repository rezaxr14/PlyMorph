import unittest
import numpy as np
from check_drops import audit

class DropTests(unittest.TestCase):
    def test_recovery_after_first_drop(self):
        result = audit(np.array([0.,1.,1.,2.,3.]),np.array([0.,100.,90.,125.,75.]),100)
        self.assertAlmostEqual(result['drops'][10]['missed_pct'],20)
        self.assertEqual(result['drops'][15]['peak_kN'],.125)
        self.assertNotIn(50,result['drops'])
        self.assertAlmostEqual(result['work_J'],.2575)

    def test_no_trigger_at_zero(self):
        result = audit(np.array([0.,2.,3.]),np.array([0.,1000.,500.]),1000)
        self.assertEqual(result['drops'][50]['mm'],3.)
        self.assertAlmostEqual(result['work_J'],1.75)
