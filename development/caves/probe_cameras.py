from pathlib import Path
import json,subprocess
from import_level import lua
P=Path(__file__).resolve().parent;cams=json.loads((P/'generated/camera-adapters.json').read_text())['cameras'];data=P/'native-sprite-probe/data';code='local function assert(c,m) if not c then _G.error(m or "Native verification failed") end end\nloadLuaFile("scripts_common/gameCamera.lua","",false,false)\ng_respectLevelLimits=false\nlocal cameras='+lua(cams)+'''\ncameraProbeResults={}
for name,c in pairs(cameras) do
 for _,size in ipairs({{1024,768},{1280,575}}) do
  local test={originalCameras={c.legacy.ios},gameEngine={screenWidth=size[1],screenHeight=size[2]},keepInsideOriginalCameras=true}
  local result=Camera.getResolutionCorrectCameraData(test,1,nil)
  local expected=c.reference_bounds_physics
  assert(math.abs(result.left/20-expected.left)<1e-5,"camera left bound differs")
  assert(math.abs(result.right/20-expected.right)<1e-5,"camera right bound differs")
  cameraProbeResults[name.."_"..size[1].."x"..size[2]]=result
 end
end
saveLuaFile("camera-probe-results.lua","cameraProbeResults",false)
''';(data/'camera-probe.lua').write_text(code)
r=subprocess.run([str(P.parent/'rehost/target/android/stella-headless'),'--data',str(data),'--script','camera-probe.lua'],capture_output=True,text=True);(P/'native-camera-probe.log').write_text(r.stdout+r.stderr);print(r.stdout+r.stderr)
if r.returncode==0:
 import shutil
 shutil.copyfile(data.parent/'appdata/camera-probe-results.lua',P/'generated/native-camera-results.lua')
raise SystemExit(r.returncode)
