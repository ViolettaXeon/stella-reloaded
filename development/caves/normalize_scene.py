"""Convert level positions from Reloaded units; convert verified procedural collider points."""
from pathlib import Path
import json,copy
from adapt_geometry import UNIT_SCALE
from terrain import convert_points
P=Path(__file__).resolve().parent

def normalize(level,birds):
 scene=copy.deepcopy(level);unresolved=[]
 for name,obj in scene['world'].items():
  for key in ['x','y','width','height','radius']:
   if key in obj:obj[key]*=UNIT_SCALE
  if obj['definition'] in ['StaticBlockPolygonFill','StaticBackgroundBlockPolygonFill']:
   source_points=copy.deepcopy(obj['points'])
   obj['points']=convert_points(source_points,UNIT_SCALE)
   unresolved.append({'name':name,'definition':obj['definition'],'source_points':source_points,'converted_points':copy.deepcopy(obj['points']),'resolved':True,'evidence':'BlockFactory.SetupCollider 0x3820658 and point lambda 0x3824390'})
 for j in scene['joints'].values():
  for key in ['x1','y1','x2','y2']:
   if key in j:j[key]*=UNIT_SCALE
 for key in ['slingshotX','slingshotY','groundLevel']:
  if key in scene:scene[key]*=UNIT_SCALE
 actors=copy.deepcopy(birds)
 for actor in actors:
  actor['spawn_transform']=copy.deepcopy(actor['source_transform'])
  for key in ['x','y']:actor['spawn_transform'][key]*=UNIT_SCALE
 cameras={k:scene.pop(k) for k in ['birdCameraData','castleCameraData'] if k in scene}
 return {'length_scale':UNIT_SCALE,'scene':scene,'actors':actors,'source_cameras':cameras,'camera_adapter_validated':False,'procedural_polygons':unresolved,'terrain_geometry_rule_verified':True,'gameplay_ready':False,'force_mass_and_damage_adapters_validated':False}
if __name__=='__main__':
 level=json.loads((P/'generated/level-scene.json').read_text());birds=json.loads((P/'generated/bird-lineup.json').read_text());r=normalize(level,birds);(P/'generated/normalized-scene.json').write_text(json.dumps(r,indent=2));print('Positions and procedural polygon instances converted:',len(r['procedural_polygons']))
