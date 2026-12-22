"""从基础场景生成山海修订版 150 秒动画，构建与批量渲染可以分开执行。"""
import sys,shutil,math,time,json
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from day_flight import sample,basis,COUNT,FPS,TITLES,CACHE
from rain_film_4k import SIZE,complete
from rain_proof import check_optics

JOB=CACHE/'production_coast'
FRAMES=JOB/'frames'
STEM='潮南漫游_从清晨到入夜_4K30_HDR10'
PROJECT=ROOT/(STEM+'_山海修订版.blend')
VIDEO=ROOT.parent/'output/video'/(STEM+'.mp4')
STOP=JOB/'暂停'
TEST=(2191,1891,2431,1081,2521,3151,4500,661,1441,3655,1)
BASE=ROOT/'潮南热电厂.blend'

def curve(owner,path,values,index=-1):
    import numpy as np
    kw={} if index<0 else dict(index=index)
    assert owner.keyframe_insert(data_path=path,frame=0,**kw),path
    a=owner.animation_data
    bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
    fc=bag.fcurves.find(path,index=max(0,index))
    points=fc.keyframe_points
    assert len(points)==1
    points.add(len(values)-1)
    xy=np.column_stack([np.arange(len(values)),values]).astype('f')
    points.foreach_set('co',xy.ravel())
    for k in points:k.interpolation='LINEAR'
    fc.update()

def animate_sky(sc,hour):
    import numpy as np
    t=sc.world.node_tree
    env=next(n for n in t.nodes if n.type=='TEX_ENVIRONMENT' and n.image.name.startswith('sky'))
    spin=env.inputs[0].links[0].from_node
    scale=spin.inputs['Vector'].links[0].from_node
    b=(hour-12)*np.pi/12
    pitch=np.maximum(.21,.9402*np.cos(b))
    curve(t,spin.inputs['Angle'].path_from_id('default_value'),math.tau*(.5-1191/2048)+np.pi/2+b+.039*np.sin(b))
    curve(t,scale.inputs[1].path_from_id('default_value'),np.tan(np.pi*(.5-380/1024))/np.tan(pitch),2)
    sun=t.nodes['天空分流'].inputs[2].links[0].from_node.inputs[1].links[0].from_node
    veil=sun.inputs[1].links[0].from_node
    # 两次回到内街时，分别重现之前清晨、蓝调两个机位的云层颜色。
    mix=np.clip((hour-8.)/10.,0.,1.)
    mix=mix*mix*(3-2*mix)
    for i,start,end in [(1,(.175,.163,.162),(.147,.177,.269)),(2,(.97,.75,.60),(1.25,.92,.86))]:
        s=veil.inputs[i].links[0].from_node.inputs[2]
        assert np.allclose(s.default_value[:3],start)
        for j in range(3):curve(t,s.path_from_id('default_value'),start[j]+mix*(end[j]-start[j]),j)

def full_rain(sc):
    # 原始合成图层是 1080p。用同一随机分布生成全画幅的两层连续雨丝。
    import bpy,numpy as np
    tree=sc.compositing_node_group
    rng=np.random.default_rng(733)
    w,h=SIZE
    for i,(count,length,speed) in enumerate([(8520,20,62),(1940,46,148)]):
        tex=next(n for n in tree.nodes if n.type=='IMAGE' and n.image and n.image.name=='雨丝 · '+str(i+1))
        move=tex.outputs[0].links[0].to_node
        grey=np.zeros((h,w),'f')
        x=rng.uniform(0,w,count)
        y=rng.integers(0,h,count)
        a=rng.uniform(.052,.37,count)
        lean=rng.normal(.269,.054,count)
        for j in range(length):
            v=x+j*lean
            k=np.floor(v).astype(int)
            f=v-k
            alpha=np.sin((j+.5)*np.pi/length)**.7*a
            for m,s in [(-1,.25*(1-f)),(0,.75-.5*f),(1,.25+.5*f),(2,.25*f)]:
                np.add.at(grey,((y-j)%h,(k+m)%w),s*alpha)
        pixels=np.ones((h,w,4),'f')
        pixels[:,:,:3]=np.minimum(1.,grey[:,:,None])
        im=bpy.data.images.new('全画幅雨丝 · '+str(i+1),width=w,height=h,alpha=False)
        im.colorspace_settings.name='Non-Color'
        im.pixels.foreach_set(pixels.ravel())
        im.update()
        im.pack()
        tex.image=im
        del pixels,grey
        for axis,expr in [('X',f'{speed*.269}*frame-3840*floor({speed*.269}*frame/3840)'),
                          ('Y',f'2160*floor({speed}*frame/2160)-{speed}*frame')]:
            path=move.inputs[axis].path_from_id('default_value')
            fc=next(d for d in tree.animation_data.drivers if d.data_path==path)
            fc.driver.expression=expr

def setup(sc):
    import bpy,numpy as np,weather_panel as ui
    from mathutils import Matrix
    sc.timeline_markers.clear()
    sc.frame_start=1
    sc.frame_end=COUNT
    sc.frame_step=1
    for t,name in TITLES:sc.timeline_markers.new(name,frame=t*FPS+1)
    cam=sc.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.name='内街 · 起飞 · 环绕 · 归航'
    cam.rotation_mode='QUATERNION'
    cam.data.sensor_width=36.
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.clip_start=.045
    cam.data.clip_end=20000.
    ctrl=sc.objects[ui.NAME]
    assert not ctrl[ui.AUTO]
    r=sc.render
    r.fps=FPS
    r.fps_base=1
    r.use_motion_blur=True
    r.motion_blur_position='CENTER'
    r.motion_blur_shutter=.5
    r.use_persistent_data=True
    r.filepath='//'+FRAMES.relative_to(ROOT).as_posix()+'/####'
    sc.cycles.samples=8
    # 每帧使用与审片相同的样条，前后各留一个快门采样点。
    p,l,w=map(np.array,zip(*(sample(i/FPS) for i in range(COUNT+1))))
    ref=json.loads((CACHE/'flight.json').read_text('utf8'))
    assert ref['fps']==FPS and np.allclose(np.c_[p[:-1],l[:-1],w[:-1]],np.array(ref['values'])[:,1:],atol=2e-6,rtol=0)
    p=np.vstack([2*p[0]-p[1],p])
    l=np.r_[l[0],l]
    w=np.vstack([w[0],w])
    qs=[]
    for row in p:
        q=Matrix(basis(row).T.tolist()).to_quaternion()
        if qs and qs[-1].dot(q)<0:q.negate()
        qs.append(q)
    for i in range(3):curve(cam,'location',p[:,i],i)
    for i in range(4):curve(cam,'rotation_quaternion',[q[i] for q in qs],i)
    curve(cam.data,'lens',l)
    for idx,key in enumerate([ui.HOUR,ui.CLOUD,ui.HAZE,ui.WET,ui.LAMPS,None,ui.RAIN]):
        if key:curve(ctrl,'["'+key+'"]',w[:,idx])
    curve(sc,'view_settings.exposure',.24+w[:,5])
    animate_sky(sc,w[:,0])
    full_rain(sc)
    sc['运镜版本']='150s-v1'
    sc.frame_set(1)
    bpy.context.view_layer.update()

def check(sc,i):
    import bpy,numpy as np,weather_panel as ui
    sc.frame_set(i)
    bpy.context.view_layer.update()
    p,l,w=sample((i-1)/FPS)
    ctrl=sc.objects[ui.NAME]
    cam=sc.camera
    assert np.allclose(cam.matrix_world.translation,p[:3],atol=.0001)
    assert np.allclose(np.array(cam.matrix_world.to_3x3()),basis(p).T,atol=.00001)
    assert abs(cam.data.lens-l)<.00001
    actual=[ctrl[k] for k in [ui.HOUR,ui.CLOUD,ui.HAZE,ui.WET,ui.LAMPS,ui.RAIN]]
    assert np.allclose(actual,w[[0,1,2,3,4,6]],atol=1e-5),(actual,w)
    assert abs(sc.view_settings.exposure-.24-w[5])<.00001
    energy=sc.objects['灯 · 道路.038'].data.energy
    expected=428*w[4]*np.clip((.078-math.cos((w[0]-12)*math.pi/12))*7.5,0,1)
    # 收尾缓动进入满值 0.0001 以内时，Blender 的驱动中间属性会先到 1。
    # 同时校验曲线、驱动值和灯具，其他区间仍用原阈值。
    driven=sc.objects['光照计算 · 只读']['厂灯']
    if 1.-.0001<expected/428<=1. and driven==1.:
        expected=428.
    assert abs(energy-expected)<.01,(i,energy,expected)
    return [round(float(x),4) for x in [*actual,sc.view_settings.exposure,energy,sc.objects['西南 · 午后'].data.energy]]

def build_from_scene(sc):
    # 依次复用 A 版摄影机、湿路试拍和最终航线设置，不依赖历史工程或试拍帧。
    import day_flight,render_master,rain_proof,ridge_air
    render_master.BASE.mkdir(exist_ok=True,parents=True)
    render_master.setup(sc)
    rain_proof.prepare(sc,'surface',48,3)
    rain_proof.set_view(sc,'sunrise',sc.world,sc.view_settings.exposure)
    day_flight.export()
    setup(sc)
    ridge_air.install(sc)

def render():
    import bpy
    args=sys.argv[sys.argv.index('--')+1:]
    sc=bpy.context.scene
    construct='--build' in args
    verify='--verify' in args
    if not (construct or verify):
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='OPTIX'
        pref.refresh_devices()
        for d in pref.devices:d.use=d.type=='OPTIX'
        print('计算设备',[d.name for d in pref.devices if d.use],flush=True)
        assert any(d.use for d in pref.devices),'正式渲染需要可用的 OptiX 设备。'
        sc.cycles.device='GPU'
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    FRAMES.mkdir(exist_ok=True,parents=True)
    build=Path(bpy.data.filepath).resolve()==BASE
    if construct:assert build,'请打开基础场景再构建动画'
    if verify:assert not build,'请打开已保存的动画工程进行检查'
    if build:
        if PROJECT.exists() and not construct:raise FileExistsError(PROJECT)
        build_from_scene(sc)
    else:assert Path(bpy.data.filepath).resolve()==PROJECT
    assert sc.get('天际线版本')==3
    check_optics(sc)
    r=sc.render
    assert sc['运镜版本']=='150s-v1' and sc['雨后材质版本']==2
    assert (r.resolution_x,r.resolution_y)==SIZE and r.resolution_percentage==100 and not r.use_border
    assert sc.frame_end==COUNT and r.fps==FPS and r.use_motion_blur
    assert sc.cycles.samples==8 and sc.cycles.max_bounces==24 and sc.cycles.use_denoising
    assert not sc.cycles.use_adaptive_sampling and r.engine=='CYCLES'
    assert sc.display_settings.display_device=='Rec.2100-PQ' and sc.view_settings.view_transform=='AgX - HDR 1000 nits'
    assert (r.image_settings.file_format,r.image_settings.color_depth,r.image_settings.color_mode)==('PNG','16','RGB')
    for i in (*TEST,3261,1):print('检查',i,check(sc,i),flush=True)
    assert not bpy.data.libraries
    for im in bpy.data.images:
        if im.users and im.source=='FILE':assert im.packed_file,im.name
    if build:
        stage=ROOT/(STEM+'.writing.blend')
        assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(stage),compress=True,relative_remap=True,copy=True)
        if PROJECT.exists():
            backup=ROOT/'tmp'/('原动画_'+str(time.time_ns())+'.blend')
            shutil.copy2(PROJECT,backup)
            print('已备份动画',backup.relative_to(ROOT),flush=True)
        stage.replace(PROJECT)
        print('保存动画工程',PROJECT.name,flush=True)
    if construct or verify:return
    order=list(TEST) if '--test' in args else [*TEST,*range(1,COUNT+1)]
    if '--pick' in args:
        order=[int(k) for k in args[args.index('--pick')+1:]]
        assert order and all(1<=i<=COUNT for i in order)
    for i in order:
        if STOP.exists():break
        target=FRAMES/f'{i:04}.png'
        if complete(target):continue
        if shutil.disk_usage(JOB).free<24*1024**3:raise RuntimeError('磁盘剩余不足 24 GiB，已保留完整帧')
        start=time.perf_counter()
        print('开始正式帧',i,check(sc,i),flush=True)
        stage=JOB/f'writing_{i:04}.png'
        r.filepath=str(stage)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        assert complete(stage)
        stage.replace(target)
        print('完成正式帧',i,round(time.perf_counter()-start,3),target.stat().st_size,flush=True)

if __name__=='__main__':
    if '--' in sys.argv:render()
    else:
        import subprocess
        from master_queue import executable,child_env
        JOB.mkdir(exist_ok=True,parents=True)
        cmd=[str(executable()),'-b','--factory-startup','--disable-autoexec',
             str((BASE if '--build' in sys.argv or not PROJECT.exists() else PROJECT).relative_to(ROOT)),
             '--python-exit-code','5','-P','src/flight_render.py','--',*sys.argv[1:]]
        with (JOB/'initial.log').open('ab') as fp:
            subprocess.run(cmd,cwd=ROOT,env=child_env(),check=True,stdout=fp,stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
