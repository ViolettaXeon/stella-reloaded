import unittest,copy
from import_level import build,adapt
class ImportTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.source,cls.level,cls.birds=build()
 def test_geometry_and_polygon_points_preserved(self):
  for k,v in self.level['world'].items():self.assertEqual(v,self.source['world'][k])
  self.assertEqual(len(self.source['world']),len(self.level['world'])+len(self.birds))
 def test_original_bird_order(self):
  self.assertEqual([b['actor'] for b in self.birds],['Stella','Poppy','Stella','Stella','Stella'])
 def test_joint_endpoints_and_parameters_preserved(self):
  for key,j in self.level['joints'].items():
   original=self.source['joints'][key]
   for field,value in original.items():
    if field not in ['type','coordinateType']:self.assertEqual(j[field],value)
   self.assertIn(j['type'],[2,3]);self.assertIn(j['end1'],self.level['world']);self.assertIn(j['end2'],self.level['world'])
 def test_duplicate_bird_order_is_rejected(self):
  data=copy.deepcopy(self.source);data['world']['PoppyBird_1']['startNumber']=1
  with self.assertRaises(ValueError):adapt(data)
 def test_unknown_joint_does_not_silently_degrade(self):
  data=copy.deepcopy(self.source);next(iter(data['joints'].values()))['type']='Unknown'
  with self.assertRaises(ValueError):adapt(data)
if __name__=='__main__':unittest.main()
