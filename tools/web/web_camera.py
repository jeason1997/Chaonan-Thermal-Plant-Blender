"""从当前工程只读提取网页航线，不切换帧、不运行驱动脚本、也不修改 Action。"""
import json
import math
from pathlib import Path


def _curves(owner, warn):
    """Blender 5 的动画属于具体槽位。只取该对象的关键帧，保留无动画的其他通道。"""
    anim = getattr(owner, 'animation_data', None)
    if anim is None:
        return {}
    name = owner.name
    if any(not d.mute for d in getattr(anim, 'drivers', ())):
        warn(f'{name} 含驱动器，驱动通道使用当前帧值。')
    if getattr(anim, 'use_nla', False) and any(not t.mute for t in anim.nla_tracks):
        warn(f'{name} 含非线性动画，仅采样活动动作。')
    action = anim.action
    if action is None:
        return {}
    slot = getattr(anim, 'action_slot', None)
    result = {}

    def collect(curves):
        for fc in curves:
            if fc.mute or getattr(getattr(fc, 'group', None), 'mute', False) or getattr(fc, 'is_empty', False):
                continue
            key = fc.data_path, fc.array_index
            if key in result:
                warn(f'{name} 存在叠加动画层，重叠通道使用最上层关键帧。')
            result[key] = fc

    if slot is not None:
        for layer in action.layers:
            for strip in layer.strips:
                if strip.type == 'KEYFRAME':
                    bag = strip.channelbag(slot)
                    if bag is not None:
                        collect(bag.fcurves)
    else:
        collect(getattr(action, 'fcurves', ()))
        if not result:
            warn(f'{name} 无法读取动画槽，采用当前静态属性。')
    return result


def _reader(owner, warn):
    curves = _curves(owner, warn)

    def read(frame, path, default, index=0):
        fc = curves.get((path, index))
        if fc is not None:
            value = fc.evaluate(frame)
            if math.isfinite(value):
                return value
            warn(f'{owner.name} 的 {path} 采样无效，使用当前静态属性。')
        return float(default)
    return read


def _transform(obj, warn, current):
    from mathutils import Matrix, Quaternion, Euler, Vector
    read = _reader(obj, warn)
    mode = obj.rotation_mode
    parent = None
    if obj.parent is not None:
        if obj.parent_type == 'OBJECT':
            parent = _transform(obj.parent, warn, current)
        else:
            warn(f'{obj.name} 使用骨骼或顶点父级，导出当前世界变换。')
            return lambda frame: obj.matrix_world
    if any(not c.mute and c.influence for c in obj.constraints):
        warn(f'{obj.name} 含约束，使用当前帧的世界修正量。')

    def vector(frame, key):
        return tuple(read(frame, key, x, i) for i, x in enumerate(getattr(obj, key)))

    def matrix(frame):
        loc = Vector(vector(frame, 'location')) + Vector(vector(frame, 'delta_location'))
        scale = [a*b for a, b in zip(vector(frame, 'scale'), vector(frame, 'delta_scale'))]
        if mode == 'QUATERNION':
            rot = Quaternion(vector(frame, 'rotation_quaternion')).normalized()
            delta = Quaternion(vector(frame, 'delta_rotation_quaternion')).normalized()
        elif mode == 'AXIS_ANGLE':
            angle, *axis = vector(frame, 'rotation_axis_angle')
            rot, delta = Quaternion(axis, angle), Quaternion((1, 0, 0, 0))
        else:
            rot = Euler(vector(frame, 'rotation_euler'), mode).to_quaternion()
            delta = Euler(vector(frame, 'delta_rotation_euler'), mode).to_quaternion()
        local = Matrix.LocRotScale(loc, delta @ rot, scale)
        return parent(frame) @ obj.matrix_parent_inverse @ local if parent else local

    if any(not c.mute and c.influence for c in obj.constraints):
        correction = obj.matrix_world.copy() @ matrix(current).inverted_safe()
        return lambda frame: correction @ matrix(frame)
    return matrix


def export_route(sc, dest):
    """导出与 CN_PATH 一致的 601×13 数组，位置单位米，角度单位度。"""
    import weather_panel as ui
    from day_flight import sample
    warned = set()

    def warn(msg):
        if msg not in warned:
            print('网页航线提示', msg, flush=True)
            warned.add(msg)

    # 试拍时临时切到固定观察机位，不应把网页 150 秒航线变成静帧。
    track = sc.objects.get(ui.TRACK) if sc.get('统一工程版本') else None
    camera = sc.objects.get(sc.get('原航线相机','')) or sc.camera
    if camera is None or camera.type != 'CAMERA':
        raise ValueError('网页航线需要工程中存在活动相机。')
    if camera.data.type != 'PERSP':
        warn('网页使用透视投影，非透视相机将沿用当前焦距。')
    world = _transform(camera, warn, sc.frame_current_final)
    optical = _reader(camera.data, warn)
    scene = None if track else _reader(sc, warn)
    control = track or sc.objects.get(ui.NAME)
    weather = _reader(control, warn)
    fps = sc.render.fps / sc.render.fps_base
    if abs((sc.frame_end - sc.frame_start + 1) / fps - 150) > .01:
        warn('当前时间轴不是 150 秒，网页仍从首帧开始采样 150 秒，超出关键帧的部分由曲线外推。')

    def prop(frame, key, default):
        if control is None or key not in control:
            warn(f'找不到时间天气参数「{key}」，使用默认航线该项。')
            return default
        return weather(frame, '["'+key+'"]', control[key])

    route = []
    previous = None
    for i in range(601):
        t = i / 4
        frame = sc.frame_start + fps*t
        matrix = world(frame)
        x, y, z = matrix.translation
        # 相机本地 -Z 是前方。四元数沿用 Blender 的实际曲线插值。
        fx, fy, fz = (-matrix[j][2] for j in range(3))
        flat = math.hypot(fx, fy)
        yaw = math.degrees(math.atan2(fy, fx))
        if previous is not None:
            yaw = previous if flat < 1.e-7 else previous + (yaw-previous+180) % 360 - 180
        previous = yaw
        pitch = math.degrees(math.atan2(fz, flat))
        lens = max(1.e-3, optical(frame, 'lens', camera.data.lens))
        values = sample(t)[2]
        hour, cloud, haze, wet, lamps, rain = (
            prop(frame, k, values[j]) for k, j in
            ((ui.HOUR, 0), (ui.CLOUD, 1), (ui.HAZE, 2), (ui.WET, 3), (ui.LAMPS, 4), (ui.RAIN, 6))
        )
        if not track and prop(frame, ui.AUTO, False) >= .5:
            period = max(24., prop(frame, ui.PERIOD, 720))
            hour += (frame - 1) * 24 / period
        if route:
            # 过午夜也保持插值连续，播放器显示时再对 24 小时取余。
            hour = route[-1][6] + (hour - route[-1][6] + 12.) % 24. - 12.
        exposure = (prop(frame, ui.EXPOSURE, values[5]+.24) if track else
                    scene(frame, 'view_settings.exposure', sc.view_settings.exposure))
        delta = exposure - .24
        row = [x, y, z, yaw, pitch, lens, hour, cloud, haze, wet, lamps, delta, rain]
        route.append([round(float(v), 5) for v in row])
    data = json.dumps(route, allow_nan=False, separators=(',', ':'))
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(data, encoding='utf8')
    print('网页航线已导出', camera.name, len(route), '个采样点', flush=True)
    return route
