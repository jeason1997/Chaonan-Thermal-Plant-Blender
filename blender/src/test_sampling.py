"""使用 A 版正式工程原尺寸进行固定采样量对照，输出单独存放。"""
from pathlib import Path
import sys,time,bpy,json
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'tmp/tour/sampling'
BASE.mkdir(exist_ok=True,parents=True)
scene=bpy.context.scene
sys.path.insert(0,str(ROOT/'src'))
from render_master import prepare_batch
prepare_batch(scene)
c=scene.cycles
r=scene.render
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for dev in prefs.devices:
    dev.use=dev.type=='OPTIX'
assert any(d.use for d in prefs.devices)
c.device='GPU'
r.use_persistent_data=True
assert (r.resolution_x,r.resolution_y,r.fps,scene.frame_end)==(1280,720,30,900)
assert c.max_bounces==24 and r.use_motion_blur and r.use_compositing
assert c.denoising_quality=='HIGH' and r.compositor_precision=='FULL'
c.use_adaptive_sampling=False
def take(frame,samples):
    target=BASE/f'{frame:04}_{samples:04}.png'
    if target.is_file():
        return
    c.samples=samples
    scene.frame_set(frame)
    print('开始对照',frame,samples,tuple(scene.camera.location),scene.view_settings.exposure,flush=True)
    start=time.monotonic()
    r.filepath=str(BASE/f'temp{frame:04}_{samples:04}.png')
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    elapsed=time.monotonic()-start
    with open(BASE/'times.jsonl','a',encoding='utf8') as log:
        print(json.dumps([frame,samples,round(elapsed,3)]),file=log)
    Path(r.filepath).replace(target)
    print('完成对照',frame,samples,round(elapsed,3),flush=True)
for frame,counts in [
    (1,[8,16,32,64,128,256]),
    (616,[8,16,32,64,128,256,512]),
    (617,[16,32,64,128,256]),
    (181,[16,32,64,128,256])]:
    for samples in counts:
        if (BASE/'暂停').exists():
            raise SystemExit(0)
        take(frame,samples)
print('采样对照已完成',flush=True)
