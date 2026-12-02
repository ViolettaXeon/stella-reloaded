import unittest,math,json
from terrain import convert_points,P
def area(points):return sum(a['x']*b['y']-b['x']*a['y'] for a,b in zip(points,points[1:]+points[:1]))/2
class TerrainTests(unittest.TestCase):
 def test_concave_shape_preserves_count_and_area_under_axis_reflection(self):
  src=[{'x':x,'y':y} for x,y in [(0,0),(4,0),(4,1),(1,1),(1,4),(0,4)]];dst=convert_points(src)
  self.assertEqual(len(src),len(dst));self.assertAlmostEqual(area(dst),-area(src)*.01)
 def test_small_polygons_are_not_enlarged_by_guessed_factor(self):
  src=json.loads((P/'generated/level-scene.json').read_text())['world']['StaticBlockPolygonFill_1']['points'];r=convert_points(src);self.assertLess(max(p['x'] for p in r)-min(p['x'] for p in r),.1)
 def test_all_source_instance_vertices_survive(self):
  level=json.loads((P/'generated/level-scene.json').read_text())
  for obj in level['world'].values():
   if 'points' in obj:self.assertEqual(len(convert_points(obj['points'])),len(obj['points']))
 def test_invalid_geometry_fails(self):
  for ps in [[],[{'x':0,'y':0}]*3,[{'x':0,'y':0},{'x':1,'y':1},{'x':math.nan,'y':0}]]:
   with self.assertRaises(ValueError):convert_points(ps)
if __name__=='__main__':unittest.main()
