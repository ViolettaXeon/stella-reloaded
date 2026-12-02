import unittest,json,copy
from pathlib import Path
from normalize_scene import normalize
P=Path(__file__).resolve().parent
class UnitTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.level=json.loads((P/'generated/level-scene.json').read_text());cls.birds=json.loads((P/'generated/bird-lineup.json').read_text());cls.before=copy.deepcopy(cls.level);cls.result=normalize(cls.level,cls.birds)
 def test_positions_and_slingshot_have_same_length_scale(self):
  self.assertAlmostEqual(self.result['scene']['slingshotX'],-7.35)
  for name,obj in self.level['world'].items():
   for key in ['x','y']:
    if key in obj:self.assertAlmostEqual(self.result['scene']['world'][name][key],obj[key]/10)
 def test_no_source_mutation(self):self.assertEqual(self.level,self.before)
 def test_bird_positions_and_order_preserved(self):
  self.assertEqual([x['actor'] for x in self.result['actors']],['Stella','Poppy','Stella','Stella','Stella'])
  self.assertAlmostEqual(self.result['actors'][0]['spawn_transform']['x'],-7.7)
 def test_procedural_ground_not_silently_invented(self):
  self.assertEqual(len(self.result['procedural_polygons']),14)
  for p in self.result['procedural_polygons']:
   self.assertEqual(p['source_points'],self.level['world'][p['name']]['points']);self.assertTrue(p['resolved'])
   for source,converted in zip(p['source_points'],p['converted_points']):
    self.assertAlmostEqual(converted['x'],source['x']*.1);self.assertAlmostEqual(converted['y'],-source['y']*.1)
 def test_camera_and_physics_uncertainties_are_explicit(self):
  self.assertFalse(self.result['camera_adapter_validated']);self.assertFalse(self.result['gameplay_ready']);self.assertIn('birdCameraData',self.result['source_cameras'])
if __name__=='__main__':unittest.main()
