"""Check integration inputs that can silently change native object behavior."""
import unittest,json,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent
class RuntimeDataTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  import runpy
  cls.runtime=runpy.run_path(str(P/'build_runtime.py'));cls.defs=cls.runtime['defs']
 def test_every_source_definition_has_distinct_namespace(self):
  self.assertEqual(len(self.defs),77)
  self.assertTrue(all(k.startswith('REV_CAVES_') for k in self.defs))
 def test_native_defence_spelling_and_physical_material_values(self):
  d=self.defs['REV_CAVES_BLOCK_WOOD_STELLA_1X4_1']
  self.assertEqual(d['defence'],2.5);self.assertNotIn('defense',d)
  self.assertEqual(d['friction'],1.5);self.assertAlmostEqual(d['restitution'],.2)
 def test_polygon_vertices_preserve_exact_imported_geometry(self):
  source=json.loads((P/'generated/collider-adapters.json').read_text())['objects'];g=next(x for x in source if x['definition']=='BLOCK_CAVES_ROCK_4')['colliders'][0]['paths'][0]
  d=self.defs['REV_CAVES_BLOCK_CAVES_ROCK_4'];self.assertEqual(len(g),len(d['vertices']))
  for a,b in zip(g,d['vertices']):self.assertAlmostEqual(a['x'],b['x']-.5);self.assertAlmostEqual(a['y'],b['y']-.5)
 def test_water_remains_a_trigger_with_explicit_pending_behavior(self):
  d=self.defs['REV_CAVES_BLOCK_SENSOR_BOX_WATER'];self.assertTrue(d['isSensor']);self.assertTrue(d['revampedSensorBehaviorPending'])
if __name__=='__main__':unittest.main()
