"""A 版正式漫游，场景与动画均保留在独立的 Blender 文件中，帧序列可续算。"""
from pathlib import Path
import sys, math, json, time, os, argparse
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import weather_panel as weather
from tour_path import trajectory, LENS

BASE=ROOT/'tmp/tour/hdr10'
FRAMES=BASE/'frames'
PROJECT=ROOT/'潮南漫游_A_720p30_HDR10.blend'
FPS=30
COUNT=30*FPS

def setup(sc):
    sc.timeline_markers.clear()
    sc.animation_data_clear()
    sc.frame_set(1)
    weather.apply(sc.objects[weather.NAME],'day')
    sc.frame_start=1
    sc.frame_end=COUNT
    sc.frame_step=1
    camera=bpy.data.cameras.new('A · 内街升空 23.5 mm')
    camera.sensor_fit='HORIZONTAL'
    camera.sensor_width=36.
    camera.lens=LENS
    camera.clip_start=.045
    camera.clip_end=20000.
    camera.passepartout_alpha=1.
    cam=bpy.data.objects.new('A · 内街至空中环绕',camera)
    sc.collection.objects.link(cam)
    sc.camera=cam
    cam.rotation_mode='QUATERNION'
    path=trajectory('lane')
    prev=None
    coords=[]
    # 按秒直接求连续样条。首尾增加快门两侧的运动信息，不改变正片帧数。
    for frame in range(0,COUNT+2):
        sec=min(len(path)-1,max(0,(frame-1)//FPS))
        u=(frame-1)/FPS-sec
        a,b,c,d=path[sec]
        pose=a+u*(b+u*(c+u*d))
        x,y,z,yaw,pitch=pose
        az,el=math.radians(yaw),math.radians(pitch)
        q=Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el))).to_track_quat('-Z','Y')
        if prev is not None and prev.dot(q)<0:
            q.negate()
        prev=q.copy()
        cam.location=(x,y,z)
        cam.rotation_quaternion=q
        for key in ('location','rotation_quaternion'):
            cam.keyframe_insert(key,frame=frame)
        if 1<=frame<=COUNT:
            coords.append(pose.tolist())
    (BASE/'camera30.json').write_text(json.dumps(coords),'utf8')
    for s,label in [(0,'沿厂房内街'),(4,'开始抬升'),(8,'越过筒仓'),(15,'环绕厂区'),(28,'收尾')]:
        sc.timeline_markers.new(label,frame=s*FPS+1)
    r=sc.render
    r.engine='CYCLES'
    r.resolution_x=1280
    r.resolution_y=720
    r.resolution_percentage=100
    r.pixel_aspect_x=r.pixel_aspect_y=1
    r.fps=FPS
    r.fps_base=1.
    r.use_persistent_data=True
    r.use_compositing=True
    r.use_sequencer=False
    r.compositor_precision='FULL'
    r.compositor_denoise_final_quality='HIGH'
    r.use_motion_blur=True
    r.motion_blur_position='CENTER'
    r.motion_blur_shutter=.5
    r.use_high_quality_normals=True
    r.anisotropic_filter='FILTER_16'
    r.use_simplify=False
    r.use_border=False
    r.film_transparent=False
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='16'
    r.image_settings.compression=12
    r.dither_intensity=0.
    r.filepath='//tmp/tour/hdr10/frames/####'
    sc.display_settings.display_device='Rec.2100-PQ'
    sc.view_settings.view_transform='AgX - HDR 1000 nits'
    r.image_settings.color_management='FOLLOW_SCENE'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.24
    c=sc.cycles
    c.samples=8
    c.use_adaptive_sampling=False
    c.adaptive_min_samples=0
    c.adaptive_threshold=.001
    c.use_animated_seed=False
    c.use_sample_subset=False
    c.time_limit=0
    c.use_layer_samples='IGNORE'
    c.use_light_tree=True
    c.light_sampling_threshold=0.
    c.max_bounces=24
    c.diffuse_bounces=12
    c.glossy_bounces=12
    c.transmission_bounces=16
    c.transparent_max_bounces=32
    c.volume_bounces=8
    c.volume_step_rate=.25
    c.volume_max_steps=4096
    c.caustics_reflective=c.caustics_refractive=True
    c.sample_clamp_direct=c.sample_clamp_indirect=0.
    c.blur_glossy=0.
    c.use_camera_cull=c.use_distance_cull=False
    c.texture_limit_render='OFF'
    c.pixel_filter_type='BLACKMAN_HARRIS'
    c.filter_width=1.5
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.denoising_prefilter='ACCURATE'
    c.denoising_quality='HIGH'
    c.denoising_use_gpu=True
    # 只有相机在运动，静止网格无需在每个快门时刻重复计算形变。
    for ob in sc.objects:
        if ob.type=='MESH' and not ob.animation_data and not ob.data.animation_data:
            ob.cycles.use_deform_motion=False
            ob.cycles.use_motion_blur=False
    sc.frame_set(1)
    bpy.context.view_layer.update()
    print('A 版正式工程', r.resolution_x,r.resolution_y,r.fps,c.samples,c.adaptive_threshold,
          sc.camera.name,sc.view_settings.exposure,sc.view_settings.look,flush=True)

def main():
    args=argparse.ArgumentParser()
    args.add_argument('--frames',nargs='+',type=int)
    args.add_argument('--save',action='store_true')
    args.add_argument('--resume',action='store_true')
    opt=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    FRAMES.mkdir(parents=True,exist_ok=True)
    sc=bpy.context.scene
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.refresh_devices()
    for dev in pref.devices:
        dev.use=dev.type=='OPTIX'
    assert any(dev.use for dev in pref.devices),'未找到 OptiX 显卡'
    sc.cycles.device='GPU'
    if not opt.resume:
        setup(sc)
    else:
        assert Path(bpy.data.filepath).resolve()==PROJECT.resolve()
    assert sc.render.fps==FPS and sc.frame_end==COUNT and sc.cycles.samples==8
    if opt.save and not PROJECT.exists():
        prefs=bpy.context.preferences.filepaths
        prefs.file_preview_type='NONE'
        prefs.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(PROJECT),compress=True,relative_remap=False,copy=True)
    assert sc.display_settings.display_device=='Rec.2100-PQ'
    assert sc.view_settings.view_transform=='AgX - HDR 1000 nits'
    print('HDR10 输出',sc.display_settings.display_device,sc.view_settings.view_transform,sc.render.image_settings.color_management,flush=True)
    raw=BASE/'linear'
    raw.mkdir(exist_ok=True)
    sequence=opt.frames or list(range(1,COUNT+1))
    for frame in sequence:
        if (BASE/'暂停').exists():
            print('收到暂停请求，保留已完成帧。',flush=True)
            break
        assert 1<=frame<=COUNT
        dst=FRAMES/f'{frame:04}.png'
        if dst.is_file():
            continue
        sc.frame_set(frame)
        print('开始正式帧',frame,tuple(sc.camera.location),time.time(),flush=True)
        begin=time.monotonic()
        work=BASE/f'writing_{frame:04}.png'
        sc.render.filepath=str(work)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        with work.open('rb') as f:
            assert f.read(26)[16:]==bytes.fromhex('00000500000002d01002')
            f.seek(-12,2)
            assert f.read()==bytes.fromhex('0000000049454e44ae426082')
        # 保存显示变换之前的线性浮点画面，之后可以改变母版亮度，不需要重新追踪光线。
        stage=BASE/f'writing_{frame:04}.exr'
        opts=sc.render.image_settings
        try:
            opts.file_format='OPEN_EXR'
            opts.color_mode='RGB'
            opts.color_depth='16'
            opts.exr_codec='ZIP'
            bpy.data.images['Render Result'].save_render(str(stage),scene=sc)
            with stage.open('rb') as f:
                assert f.read(4)==bytes.fromhex('762f3101')
            stage.replace(raw/f'{frame:04}.exr')
        finally:
            opts.file_format='PNG'
            opts.color_mode='RGB'
            opts.color_depth='16'
            opts.compression=12
            opts.color_management='FOLLOW_SCENE'
        work.replace(dst)
        print('完成正式帧',frame,round(time.monotonic()-begin,2),time.time(),flush=True)

if __name__=='__main__':
    main()
