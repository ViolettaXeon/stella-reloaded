"""Generate a scoped adapter for Stella's original createObject path."""
from pathlib import Path
import json,copy
from import_level import lua
P=Path(__file__).resolve().parent;out=P/'integration/data';out.mkdir(parents=True,exist_ok=True)
profiles=json.loads((P/'generated/block-profiles.json').read_text())['profiles'];source={r['name']:r['data'] for r in json.loads((P/'generated/decoded-block-definitions.json').read_text())};bindings={r['definition']:r['sprites'] for r in json.loads((P/'source-sprite-bindings.json').read_text())};physics={(r['source_file'],r['path_id']):r['data'] for r in json.loads((P/'source-physics-materials.json').read_text())};defs={};diagnostics=[]
for p in profiles:
 name=p['definition'];d=copy.deepcopy(p['legacy_field_candidates']);d['defence']=d.pop('defense',d.get('defence'));d['definition']='REV_CAVES_'+name;d['revampedSourceDefinition']=name
 d['particlesDestroyed']='';d['revampedDestructionEffectsPending']=True
 d['damageFactors']=copy.deepcopy(p['damage_multipliers']['values']);d['damageFactors']['default']=p['damage_multipliers']['default']
 sprites=bindings[name];d['sprite']=sprites[0]['native_sprite_name'] if sprites else '';d['scale']=20/(sprites[0]['pixels_per_unit']*10) if sprites else 1
 body=p['source_body'];mat=None
 if body:
  ref=body['m_Material'];mat=physics.get(('resources.assets',ref['m_PathID']))
  d['physicsObjectType']={0:'dynamic',1:'kinematic',2:'static'}[body['m_BodyType']]
 if mat:
  d.setdefault('friction',mat['friction']);d.setdefault('restitution',mat['bounciness'])
 # Pure decorations have no fixture and never use these coefficients.
 elif p['colliders']:raise ValueError('Missing actual physical material '+name)
 else:d.setdefault('friction',0);d.setdefault('restitution',0)
 colliders=[c for c in p['colliders'] if c['enabled']]
 if len(colliders)>1:
  d['revampedCompoundPending']=True;diagnostics.append({'definition':name,'reason':'compound actor collider; original Stella bird controller will be used for actors'})
 c=colliders[0] if colliders else None
 if c is None:d['type']='none'
 elif c['shape']=='instance_generated_polygon':d.update(type='polygon',width=1,height=1)
 elif c['shape']=='circle':
  if any(c['center'].values()):d['revampedOffsetCirclePending']=True
  d.update(type='circle',radius=c['radius'])
 elif c['shape']=='box' and not any(c['center'].values()):d.update(type='box',width=c['width'],height=c['height'])
 else:
  if c['shape']=='box':
   x,y=c['center']['x'],c['center']['y'];w,h=c['width']/2,c['height']/2;verts=[{'x':x-w,'y':y-h},{'x':x+w,'y':y-h},{'x':x+w,'y':y+h},{'x':x-w,'y':y+h}]
  else:
   assert len(c['paths'])==1,name;verts=c['paths'][0]
  d.update(type='polygon',width=1,height=1,vertices=[{'x':v['x']+.5,'y':v['y']+.5} for v in verts])
 if c and c['is_trigger']:
  d['isSensor']=True;d['sensorType']='killing' if name=='BLOCK_SENSOR_BOX_WATER' else 'revamped_unmapped';d['isWater']=False
  # Source water behavior is not yet adapted: retain trigger metadata without claiming a water simulation.
  d['revampedSensorBehaviorPending']=True;d['sensorType']='revamped_unmapped'
 defs[d['definition']]=d
manifest=json.loads((P/'generated/native-sprite-manifest.json').read_text());sheets=['images/1024x768/'+r['sheet'] for r in manifest['bindings']]
normalized=json.loads((P/'generated/normalized-scene.json').read_text());scene=normalized['scene'];actors=normalized['actors'];cameras=json.loads((P/'generated/camera-adapters.json').read_text())['cameras'];code='''-- Source-backed Caves adapter. Development integration; not a shipped game mode.
RevampedCaves=RevampedCaves or {}
local M=RevampedCaves
M.developmentOnly=true;M.canShip=false
local function assert(condition,message) if not condition then _G.error(message or "Caves integration check failed") end return condition end
'''+ 'local definitions='+lua(defs)+'\nlocal sheets='+lua(sheets)+'\nlocal actors='+lua(actors)+'\nlocal cameras='+lua(cameras)+'\nlocal scene='+lua(scene)+'''
local function clone(v,seen)
 if type(v)~="table" then return v end
 seen=seen or {};if seen[v] then return seen[v] end
 local out={};seen[v]=out;for k,x in pairs(v) do out[k]=clone(x,seen) end;return out
end
local function metadataCopy(v)
 local out={};for k,x in pairs(v or {}) do out[k]=x end;return out
end
function M.register()
 assert(blockTable and blockTable.blocks,"Stella block table is not initialized")
 if M.registered then return M.definitionCount end
 for name in pairs(definitions) do assert(blockTable.blocks[name]==nil,"Caves namespace conflict: "..name) end
 for _,sheet in ipairs(sheets) do _G.ResourceManager.native_createSpriteSheet(sheet) end
 local count=0
 for name,d in pairs(definitions) do
  local definition=clone(d)
  if blockTable.materials[definition.material]==nil then
   local sourceMaterial=definition.material;local scoped="REV_CAVES_MATERIAL_"..sourceMaterial
   definition.revampedSourceMaterial=sourceMaterial;definition.material=scoped
   if blockTable.materials[scoped]==nil then
    blockTable.materials[scoped]={density=definition.density,friction=definition.friction,restitution=definition.restitution,strength=definition.strength,defence=definition.defence,damageFactors=clone(definition.damageFactors),particlesDestroyed="",destroyedSound="",collision=true,revampedEffectsPending=true}
   end
  end
  blockTable.blocks[name]=definition;count=count+1
 end
 M.registered=true;M.definitionCount=count;return count
end
function M.prepareObjects()
 assert(M.registered,"Register Caves before preparing a level")
 local output={}
 for name,obj in pairs(scene.world) do
  local v=clone(obj);v.definition="REV_CAVES_"..obj.definition
  v.angle=v.angle or 0
  -- Source level flips must not be passed as negative physical widths.
  local sx,sy=v.scaleX or 1,v.scaleY or 1
  if v.points or sx~=1 or sy~=1 or v.width or v.height or v.radius then
   local base=clone(blockTable.blocks[v.definition]);local variant="REV_CAVES_INSTANCE_DEF_"..name
   if v.points then
    base.vertices={};base.type="polygon";base.width=1;base.height=1
    for _,p in ipairs(v.points) do table.insert(base.vertices,{x=.5+p.x*sx,y=.5+p.y*sy}) end
   elseif base.type=="polygon" then
    local vertices={};for _,p in ipairs(base.vertices) do table.insert(vertices,{x=.5+(p.x-.5)*sx,y=.5+(p.y-.5)*sy}) end;base.vertices=vertices
   elseif base.type=="box" then base.width=base.width*math.abs(sx);base.height=base.height*math.abs(sy)
   elseif base.type=="circle" then assert(math.abs(sx)==math.abs(sy),"Elliptical collider unsupported");base.radius=base.radius*math.abs(sx) end
   if v.width then base.width=v.width end;if v.height then base.height=v.height end;if v.radius then base.radius=v.radius end
   base.horFlip=sx<0;base.definition=variant
   assert(blockTable.blocks[variant]==nil or blockTable.blocks[variant].revampedSourceDefinition==obj.definition,"Caves variant conflict")
   blockTable.blocks[variant]=base;v.definition=variant
  end
  v.revampedSourceName=name;v.revampedSourceScaleX=sx;v.revampedSourceScaleY=sy;v.scaleX=nil;v.scaleY=nil;v.points=nil;v.width=nil;v.height=nil;v.radius=nil
  output[name]=v
 end
 return output
end
function M.createProbe(prefix,offsetX)
 M.register();local entries=M.prepareObjects();local created={}
 local ok,err=pcall(function()
  for source,obj in pairs(entries) do
   local name=prefix..source;local d=blockTable.blocks[obj.definition]
   assert(not d.revampedCompoundPending and not d.revampedOffsetCirclePending,"Unsupported actor collider in world: "..source)
   createObject(blockTable,obj.definition,name,obj.x+offsetX,obj.y,nil,nil,nil,nil,nil,obj.vertices,obj.z_order,true)
   table.insert(created,name);setAngle(name,obj.angle)
   objects.world[name].revampedSourceName=source
   objects.world[name].revampedSourceDefinition=d.revampedSourceDefinition
  end
 end)
 if not ok then
  for _,name in ipairs(created) do removeObject(name);levelGoals[name]=nil end
  error(err)
 end
 return created
end
function M.removeProbe(names)
 for _,name in ipairs(names) do removeObject(name);levelGoals[name]=nil end
end
function M.makeLevel()
 local level=clone(scene);level.world=M.prepareObjects();level.counts={};level.physicsToWorld=20;level.filename="RevampedCaves_L01.lua"
 for _,actor in ipairs(actors) do
  local v=clone(actor.spawn_transform);v.definition=actor.actor;v.name=actor.source_name;v.angle=v.angle or 0;v.scaleX=nil;v.scaleY=nil
  level.world[v.name]=v
 end
 for key,c in pairs(cameras) do level[key]=clone(c.legacy) end
 level.theme=g_defaultTheme
 return level
end
function M.installEpisode()
 M.register()
 if not M.originalInitializeObject then
  M.originalInitializeObject=initializeObject
  initializeObject=function(key,obj)
   if levelName~="RevampedCaves_L01" then return M.originalInitializeObject(key,obj) end
   local previous=countsSaved;countsSaved=true
   local ok,result=pcall(M.originalInitializeObject,key,obj);countsSaved=previous
   if not ok then _G.error(result) end
   assert(objects.world[obj.name],"Caves authored object name lost: "..obj.name)
   return result
  end
 end
 if not actions.myLevels.RevampedCaves then
  actions.myLevels.RevampedCaves={"RevampedCaves_L01"}
  table.insert(actions.myEpisodes,"RevampedCaves")
  local registered=false
  for _,folders in pairs(actions.myLevelFolders) do
   for _,folder in ipairs(folders) do if folder=="Chapter01" then table.insert(folders,"RevampedCaves");registered=true;break end end
   if registered then break end
  end
  assert(registered,"Original episode folder list missing")
  local metadata={tutorialType="none"}
  metadata.tutorial=nil;metadata.theme=g_defaultTheme;metadata.isRevampedCavesDevelopment=true
  actions.myLevelsMetadata.RevampedCaves_L01=metadata
  actions.myEpisodesMetadata.RevampedCaves=metadataCopy(actions.myEpisodesMetadata.Chapter01)
  starTable.RevampedCaves_L01={goldScore=scene.scores.Gold,silverScore=scene.scores.Silver}
 end
end
M.sourceScene=scene
'''
(out/'revamped-caves.lua').write_text(code)
levels=out/'levels'
if levels.is_symlink():levels.unlink()
levels.mkdir(exist_ok=True)
for f in (P.parent/'native-audit-0.6/data/levels').iterdir():
 dest=levels/f.name
 if not dest.exists():dest.symlink_to(f.resolve(),target_is_directory=f.is_dir())
chapter=levels/'RevampedCaves';chapter.mkdir(exist_ok=True)
(chapter/'RevampedCaves_L01.lua').write_text('local data=RevampedCaves.makeLevel();for key,value in pairs(data) do getfenv(1)[key]=value end\n')
(P/'generated/runtime-registration.json').write_text(json.dumps({'definitions':len(defs),'world_objects':len(scene['world']),'namespace':'REV_CAVES_','original_definitions_overwritten':False,'physical_materials_read_from_unity':True,'actors_pending':diagnostics,'full_gameplay_ready':False},indent=2));print('Generated original-engine adapter:',len(defs),'definitions;',len(scene['world']),'scene objects')
