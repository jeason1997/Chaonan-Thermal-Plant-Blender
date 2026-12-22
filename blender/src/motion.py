"""单工程共用原片机位、漫游、手动气象及航线关键帧。所有驱动均可在禁用自动执行时运行。"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import motion_air as air

import weather_panel as ui

NAME=ui.WIND
STAGE=ROOT/'.潮南热电厂.writing.blend'


def cameras(sc,col):
    # 观察相机不替换主航线，切换时可检查同一时刻的真实空间位置。
    result={}
    for name,eye,focus,lens in [
        ('筒口',(-13,-70,113),(-6,0,111),55),
        ('蒸汽',(-49,-128,96),(-24,8,117),51),
        ('红旗',(-86.7,121.9,9.4),(-89.65,115.47,9.12),68),
        ('风机',(112,174,29),(112,190,8.65),29),
        ('叶轮',(104.3,184.3,16),(101.5,190,9.05),36),
        ('厂街',(-67,-216,46),(39,34,73),35),
        ('夕照',(55,-199,41),(33,10,73),29),
        ('城南',(-74,-151,24),(36,10,67),26),
        ('西晒',(132,-157,42),(21,14,69),29),
        ('内街',(-37,-32,1.82),(-29,-7,12),23.5),
        ('余晖',(160,64,34),(-21,-23,67),31),
        ('路旁',(-38.7,-0.5,1.53),(-34.55,-10,1.75),37),
    ]:
        data=bpy.data.cameras.new('观察 · '+name)
        ob=bpy.data.objects.new(data.name,data)
        col.objects.link(ob)
        ob.location=eye
        ob.rotation_euler=(Vector(focus)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        data.clip_end=24000.
        data.lens=lens
        data.sensor_fit='HORIZONTAL'
        data.sensor_width=36.
        data.passepartout_alpha=1.
        result[name]=ob
    return result


def setup(sc,only_air=False):
    if NAME in sc.objects:
        raise ValueError('请从山海修订版创建，避免重复添加。')
    col=bpy.data.collections.new('动态 · 厂区与海风')
    sc.collection.children.link(col)
    ctrl=bpy.data.objects.new(NAME,None)
    col.objects.link(ctrl)
    ctrl.location=(-8,0,115)
    ctrl.empty_display_type='PLAIN_AXES'
    ctrl.empty_display_size=1.2
    air.property_value(ctrl,'风速',5.5,0.,14.,'地面基准风速，米每秒')
    air.property_value(ctrl,'风向',155.,0.,360.,'吹向，+X 为零度，+Y 为九十度')
    air.property_value(ctrl,'流速',1.,0.,3.,'风场演变和水汽运动倍率。设为零可冻结气流')
    air.install(sc,ctrl,col)
    cams=cameras(sc,col)
    if not only_air:
        import motion_wind,motion_plant,motion_traffic
        for part in (motion_wind,motion_plant,motion_traffic):
            print('安装',part.__name__,flush=True)
            part.install(sc,ctrl)
    ctrl.update_tag()
    bpy.context.view_layer.update()
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    ctrl.select_set(True)
    bpy.context.view_layer.objects.active=ctrl
    sc['环境动态版本']=1
    sc.cycles.volume_biased=True
    sc.frame_set(1)
    return ctrl,cams


def environment(sc):
    """工程中所有材质和光源始终指向同一份有效气象。切换时不改写手动参数或动画。"""
    from flight_render import curve
    weather=sc.objects[ui.NAME]
    group=weather.users_collection[0]
    track=weather.copy()
    track.name=ui.TRACK
    group.objects.link(track)
    track.hide_select=True
    track.empty_display_size=.01
    # 相机运动保持原关键帧。曝光移到航线控制器，帧和插值一并保留。
    anim=sc.animation_data
    bag=anim.action.layers[0].strips[0].channelbag(anim.action_slot)
    exposure=bag.fcurves.find('view_settings.exposure')
    assert exposure and len(exposure.keyframe_points)==4502
    track[ui.EXPOSURE]=.24
    curve(track,'["'+ui.EXPOSURE+'"]',[p.co.y for p in exposure.keyframe_points])
    anim.action=None
    sc.world.node_tree.animation_data.action=None
    weather.animation_data_clear()
    weather.name=ui.EFFECTIVE
    manual=weather.copy()
    manual.name=ui.NAME
    group.objects.link(manual)
    weather.hide_select=True
    weather.empty_display_size=.01
    manual[ui.FOLLOW]=False
    manual.id_properties_ui(ui.FOLLOW).update(description='播放原航线的天气和曝光。关闭后恢复上次的手动值')
    air.property_value(manual,ui.SUN,1.,0.,3.,'晴空直射光倍率')
    air.property_value(manual,ui.EXPOSURE,.24,-6.,6.,'场景曝光，单位 EV')
    ui.apply(manual,'sunny')
    manual.update_tag()
    track.update_tag()
    bpy.context.view_layer.update()
    def channel(target,path,key,expr):
        air.drive(target,path,expr,{'linked':(manual,ui.FOLLOW),'autoenv':(track,key),'hand':(manual,key)})
    for key,*_ in ui.PROPS:
        expr='autoenv if linked else hand'
        if key==ui.AUTO:expr='0 if linked else hand'
        if key in (ui.OFFICE,ui.HOMES,ui.STREET,ui.PERIOD):expr='hand'
        channel(weather,'["'+key+'"]',key,expr)
    channel(sc,'view_settings.exposure',ui.EXPOSURE,'autoenv if linked else hand')
    sun=sc.objects['西南 · 午后'].data
    d=next(fc.driver for fc in sun.animation_data.drivers if fc.data_path=='energy')
    for var,key in [('linked',ui.FOLLOW),('gain',ui.SUN)]:
        v=d.variables.new()
        v.name=var
        v.type='SINGLE_PROP'
        v.targets[0].id=manual
        v.targets[0].data_path='["'+key+'"]'
    d.expression='(1 if linked else gain)*('+d.expression+')'
    assert d.is_simple_expression
    # 用同一时角、太阳高度控制环境贴图的水平与垂直方向，切换时间仍和日盘对齐。
    src=air.sources(sc,sc.objects[NAME])
    src['angle']=(sc.objects['光照计算 · 只读'],'太阳时角')
    env=next(n for n in sc.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
    spin=env.inputs[0].links[0].from_node
    scale=spin.inputs['Vector'].links[0].from_node
    air.drive(spin.inputs['Angle'],'default_value','2*pi*(.5-1191/2048)+pi/2+angle+.039*sin(angle)',src)
    air.drive(scale.inputs[1],'default_value','tan(pi*(.5-380/1024))/tan(.9402*alt if .9402*alt>.21 else .21)',src,2)
    # 原航线的两段天光颜色曲线改为跟随时角，手调时刻也能正确过渡。
    sky=sc.world.node_tree.nodes['天空分流'].inputs[2].links[0].from_node
    solar=sky.inputs[1].links[0].from_node
    veil=solar.inputs[1].links[0].from_node.inputs[2].links[0].from_node
    daylight='(12+angle*12/pi-24*floor(.5+angle/(2*pi)))'
    phase=f'(({daylight}-8)/10)'
    factor=f'(0 if {daylight}<8 else 1 if {daylight}>18 else pow({phase},2)*(3-2*{phase}))'
    for i,start,end in [(1,(.175,.163,.162),(.147,.177,.269)),(2,(.97,.75,.60),(1.25,.92,.86))]:
        color=veil.inputs[i].links[0].from_node.inputs[2]
        for j,(a,b) in enumerate(zip(start,end)):
            air.drive(color,'default_value',f'{a}+({b-a:.6f})*{factor}',src,j)
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    manual.select_set(True)
    bpy.context.view_layer.objects.active=manual
    ui.flight(sc,False)


def finish(sc):
    if sc.get('运镜版本')!='150s-v1' or sc.frame_end!=4500:
        raise ValueError('缺少原来的 150 秒运镜。')
    ctrl,cams=setup(sc)
    sc['原航线相机']=sc.camera.name
    sc['统一工程版本']=1
    environment(sc)
    sc.name='潮南热电厂'
    sc.render.filepath='//../output/frames/SDR/####'
    sc.cycles.samples=64
    ui.output(sc,False)
    ui.select(sc,cams['城南'].name)
    sc.frame_set(2910)
    txt=bpy.data.texts['潮南 · 天气面板.py']
    txt.clear()
    txt.write(Path(ui.__file__).read_text(encoding='utf8'))
    txt.use_module=False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.use_local_camera=False
                view.clip_end=24000.
                view.overlay.show_overlays=False
                view.region_3d.view_perspective='CAMERA'
            elif area.type=='TEXT_EDITOR':
                area.spaces.active.text=txt
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(STAGE),compress=True,relative_remap=True,copy=True)
    print('待验证',STAGE.name,flush=True)


def verify(sc):
    assert sc.get('统一工程版本')==1
    ui.select(sc,sc['原航线相机'])
    ui.apply(sc.objects[ui.NAME],'sunny')
    ui.flight(sc,False)
    assert sc.frame_end==4500 and sc.render.fps==30
    assert sc['旗面与叶轮版本']==sc['林带水纹版本']==sc['环境动态版本']==1
    assert sc.cycles.volume_biased and sc.render.use_motion_blur
    assert sc.objects.get(sc['原航线相机']) and sc.camera
    # 路肩和混凝土铺装不等高。重建后检查每辆厢货都有轮胎且接地。
    trucks=[o for o in sc.objects if o.name.startswith('南路厢货 · ')]
    assert len(trucks)==7
    for truck in trucks:
        assert any(m.name.startswith('厂车 · 轮胎') for m in truck.data.materials)
        assert abs(min((truck.matrix_world@Vector(v)).z for v in truck.bound_box)-truck['车位地面'])<.001
        assert len(truck.children)==1 and truck.children[0].name.startswith('厢货号牌')
    assert not bpy.data.libraries
    for im in bpy.data.images:
        if im.users and im.source=='FILE':
            assert im.packed_file,im.name
    weather=sc.objects[ui.EFFECTIVE]
    hours=set()
    rotors=[o for o in sc.objects if o.name.startswith('循环水泵房 · 叶轮')]
    assert len(rotors)==4
    for index in (1,112,113,1510,2191,2910,3712,4500):
        sc.frame_set(index)
        bpy.context.view_layer.update()
        hours.add(round(weather['01 时刻'],3))
        assert weather[ui.HOUR]==17. and weather[ui.RAIN]==0.
        assert sc.objects['西南 · 午后'].data.energy>3
        if index==112:
            assert not sc.objects['厂路 · 清晨罐车 · 车厢'].hide_render
            rotor_angles=[ob.rotation_euler.z for ob in rotors]
            root=sc.objects['厂路 · 清晨罐车']
            y=root.matrix_world.translation.y
        if index==113:
            assert all(abs(ob.rotation_euler.z-a)>.05 for ob,a in zip(rotors,rotor_angles))
            assert root.matrix_world.translation.y>y+.1
    assert hours=={17.}
    from flight_render import check,TEST
    ui.flight(sc,True)
    for frame in (*TEST,1,112,2910):
        check(sc,frame)
        hours.add(round(weather[ui.HOUR],2))
    assert len(hours)>5
    ui.flight(sc,False)
    assert weather[ui.HOUR]==17.
    owners=[sc,sc.world.node_tree,*bpy.data.objects,*bpy.data.lights,*bpy.data.node_groups,
            *bpy.data.shape_keys,*(m.node_tree for m in bpy.data.materials if m.node_tree)]
    drivers=[d for obj in owners if obj.animation_data for d in obj.animation_data.drivers]
    bad=[d.data_path for d in drivers if not d.is_valid or not d.driver.is_valid]
    assert not bad,bad[:15]
    print('动态回读通过',bpy.path.basename(bpy.data.filepath),sorted(hours),len(drivers),'条驱动',flush=True)


if __name__=='__main__':
    if '--verify' in sys.argv:
        verify(bpy.context.scene)
    else:
        finish(bpy.context.scene)
