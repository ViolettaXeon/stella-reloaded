"""Prepare legacy-engine level data, preserving source geometry and refusing missing runtime adapters."""
from pathlib import Path
import json,copy,hashlib,math,collections
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT.parent/'reloaded-analysis'
BIRDS={'StellaBird':'Stella','PoppyBird':'Poppy'}
JOINTS={'Weld':2,'Revolute':3}
def lua(v):
 if v is None:return 'nil'
 if isinstance(v,bool):return 'true' if v else 'false'
 if isinstance(v,(float,int)):
  if not math.isfinite(v):raise ValueError('nonfinite geometry')
  return repr(v)
 if isinstance(v,str):return json.dumps(v,ensure_ascii=False)
 if isinstance(v,list):return '{'+','.join(lua(x) for x in v)+'}'
 if isinstance(v,dict):return '{'+','.join('['+lua(k)+']='+lua(x) for k,x in v.items())+'}'
 raise TypeError(type(v))
def adapt(source):
 level=copy.deepcopy(source);world=level['world'];birds=[]
 for name,obj in list(world.items()):
  if obj['definition'] in BIRDS:
   birds.append({'actor':BIRDS[obj['definition']],'startNumber':obj['startNumber'],'source_name':name,'source_definition':obj['definition'],'source_transform':copy.deepcopy(obj)})
   del world[name]
 birds.sort(key=lambda b:b['startNumber'])
 if [b['startNumber'] for b in birds]!=list(range(1,len(birds)+1)):raise ValueError('ambiguous bird lineup')
 for name,joint in level['joints'].items():
  if joint['type'] not in JOINTS:raise ValueError('Unsupported joint: '+str(joint['type']))
  for endpoint in ['end1','end2']:
   if joint[endpoint] not in world:raise ValueError('Unresolved joint endpoint '+joint[endpoint])
  joint['type']=JOINTS[joint['type']]
  if 'coordinateType' in joint:joint['coordType']=joint.pop('coordinateType')
 return level,birds

def build():
 raw=(SOURCE/'extracted/levels/Caves/Caves_level_01.json').read_bytes();source=json.loads(raw);level,birds=adapt(source)
 old=set(json.loads((SOURCE/'original-block-names.json').read_text()));aliases=json.loads((SOURCE/'definition-alias-candidates.json').read_text())
 counts=collections.Counter(o['definition'] for o in level['world'].values());missing={k:v for k,v in counts.items() if k not in old}
 manifest={'source_sha256':hashlib.sha256(raw).hexdigest(),'source_objects':len(source['world']),'scene_objects':len(level['world']),'bird_lineup':birds,'joints':len(level['joints']),'joint_type_mapping':JOINTS,'joint_mapping_status':'enum and field conversion implemented; runtime force/anchor equivalence pending','geometry_transforms_modified':False,'definition_names_modified':False,'missing_definitions':missing,'alias_candidates':{k:aliases[k] for k in missing if k in aliases},'runtime_gate':'blocked until definitions, theme and camera adapters are validated','playable':False}
 out=ROOT/'generated';out.mkdir(exist_ok=True)
 (out/'level-scene.json').write_text(json.dumps(level,indent=2));(out/'import-manifest.json').write_text(json.dumps(manifest,indent=2))
 # This file is intentionally outside mods/ and refuses to launch incomplete data.
 guard='-- Development only. Not included in the shipping APK.\nlocal required='+lua(sorted(missing))+'\nfor _,name in ipairs(required) do\n if not blockTable or not blockTable.blocks[name] then error("Caves adapter missing: "..name) end\nend\n'
 (out/'Caves_level_01.lua').write_text(guard+'\n'.join(k+' = '+lua(v) for k,v in level.items())+'\nfilename = "Caves_level_01.lua"\n')
 (out/'bird-lineup.json').write_text(json.dumps(birds,indent=2))
 print(json.dumps({'scene_objects':len(level['world']),'birds':[b['actor'] for b in birds],'joints':len(level['joints']),'missing_definition_count':len(missing),'alias_candidates':len(manifest['alias_candidates']),'playable':False},indent=2))
 return source,level,birds
if __name__=='__main__':build()
