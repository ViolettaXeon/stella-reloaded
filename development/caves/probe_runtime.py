"""Exercise registration and object construction through unmodified Stella Lua."""
from pathlib import Path
import json,os,subprocess,shutil
P=Path(__file__).resolve().parent;data=P/'integration/data';base=P/'native-sprite-probe/data'
for f in base.iterdir():
 if f.is_dir() and not (data/f.name).exists():(data/f.name).symlink_to(f.resolve(),target_is_directory=True)
code='''local function assert(c,m) if not c then _G.error(m or "Runtime integration check failed") end end
loadLuaFile("revamped-caves.lua","",false,false)
local originalWood=blockTable.blocks.BLOCK_WOOD_1X4_1
local originalPig=blockTable.blocks.pig_small
assert(RevampedCaves.register()==77)
assert(RevampedCaves.register()==77,"Registration must be idempotent")
assert(blockTable.blocks.BLOCK_WOOD_1X4_1==originalWood and blockTable.blocks.pig_small==originalPig,"Original definitions changed")
local previousCountsSaved=countsSaved;countsSaved=true
local names=RevampedCaves.createProbe("REV_CAVES_PROBE_",1000)
countsSaved=previousCountsSaved
assert(#names==222,"Not all source scene objects created")
local goals,wood,terrain=0,0,0
for _,name in ipairs(names) do
 local o=objects.world[name];assert(o and o.definition,"Original createObject did not produce full Lua object")
 if o.levelGoal then assert(levelGoals[name]==o,"Pig not registered as level goal");goals=goals+1 end
 if o.revampedSourceDefinition=="BLOCK_WOOD_STELLA_1X4_1" then assert(o.strength==42 and o.defence==2.5,"Wood gameplay values lost");wood=wood+1 end
 if string.find(o.revampedSourceDefinition,"PolygonFill") then terrain=terrain+1 end
end
assert(goals>0 and wood>0 and terrain==14,"Incomplete Caves world")
runtimeCavesResult={objects=#names,goals=goals,wood=wood,terrain=terrain,definitions=77,originalCreateObject=true,originalDefinitionsUnchanged=true,gameplayReady=false}
RevampedCaves.removeProbe(names)
for _,name in ipairs(names) do assert(objects.world[name]==nil and levelGoals[name]==nil,"Probe cleanup failed") end
saveLuaFile("runtime-caves-result.lua","runtimeCavesResult",false)
'''
(data/'runtime-probe.lua').write_text(code);env=os.environ.copy();env['VK_ICD_FILENAMES']='/usr/lib/chromium/vk_swiftshader_icd.json'
cmd=[str(P.parent/'rehost/target/android/stella-app'),'--data',str(data),'--width','640','--height','288','--screenshot',str(P/'native-runtime-registration.png'),'--screenshot-frames','555','--script-eval','550,loadLuaFile("runtime-probe.lua","",false,false)','--eval','if not runtimeCavesResult or runtimeCavesResult.objects~=222 then _G.error("Runtime registration failed") end']
with (P/'native-runtime-registration.log').open('w') as f:r=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
print((P/'native-runtime-registration.log').read_text()[-4500:])
if r.returncode==0:shutil.copyfile(data.parent/'appdata/runtime-caves-result.lua',P/'generated/native-runtime-result.lua');print((P/'generated/native-runtime-result.lua').read_text())
raise SystemExit(r.returncode)
