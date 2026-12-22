"""从已保存的工程渲染单张或多张。示例 -- 0 38 78。"""
from pathlib import Path
import sys,bpy,json
root=Path(__file__).resolve().parents[1]
cams=json.loads((root/'src/flight.json').read_text())
sc=bpy.context.scene
sys.path.insert(0,str(root/'src'))
import weather_panel as ui
if sc.get('统一工程版本'):
 ui.select(sc,'01')
 ui.apply(sc.objects[ui.NAME],'day')
 ui.output(sc,False)
 sc.render.resolution_x,sc.render.resolution_y=1920,1080
 sc.cycles.samples=192
 sc.cycles.use_adaptive_sampling=True
 sc.cycles.adaptive_threshold=.008
 sc.render.use_motion_blur=False
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if 'audit' in args:
 args.remove('audit');sc.render.resolution_percentage=30;sc.cycles.samples=4;sc.cycles.adaptive_min_samples=2
 sc.render.use_persistent_data=True
 folder=root/'tmp'/'audit'
elif 'study' in args:
 args.remove('study');sc.cycles.samples=12;sc.cycles.adaptive_min_samples=6
 folder=root/'tmp'
elif 'proof' in args:
 args.remove('proof');sc.render.resolution_percentage=50;sc.cycles.samples=6;sc.cycles.adaptive_min_samples=2
 folder=root/'tmp'
else:folder=root/'images'
climate='climate' in args
if climate:
 args.remove('climate')
 sys.dont_write_bytecode=True;sys.path.insert(0,str(root/'src'))
 import weather_panel as ui
 folder=folder/'weather'
 label=args.pop(0).upper() if args else '38'
 if label.startswith('D'):
  k=int(label[1:]);index=[0,82,38,58,48,82][k]
  sc.camera=next(o for o in sc.objects if o.type=='CAMERA' and o.name.startswith(f'D{k} '))
 else:index=int(label);label=f'{index:02}'
 args=args or list(ui.STATES)
folder.mkdir(exist_ok=True,parents=True)
prefs=bpy.context.preferences.addons['cycles'].preferences
for tech in ['OPTIX','CUDA','METAL','HIP']:
 try:
  prefs.compute_device_type=tech;prefs.refresh_devices()
  for d in prefs.devices:d.use=d.type==tech
  if any(d.use for d in prefs.devices):
   print('计算设备',tech,flush=True);sc.cycles.device='GPU';break
 except Exception:pass
else:sc.cycles.device='CPU'
sc.render.use_persistent_data=True
route=sc.camera
for arg in args or ['0','38','78']:
 if climate:
  ui.apply(sc.objects[ui.NAME],arg);sc.frame_set(cams[index]['frame']);file=f'CN_{label}_{arg}.png'
 elif arg.upper().startswith('D'):
  k=int(arg[1:])
  sc.camera=next(o for o in sc.objects if o.type=='CAMERA' and o.name.startswith('D%d '%k))
  sc.frame_set(cams[[0,82,38,58,48,82][k]]['frame']);file=f'Detail_{k:02}.png'
 else:
  sc.camera=route;i=int(arg);sc.frame_set(cams[i]['frame']);file=f'CN_{i:02}.png'
 sc.render.filepath=str(folder/file)
 bpy.ops.render.render(write_still=True)
