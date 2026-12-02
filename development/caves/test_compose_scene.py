import math,unittest
from compose_scene import mul,trs,sprite_matrix,decompose
class ComposeTests(unittest.TestCase):
 def test_parent_rotation_moves_child(self):
  m=mul(trs(5,8,math.pi/2),trs(2,0,0));self.assertAlmostEqual(m[4],5);self.assertAlmostEqual(m[5],10)
 def test_unity_child_y_and_rotation_are_reflected(self):
  s={'transform_chain':[{'m_LocalPosition':{'x':2,'y':3},'m_LocalRotation':{'x':0,'y':0,'z':math.sin(math.pi/4),'w':math.cos(math.pi/4)},'m_LocalScale':{'x':1,'y':1}}],'renderer':{},'pixels_per_unit':20}
  x,y,sx,sy,a=decompose(sprite_matrix({'x':1,'y':2},s));self.assertAlmostEqual(x,1.2);self.assertAlmostEqual(y,1.7);self.assertAlmostEqual(a,-math.pi/2);self.assertAlmostEqual(sx,.005)
 def test_mirror_preserves_negative_determinant(self):
  x,y,sx,sy,a=decompose(trs(0,0,.4,-2,3));self.assertLess(sx*sy,0)
 def test_shear_is_rejected(self):
  with self.assertRaises(ValueError):decompose((1,0,.5,1,0,0))
if __name__=='__main__':unittest.main()
