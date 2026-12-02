import unittest,json,math
from pathlib import Path
from adapt_geometry import build,collider
P=Path(__file__).resolve().parent
class GeometryTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.result=build();cls.source=json.loads((P/'source-prefab-geometry.json').read_text())
 def test_shared_wood_size_calibration(self):
  d=next(x for x in self.result['objects'] if x['definition']=='BLOCK_WOOD_STELLA_1X4_1')['colliders'][0]
  self.assertAlmostEqual(d['width'],.4);self.assertAlmostEqual(d['height'],.1)
 def test_source_polygon_vertices_are_not_replaced_with_boxes(self):
  for src,dst in zip(self.source,self.result['objects']):
   originals=[x['data']['m_Points']['m_Paths'] for x in src['components'] if x['type']=='PolygonCollider2D']
   converted=[x for x in dst['colliders'] if x['source_type']=='PolygonCollider2D']
   for paths,output in zip(originals,converted):
    if not paths:self.assertFalse(output['resolved']);continue
    self.assertEqual([len(p) for p in paths],[len(p) for p in output['paths']])
 def test_axis_conversion_and_offset(self):
  s=collider({'type':'PolygonCollider2D','data':{'m_Offset':{'x':2,'y':3},'m_Points':{'m_Paths':[[{'x':1,'y':4}]]}}})
  self.assertAlmostEqual(s['paths'][0][0]['x'],.3);self.assertAlmostEqual(s['paths'][0][0]['y'],-.7)
 def test_finite_and_positive_geometry(self):
  for obj in self.result['objects']:
   for c in obj['colliders']:
    for key in ['width','height','radius']:
     if key in c:self.assertTrue(math.isfinite(c[key]) and c[key]>0)
if __name__=='__main__':unittest.main()
