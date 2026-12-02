"""Native contact and ray probes for all 14 source terrain polygons, isolated from gameplay."""
from pathlib import Path
import json,subprocess,shutil,sys
without_terrain="--without-terrain" in sys.argv
from import_level import lua
P=Path(__file__).resolve().parent;terrain=json.loads((P/'generated/terrain-geometry.json').read_text())['instances'];data=P/'native-terrain-probe/data';data.mkdir(parents=True,exist_ok=True)
for f in (P.parent/'native-audit-0.6/data').iterdir():
 if f.is_dir() and not (data/f.name).exists():(data/f.name).symlink_to(f.resolve(),target_is_directory=True)
code='''local function assert(c,m) if not c then _G.error(m or "Terrain check failed") end end
function update(dt,t) end
function draw() end
function updatePhysics(dt) end
function removeBlocks() end
scoreTable={blocks={score=0}}
terrainContacts={}
function blockCollision(a,b,...)
 local n=string.match(a,"^terrain_(%d+)$") or string.match(b,"^terrain_(%d+)$")
 if n then terrainContacts[tonumber(n)]=true end
end
'''
cases=[]
for i,t in enumerate(terrain,1):
 vs=t['local_vertices'];xs=[p['x'] for p in vs];ys=[p['y'] for p in vs];mx=(max(xs)+min(xs))/2;hits=[]
 for a,b in zip(vs,vs[1:]+vs[:1]):
  if min(a['x'],b['x'])<mx<max(a['x'],b['x']):hits.append(a['y']+(b['y']-a['y'])*(mx-a['x'])/(b['x']-a['x']))
 top=min(hits);ox=i*20;oy=4-min(ys);r=max(.003,min(.04,(max(xs)-min(xs))*.025));code+='clearVertices()\n'
 for p in vs:code+=f"addVertex({p['x']},{p['y']})\n"
 if not without_terrain:code+=f'createPolygon("terrain_{i}","",{ox},{oy},2,2,0,1,0,true,false,1)\n'
 if not without_terrain:code+=f'local hit=getRayCastedObjects({{x1={ox+mx},y1={oy+min(ys)-1},x2={ox+mx},y2={oy+max(ys)+1}}});assert(hit[1]=="terrain_{i}","terrain ray missed {i}")\n'
 code+=f'createCircle("ball_{i}","",{ox+mx},{oy+top-r-.02},{r},1,1,0,true,false,2)\n'
 cases.append({'index':i,'source':t['name'],'vertices':len(vs),'ray_surface_y':oy+top,'ball_radius':r})
code+='setWorldGravity(0,.5)\nsetPhysicsEnabled(true)\n';(data/'probe.lua').write_text(code)
check='for i=1,14 do assert(terrainContacts[i],"No native contact on terrain "..i) end;saveLuaFile("terrain-contact-result.lua","terrainContacts",false)'
if without_terrain:check='for i=1,14 do assert(not terrainContacts[i],"Unexpected terrain contact");assert(objects.world["ball_"..i].y>5,"Control ball did not fall") end;saveLuaFile("terrain-control-result.lua","terrainContacts",false)'
check='local function assert(c,m) if not c then _G.error(m or "Terrain contact coverage incomplete") end end;terrainPositions={};for i=1,14 do local o=objects.world["ball_"..i];terrainPositions[i]={x=o.x,y=o.y} end;saveLuaFile("terrain-positions.lua","terrainPositions",false);'+check
label='terrain-control' if without_terrain else 'terrain'
r=subprocess.run([str(P.parent/'rehost/target/android/stella-headless'),'--data',str(data),'--script','probe.lua','--frames','300','--eval',check],text=True,capture_output=True);(P/('native-'+label+'-probe.log')).write_text(r.stdout+r.stderr);print(r.stdout+r.stderr)
result={'isolated_geometry_test':True,'runtime':'stella-headless native physics','frames':300,'ray_check':'expected polygon name returned along vertical query','all_14_contact_and_ray_checks_passed':not without_terrain and r.returncode==0,'ray_checks_have_hard_failures':True,'callback_contact_coverage_established':r.returncode==0 and not without_terrain,'negative_control':without_terrain,'checks_passed':r.returncode==0,'source_collision_layer_matrix_validated':False,'gameplay_callbacks_replaced_for_isolation':True,'cases':cases};(P/('generated/native-'+label+'-result.json')).write_text(json.dumps(result,indent=2))
if r.returncode==0 and not without_terrain:shutil.copyfile(data.parent/'appdata/terrain-contact-result.lua',P/'generated/native-terrain-contacts.lua')
raise SystemExit(r.returncode)
