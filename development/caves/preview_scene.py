"""Render the imported scene in the native engine without adding it to the shipping game."""
from pathlib import Path
import json,math,os,subprocess,sys
from import_level import lua
camera_mode=sys.argv[1] if len(sys.argv)>1 else 'auto'
P=Path(__file__).resolve().parent;scene=json.loads((P/'generated/sprite-scene.json').read_text());catalog={x['native_name']:x for x in json.loads((P/'generated/native-sprite-manifest.json').read_text())['bindings']};bounds=[]
for d in scene['draws']:
 s=catalog[d['sprite']];px,py=s['native_pivot'];c,t=math.cos(d['angle']),math.sin(d['angle'])
 for xx,yy in [(0,0),(s['width'],0),(0,s['height']),(s['width'],s['height'])]:
  x,y=(xx-px)*d['sx'],(yy-py)*d['sy'];bounds.append((d['x']+c*x-t*y,d['y']+t*x+c*y))
x0,x1=min(x for x,y in bounds),max(x for x,y in bounds);y0,y1=min(y for x,y in bounds),max(y for x,y in bounds)
terrain=json.loads((P/'generated/terrain-geometry.json').read_text())['instances']
sheets=['images/1024x768/'+x['sheet'] for x in catalog.values()]
camera=None
if camera_mode!='auto':camera=json.loads((P/'generated/camera-adapters.json').read_text())['cameras'][camera_mode+'CameraData']['legacy']['ios']
code='local camera='+lua(camera)+'\nlocal terrain='+lua(terrain)+'\nlocal scene='+lua(scene['draws'])+'\nlocal sheets='+lua(sheets)+'\nlocal bounds='+lua([x0,y0,x1,y1])+'''
local V=ui.Frame:inherit()
function V:init()
 ui.Frame.init(self);self.name="CavesImportedScenePreview"
 for _,sheet in _G.ipairs(sheets) do _G.ResourceManager.native_createSpriteSheet(sheet) end
end
function V:draw()
 local sw,sh=gamelua.screenWidth,gamelua.screenHeight
 local s=_G.math.min((sw-30)/(bounds[3]-bounds[1]),(sh-30)/(bounds[4]-bounds[2]))
 local ox=(sw-s*(bounds[3]+bounds[1]))/2
 local oy=(sh-s*(bounds[4]+bounds[2]))/2
 if camera then
  s=sw/1024*camera.sx*20
  ox=sw/2-s*camera.px/20
  oy=sh/2-s*camera.py/20
 end
 for _,layer in _G.ipairs({true,false}) do
  for _,poly in _G.ipairs(terrain) do
   if poly.background==layer then
    local verts={}
    for _,p in _G.ipairs(poly.world_vertices) do _G.table.insert(verts,{x=(ox+s*p.x)/20,y=(oy+s*p.y)/20}) end
    gamelua.setRenderState(0,0,1,1,0,0,0,1)
    if layer then gamelua.drawPolygon(verts,0,0,.12,.06,.23,1)
    else gamelua.drawPolygon(verts,0,0,.22,.12,.36,1) end
   end
  end
 end
 for _,d in _G.ipairs(scene) do
  gamelua.setRenderState(0,0,1,1,0,0,0,1)
  local shader={name="2d-sprite-diffuse-modulate",params={{name="DIFFUSEC",type="vector",value={d.tint.r,d.tint.g,d.tint.b,d.tint.a}}}}
  gamelua.drawSpriteWithShader(d.sprite,shader,ox+s*d.x,oy+s*d.y,s*d.sx,s*d.sy,d.angle)
 end
 gamelua.setRenderState(0,0,1,1,0,0,0,1)
end
menuManager:changeRoot(V:new())
'''
data=P/'native-sprite-probe/data';(data/'scene-preview.lua').write_text(code);env=os.environ.copy();env['VK_ICD_FILENAMES']='/usr/lib/chromium/vk_swiftshader_icd.json'
cmd=[str(P.parent/'rehost/target/android/stella-app'),'--data',str(data),'--width','960','--height','540','--screenshot',str(P/('native-scene-'+camera_mode+'-preview.png')),'--screenshot-frames','40','--script-eval','20,loadLuaFile("scene-preview.lua","",false,false)','--eval','assert(menuManager:getRoot().name=="CavesImportedScenePreview")']
with (P/('native-scene-'+camera_mode+'-preview.log')).open('w') as f:subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
print('Native scene render passed:',len(scene['draws']),'sprites + 14 terrain polygons; ground texture and animation pending.')
