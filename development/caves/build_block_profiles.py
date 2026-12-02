"""Prepare legacy field profiles from actual decoded source definitions; keep runtime gates."""
from pathlib import Path
import json
P=Path(__file__).resolve().parent
rows=json.loads((P/'generated/decoded-block-definitions.json').read_text());geometry={x['definition']:x for x in json.loads((P/'generated/collider-adapters.json').read_text())['objects']};sprites={x['definition']:x['sprites'] for x in json.loads((P/'source-sprite-bindings.json').read_text())};output=[]
def dictionary(x):return {'default':x.get('default'),'values':{e['key']:e['value'] for e in x.get('entries',[])}}
for r in rows:
 d=r['data'];b=d['m_blockData'];m=d['m_materialData'];g=geometry[r['name']];direct={k:m[k] for k in ['strength','density','densityInWater','forceX','forceY','controllable']};direct['defence']=m['defence']
 for k in ['group','materialName','levelGoal','specialty','tutorialInfo']:direct[{'materialName':'material'}.get(k,k)]=b[k]
 for k in ['destroyedScoreInc','damageScore']:
  if b[k]['hasValue']:direct[k]=b[k]['value']
 material=b['materialData'];direct['collision']=material['collision'];direct['z_order']=b['spriteData']['z_order']
 for old,new in [('friction','friction'),('bounciness','restitution')]:
  if material[old]['hasValue']:direct[new]=material[old]['value']
 output.append({'definition':r['name'],'decoded_all_source_bytes':r['all_bytes_consumed'],'legacy_field_candidates':direct,'source_block_data':b,'source_material_properties':m,'damage_multipliers':dictionary(d['m_damageFactors']['m_multipliers']),'damage_velocity_multipliers':dictionary(d['m_damageFactors']['m_velocities']),'colliders':g['colliders'],'source_body':g['source_body'],'sprite_parts':[s['native_sprite_name'] for s in sprites[r['name']]],'runtime_registered':False,'physical_material_defaults_validated':False,'damage_behavior_validated':False,'mass_and_force_equivalence_validated':False})
(P/'generated/block-profiles.json').write_text(json.dumps({'profile_count':len(output),'gameplay_ready':False,'profiles':output},indent=2));print('Prepared source-backed block profiles:',len(output))
