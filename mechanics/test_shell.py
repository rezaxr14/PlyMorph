import unittest,json
from inverse_shell import build,out
from verify_shell_points import expected_sections

class ShellExport(unittest.TestCase):
    def test_round_trip(self):
        meta=build()
        for case,info in meta['cases'].items():
            lines=(out/(case+'.inp')).read_text().splitlines()
            expected=expected_sections(lines)
            self.assertEqual(len(expected),info['elements'])
            self.assertEqual(sum(expected.values()),info['section_points'])
            self.assertIn('*Element Output, directions=YES, ALLSECTIONPTS',lines)
            self.assertIn('GRIP_RIGHT, 2, 2, 0.',lines)

    def test_duplicate(self):
        lines=(out/'731.inp').read_text().splitlines()
        i=next(i for i,s in enumerate(lines) if s.startswith('*Elset, elset=GROUP'))
        lines.insert(i+1,lines[i+1])
        with self.assertRaises(ValueError): expected_sections(lines)
