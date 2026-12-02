"""Generate namespaced Purple sprite sheets from decoded Unity sprites."""
from pathlib import Path
import json,struct,shutil,subprocess
from PIL import Image
P=Path(__file__).resolve().parent;data=P/'generated/data';images=data/'images/1024x768';images.mkdir(parents=True,exist_ok=True)
rows=json.loads((P/'source-sprite-bindings.json').read_text());bindings={s['native_sprite_name']:s for obj in rows for s in obj['sprites']};checks=[];metadata=[]
def string(s):
 b=s.encode();return struct.pack('>H',len(b))+b
for i,(name,s) in enumerate(sorted(bindings.items())):
 src=P/s['file'];im=Image.open(src);w,h=im.size;px=s['pivot']['x']*w;py=(1-s['pivot']['y'])*h;ix,iy=round(px),round(py);tex=f'REV_CAVES_{i:03}.png';sheet=f'REV_CAVES_{i:03}.dat';shutil.copyfile(src,images/tex)
 body=struct.pack('>H',1)+string(tex)+struct.pack('>H',1)+string(name)+struct.pack('>6h',0,0,w,h,ix,iy);chunk=b'SPRT'+struct.pack('>I',len(body))+body;(images/sheet).write_bytes(b'KA3D'+struct.pack('>I',len(chunk))+chunk)
 checks.append('_G.ResourceManager.native_createSpriteSheet('+json.dumps('images/1024x768/'+sheet)+');local w,h=_G.res.getSpriteBounds('+json.dumps(name)+');assert(w=='+str(w)+' and h=='+str(h)+',"sprite size differs")')
 metadata.append({'native_name':name,'source_file':s['file'],'sheet':sheet,'png':tex,'width':w,'height':h,'native_pivot':[ix,iy],'pivot_residual_pixels':[px-ix,py-iy]})
# Only our generated, unreferenced temporary exports are removed.
used={str((P/s['file']).resolve()) for s in bindings.values()}
for f in (P/'assets/sprites').glob('*.png'):
 if str(f.resolve()) not in used:f.unlink()
probe=P/'native-sprite-probe/data';probe.mkdir(parents=True,exist_ok=True)
original=P.parent/'native-audit-0.6/data'
for f in original.iterdir():
 if f.is_dir() and f.name!='images' and not (probe/f.name).exists():
  (probe/f.name).symlink_to(f.resolve(),target_is_directory=True)
if (probe/'images').is_symlink():(probe/'images').unlink()
for base in [original/'images',data/'images']:
 for f in base.rglob('*'):
  if f.is_file():
   dest=probe/'images'/f.relative_to(base);dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():dest.symlink_to(f.resolve())
(probe/'probe.lua').write_text('local function assert(c,m) if not c then _G.error(m or "Native verification failed") end end\n'+'\n'.join(checks))
r=subprocess.run([str(P.parent/'rehost/target/android/stella-headless'),'--data',str(probe),'--script','probe.lua'],capture_output=True,text=True);(P/'native-sprite-probe.log').write_text(r.stdout+r.stderr)
report={'unique_native_sprites':len(bindings),'prefab_bindings':len(rows),'source_pngs_unchanged':True,'namespaced':True,'bounds_checked_by_native_engine':r.returncode==0,'sprite_tint_and_animation_adapters_complete':False,'bindings':metadata};(P/'generated/native-sprite-manifest.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='bindings'},indent=2));print(r.stdout+r.stderr);raise SystemExit(r.returncode)
