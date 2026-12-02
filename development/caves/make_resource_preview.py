from pathlib import Path
import json,subprocess,os
from import_level import lua
P=Path(__file__).resolve().parent;data=P/'native-sprite-probe/data';manifest=json.loads((P/'generated/native-sprite-manifest.json').read_text());bindings=json.loads((P/'source-sprite-bindings.json').read_text());wanted=['BLOCK_CAVES_ROCK_4','BLOCK_CAVES_ROCK_1','BLOCK_CAVES_DIAMOND_1','BLOCK_CAVES_DIAMOND_2','BLOCK_CART','ExtraCavePickaxe_2','SkeletonHead_1','AncientVase','BLOCK_CAVES_STALACTITE_1','BLOCK_WOOD_STELLA_1X4_1','NEW17_BARREL','ExtraHolyGrail'];names=[next(x for x in bindings if x['definition']==n)['sprites'][0]['native_sprite_name'] for n in wanted]
sheets=['images/1024x768/'+x['sheet'] for x in manifest['bindings']]
source='local names='+lua(names)+'\nlocal sheets='+lua(sheets)+'''
local V=ui.Frame:inherit()
function V:init()
 ui.Frame.init(self);self.name="CavesImportedResourcePreview"
 for _,sheet in _G.ipairs(sheets) do _G.ResourceManager.native_createSpriteSheet(sheet) end
end
function V:draw()
 local sw,sh=gamelua.screenWidth,gamelua.screenHeight
 for i,name in _G.ipairs(names) do
  local w,h=_G.res.getSpriteBounds(name);local px,py=_G.res.getSpritePivot(name)
  local cellw,cellh=sw/4,sh/3
  local s=_G.math.min((cellw*.8)/w,(cellh*.8)/h)
  local x=((i-1)%4+.5)*cellw;local y=(_G.math.floor((i-1)/4)+.5)*cellh
  gamelua.setRenderState(0,0,s,s,0,0,0,1)
  _G.res.drawSprite(name,x/s+px-w/2,y/s+py-h/2)
 end
 gamelua.setRenderState(0,0,1,1,0,0,0,1)
end
menuManager:changeRoot(V:new())
'''
(data/'asset-preview.lua').write_text(source)
env=os.environ.copy();env['VK_ICD_FILENAMES']='/usr/lib/chromium/vk_swiftshader_icd.json'
cmd=[str(P.parent/'rehost/target/android/stella-app'),'--data',str(data),'--width','640','--height','360','--screenshot',str(P/'native-resource-preview.png'),'--screenshot-frames','40','--script-eval','20,loadLuaFile("asset-preview.lua","",false,false)','--eval','assert(menuManager:getRoot().name=="CavesImportedResourcePreview","preview root changed")']
with (P/'native-resource-preview.log').open('w') as log:subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
print('Native Vulkan sprite preview saved.')
