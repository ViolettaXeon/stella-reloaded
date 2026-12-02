import unittest,json,struct
from decode_definitions import decode,raws
class DefinitionTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.rows={x['name']:decode(x) for x in raws}
 def test_all_77_identifiers_and_component_bytes_match(self):
  self.assertEqual(len(self.rows),77)
  self.assertTrue(all(x['all_bytes_consumed'] for x in self.rows.values()))
 def test_reference_wood_material_parameters(self):
  m=self.rows['BLOCK_WOOD_STELLA_1X4_1']['data']['m_materialData']
  self.assertEqual(m['strength'],42);self.assertEqual(m['density'],1.5);self.assertEqual(m['defence'],2.5)
 def test_immovable_terrain_stays_static(self):
  for name in ['StaticBlockPolygonFill','StaticBackgroundBlockPolygonFill']:
   m=self.rows[name]['data']['m_materialData'];self.assertEqual(m['density'],0);self.assertEqual(m['defence'],100000)
 def test_pig_is_a_level_goal(self):self.assertTrue(self.rows['StellaPiglette']['data']['m_blockData']['levelGoal'])
 def test_truncated_and_trailing_component_data_are_rejected(self):
  for h in [raws[0]['raw_hex'][:-8],raws[0]['raw_hex']+'00000000']:
   with self.assertRaises((ValueError,AssertionError,struct.error)):decode({**raws[0],'raw_hex':h})
if __name__=='__main__':unittest.main()
