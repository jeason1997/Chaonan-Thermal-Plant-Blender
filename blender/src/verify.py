"""独立重开工程，自检相机、网格、内嵌图像和几何节点。"""
import sys,bpy,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sc=bpy.context.scene
root=Path(__file__).resolve().parents[1]
flight=json.loads((root/'src/flight.json').read_text())
print(sc.name)
assert not bpy.data.libraries
for im in bpy.data.images:
 if im.users and im.source=='FILE':assert im.packed_file,im.name
sys.path.insert(0,str(root/'src'))
import weather_panel as ui, motion
assert sc.get('统一工程版本')==1
assert sc.objects.get(sc['原航线相机'])
assert sc.frame_start==1
assert ui.select(sc,'01')
assert sc.frame_end==4903
ui.apply(sc.objects[ui.NAME],'day')
sc.frame_set(1)
assert len(flight)==83
for i in range(1,6):
 extra=next(x for x in sc.objects if x.type=='CAMERA' and x.name.startswith(f'D{i} '))
 assert extra.data.lens>0 and extra.data.clip_end>9000
assert sc.render.engine=='CYCLES'
assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(3840,2160,100)
assert sc.render.image_settings.color_depth=='16'
assert sc.cycles.samples>=8 and sc.cycles.adaptive_threshold<.00801
assert len([im for im in bpy.data.images if im.packed_file])>=30
for k in ['实地 · ground','实地 · district','感光层 · 3840','全画幅雨丝 · 1','全画幅雨丝 · 2','筒身展开 · 褪色漆与流挂']:
 assert k in bpy.data.images and bpy.data.images[k].packed_file,k
assert sc.compositing_node_group and len(sc.compositing_node_group.nodes)>8
print('已打包图像',sum(bool(i.packed_file) for i in bpy.data.images))
assert sc.camera and len(sc.timeline_markers)>=10
assert len([o for o in sc.objects if o.type=='CAMERA'])>=41
# 视点必须在地上、无遮挡且不位于建筑内部
dg=bpy.context.evaluated_depsgraph_get()
starts=[o for o in sc.objects if o.type=='CAMERA' and o.name.startswith('步行 · ')]
assert len(starts)==11
for ob in starts:
 assert 1.5<ob.location.z<1.8 and ob.data.clip_start<.04
 hit,p,n,*_=sc.ray_cast(dg,ob.location,(0,0,-1),distance=2.)
 assert hit and n.z>.5 and 1.45<ob.location.z-p.z<1.85,ob.name
 for v in [(0,0,1),(0,0,-1),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0)]:
  assert not sc.ray_cast(dg,ob.location,v,distance=.34)[0],ob.name
 forward=ob.rotation_euler.to_quaternion()@Vector((0,0,-1))
 assert not sc.ray_cast(dg,ob.location,forward,distance=.45 if '原机位' in ob.name else 2.)[0],ob.name
 print('地面起点',ob.name,round(ob.location.z-p.z,2))
for tag in ('入户','楼门0','楼门1','楼门2','厂窗0','厂窗2','阳台','雨管','棚檐','外机','水塔','盆栽'):
 points=sc.objects['细部 · '+tag+' · 立面']
 assert len(points.data.vertices)>0 and points.modifiers[0].node_group
 assert all(k in points.data.attributes for k in ('开间尺寸','朝向'))

# 三种窗框和独立护窗款均应覆盖六类室内。
count=0
for f in range(4):
 for r in range(6):
  instance=sc.objects[f'细部 · 窗{f}室{r} · 立面']
  assert instance.modifiers[0].node_group
  n=len(instance.data.vertices)
  assert n>0 and len(instance.data.attributes['住户灯光'].data)==n
  count+=n
sys.path.insert(0,str(root/"src"))
from audit_windows import GROUPS,PANE_PREFIX
n_panes=0
for ob in sc.objects:
 if ob.type!='MESH':continue
 indices=[i for i,m in enumerate(ob.data.materials) if m and m.name.startswith(PANE_PREFIX)]
 if not indices:continue
 assert any(col.name in GROUPS for col in ob.users_collection),ob.name
 ids=np.empty(len(ob.data.polygons),'i')
 ob.data.polygons.foreach_get('material_index',ids)
 n_panes+=int(np.isin(ids,indices).sum())
assert count==n_panes==105543,(count,n_panes)
assert sum(len(sc.objects['细部 · 厂窗'+k+' · 立面'].data.vertices) for k in ['0','2'])==192
assert len([m for m in bpy.data.materials if '窗内 · 吸顶灯' in m.name and m.cycles.emission_sampling=='FRONT'])==6
assert all(m.cycles.emission_sampling=='NONE' for m in bpy.data.materials if m.name.startswith('面砖 · '))
assert any(m.attributes.get('窗台排水') for m in bpy.data.meshes)
print('带窗扇和室内的开间',count)
from window_alignment import check_alignment
check_alignment(sc)
samples=bpy.data.collections['苗木样本 · 可编辑树冠']
assert len(samples.objects)==24 and all(ob.location.z<0 for ob in samples.objects)
for im in bpy.data.images:
 if im.source=='FILE':
  print('内嵌',im.name,list(im.size),bool(im.packed_file))
  assert im.packed_file and im.size[0]
  if im.filepath:
   print('资源',im.filepath)
   assert im.filepath.startswith('//'),im.filepath
for m in bpy.data.meshes:
 a=np.empty(len(m.vertices)*3,'f')
 m.vertices.foreach_get('co',a)
 assert np.isfinite(a).all(),m.name
 assert not m.validate(verbose=False),m.name
for p in bpy.data.materials:
 assert p.node_tree and any(x.type=='OUTPUT_MATERIAL' and (x.inputs[0].is_linked or x.inputs[1].is_linked) for x in p.node_tree.nodes),p.name
print('网格数',len(bpy.data.meshes),'面数',sum(len(m.polygons) for m in bpy.data.meshes),'材质',len(bpy.data.materials))
print('几何节点',sum(o.type=='MESH' and len(o.modifiers)>0 for o in sc.objects))
# 在保存后重新核对相机曲线，以及对应图像坐标
marks={0:(529,197),17:(567,220),26:(553,222),38:(644,228),48:(632,229),58:(651,234),69:(665,246),75:(697,268),78:(765,253),80:(799,419)}
re=[]
for i,key in enumerate(flight):
 sc.frame_set(key['frame'])
 p=np.asarray(sc.camera.location)
 assert np.max(abs(p-key['pose'][:3]))<.001
 u=world_to_camera_view(sc,sc.camera,Vector((0,0,102.12)))
 assert u.z>0
 xy=np.array([u.x*1152,(1-u.y)*648])
 if i in marks:
  err=np.linalg.norm(marks[i]-xy)
  assert err<7
  re.append([i,key['frame'],*xy,*marks[i],err])
print('校准点误差（1152 × 648 分析图）',np.round(np.array(re)[:,-1],2))
np.savetxt(root/'logs/control.csv',re,fmt='%.3f',delimiter=',',header='shot,frame,projected_x,projected_y,annotated_x,annotated_y,error_px',comments='')
# 检查关键点间插值、可见标高、相邻取向及最大步长
previous=None
steps=[]
for f in list(range(1,4903,12))+[4903]:
 sc.frame_set(f)
 position=sc.camera.location.copy()
 assert position.z>113 and 20 < sc.camera.data.lens < 40
 if previous is not None:steps.append((position-previous).length)
 previous=position
assert max(steps)<15
print('每12帧位移最大值',round(max(steps),3))
# 重新载入后做一次时间往返，覆盖手动、自动与天气联动。自检不回写工程。
sys.dont_write_bytecode=True;sys.path.insert(0,str(root/'src'))
import weather_panel as ui
o=sc.objects[ui.NAME];solar=sc.objects['西南 · 午后']
calc=sc.objects['光照计算 · 只读']
bulb=bpy.data.lights['灯具 · 道路']
fog=bpy.data.node_groups['潮湿空气 · 距离衰减'].nodes['空气密度'].inputs[1]
assert ui.WIND in sc.objects and ui.FOLLOW in o
assert not bpy.data.texts['潮南 · 天气面板.py'].use_module
assert not bpy.app.autoexec_fail
assert not o[ui.AUTO] and abs(o[ui.HOUR]-13.4)<1.e-4
def sample(key,f=1):
 ui.apply(o,key);sc.frame_set(f)
 print('环境',key,round(solar.data.energy,4),round(bulb.energy,4),round(fog.default_value,7))
 return (solar.data.energy,bulb.energy,fog.default_value)
day=sample('day')
assert abs(day[0]-3.36)<.001 and day[1]==0 and abs(day[2]+.000435)<1.e-7
assert sample('night')[0]==0 and bulb.energy>200
for key,source in [(ui.HOMES,'沿街 · 巷尾'),(ui.STREET,'沿街 · 街道')]:
 lamp=bpy.data.lights[source]
 assert lamp.energy>0
 o[key]=0.;o.update_tag();bpy.context.view_layer.update()
 assert lamp.energy==0 and bulb.energy>200
 o[key]=1.;o.update_tag();bpy.context.view_layer.update()
 assert lamp.energy>0
assert bpy.data.images['室内 · 窗框与分间照明'].packed_file
assert any(me.uv_layers.get('窗洞 · 室内分间') for me in bpy.data.meshes)
assert sample('mist')[2]<day[2]*4 and sample('rain')[0]<.1 and calc['水膜']>.9
assert sample('sunset')[0]>.1 and sample('morning')[0]>.1
ui.apply(o,'day');o[ui.AUTO]=True;o[ui.HOUR]=12.;o[ui.PERIOD]=360;o.update_tag()
sc.frame_set(1);rot=solar.matrix_world.to_quaternion();assert solar.data.energy>3.3
sc.frame_set(181);assert solar.data.energy==0 and bulb.energy>200
sc.frame_set(361);assert solar.data.energy>3.3 and abs(rot.dot(solar.matrix_world.to_quaternion()))>.99999
o[ui.LAMPS]=0.;o.update_tag();sc.frame_set(181);assert bulb.energy==0
sample('day',4903)
trees=list(bpy.data.node_groups)+[sc.world.node_tree]+[m.node_tree for m in bpy.data.materials if m.node_tree]
drivers=[fc for block in [*sc.objects,*bpy.data.lights,*trees] if block.animation_data for fc in block.animation_data.drivers]
assert len(drivers)>50 and all(d.is_valid and d.driver.is_simple_expression for d in drivers)
# 手动拖动时刻时，即使时间轴停在当前帧也必须刷新
o[ui.HOUR]=23.;o.update_tag();bpy.context.view_layer.update()
assert solar.data.energy==0 and bulb.energy>200
o[ui.HOUR]=13.4;o.update_tag();bpy.context.view_layer.update()
assert abs(solar.data.energy-3.36)<.001 and bulb.energy==0
assert bpy.data.texts['潮南 · 天气面板.py'].as_string().strip()==(root/'src/weather_panel.py').read_text(encoding='utf8').strip()
ui.register()
assert len(ui.STATES)==13 and all(key in o for key,*_ in ui.PROPS)
for state in ui.STATES:
 assert 'FINISHED' in bpy.ops.chaonan.preset(key=state)
 for key,expected in zip((ui.HOUR,ui.CLOUD,ui.HAZE,ui.RAIN,ui.WET),ui.STATES[state][1:]):
  assert abs(sc.objects[ui.EFFECTIVE][key]-expected)<1e-5,(state,key)
 assert abs(calc['水膜']-max(o[ui.WET],o[ui.RAIN]*.95))<1e-5,state
 print('已验证预设',state,ui.STATES[state][0])
assert 'FINISHED' in bpy.ops.chaonan.camera(key='58') and sc.camera.name.startswith('58  ')
assert 'FINISHED' in bpy.ops.chaonan.camera(key='01') and sc.camera.name.startswith('01  ')
assert 'FINISHED' in bpy.ops.chaonan.preset(key='sunny')
o[ui.HAZE]=.51
o[ui.EXPOSURE]=.735
wind=sc.objects[ui.WIND]
wind['风速']=7.25
wind.update_tag()
o.update_tag()
assert 'FINISHED' in bpy.ops.chaonan.route()
assert sc.camera.name==sc['原航线相机'] and sc.frame_end==4500
sc.frame_set(2191)
assert sc.objects[ui.EFFECTIVE][ui.RAIN]>.4
ui.flight(sc,False)
for hdr in (True,False):
 assert 'FINISHED' in bpy.ops.chaonan.display(hdr=hdr)
 sc.frame_set(2910)
 assert sc.display_settings.display_device==('Rec.2100-PQ' if hdr else 'sRGB')
 assert sc.view_settings.view_transform==('AgX - HDR 1000 nits' if hdr else 'AgX')
 assert sc.render.image_settings.color_depth=='16'
 if '/output/frames/' in sc.render.filepath.replace(chr(92),'/'):
  assert ('/HDR/' if hdr else '/SDR/') in sc.render.filepath.replace(chr(92),'/')
 assert abs(sc.view_settings.exposure-.735)<1e-5 and wind['风速']==7.25
 assert abs(sc.objects[ui.EFFECTIVE][ui.HAZE]-.51)<1e-5 and sc.objects[ui.EFFECTIVE][ui.HOUR]==17.
 print('保留手动值',sc.display_settings.display_device,sc.view_settings.view_transform,sc.render.filepath)
ui.unregister()
motion.verify(sc)
print('时间、灯光、天气与循环验证通过，简单驱动器',len(drivers))
print('工程验证通过')
