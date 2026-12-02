"""Record the first destruction events to diagnose the current dynamic instability."""
from pathlib import Path
import os,subprocess,shutil
P=Path(__file__).resolve().parent;data=P/'integration/data';env=os.environ.copy();env['VK_ICD_FILENAMES']='/usr/lib/chromium/vk_swiftshader_icd.json'
start='''loadLuaFile("revamped-caves.lua","",false,false);RevampedCaves.installEpisode();cavesDynamicTrace={deaths={}};local removeOriginal=removeBlocks;removeBlocks=function(...) if levelName=="RevampedCaves_L01" and deadBlocks then for name,cause in pairs(deadBlocks) do if #cavesDynamicTrace.deaths<30 then local o=objects.world[name];if o then local vx,vy=getLinearVelocity(name);table.insert(cavesDynamicTrace.deaths,{name=name,definition=o.definition,material=o.material,x=o.x,y=o.y,strength=o.strength,defence=o.defence,cause=tostring(cause),vx=vx,vy=vy}) end end end end;return removeOriginal(...) end;LevelLoad.transitionToLevel("RevampedCaves",1)'''
end='''cavesDynamicTrace.remainingGoals=0;for _ in pairs(levelGoals) do cavesDynamicTrace.remainingGoals=cavesDynamicTrace.remainingGoals+1 end;saveLuaFile("caves-dynamic-trace.lua","cavesDynamicTrace",false)'''
args=[str(P.parent/'rehost/target/android/stella-app'),'--data',str(data),'--width','640','--height','288','--screenshot',str(P/'native-dynamic-trace.png'),'--screenshot-frames','950','--script-eval','550,'+start,'--eval',end]
with (P/'native-dynamic-trace.log').open('w') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT)
if r.returncode==0:shutil.copyfile(data.parent/'appdata/caves-dynamic-trace.lua',P/'generated/native-dynamic-trace.lua')
print((P/'native-dynamic-trace.log').read_text()[-2000:]);raise SystemExit(r.returncode)
