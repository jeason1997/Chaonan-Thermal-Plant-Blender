"""可选操作面板。可作为单文件插件安装，也可从工程内文本编辑器手动运行。"""
import bpy
bl_info={"name":"潮南 · 时间与天气","author":"Chaonan","version":(1,0,0),"blender":(5,2,0),"location":"3D 视图 > 侧栏 > 潮南","category":"Scene"}
NAME='00 · 时间与天气'
WIND='01 · 风与厂区动态'
EFFECTIVE='当前天气 · 只读'
TRACK='航线气象 · 关键帧'
FOLLOW='00 跟随航线天气'
EXPOSURE='12 曝光补偿'
SUN='13 直射光倍率'
HOUR,AUTO,PERIOD,CLOUD,HAZE,RAIN,WET,LAMPS=('01 时刻','02 自动循环','03 每天帧数','04 云量','05 雾量','06 雨量','07 路面湿度','08 夜灯总亮度')
OFFICE,HOMES,STREET='09 园区窗光','10 村镇灯光','11 外围道路'
PROPS=[
 (HOUR,13.4,0.,24.,'当地钟点示意，13.5 为 13 时 30 分。开启循环时表示第 1 帧的时刻'),
 (AUTO,False,0,1,'播放时间轴时推进昼夜，关闭后保持手动时刻'),
 (PERIOD,720,24,14400,'完整一天所用帧数，720 帧约为 24 秒'),
 (CLOUD,.16,0.,1.,'云量增大时光照趋向漫射，阴影变软'),
 (HAZE,.2,0.,1.,'调节沿视线累积的雾及远处地物可见度'),
 (RAIN,0.,0.,1.,'降低直射光，增加水汽并在成片合成时加入近镜雨丝'),
 (WET,0.,0.,1.,'独立保留雨后路面反射，降雨期间会自动加湿'),
 (LAMPS,1.,0.,3.,'控制夜间厂灯、窗光和烟囱警示灯，设为零全部关闭'),
 (OFFICE,1.,0.,3.,'单独调节办公楼、厂房与厂区窗光，不改变其他灯具'),
 (HOMES,1.,0.,3.,'单独调节住宅窗光与村巷小灯'),
 (STREET,1.,0.,3.,'调节厂界外道路和园区檐下的灯光')]
# 时刻、云量、雾量、雨量、路面湿度
STATES={
 'sunny':('晴空 17:00',17.,.16,.078,0.,.028),
 'day':('原片日光',13.4,.16,.20,0.,0.),
 'dawn':('破晓',5.85,.29,.38,0.,.14),
 'morning':('清晨',7.3,.18,.29,0.,.1),
 'evening':('斜阳',16.8,.22,.23,0.,0.),
 'sunset':('日落',17.78,.19,.26,0.,.03),
 'blue':('暮色',18.64,.31,.28,0.,.09),
 'night':('夜班',22.,.1,.18,0.,0.),
 'cloud':('阴天',13.4,.98,.32,0.,.07),
 'mist':('海雾',9.,.72,.90,0.,.26),
 'rain':('阵雨',13.4,.94,.54,.88,1.),
 'rainnight':('雨夜',22.,.85,.43,.72,1.),
 'after':('雨后',16.8,.4,.25,0.,1.)}
def apply(o,key):
 if FOLLOW in o:
  o[FOLLOW]=False
  o[SUN],o[EXPOSURE]=((1.86,.66) if key=='sunny' else (1.,.24))
 for k,v in zip([HOUR,CLOUD,HAZE,RAIN,WET],STATES[key][1:]):o[k]=v
 o[AUTO]=False;o[LAMPS]=1.
 for k in (OFFICE,HOMES,STREET):o[k]=1.
 o.update_tag()
def time_at(o,f):
 return (o[HOUR]+(f-1)*24*int(o[AUTO])/max(24,o[PERIOD]))%24

def output(s,hdr):
 # 颜色管理和输出格式一起切换，手动构图、天气、曝光、采样和尺寸不变。
 r=s.render
 s.display_settings.display_device='Rec.2100-PQ' if hdr else 'sRGB'
 s.view_settings.view_transform='AgX - HDR 1000 nits' if hdr else 'AgX'
 s.view_settings.look='AgX - Medium High Contrast'
 r.image_settings.color_management='FOLLOW_SCENE'
 r.image_settings.file_format='PNG'
 r.image_settings.color_mode='RGB'
 r.image_settings.color_depth='16'
 if r.filepath.replace(chr(92),'/') in ('//../output/frames/SDR/####','//../output/frames/HDR/####'):
  r.filepath='//../output/frames/'+('HDR' if hdr else 'SDR')+'/####'

def flight(s,follow=True):
 o=s.objects[NAME]
 if FOLLOW not in o:raise ValueError('当前场景缺少航线气象')
 o[FOLLOW]=follow
 o.update_tag()
 s.frame_set(s.frame_current)
 bpy.context.view_layer.update()

def select(s,key):
 ob=s.objects.get(key)
 if ob is None:
  ob=next((a for a in s.objects if a.type=='CAMERA' and a.name.startswith(key+'  ')),None)
 if ob is None or ob.type!='CAMERA':return False
 s.camera=ob
 if '统一工程版本' in s:
  s.frame_end=4903 if ob.name.startswith('01  ') else 4500
  s.render.fps_base=1.001 if s.frame_end==4903 else 1.
  if s.frame_current>s.frame_end:s.frame_set(s.frame_end)
 return True

class CN_OT_Display(bpy.types.Operator):
 bl_idname='chaonan.display'
 bl_label='输出色彩'
 bl_description='切换 sRGB 或 Rec.2100 PQ 显示变换和 16 位 PNG 输出'
 bl_options={'REGISTER','UNDO'}
 hdr:bpy.props.BoolProperty()
 def execute(self,context):
  output(context.scene,self.hdr)
  return {'FINISHED'}

class CN_OT_Route(bpy.types.Operator):
 bl_idname='chaonan.route'
 bl_label='播放整段漫游'
 bl_description='从内街出发，使用原有 150 秒运镜和天气曲线。保留手调值和输出色彩'
 bl_options={'REGISTER','UNDO'}
 def execute(self,context):
  s=context.scene
  if not select(s,s['原航线相机']):return {'CANCELLED'}
  s.frame_start=1
  s.frame_set(1)
  flight(s)
  return {'FINISHED'}
class CN_OT_Env(bpy.types.Operator):
 bl_idname='chaonan.preset'
 bl_label='切换环境'
 bl_description='应用该组时间和天气，关闭自动循环'
 bl_options={'REGISTER','UNDO'}
 key:bpy.props.StringProperty()
 def execute(self,context):
  apply(context.scene.objects[NAME],self.key)
  context.scene.frame_set(context.scene.frame_current)
  return {'FINISHED'}
class CN_OT_Camera(bpy.types.Operator):
 bl_idname='chaonan.camera'
 bl_label='固定构图或返回环飞'
 bl_options={'REGISTER','UNDO'}
 key:bpy.props.StringProperty()
 def execute(self,context):
  s=context.scene
  if not select(s,self.key):return {'CANCELLED'}
  for area in context.screen.areas if context.screen else ():
   if area.type=='VIEW_3D':
    v=area.spaces.active;v.use_local_camera=False;v.region_3d.view_perspective='CAMERA'
  return {'FINISHED'}
class CN_OT_Walk(bpy.types.Operator):
 bl_idname='chaonan.walk'
 bl_label='从地面进入步行导航'
 bl_description='进入自由透视，按 WASD 移动，鼠标转向，左键停下。不会改动相机'
 key:bpy.props.StringProperty()
 def execute(self,context):
  from mathutils import Vector
  ob=context.scene.objects.get(self.key)
  area=context.area
  if ob is None or not area or area.type!='VIEW_3D':return {'CANCELLED'}
  space=area.spaces.active
  region=next(r for r in area.regions if r.type=='WINDOW')
  rv=space.region_3d
  rv.view_perspective='PERSP'
  rv.view_rotation=ob.matrix_world.to_quaternion()
  rv.view_distance=3.
  rv.view_location=ob.location+rv.view_rotation@Vector((0,0,-3))
  rv.update()
  with context.temp_override(area=area,region=region):
   bpy.ops.view3d.walk('INVOKE_DEFAULT')
  return {'FINISHED'}

class CN_PT_Env(bpy.types.Panel):
 bl_label='场景控制'
 bl_space_type='VIEW_3D'
 bl_region_type='UI'
 bl_category='潮南'
 @classmethod
 def poll(cls,context):return NAME in context.scene.objects
 def draw(self,ctx):
  s=ctx.scene;o=s.objects[NAME];ui=self.layout
  linked=bool(o.get(FOLLOW,False))
  minute=round(time_at(s.objects.get(EFFECTIVE,o),s.frame_current)*60)%1440
  ui.label(text=f'{minute//60:02}:{minute%60:02}   ·   第 {s.frame_current} 帧',icon='TIME')
  if FOLLOW in o:
   ui.operator('chaonan.route',text='回到开头 · 全天漫游')
   ui.prop(o,'["'+FOLLOW+'"]',text='跟随航线天气')
   if linked:ui.label(text='取消跟随即可恢复手动值')
  box=ui.box()
  box.label(text='输出色彩 · 16 位 PNG')
  row=box.row(align=True)
  for hdr,title in [(False,'SDR · sRGB'),(True,'HDR · PQ')]:
   row.operator('chaonan.display',text=title,depress=s.display_settings.display_device==('Rec.2100-PQ' if hdr else 'sRGB')).hdr=hdr
  ui.label(text='环境预设 · 切换为手动')
  g=ui.grid_flow(columns=2,align=True)
  for key,(title,*_) in STATES.items():g.operator('chaonan.preset',text=title).key=key
  for k in [HOUR,AUTO,PERIOD,CLOUD,HAZE,RAIN,WET,LAMPS,OFFICE,HOMES,STREET]:
   row=ui.row()
   row.enabled=(not linked or k in (OFFICE,HOMES,STREET)) and (k!=PERIOD or bool(o[AUTO]))
   row.prop(o,'["'+k+'"]',text='起始时刻' if k==HOUR and o[AUTO] else k[3:],slider=k not in [AUTO,PERIOD])
  if FOLLOW in o:
   for k in [EXPOSURE,SUN]:
    row=ui.row();row.enabled=not linked;row.prop(o,'["'+k+'"]',text=k[3:],slider=True)
  if WIND in s.objects:
   wind=s.objects[WIND]
   box=ui.box();box.label(text='风、云和厂区动态')
   for k in ('风速','风向','流速','云层厚度','水汽浓度','树冠摆幅','水纹幅度','航标脉冲','厂区车流'):
    if k in wind:box.prop(wind,'["'+k+'"]',text=k,slider=k!='厂区车流')
  ui.separator();ui.label(text='机位')
  g=ui.grid_flow(columns=2,align=True)
  if '原航线相机' in s:
   key=s['原航线相机']
   g.operator('chaonan.camera',text='内街升空',depress=s.camera==s.objects.get(key)).key=key
   for ob in s.objects:
    if ob.type=='CAMERA' and ob.name.startswith('观察 · '):
     g.operator('chaonan.camera',text=ob.name[5:],depress=ob==s.camera).key=ob.name
  for k,v in [('01','连续航拍'),('38','向海'),('58','办公院'),('69','料棚和村庄'),('78','筒顶'),('82','北路')]:
   g.operator('chaonan.camera',text=v,depress=bool(s.camera and s.camera.name.startswith(k+'  '))).key=k
  ui.separator();ui.label(text='步行起点 · WASD 移动')
  grid=ui.grid_flow(columns=2,align=True)
  for ob in s.objects:
   if ob.type=='CAMERA' and ob.name.startswith('步行 · '):
    grid.operator('chaonan.walk',text=ob.name.split(' · ')[1]).key=ob.name
  ui.label(text='切换渲染视图查看光照')
  ui.label(text='雨丝与镜头效果见 F12 成片')
classes=(CN_OT_Display,CN_OT_Route,CN_OT_Walk,CN_OT_Env,CN_OT_Camera,CN_PT_Env)
def register():
 for c in classes:
  old=getattr(bpy.types,c.__name__,None)
  if old:bpy.utils.unregister_class(old)
  bpy.utils.register_class(c)
def unregister():
 for c in reversed(classes):bpy.utils.unregister_class(c)
if __name__=='__main__':register()
