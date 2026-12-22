"""30 秒沿街升空长镜头。OptiX 批量追踪 24 个独立子画面，不覆写工程或原航线。"""
from pathlib import Path
import sys,math,json
import bpy
import numpy as np
from mathutils import Vector
from math import radians,cos,sin
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import weather_panel as ui
from tour_path import trajectory, position, LENS, FPS, ROUTES, WIDTH, HEIGHT, COLS, ROWS, PAD, SW, SH

def camera_script():
    names=['px','py','pz','az','el']
    args=',\n'.join('float '+name+str(i)+'=0.0' for name in names for i in range(4))
    equations='\n'.join('  float {0}={0}0+dt*({0}1+dt*({0}2+dt*{0}3));'.format(name) for name in names)
    return f"""
shader ChaonanFlight(
{args},
output point position=0,
output vector direction=0,
output color throughput=1)
{{
  point sensor=camera_shader_raster_position();
  float tx=sensor.x*{COLS}.0;
  float ty=(1-sensor.y)*{ROWS}.0;
  float k=floor(tx)+floor(ty)*{COLS};
  float dt=k/{FPS}.0;
  float sx=(tx-floor(tx)-.5)*{SW}*36.0/({WIDTH}*{LENS});
  float sy=(.5-ty+floor(ty))*{SH}*36.0/({WIDTH}*{LENS});
{equations}
  float yaw=radians(az);
  float a=radians(el);
  vector aim=vector(cos(yaw)*cos(a),sin(yaw)*cos(a),-sin(a));
  vector right=vector(sin(yaw),-cos(yaw),0);
  vector up=vector(-cos(yaw)*sin(a),-sin(yaw)*sin(a),-cos(a));
  position=point(px,py,-pz);
  direction=normalize(aim+sx*right+sy*up);
  throughput=color(1);
}}
"""

def main():
    import cycles.osl
    folder=ROOT/'tmp/tour'
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    route=args[args.index('--route')+1] if '--route' in args else 'west'
    assert route in ROUTES
    out=folder/('batches' if route=='west' else 'batches_'+route)
    out.mkdir(exist_ok=True,parents=True)
    sc=bpy.context.scene
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX';pref.refresh_devices()
    for dev in pref.devices:dev.use=dev.type=='OPTIX'
    assert any(dev.use for dev in pref.devices),'本机批渲路径需要 OptiX'
    sc.cycles.device='GPU'
    ui.apply(sc.objects[ui.NAME],'day')
    if sc.get('统一工程版本'):
        ui.output(sc,False)
        for name in ('烟囱 · 凝结与卷吸','海风 · 层积云'):
            # 这个预览使用自定义平铺镜头，跳过不支持的体积积分域。
            obj=sc.objects.get(name)
            if obj:
                obj.hide_set(True)
                obj.hide_render=True
    sc.timeline_markers.clear()
    sc.animation_data_clear()
    sc.frame_set(1)
    cam=bpy.data.objects['步行 · 西侧厂道'].copy()
    cam.data=cam.data.copy()
    sc.collection.objects.link(cam);sc.camera=cam
    cam.data.lens=LENS
    cam.rotation_mode='QUATERNION';cam.rotation_quaternion=(1,0,0,0)
    sc.view_settings.exposure=.24
    r=sc.render;r.use_persistent_data=True
    r.resolution_x=SW*COLS;r.resolution_y=SH*ROWS;r.resolution_percentage=100
    r.use_compositing=False
    r.image_settings.file_format='BMP'
    r.image_settings.color_mode='RGB'
    r.fps=FPS;r.fps_base=1
    c=sc.cycles
    c.use_adaptive_sampling=False;c.samples=6
    c.max_bounces=4;c.diffuse_bounces=2;c.glossy_bounces=2;c.transparent_max_bounces=6
    c.use_animated_seed=False
    c.denoiser='OPTIX';c.use_denoising=True
    # 雾和细缝取每条主射线的实际长度，不能用批次共用的相机原点计算距离。
    for name in ['潮湿空气 · 距离衰减','自建房 · 面砖与勒脚']:
        tree=bpy.data.node_groups[name]
        for n in list(tree.nodes):
            if n.type=='CAMERA':
                ray=tree.nodes.new('ShaderNodeLightPath')
                for link in list(n.outputs['View Distance'].links):
                    tree.links.new(ray.outputs['Ray Length'],link.to_socket)
    data=trajectory(route)
    coords=[position(data,i).tolist() for i in range(720)]
    (out/'camera.json').write_text(json.dumps(coords),'utf8')
    # 碰撞检测覆盖相邻轨迹点和实景中的立柱、附楼、架空管线。
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    for i in range(0,720,12):
        p=Vector(coords[i][:3])
        d=Vector(position(data,i+12)[:3])-p
        hit,loc,_,_,ob,_=sc.ray_cast(graph,p,d.normalized(),distance=d.length+.2)
        if hit:raise ValueError((i,ob.name,tuple(loc)))
    print('轨迹净空通过',flush=True)
    cam.data.type='CUSTOM'
    cam.data.custom_mode='INTERNAL'
    shader=bpy.data.texts.new('连续运动相机.osl')
    shader.write(camera_script())
    cam.data.custom_shader=shader
    assert cycles.osl.update_custom_camera_shader(cam.data,lambda typ,msg:print(typ,msg,flush=True))
    for sec,values in enumerate(data):
        file=out/f'{sec:02}.bmp'
        if file.is_file() and file.stat().st_size>=SW*SH*COLS*ROWS*3:
            continue
        cam.location=values[0,:3]
        for j,name in enumerate(['px','py','pz','az','el']):
            for k in range(4):
                cam.data.cycles_custom[name+str(k)]=0. if k==0 and j<3 else float(values[k,j])
        cam.data.update_tag()
        r.filepath=str(out/f'working_{sec:02}.bmp')
        print('渲染第',sec+1,'秒',flush=True)
        bpy.ops.render.render(write_still=True)
        Path(r.filepath).replace(file)
    print('全部批次渲染完成',flush=True)
if __name__=='__main__':main()
