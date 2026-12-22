"""从主工程切换到晴空预设并在后台输出定帧，不会修改工程文件。"""
from pathlib import Path
import sys
import time
import bpy

OUT = Path(__file__).resolve().parents[2] / 'output/motion'
SHOTS = {
    'plant': ('城南', 2910, '城南厂区'),
    'street': ('内街', 2745, '内街'),
    'side': ('夕照', 2520, '厂房侧光'),
    'rim': ('余晖', 2030, '逆光'),
    'rotor': ('叶轮', 74, '风机'),
    'truck': ('原', 110, '厂路'),
}


def render(sc, shots):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import weather_panel as ui
    assert sc.get('统一工程版本'), '请使用潮南热电厂主工程'
    ui.apply(sc.objects[ui.NAME],'sunny')
    ui.flight(sc,False)
    ui.output(sc,False)
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for api in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
        try:
            prefs.compute_device_type = api
            prefs.refresh_devices()
        except (TypeError, ValueError, RuntimeError):
            continue
        if any(device.type == api for device in prefs.devices):
            for device in prefs.devices:
                device.use = device.type == api
            sc.cycles.device = 'GPU'
            print('计算设备', api, flush=True)
            break
    else:
        sc.cycles.device = 'CPU'
        print('未发现支持的显卡，使用 CPU，渲染速度会降低。', flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    sc.render.resolution_percentage = 50
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.color_mode = 'RGB'
    for key in shots:
        name, frame, title = SHOTS[key]
        assert ui.select(sc,sc['原航线相机'] if name=='原' else '观察 · '+name)
        sc.frame_set(frame)
        bpy.context.view_layer.update()
        assert sc.objects[ui.EFFECTIVE][ui.HOUR] == 17.
        sc.render.filepath = str(OUT / ('晴空17时_'+title+'.png'))
        print('开始', sc.camera.name, frame, '采样', sc.cycles.samples, flush=True)
        start = time.monotonic()
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        print('输出', title, round(time.monotonic()-start, 2), '秒', flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    render(bpy.context.scene, args or ('plant','street','side'))
