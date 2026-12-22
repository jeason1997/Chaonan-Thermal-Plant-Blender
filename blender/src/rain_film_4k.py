"""将原灯光、只改湿路的两份工程制作成八个同机位镜头的 4K HDR10 定帧片。"""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from tour_weather import STILLS,STYLES
from rain_proof import OUT,VIEWS,check_optics

WORK=ROOT/'tmp/tour/rain/film4k'
TARGET=ROOT/'潮南漫游_雨后清晨与蓝调_4K_HDR10定帧.mp4'
ORDER=('sunrise','twilight')
SIZE=(3840,2160)
FPS=30
HOLD=2*FPS

def master(key):
    return OUT/(VIEWS[key][1]+'_只改湿路.blend')

def still(key,frame):
    if frame==VIEWS[key][0]:
        return OUT/(master(key).stem+'_PQ.png')
    return WORK/f'{key}_{frame:04}.png'

def complete(path):
    if not path.is_file() or path.stat().st_size<256:return False
    with path.open('rb') as f:
        h=f.read(24)
        if h[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',h[16:])!=SIZE:return False
        if f.read(2)!=bytes((16,2)):return False
        f.seek(-12,2)
        return f.read()==bytes.fromhex('0000000049454e44ae426082')

def render(key):
    import bpy,weather_panel as ui
    sc=bpy.context.scene
    assert Path(bpy.data.filepath).resolve()==master(key).resolve()
    assert sc.get('雨后材质版本')==2 and sc.camera.animation_data
    check_optics(sc)
    r=sc.render
    assert (r.resolution_x,r.resolution_y)==SIZE and r.resolution_percentage==100
    assert not (r.use_border or r.use_motion_blur or sc.cycles.use_adaptive_sampling)
    assert sc.cycles.samples==48 and sc.cycles.max_bounces==24 and sc.cycles.use_denoising
    assert (r.image_settings.file_format,r.image_settings.color_depth,r.image_settings.color_mode)==('PNG','16','RGB')
    assert sc.display_settings.display_device=='Rec.2100-PQ'
    assert sc.view_settings.view_transform=='AgX - HDR 1000 nits'
    assert tuple(next(n for n in sc.compositing_node_group.nodes if n.label=='感光颗粒与周边光量').image.size)==SIZE
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.refresh_devices()
    for dev in pref.devices:dev.use=dev.type=='OPTIX'
    assert any(dev.use for dev in pref.devices)
    sc.cycles.device='GPU'
    r.use_persistent_data=True
    ctrl=sc.objects[ui.NAME]
    h,cloud,haze,wet,lights,delta=STYLES[key]
    assert not ctrl[ui.AUTO] and [ctrl[p] for p in (ui.HOUR,ui.CLOUD,ui.HAZE,ui.RAIN,ui.WET,ui.LAMPS)]==[h,cloud,haze,0.,wet,lights]
    assert abs(sc.view_settings.exposure-(.24+delta))<1e-5
    for f in STILLS:
        if (WORK/'暂停').exists():raise RuntimeError('已暂停，下次继续')
        sc.frame_set(f)
        bpy.context.view_layer.update()
        lamp=sc.objects['灯 · 道路.038'].data
        assert lamp.type=='POINT' and abs(lamp.energy-(0 if key=='sunrise' else 393.76))<.001
        p=still(key,f)
        note=WORK/f'{key}_{f:04}.json'
        info=dict(frame=f,view=key,version=master(key).stat().st_mtime_ns,settings=STYLES[key],
                  camera=[list(row) for row in sc.camera.matrix_world],lens=sc.camera.data.lens,
                  exposure=sc.view_settings.exposure,energy=lamp.energy,samples=sc.cycles.samples)
        expected=json.dumps(info,ensure_ascii=False,indent=2)
        if f==VIEWS[key][0]:
            saved=json.loads(master(key).with_suffix('.json').read_text('utf8'))
            assert saved['帧']==f and saved['世界变换']==info['camera'] and saved['采样']==48
            assert complete(p)
            print('复用已核验的 4K 原始 PQ 帧',key,f,flush=True)
        elif complete(p) and note.is_file() and note.read_text('utf8')==expected:
            print('继续使用已完成帧',key,f,flush=True)
        else:
            work=p.with_suffix('.writing.png')
            r.filepath=str(work)
            print('开始渲染',key,f,info['energy'],info['samples'],flush=True)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            assert complete(work)
            work.replace(p)
            print('完成渲染',key,f,p.stat().st_size,flush=True)
        note.write_text(expected,'utf8')

def frames():
    from master_queue import executable,child_env
    WORK.mkdir(parents=True,exist_ok=True)
    for key in ORDER:
        if not master(key).exists() or not complete(still(key,VIEWS[key][0])):
            subprocess.run([sys.executable,'-B','src/rain_proof.py','--mode','surface','--views',key,
                            '--samples','48','--save'],cwd=ROOT,check=True)
        cmd=[str(executable()),'-b','--factory-startup','--disable-autoexec',str(master(key).relative_to(ROOT)),
             '--python-exit-code','5','-P','src/rain_film_4k.py','--',key]
        with (WORK/'render.log').open('ab') as log:
            subprocess.run(cmd,cwd=ROOT,env=child_env(),check=True,stdout=log,stderr=subprocess.STDOUT,
                           creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)

def make_film():
    from encode_hdr10 import encode
    paths=[]
    for key in ORDER:
        for f in STILLS:
            note=json.loads((WORK/f'{key}_{f:04}.json').read_text('utf8'))
            assert note['version']==master(key).stat().st_mtime_ns
            assert note['settings']==list(STYLES[key]) and note['samples']==48
            paths.append(still(key,f))
    assert len(paths)==8 and all(map(complete,paths))
    encode(paths,TARGET,hold=HOLD,size=SIZE)

if __name__=='__main__':
    if '--' in sys.argv:
        render(sys.argv[sys.argv.index('--')+1])
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        mode=parser.add_mutually_exclusive_group()
        mode.add_argument('--render-only',action='store_true')
        mode.add_argument('--encode-only',action='store_true')
        options=parser.parse_args()
        if not options.encode_only:frames()
        if not options.render_only:make_film()
