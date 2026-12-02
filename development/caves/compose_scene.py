"""Compose imported prefab sprites at level positions; animation/materials remain pending."""
from pathlib import Path
import json,math
P=Path(__file__).resolve().parent
IDENTITY=(1,0,0,1,0,0)
def mul(m,n):
 a,b,c,d,x,y=m;e,f,g,h,u,v=n
 return (a*e+c*f,b*e+d*f,a*g+c*h,b*g+d*h,a*u+c*v+x,b*u+d*v+y)
def trs(x,y,angle,sx=1,sy=1):
 c,s=math.cos(angle),math.sin(angle)
 return (c*sx,s*sx,-s*sy,c*sy,x,y)
def sprite_matrix(obj,s):
 # Level JSON is already Y-down; Unity prefab children remain Y-up.
 m=IDENTITY
 for tr in s['transform_chain']:
  p,q,z=tr['m_LocalPosition'],tr['m_LocalRotation'],tr['m_LocalScale']
  if abs(q['x'])>1e-5 or abs(q['y'])>1e-5:raise ValueError('non-planar prefab transform')
  angle=2*math.atan2(q['z'],q['w'])
  m=mul(m,trs(p['x'],p['y'],angle,z['x'],z['y']))
 # F * Unity local matrix * F, converting both the local and world Y axes.
 a,b,c,d,x,y=m;m=(a,-b,-c,d,x*.1,-y*.1)
 world=trs(obj['x'],obj['y'],obj.get('angle',0),obj.get('scaleX',1),obj.get('scaleY',1))
 m=mul(world,m);r=s['renderer'];ppu=s['pixels_per_unit']
 return mul(m,trs(0,0,0,(-1 if r.get('m_FlipX') else 1)*.1/ppu,(-1 if r.get('m_FlipY') else 1)*.1/ppu))
def decompose(m):
 a,b,c,d,x,y=m;sx=math.hypot(a,b)
 if sx<1e-12:raise ValueError('zero sprite scale')
 sy=(a*d-b*c)/sx
 if abs(a*c+b*d)>1e-6*max(sx*abs(sy),1e-12):raise ValueError('sheared sprite requires matrix renderer')
 return x,y,sx,sy,math.atan2(b,a)
def build():
 scene=json.loads((P/'generated/normalized-scene.json').read_text())['scene'];bindings={r['definition']:r['sprites'] for r in json.loads((P/'source-sprite-bindings.json').read_text())};catalog={r['native_name']:r for r in json.loads((P/'generated/native-sprite-manifest.json').read_text())['bindings']};draws=[];skips=[];defaults={r['name']:r['data']['m_blockData']['spriteData']['z_order'] for r in json.loads((P/'generated/decoded-block-definitions.json').read_text())}
 for name,obj in scene['world'].items():
  sprites=bindings.get(obj['definition'],[])
  if not sprites:skips.append({'name':name,'reason':'procedural mesh rendered separately by terrain adapter'});continue
  for s in sprites:
   if not s['renderer']['m_Enabled'] or any(not g['active_self'] for g in s['gameobject_chain']):continue
   try:x,y,sx,sy,a=decompose(sprite_matrix(obj,s))
   except ValueError as e:skips.append({'name':name,'reason':str(e)});continue
   cat=catalog[s['native_sprite_name']]
   # Native .dat pivots are integral; move the origin by the missing pixel fraction.
   rx,ry=cat['pivot_residual_pixels'];co,si=math.cos(a),math.sin(a);x-=co*sx*rx-si*sy*ry;y-=si*sx*rx+co*sy*ry
   draws.append({'object':name,'sprite':s['native_sprite_name'],'x':x,'y':y,'sx':sx,'sy':sy,'angle':a,'z':obj.get('z_order',0) or defaults[obj['definition']],'sort':s['renderer'].get('m_SortingOrder',0),'tint':s['renderer']['m_Color']})
 draws.sort(key=lambda d:(d['z'],d['sort']))
 result={'diagnostic_only':True,'camera':'auto-fit for inspection, not source camera','draws':draws,'skipped':skips,'animation_adapted':False,'material_adapter':'native diffuse-modulate multiplies SpriteRenderer.m_Color; source shader semantics beyond multiplication pending','source_material_tints_applied':True,'source_render_order_validated':False}
 (P/'generated/sprite-scene.json').write_text(json.dumps(result,indent=2));print('Sprite instances:',len(draws),'meshes handled separately or unresolved transforms:',len(skips));return result
if __name__=='__main__':build()
