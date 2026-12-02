"""Convert center/horizontal source cameras using the recovered pixel/world mapping."""
from pathlib import Path
import json,math
P=Path(__file__).resolve().parent
def convert(source):
 if source.get('anchor')!='Center' or source.get('stretch')!='Horizontal':raise ValueError('Camera anchor/stretch adapter not implemented')
 if source['sx']<=0:raise ValueError('Camera zoom must be positive')
 # Reloaded camera serialized coordinates divide by (+20,-20) in Unity.
 # Stella uses 20 pixels per physical unit; physical lengths have factor .1.
 return {'px':source['px']*.1,'py':source['py']*.1,'sx':source['sx']*10,'sy':source['sx']*10,'screenWidth':1024,'screenHeight':768}
def visible_physics_bounds(c):
 return {'left':(c['px']-c['screenWidth']/2/c['sx'])/20,'right':(c['px']+c['screenWidth']/2/c['sx'])/20,'top':(c['py']-c['screenHeight']/2/c['sy'])/20,'bottom':(c['py']+c['screenHeight']/2/c['sy'])/20}
def build():
 scene=json.loads((P/'generated/normalized-scene.json').read_text());out={}
 for k,v in scene['source_cameras'].items():
  c=convert(v['ipad']);out[k]={'legacy':{'ios':c,'referenceCamera':c,'version':'0.02'},'reference_bounds_physics':visible_physics_bounds(c)}
 result={'reference_geometry_verified':True,'source_methods':['CameraData.ConvertFromSerializedToGameCoordinates 0x39d1b7c','CameraData.GenerateBounds 0x39d1b20'],'source_divisor':[20,-20],'source_reference_extent':[51.2,38.4],'legacy_pixels_per_physics_unit':20,'source_to_stella_length':.1,'resolution_policy':'Center/horizontal only; preserve horizontal view when adapting to wide displays','panning_limits_and_runtime_transitions_validated':False,'cameras':out}
 (P/'generated/camera-adapters.json').write_text(json.dumps(result,indent=2));print('Converted source bird and castle reference cameras.');return result
if __name__=='__main__':build()
