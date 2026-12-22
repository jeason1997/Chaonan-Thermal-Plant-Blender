"""用已有的漫游工程试拍不同的日照、湿路和灯光，不改动原始工程或日光成片。"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'tmp/tour/light'
# 本地示意时刻、云量、雾量、残余水膜、夜灯强度、曝光补偿（相对原片日光）
STYLES = {
    'east': (6.85, .16, .17, .87, 1., 0.),
    'west': (16.95, .16, .14, .93, 1., 0.),
    'dusk': (18.46, .23, .21, .98, 1.15, 0.),
    'dawn': (6.85, .16, .16, .74, 1., .7),
    'morning': (7.2, .16, .15, .74, 1., .7),
    'blue': (18.8, .22, .17, .90, .92, 1.05),
    'sunrise': (7.10, .19, .17, .78, 1., .57),
    'twilight': (18.80, .22, .17, .90, .92, 1.05),
}
STILLS = (55, 245, 331, 697)

def sun_optics(scene):
    # 只在试拍工程内改动。沿用世界着色器中的朝向、颜色、雾和日出日落驱动。
    t = scene.world.node_tree
    def source(socket):
        return socket.links[0].from_node
    def math(op, a, b, x, y):
        n=t.nodes.new('ShaderNodeMath')
        n.operation=op
        n.location=(x,y)
        for i,p in enumerate((a,b)):
            if isinstance(p,(int,float)):
                n.inputs[i].default_value=float(p)
            else:
                t.links.new(p,n.inputs[i])
        return n.outputs[0]
    tint=source(t.nodes['天空分流'].inputs[2])
    solar=source(tint.inputs[1])
    assert solar.blend_type=='ADD'
    power=source(solar.inputs[0])
    disc=source(power.inputs[0])
    corona=source(disc.inputs[0])
    assert corona.operation=='POWER' and disc.operation=='ADD'
    dot=corona.inputs[0].links[0].from_socket
    # 用三个角尺度使直射核心和湿空气下的散射光晕可以分别辨认。
    terms=[]
    for i,(scale,strength) in enumerate(((220,.27),(3600,.71),(23500,1.05))):
        term=math('POWER',dot,scale,-600,2280+200*i)
        terms.append(math('MULTIPLY',term,strength,-390,2280+200*i))
    halo=math('ADD',math('ADD',terms[0],terms[1],-180,2330),terms[2],30,2330)
    t.links.new(halo,disc.inputs[0])
    # 颜色先按日盘强度缩放，避免混合因子截断高光。
    scale=t.nodes.new('ShaderNodeVectorMath')
    scale.operation='SCALE'
    scale.location=(223,1780)
    scale.inputs[0].default_value=tuple(solar.inputs[2].default_value[:3])
    t.links.new(power.outputs[0],scale.inputs['Scale'])
    t.links.new(scale.outputs[0],solar.inputs[2])
    t.links.remove(solar.inputs[0].links[0])
    solar.inputs[0].default_value=1.
    lamp=scene.objects['西南 · 午后'].data
    driver=next(fc.driver for fc in lamp.animation_data.drivers if fc.data_path=='angle')
    driver.expression='.011+.268*k*k+.075*r'

def sky_after_rain(scene,hour):
    """把工程内全景云层的透光处对准固定试拍时刻，天空和环境反射共用方向。"""
    t=scene.world.node_tree
    env=next(n for n in t.nodes if n.type=='TEX_ENVIRONMENT' and n.image.name.startswith('sky'))
    coord=next(n for n in t.nodes if n.type=='TEX_COORD')
    def node(kind,x,y):
        n=t.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    # 2K 全景图中透光最亮处位于 (1191,380)，水平旋转和天顶方向的拉伸保持地平线水平。
    b=(hour-12)*math.pi/12
    pitch=max(.21,.9402*math.cos(b))
    yaw=-math.pi/2-b-.039*math.sin(b)
    factor=node('VectorMath',-1320,-723)
    factor.operation='MULTIPLY'
    t.links.new(coord.outputs['Generated'],factor.inputs[0])
    factor.inputs[1].default_value=(1.,1.,math.tan(math.pi*(.5-380/1024))/math.tan(pitch))
    spin=node('VectorRotate',-942,-660)
    spin.rotation_type='Z_AXIS'
    t.links.new(factor.outputs[0],spin.inputs['Vector'])
    spin.inputs['Angle'].default_value=math.tau*(.5-1191/2048)-yaw
    t.links.new(spin.outputs[0],env.inputs[0])
    # 低角度透光偏暖，保留原有地平线与沿视线的雾色衔接。
    solar=t.nodes['天空分流'].inputs[2].links[0].from_node.inputs[1].links[0].from_node
    # 地平线附近按光程指数衰减，避免在天空里出现水平分界线。
    falloff=node('Math',-1240,3121)
    falloff.operation='MULTIPLY'
    falloff.inputs[1].default_value=19.
    t.links.new(t.nodes['天顶高度'].outputs[2],falloff.inputs[0])
    height=node('Math',-1042,3121)
    height.operation='EXPONENT'
    height.use_clamp=True
    t.links.new(falloff.outputs[0],height.inputs[0])
    cloud=node('MixRGB',-742,2942)
    cloud.blend_type='MULTIPLY'
    cloud.inputs[0].default_value=1.
    cloud.inputs[2].default_value=(.175,.163,.162,1.) if hour<12 else (.147,.177,.269,1.)
    t.links.new(env.outputs[0],cloud.inputs[1])
    veil=node('MixRGB',-480,3092)
    t.links.new(height.outputs[0],veil.inputs[0])
    t.links.new(cloud.outputs[0],veil.inputs[1])
    haze=node('MixRGB',-727,3320)
    haze.blend_type='MULTIPLY'
    haze.inputs[0].default_value=1.
    haze.inputs[2].default_value=(.97,.75,.60,1.) if hour<12 else (1.25,.92,.86,1.)
    t.links.new(solar.inputs[1].links[0].from_socket,haze.inputs[1])
    t.links.new(haze.outputs[0],veil.inputs[2])
    t.links.new(veil.outputs[0],solar.inputs[1])

def render(keys, frames):
    import bpy
    import render_master as master
    import weather_panel as ui
    scene = bpy.context.scene
    assert Path(bpy.data.filepath).resolve() == master.PROJECT
    master.prepare_batch(scene)
    control = scene.objects[ui.NAME]
    base_ev = scene.view_settings.exposure
    base_world = scene.world
    # 统一工程的日盘与云层已经由时间驱动，不能再次覆盖着色网络。
    unified = bool(scene.get('统一工程版本'))
    optics = False
    for key in keys:
        if not unified and key in ('dawn','morning','sunrise','twilight') and not optics:
            sun_optics(scene)
            optics = True
        if not unified and key in ('sunrise','twilight'):
            scene.world = scene.world.copy()
            sky_after_rain(scene,STYLES[key][0])
        if key in ('east','west','dusk') and optics:
            raise ValueError('原版对比请排在新版日照之前。')
        master.BASE = WORK / key
        master.FRAMES = master.BASE / 'frames'
        h, cloud, fog, wet, lamps, delta = STYLES[key]
        ui.apply(control,'day')
        for prop, value in zip((ui.HOUR,ui.CLOUD,ui.HAZE,ui.WET,ui.LAMPS),
                               (h,cloud,fog,wet,lamps)):
            control[prop] = value
        control.update_tag()
        scene.view_settings.exposure = base_ev + delta
        scene.frame_set(frames[0])
        bpy.context.view_layer.update()
        print('天气试拍', key, STYLES[key], '直射', scene.objects['西南 · 午后'].data.energy,
              '灯光',scene.objects['光照计算 · 只读']['厂灯'],flush=True)
        sys.argv = [sys.argv[0],'--','--resume','--frames', *map(str, frames)]
        master.main(prepared=True)
        if (master.BASE/'暂停').exists():
            break
        if not unified and key in ('sunrise','twilight'):
            scene.world = base_world

def launch(args):
    from master_queue import child_env, executable, PROJECT
    if not PROJECT.is_file():
        raise SystemExit('需先生成潮南热电厂主工程。')
    WORK.mkdir(exist_ok=True,parents=True)
    cmd = [str(executable()),'-b','--factory-startup','--disable-autoexec',PROJECT.name,
           '--python-exit-code','5','-P','src/tour_weather.py','--',*args]
    with (WORK/'render.log').open('ab') as log:
        subprocess.run(cmd, cwd=ROOT, env=child_env(), check=True, stdout=log,
                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    sys.path.insert(0,str(ROOT/'src'))
    inside = '--' in sys.argv
    args = sys.argv[sys.argv.index('--')+1:] if inside else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('styles',choices=STYLES,nargs='+')
    parser.add_argument('--frames',type=int,nargs='+',default=STILLS)
    parser.add_argument('--proof',action='store_true',help='合成清晨与蓝调时刻的 HDR10 定帧样片')
    opt = parser.parse_args(args)
    if opt.proof and (opt.styles!=['sunrise','twilight'] or tuple(opt.frames)!=STILLS):
        parser.error('使用方式为 python -B src/tour_weather.py sunrise twilight --proof')
    if any(not 1 <= f <= 900 for f in opt.frames):
        parser.error('帧号范围为 1 到 900')
    if inside:
        render(opt.styles,opt.frames)
    else:
        launch(args)
        if opt.proof:
            from encode_hdr10 import encode, FPS
            images=[WORK / k / 'frames' / f'{f:04d}.png' for k in opt.styles for f in STILLS]
            encode(images,ROOT/'潮南漫游_雨后清晨与蓝调_HDR10定帧.mp4',hold=2*FPS)
