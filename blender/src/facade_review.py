"""无头复核住区，使用场景原有的输出尺寸、采样和色彩管理。"""
from pathlib import Path
from math import cos,sin
from mathutils import Vector
import bpy,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import weather_panel as ui
import walk

sc=bpy.context.scene
settings=bpy.context.preferences.addons['cycles'].preferences
sc.cycles.device='CPU'
for tech in ('OPTIX','CUDA','METAL','HIP'):
    try:
        settings.compute_device_type=tech
        settings.refresh_devices()
    except (TypeError,RuntimeError):
        continue
    for d in settings.devices:d.use=d.type==tech
    if any(d.use for d in settings.devices):
        sc.cycles.device='GPU'
        print('计算设备',tech,flush=True)
        break
sc.render.use_persistent_data=True
result=root/'images'/'facade'
result.mkdir(exist_ok=True,parents=True)
# 白楼一层左窗相对门心的实测位置。镜头保持原场景的 26 mm 焦段。
def point(u,back,h):
    a=.13
    return Vector((-828.001+cos(a)*u+sin(a)*back,27.71448+sin(a)*u-cos(a)*back,h))
shots={
    'window':((-2.03,1.32,1.61),(-3.57,0,1.72)),
    'seal':((-2.32,.56,1.43),(-2.95,0,1.32)),
    'reverse':((-4.93,1.32,1.61),(-3.57,0,1.72)),
    'porch':((1.77,3.,1.61),(0,0,1.48)),
    'straight':((-3.52,2.05,1.62),(-3.52,0,1.75)),
}
camera=bpy.data.objects['步行 · 村巷'].copy()
sc.collection.objects.link(camera)
for key in sys.argv[sys.argv.index('--')+1:]:
    name,_,weather=key.partition('_')
    if name=='turbine':
        sc.camera=camera
        camera.location=(144.6,16,1.68)
        camera.rotation_euler=(Vector((137.3,21.54,5.33))-camera.location).to_track_quat('-Z','Y').to_euler()
    elif name in shots:
        cam,target=shots[name]
        sc.camera=camera
        camera.location=point(*cam)
        camera.rotation_euler=(point(*target)-camera.location).to_track_quat('-Z','Y').to_euler()
    else:
        sc.camera=bpy.data.objects['步行 · '+list(walk.views)[int(name)]]
    ui.apply(sc.objects[ui.NAME],weather or 'day')
    sc.frame_set(1)
    path=result/(key+'.png')
    if name.isdigit() and not weather:path=root/'images'/('walk_'+name+'.png')
    sc.render.filepath=str(path)
    print('开始渲染',key,sc.cycles.samples,sc.render.resolution_percentage,flush=True)
    bpy.ops.render.render(write_still=True)
