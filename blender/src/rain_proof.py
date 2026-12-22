"""在主工程内存副本中重现两种路面响应，按相同灯光和机位输出对照静帧。"""
import argparse
from pathlib import Path
import sys,subprocess,json
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
WORK=ROOT/'tmp/tour/rain'
OUT=ROOT/'雨后实拍机位'
VIEWS={'sunrise':(331,'清晨厂道'),'twilight':(55,'蓝调内街')}
MODES={'original':'原版','surface':'只改湿路'}

def name_for(key,opt):
    return VIEWS[key][1]+'_'+MODES[opt.mode]

def record(sc,key,opt,ctrl):
    import weather_panel as ui
    from tour_weather import STYLES
    settings=dict(zip(['时刻','云量','雾量','降雨','路面湿度','灯光总控','办公区','村镇','道路'],
                      (ctrl[p] for p in (ui.HOUR,ui.CLOUD,ui.HAZE,ui.RAIN,ui.WET,ui.LAMPS,ui.OFFICE,ui.HOMES,ui.STREET))))
    h,c,f,w,n,delta=STYLES[key]
    assert list(settings.values())==[h,c,f,0.,w,n,1.,1.,1.] and not ctrl[ui.AUTO]
    cam=sc.camera
    settings.update({'机位':cam.name,'世界变换':[list(row) for row in cam.matrix_world],'焦距':cam.data.lens,
                     '帧':sc.frame_current,'运动模糊':sc.render.use_motion_blur,'采样':sc.cycles.samples,
                     '随机种子':sc.cycles.seed,'曝光':sc.view_settings.exposure,'变换':sc.view_settings.view_transform,
                     '对比度':sc.view_settings.look,'太阳辐照度':sc.objects['西南 · 午后'].data.energy,
                     '渲染尺寸':[sc.render.resolution_x,sc.render.resolution_y],
                     '降噪':sc.cycles.denoiser,'反弹上限':sc.cycles.max_bounces})
    info=json.dumps(settings,ensure_ascii=False,indent=2)
    if not opt.patch:
        before=OUT/(VIEWS[key][1]+'_原版.json')
        if opt.mode!='original' and before.exists() and json.loads(before.read_text('utf8'))!=settings:
            raise ValueError('对照条件有变动，请检查相机或天气参数')
        (OUT/(name_for(key,opt)+'.json')).write_text(info,'utf8')
    print('控制参数',key,settings,flush=True)

def check_optics(scene):
    # A/B 对比统一保留原镜头散射与辉光，不给某一张单独锐化、抑制光晕或提亮。
    nodes=scene.compositing_node_group.nodes
    expected={'镜片间杂散光':.051,'光学低通':.401,'相机锐度':.085,'感光层':.063}
    measured={n.label:round(n.inputs[0].default_value,5) for n in nodes if n.label in expected}
    assert measured==expected, measured
    glare=next(n for n in nodes if n.bl_idname=='CompositorNodeGlare')
    assert not glare.mute and scene.render.use_compositing
    measured.update({k:round(glare.inputs[k].default_value,5) for k in ('Threshold','Strength')})
    assert measured['Threshold']==.54 and measured['Strength']==.75
    print('原片光学设定保持一致',measured,flush=True)

def match_film(scene):
    # 沿用 optics.py 的感光响应和种子，在实际输出尺寸生成颗粒，避免 1080p 感光层边界穿过天空。
    import bpy, numpy as np
    film=next(n for n in scene.compositing_node_group.nodes if n.label=='感光颗粒与周边光量')
    w,h=scene.render.resolution_x,scene.render.resolution_y
    if tuple(film.image.size)==(w,h):return
    image=bpy.data.images.new('感光层 · '+str(w),width=w,height=h,alpha=False)
    image.colorspace_settings.name='Non-Color'
    rng=np.random.default_rng(63487)
    x2=np.linspace(-1,1,w)**2
    y2=np.linspace(-1,1,h)**2
    pixels=np.ones((h,w,4),dtype='f')
    for j in range(0,h,80):
        rows=min(80,h-j)
        g=rng.normal(.5,.108,(rows,w))-.075*(x2[None,:]+.59*y2[j:j+rows,None])**2
        pixels[j:j+rows,:,:3]=np.clip(g[:,:,None],.03,.97)
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    film.image=image
    print('感光层',tuple(film.image.size),'种子 63487',flush=True)

def save_frame(sc,prefix):
    import bpy
    r=sc.render
    v=sc.view_settings
    # 保留 Cycles 的原始浮点结果，在 Blender 内分别通过 PQ 和 sRGB 显示变换输出。
    r.filepath=str(prefix)+'_PQ.png'
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    img=bpy.data.images['Render Result']
    oldlook=v.look
    try:
        sc.display_settings.display_device='sRGB'
        v.view_transform='AgX'
        v.look='AgX - Medium High Contrast'
        img.save_render(str(prefix)+'.png',scene=sc)
    finally:
        sc.display_settings.display_device='Rec.2100-PQ'
        v.view_transform='AgX - HDR 1000 nits'
        v.look=oldlook

def original_surface():
    """重新接回 nightshift.wet 留下的水膜与粗糙度节点，仅用于旧版对照。"""
    import bpy
    count=0
    for m in bpy.data.materials:
        t=m.node_tree
        if not t:continue
        group=next((n for n in t.nodes if n.type=='GROUP' and n.node_tree and
                    n.node_tree.name=='雨后 · 路表蓄水与排水'),None)
        if not group:continue
        p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
        amount=group.inputs[2].links[0].from_node
        base=p.inputs['Base Color'].links[0].from_node
        rough=next(l.to_node for l in amount.outputs[0].links if l.to_node.type=='MIX_RGB')
        weight=next(n for n in t.nodes if n.type=='MATH' and n.operation=='MULTIPLY'
                    and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='VALTORGB'
                    and n.inputs[1].is_linked and n.inputs[1].links[0].from_node.type=='MATH'
                    and n.inputs[1].links[0].from_node.operation=='ABSOLUTE')
        t.links.new(weight.outputs[0],amount.inputs[0])
        t.links.new(amount.outputs[0],base.inputs[0])
        base.inputs[2].default_value=(.444,.444,.444,1.)
        t.links.new(rough.outputs[0],p.inputs['Roughness'])
        t.links.new(amount.outputs[0],p.inputs['Coat Weight'])
        for name in ('Specular IOR Level','Coat Roughness','Coat Normal'):
            for link in list(p.inputs[name].links):t.links.remove(link)
        p.inputs['Coat Roughness'].default_value=.087
        p.inputs['Coat IOR'].default_value=1.5
        count+=1
    assert count>0,'未找到用于原版对照的雨后路面'
    print('内存中恢复原版水膜',count,flush=True)

def prepare(sc,mode,samples,scale):
    """静帧试拍和动画共用湿路、光学效果和输出设置，不启动渲染。"""
    import bpy,rain_surface
    from tour_weather import sun_optics
    r=sc.render
    sc.cycles.device='GPU'
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.samples=samples
    r.resolution_percentage=100
    r.resolution_x=1280*scale
    r.resolution_y=720*scale
    r.use_motion_blur=False
    r.use_border=False
    r.use_crop_to_border=False
    r.image_settings.file_format='PNG'
    r.image_settings.color_depth='16'
    r.image_settings.color_mode='RGB'
    r.image_settings.compression=20
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.context.preferences.filepaths.save_version=0
    if mode=='surface':rain_surface.install(sc)
    elif sc.get('雨后材质版本')==2:original_surface()
    check_optics(sc)
    match_film(sc)
    if not sc.get('统一工程版本'):sun_optics(sc)

def set_view(sc,key,original,ev):
    import bpy,weather_panel as ui
    from tour_weather import STYLES,sky_after_rain
    ctrl=sc.objects[ui.NAME]
    h,cloud,fog,wet,lamps,delta=STYLES[key]
    if not sc.get('统一工程版本'):
        sc.world=original.copy()
        sky_after_rain(sc,h)
    ui.apply(ctrl,'day')
    for p,value in zip((ui.HOUR,ui.CLOUD,ui.HAZE,ui.WET,ui.LAMPS),(h,cloud,fog,wet,lamps)):ctrl[p]=value
    ctrl.update_tag()
    sc.view_settings.exposure=ev+delta
    sc.frame_set(VIEWS[key][0])
    bpy.context.view_layer.update()
    return ctrl

def run(opt):
    import bpy
    sc=bpy.context.scene
    r=sc.render
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.refresh_devices()
    for dev in pref.devices:dev.use=dev.type=='OPTIX'
    assert any(dev.use for dev in pref.devices)
    from render_master import prepare_batch
    prepare_batch(sc)
    prepare(sc,opt.mode,opt.samples,opt.scale)
    original=sc.world
    ev=sc.view_settings.exposure
    for key in opt.views:
        frame=VIEWS[key][0]
        title=name_for(key,opt)
        ctrl=set_view(sc,key,original,ev)
        record(sc,key,opt,ctrl)
        lamp=sc.objects['灯 · 道路.038']
        assert lamp.data.type=='POINT' and abs(lamp.data.shadow_soft_size-.29)<.0001
        assert not any(o.name.startswith('次配光 · ') for o in sc.objects)
        print('原灯具',lamp.data.name,lamp.data.type,lamp.data.energy,tuple(lamp.location),flush=True)
        print('试拍',key,frame,r.resolution_x,r.resolution_y,sc.cycles.samples,sc.view_settings.exposure,flush=True)
        if opt.patch:
            r.use_border=r.use_crop_to_border=True
            r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=(.71875,1.,0.,.4375) if key=='sunrise' else (.4375,.8125,.0625,.875)
        save_frame(sc,WORK/(opt.patch+'-'+key) if opt.patch else OUT/title)

def launch(args,opt):
    from master_queue import executable,child_env,PROJECT
    WORK.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    with (WORK/'rain.log').open('ab') as fp:
        cmd=[str(executable()),'-b','--factory-startup','--disable-autoexec',PROJECT.name,
             '--python-exit-code','5','-P','src/rain_proof.py','--',*args]
        subprocess.run(cmd,cwd=ROOT,env=child_env(),check=True,stdout=fp,stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    if not opt.patch:
        for k in opt.views:
            title=name_for(k,opt)
            subprocess.run([sys.executable,'-B','src/save_proof_hdr.py',str(OUT/(title+'_PQ.png')),
                            str(OUT/(title+'_HDR.png'))],cwd=ROOT,check=True)

if __name__=='__main__':
    inside='--' in sys.argv
    args=sys.argv[sys.argv.index('--')+1:] if inside else sys.argv[1:]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--views',nargs='+',choices=VIEWS,default=list(VIEWS))
    parser.add_argument('--patch',default='')
    parser.add_argument('--mode',choices=MODES,default='surface')
    parser.add_argument('--samples',type=int,default=48)
    parser.add_argument('--scale',type=int,default=3)
    parser.add_argument('--save',action='store_true',help='兼容旧参数，自动保留静帧和配置，不另存工程')
    opt=parser.parse_args(args)
    if inside:run(opt)
    else:launch(args,opt)
