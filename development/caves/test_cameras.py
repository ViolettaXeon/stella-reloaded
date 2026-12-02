import unittest,json
from cameras import convert,visible_physics_bounds,P
class CameraTests(unittest.TestCase):
 def test_reference_bounds_match_source_code_equations(self):
  cameras=json.loads((P/'generated/normalized-scene.json').read_text())['source_cameras']
  for root in cameras.values():
   s=root['ipad'];c=convert(s);b=visible_physics_bounds(c)
   self.assertAlmostEqual(b['left'],(s['px']/20-51.2/s['sx']/2)*.1)
   self.assertAlmostEqual(b['right'],(s['px']/20+51.2/s['sx']/2)*.1)
   self.assertAlmostEqual(b['top'],(s['py']/20-38.4/s['sx']/2)*.1)
   self.assertAlmostEqual(b['bottom'],(s['py']/20+38.4/s['sx']/2)*.1)
 def test_unsupported_stretch_fails(self):
  with self.assertRaises(ValueError):convert({'anchor':'Center','stretch':'Vertical','sx':1,'px':0,'py':0})
if __name__=='__main__':unittest.main()
