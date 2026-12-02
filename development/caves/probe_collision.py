from pathlib import Path
import json,sys,subprocess,shutil
from import_level import lua
P=Path(__file__).resolve().parent;source=json.loads((P/'generated/collider-adapters.json').read_text());rock=next(x for x in source['objects'] if x['definition']=='BLOCK_CAVES_ROCK_4')['colliders'][0]
without_rock='--without-rock' in sys.argv
base=P/'native-collision-probe/data';base.mkdir(parents=True,exist_ok=True)
for f in (P.parent/'native-audit-0.6/data').iterdir():
 if f.is_dir() and not (base/f.name).exists():(base/f.name).symlink_to(f.resolve(),target_is_directory=True)
vertices=rock['paths'][0]
script='''-- Geometry contact probe, not a playable level.
function update(dt,t) end
function draw() end
function updatePhysics(dt) end
function removeBlocks() end
function blockCollision(...) end
scoreTable={blocks={score=0}}
clearVertices()
'''
for v in vertices:script+='addVertex('+str(v['x'])+','+str(v['y'])+')\n'
script+='''createPolygon("caves_rock_probe","",0,4,2,2,0,0.6,0,true,false,1)
createCircle("caves_ball_probe","",0,0,0.1,1,0.5,0,true,false,2)
setWorldGravity(0,9.81)
setPhysicsEnabled(true)
'''
(base/'probe.lua').write_text(script)
if without_rock:
 script=script.replace('createPolygon("caves_rock_probe","",0,4,2,2,0,0.6,0,true,false,1)','')
 (base/'probe.lua').write_text(script)
check='local ball=objects.world.caves_ball_probe; assert(ball.y>2.5 and ball.y<3.8,"rock contact failed, ballY="..tostring(ball.y)); cavesContact={ballX=ball.x,ballY=ball.y,rockY=objects.world.caves_rock_probe.y,realNativePhysics=true};saveLuaFile("contact-result.lua","cavesContact",false)'
if without_rock:check='local ball=objects.world.caves_ball_probe;assert(ball.y>10,"free fall control did not fall");cavesContact={ballX=ball.x,ballY=ball.y,realNativePhysics=true};saveLuaFile("contact-result.lua","cavesContact",false)'
check='local function assert(c,m) if not c then _G.error(m or "Native verification failed") end end\n'+check
label='free-fall' if without_rock else 'contact'
r=subprocess.run([str(P.parent/'rehost/target/android/stella-headless'),'--data',str(base),'--script','probe.lua','--frames','300','--eval',check],capture_output=True,text=True);(P/('native-'+label+'-probe.log')).write_text(r.stdout+r.stderr);print(r.stdout+r.stderr)
if r.returncode==0:
 target=P/('generated/native-'+label+'-result.lua');shutil.copyfile(base.parent/'appdata/contact-result.lua',target);print(target.read_text())
raise SystemExit(r.returncode)
