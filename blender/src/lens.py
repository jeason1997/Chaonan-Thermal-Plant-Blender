"""所有镜头共享世界、太阳、空气和表面材质。"""
import bpy,json
from math import *
from mathutils import Matrix,Vector
from pathlib import Path
from geo import sc,node,collection

def light():
 w=bpy.data.worlds.new('粤东 · 海雾');w.use_nodes=True;sc.world=w
 t=w.node_tree;t.nodes.clear();l=t.links.new
 tc=node(t,'TexCoord',-980,220);v=node(t,'SeparateXYZ',-780,220);l(tc.outputs['Normal'],v.inputs[0])
 m=node(t,'Math',-580,220,operation='MULTIPLY');m.inputs[1].default_value=-3.7;v.name='天顶高度';l(v.outputs[2],m.inputs[0])
 sky=node(t,'ValToRGB',-380,210)
 for i,c in enumerate([(.164,.218,.33,1),(.128,.172,.279,1)]):sky.color_ramp.elements[i].color=c
 l(m.outputs[0],sky.inputs[0])
 path=node(t,'LightPath',-280,-80)
 tint=node(t,'MixRGB',100,130);tint.inputs[1].default_value=(.268,.312,.438,1)
 # 逆光方位受薄雾影响，颜色稍暖
 sun=node(t,'VectorMath',-640,-310,operation='DOT_PRODUCT')
 sun.inputs[1].default_value=(-.425,-.9,-.06);l(tc.outputs[0],sun.inputs[0])
 a=node(t,'Math',-420,-330,operation='MULTIPLY',use_clamp=True);a.inputs[1].default_value=.93
 l(sun.outputs['Value'],a.inputs[0])
 glow=node(t,'MixRGB',-82,305);glow.inputs[2].default_value=(.48,.55,.699,1)
 l(a.outputs[0],glow.inputs[0]);l(sky.outputs[0],glow.inputs[1])
 from finishes import asset
 env=node(t,'TexEnvironment',-284,-579);env.image=asset('sky','kloofendal')
 cloud=node(t,'MixRGB',54,-384,blend_type='MULTIPLY')
 cloud.inputs[0].default_value=1
 cloud.inputs[2].default_value=(.296,.295,.324,1)
 l(env.outputs[0],cloud.inputs[1]);l(cloud.outputs[0],tint.inputs[1])
 # 在远端天光上叠一层柔软的薄云，环境反射保留真实 HDR
 vec=node(t,'VectorMath',-1121,731,operation='MULTIPLY')
 l(tc.outputs[0],vec.inputs[0]);vec.inputs[1].default_value=(1,1,4.6)
 skytex=node(t,'TexNoise',-871,754)
 l(vec.outputs[0],skytex.inputs[0]);skytex.inputs['Scale'].default_value=4.4
 skytex.inputs['Detail'].default_value=6;skytex.inputs['Roughness'].default_value=.68
 whisp=node(t,'ValToRGB',-652,750);l(skytex.outputs[0],whisp.inputs[0])
 for i,c in enumerate([(.915,.931,.964,1),(1.11,1.103,1.09,1)]):
  whisp.color_ramp.elements[i].color=c;whisp.color_ramp.elements[i].position=(.29,.714)[i]
 veil=node(t,'MixRGB',-214,631,blend_type='MULTIPLY');veil.inputs[0].default_value=.72
 l(glow.outputs[0],veil.inputs[1]);l(whisp.outputs[0],veil.inputs[2])
 l(path.outputs[0],tint.inputs[0]);l(veil.outputs[0],tint.inputs[2])
 bg=node(t,'Background',345,120);out=node(t,'OutputWorld',560,120)
 glow.name='天空渐变';tint.name='天空分流';sun.name='向光';skytex.name='云纹';bg.name='背景';out.name='世界输出'
 l(tint.outputs[0],bg.inputs[0]);l(bg.outputs[0],out.inputs[0])
 s=bpy.data.lights.new('西南 · 午后','SUN');s.energy=3.36;s.angle=radians(1.43);s.color=(1,.91,.851)
 ob=bpy.data.objects.new(s.name,s);collection('日照').objects.link(ob)
 ob.rotation_euler=Vector((.338,.846,-1.096)).to_track_quat('-Z','Y').to_euler()
 sc.view_settings.view_transform='AgX'
 sc.view_settings.look='AgX - Medium High Contrast'
 sc.view_settings.exposure=.055
def cameras():
 cams=json.loads(Path(__file__).with_name('flight.json').read_text())
 c=collection('航拍 · 已配准机位')
 route=bpy.data.cameras.new('环飞 · 约 26.2 mm')
 route.sensor_fit='HORIZONTAL';route.sensor_width=36;route.clip_start=.15;route.clip_end=20000;route.display_size=1.7;route.passepartout_alpha=1.
 ob=bpy.data.objects.new('01  连续航拍  |  00:00 – 02:43',route);c.objects.link(ob)
 ob.rotation_mode='QUATERNION';sc.camera=ob
 prev=None
 keys={0:'起幅 · 染整园与农田',17:'北望南 · 双罐列阵',26:'西北 · 立体烟道',38:'向海 · 锅炉正立面',48:'西南 · 五炉并列',58:'南望北 · 行政楼',69:'东南 · 三跨料棚',75:'接近筒首',78:'云纹与平台',80:'越过烟囱',82:'收幅 · 输煤廊桥'}
 for j,cam in enumerate(cams):
  x,y,z,_,_,_,f=cam['pose'];frame=cam['frame'];a,b,d=cam['basis']
  q=Matrix([a,[-u for u in b],[-u for u in d]]).transposed().to_quaternion()
  if prev and q.dot(prev)<0:q.negate()
  ob.location=(x,y,z);ob.rotation_quaternion=q;route.lens=f/1152*36
  route.keyframe_insert('lens',frame=frame)
  ob.keyframe_insert('location',frame=frame);ob.keyframe_insert('rotation_quaternion',frame=frame)
  # 模仿无人机转向和俯冲时测光的连续变化
  import numpy as np
  sc.view_settings.exposure=float(np.interp(j,[0,11,17,26,38,48,58,69,75,78,79,80,81,82],[.076,.028,-.062,.203,.35,.19,.17,.42,.61,.815,.795,.705,.628,.505]))
  sc.view_settings.keyframe_insert(data_path='exposure',frame=frame)
  prev=q.copy()
  if j in keys:
   name='%02d  %s'%(j,keys[j]);sc.timeline_markers.new(name,frame=frame)
   key=bpy.data.objects.new(name,route.copy());c.objects.link(key)
   key.data.animation_data_clear();key.location=(x,y,z);key.rotation_mode='QUATERNION';key.rotation_quaternion=q
   key['源帧号（从零起）']=frame-1;key.hide_render=True
 # 辅助镜头单独编组，便于放大检查。连续轨迹不受影响
 audit=collection('细部视角 · 补充观察')
 for name,p,q,lens in [
  ('D1 化水院与化验室',(-57,85,43),(14,144,6),31.5),
  ('D2 南区水池和泵房',(61,-141,68),(-33,-274,1),42),
  ('D3 园区和远方城镇',(-45,99,84),(104,397,11),32),
  ('D4 烟道和钢构',(-47,-117,53),(22,-29,23),38),
  ('D5 行政院与停车区',(-38,87,42),(-90,145,4),30)]:
  data=route.copy();data.animation_data_clear();data.lens=lens;data.name=name
  camera=bpy.data.objects.new(name,data);audit.objects.link(camera);camera.location=p
  camera.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
  camera.hide_render=True
 sc.frame_start=1;sc.frame_end=4903;sc.render.fps=30;sc.render.fps_base=1.001
 sc.frame_set(1)
def setup():
 sc.name='云下 · 潮南热电厂'
 sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='METERS'
 sc['位置参考']='广东省汕头市潮南区 · 中圣科营热电有限公司，厂区约 23.1635 N, 116.5419 E'
 sc['坐标']='烟囱轴心为原点，+X 指向锅炉房，+Y 指向办公院。建筑与机位由视频估算。'
 sc.render.engine='CYCLES'
 sc.cycles.samples=192;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.008;sc.cycles.adaptive_min_samples=24
 sc.cycles.use_denoising=True;sc.cycles.max_bounces=8;sc.cycles.diffuse_bounces=4
 sc.cycles.glossy_bounces=4;sc.cycles.sample_clamp_indirect=7
 sc.render.resolution_percentage=100;sc.render.resolution_x=1920;sc.render.resolution_y=1080
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='16';sc.render.image_settings.color_mode='RGB'
 sc.render.filepath='//images/flight_'
 light();cameras()
 for s in bpy.data.screens:
  for a in s.areas:
   if a.type=='VIEW_3D':
    vs=a.spaces.active;vs.clip_end=20000;vs.clip_start=.15
    vs.region_3d.view_distance=227;vs.region_3d.view_location=(0,0,55)
    vs.region_3d.view_perspective='CAMERA';vs.region_3d.view_camera_zoom=7
    vs.shading.color_type='MATERIAL';vs.shading.show_cavity=True;vs.shading.cavity_type='WORLD'
    vs.overlay.show_overlays=False
