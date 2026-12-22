"""不计算场景光照和材质，仅输出 Blender 实体视图的连续镜头预演。"""
from pathlib import Path
from math import radians, cos, sin
import json,sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from tour_path import trajectory, position, LENS, FPS, ROUTES, JOIN

def place(cam,pose):
    x,y,z,yaw,tilt=pose
    a,b=radians(yaw),radians(tilt)
    cam.location=(x,y,z)
    cam.rotation_quaternion=Vector((cos(a)*cos(b),sin(a)*cos(b),sin(b))).to_track_quat('-Z','Y')


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    test='--check' in args
    route=args[args.index('--route')+1] if '--route' in args else 'west'
    assert route in ROUTES
    name='solid' if route=='west' else 'solid_'+route
    folder=ROOT/'tmp/tour'/(name+'_check' if test else name)
    folder.mkdir(parents=True,exist_ok=True)
    sc=bpy.context.scene
    sc.timeline_markers.clear()
    sc.animation_data_clear()
    sc.frame_set(1)
    # 镜头只在内存中存在。单独导出轨迹沿用 --camera，避免复制整套场景。
    camera_only='--camera' in args
    cam=bpy.data.objects.new('街道至俯瞰',bpy.data.cameras.new('漫游镜头'))
    sc.collection.objects.link(cam)
    cam.data.clip_end=20000.
    for name in ('烟囱 · 凝结与卷吸','海风 · 层积云'):
        obj=sc.objects.get(name)
        if obj:
            # Workbench 不读取体积材质，要排除积分域的外壳和碰撞。
            obj.hide_render=True
            obj.hide_set(True)
    sc.camera=cam
    cam.data.lens=LENS
    cam.rotation_mode='QUATERNION'
    r=sc.render
    r.engine='BLENDER_WORKBENCH'
    r.use_compositing=False
    r.use_sequencer=False
    r.resolution_x=768
    r.resolution_y=432
    r.resolution_percentage=100
    step=1 if camera_only else 2
    r.fps=FPS//step
    r.fps_base=1
    r.film_transparent=False
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.compression=2
    sc.display_settings.display_device='sRGB'
    sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'
    sc.view_settings.exposure=0
    sc.view_settings.gamma=1
    sc.world.color=(.63,.72,.815)
    display=sc.display
    display.render_aa='FXAA'
    s=display.shading
    s.light='STUDIO'
    s.studio_light='paint.sl'
    s.color_type='MATERIAL'
    # 只取视口色块来区分建筑与植被，省略节点、纹理和真实光照。
    for mat in bpy.data.materials:
        if mat.library:
            continue
        c=mat.diffuse_color
        mat.diffuse_color=tuple(.072+min(1,v)*.85 for v in c[:3])+(1.,)
    s.single_color=(.69,.68,.65)
    s.show_shadows=False
    s.show_cavity=True
    s.cavity_type='WORLD'
    s.cavity_ridge_factor=.22
    s.cavity_valley_factor=1.2
    s.curvature_ridge_factor=.7
    s.curvature_valley_factor=1.1
    s.show_specular_highlight=False
    s.show_object_outline=False
    s.background_type='WORLD'
    data=trajectory(route)
    limit=JOIN if '--opening' in args and not camera_only else 30
    if not camera_only:
        bpy.context.view_layer.update()
        graph=bpy.context.evaluated_depsgraph_get()
        # 每四分之一秒沿运动方向检测实体，着重检查灯柱、管廊及货棚边缘。
        for i in range(0,limit*FPS,6):
            point=Vector(position(data,i)[:3])
            delta=Vector(position(data,i+6)[:3])-point
            hit,loc,_,_,ob,_=sc.ray_cast(graph,point,delta.normalized(),distance=delta.length+.12)
            if hit:
                raise ValueError((i,ob.name,tuple(loc)))
        print('相机路径检测通过',route,flush=True)
    times=[0,3*FPS,6*FPS,8*FPS,11*FPS,14*FPS] if test else range(0,limit*FPS,step)
    for frame,idx in enumerate(times,1):
        pose=position(data,idx)
        place(cam,pose)
        # 随起飞高度推进近裁面，让实体视图在远距离也能分开场坪和下方的海面。
        cam.data.clip_start=max(.52,min(20.,pose[2]*.17))
        cam.data.keyframe_insert('clip_start',frame=frame)
        for key in ('location','rotation_quaternion'):
            cam.keyframe_insert(key,frame=frame)
    sc.frame_start=1
    sc.frame_end=len(times)
    if camera_only:
        dest=folder/'camera.json'
        dest.write_text(json.dumps(dict(fps=r.fps,lens=LENS,poses=[position(data,i).tolist() for i in times])),'utf8')
        print('已导出相机轨迹',dest.relative_to(ROOT),flush=True)
        return
    r.filepath=str(folder/'####')
    print('实体视图预演',sc.statistics(bpy.context.view_layer),flush=True)
    bpy.ops.render.render(animation=True)
if __name__=='__main__':
    main()
