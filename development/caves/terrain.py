"""Reloaded instance polygons: SetupCollider copies PolygonPoint(x,y) directly to Unity."""
from pathlib import Path
import json,math,hashlib
P=Path(__file__).resolve().parent
TERRAIN={'StaticBlockPolygonFill','StaticBackgroundBlockPolygonFill'}
def convert_points(points,length_scale=.1):
 if len(points)<3:raise ValueError('Terrain needs at least three vertices')
 output=[]
 for p in points:
  if not all(isinstance(p[k],(int,float)) and math.isfinite(p[k]) for k in ['x','y']):raise ValueError('Invalid terrain vertex')
  output.append({'x':p['x']*length_scale,'y':-p['y']*length_scale})
 area=sum(a['x']*b['y']-b['x']*a['y'] for a,b in zip(output,output[1:]+output[:1]))/2
 if abs(area)<1e-10:raise ValueError('Degenerate terrain polygon')
 return output

def build():
 scene=json.loads((P/'generated/normalized-scene.json').read_text())['scene'];out=[]
 for name,obj in scene['world'].items():
  if obj['definition'] not in TERRAIN:continue
  c,s=math.cos(obj.get('angle',0)),math.sin(obj.get('angle',0));vertices=[]
  for p in obj['points']:
   x,y=p['x']*obj.get('scaleX',1),p['y']*obj.get('scaleY',1);vertices.append({'x':obj['x']+c*x-s*y,'y':obj['y']+s*x+c*y})
  out.append({'name':name,'definition':obj['definition'],'source_points_preserved':True,'local_vertices':obj['points'],'world_vertices':vertices,'background':obj['definition'].startswith('StaticBackground'),'collision_layer_mapping_validated':False})
 report={'source_rule_verified_statically':True,'source_method':'GameModel.Factory.BlockFactory.SetupCollider','method_address':'0x3820658','point_lambda_address':'0x3824390','point_lambda_rule':'ldp s0,s1,[x1,#0x10]; return Vector2(x,y), no scaling or axis flip','position_rule':'SetupTransformConfiguration at 0x3822d70 negates WorldBlock.y before Unity set_position','stella_rule':'source point x * 0.1; source point y * -0.1; level position x,y * 0.1','no_extra_factor_81':True,'instances':out,'gameplay_ready':False}
 (P/'generated/terrain-geometry.json').write_text(json.dumps(report,indent=2));print('Converted terrain polygons:',len(out));return report
if __name__=='__main__':build()
