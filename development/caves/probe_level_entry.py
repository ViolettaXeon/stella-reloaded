from pathlib import Path
import os,subprocess,shutil,sys
frozen="--frozen" in sys.argv
P=Path(__file__).resolve().parent;data=P/'integration/data';env=os.environ.copy();env['VK_ICD_FILENAMES']='/usr/lib/chromium/vk_swiftshader_icd.json'
start='local function assert(c,m) if not c then _G.error(m or "Entry check failed") end end;loadLuaFile("revamped-caves.lua","",false,false);RevampedCaves.installEpisode();assert(getLevelNumberForLevelNameUI("RevampedCaves_L01")==1);LevelLoad.transitionToLevel("RevampedCaves",1)'
if frozen:start+=';local original=setPhysicsEnabled;setPhysicsEnabled=function(_) return original(false) end;original(false)'
check='local function assert(c,m) if not c then _G.error(m or "Entry check failed") end end;assert(levelName=="RevampedCaves_L01","Caves level did not enter");assert(menuManager:getRoot().name=="GameScene","Original GameScene not active");local n=0;for name,obj in pairs(objects.world) do if obj.definition and string.find(obj.definition,"REV_CAVES_",1,true)==1 then n=n+1 end end;local goals=0;for _ in pairs(levelGoals) do goals=goals+1 end;entryCavesResult={level=levelName,root=menuManager:getRoot().name,cavesObjects=n,goals=goals,fullGameScene=true,physicalPhoneTested=false,frozen='+str(frozen).lower()+'};assert(n>150,"Source objects missing: "..n);assert(goals>0,"All pigs died before any shot");local joints=0;for _ in pairs(objects.joints) do joints=joints+1 end;entryCavesResult.joints=joints;saveLuaFile("caves-entry-result.lua","entryCavesResult",false)'
args=[str(P.parent/'rehost/target/android/stella-app'),'--data',str(data),'--width','640','--height','288','--screenshot',str(P/('native-level-'+('frozen' if frozen else 'dynamic')+'.png')),'--screenshot-frames','950','--script-eval','550,'+start,'--eval',check]
with (P/('native-level-'+('frozen' if frozen else 'dynamic')+'.log')).open('w') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT)
print((P/('native-level-'+('frozen' if frozen else 'dynamic')+'.log')).read_text()[-5000:])
if r.returncode==0:shutil.copyfile(data.parent/'appdata/caves-entry-result.lua',P/('generated/native-level-'+('frozen' if frozen else 'dynamic')+'-result.lua'));print((P/('generated/native-level-'+('frozen' if frozen else 'dynamic')+'-result.lua')).read_text())
raise SystemExit(r.returncode)
