"""Convert unambiguous Unity collider geometry to Stella units; no inferred filler terrain."""
from pathlib import Path
import json,math
ROOT=Path(__file__).resolve().parent
UNIT_SCALE=.1

def collider(c):
 d=c['data'];offset=d.get('m_Offset',{'x':0,'y':0});center={'x':offset['x']*UNIT_SCALE,'y':-offset['y']*UNIT_SCALE}
 common={'center':center,'source_type':c['type'],'enabled':bool(d.get('m_Enabled',1)),'is_trigger':bool(d.get('m_IsTrigger',False)),'source_density':d.get('m_Density')}
 if c['type']=='BoxCollider2D':return {**common,'shape':'box','width':d['m_Size']['x']*UNIT_SCALE,'height':d['m_Size']['y']*UNIT_SCALE}
 if c['type']=='CircleCollider2D':return {**common,'shape':'circle','radius':d['m_Radius']*UNIT_SCALE}
 if c['type']=='PolygonCollider2D':
  paths=d['m_Points']['m_Paths']
  if not paths:return {**common,'shape':'instance_generated_polygon','resolved':False,'reason':'Prefab has no polygon. Level-specific points require the Unity generation rule; no shape is guessed.'}
  return {**common,'center':{'x':0,'y':0},'source_offset':center,'offset_baked_into_vertices':True,'shape':'polygon','paths':[[{'x':(v['x']+offset['x'])*UNIT_SCALE,'y':-(v['y']+offset['y'])*UNIT_SCALE} for v in path] for path in paths],'resolved':True}
 raise ValueError('Unsupported collider '+c['type'])

def build():
 source=json.loads((ROOT/'source-prefab-geometry.json').read_text());items=[]
 for prefab in source:
  body=next((c['data'] for c in prefab['components'] if c['type']=='Rigidbody2D'),None)
  shapes=[collider(c) for c in prefab['components'] if c['type'] in ['BoxCollider2D','CircleCollider2D','PolygonCollider2D']]
  items.append({'definition':prefab['name'],'source_body':body,'colliders':shapes,'gameplay_callbacks_ported':False,'density_and_mass_mapping_validated':False})
 result={'source_to_stella_length':UNIT_SCALE,'local_y_axis':'Unity Y-up -> Stella Y-down','calibration':'BLOCK_WOOD_STELLA_1X4_1 collider 4x1 -> original BLOCK_WOOD_1X4_1 dimensions .4x.1. Shared first-level fruit/slingshot positions also have factor 10.','objects':items,'full_level_playable':False}
 (ROOT/'generated/collider-adapters.json').write_text(json.dumps(result,indent=2));print('Converted collider definitions:',len(items));return result
if __name__=='__main__':build()
