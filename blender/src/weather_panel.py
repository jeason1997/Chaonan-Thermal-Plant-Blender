"""可选操作面板。可作为单文件插件安装，也可从工程内文本编辑器手动运行。"""
import bpy
bl_info={"name":"潮南 · 时间与天气","author":"Chaonan","version":(1,0,0),"blender":(5,2,0),"location":"3D 视图 > 侧栏 > 潮南","category":"Scene"}
NAME='00 · 时间与天气'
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
 for k,v in zip([HOUR,CLOUD,HAZE,RAIN,WET],STATES[key][1:]):o[k]=v
 o[AUTO]=False;o[LAMPS]=1.
 for k in (OFFICE,HOMES,STREET):o[k]=1.
 o.update_tag()
def time_at(o,f):
 return (o[HOUR]+(f-1)*24*int(o[AUTO])/max(24,o[PERIOD]))%24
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
  ob=next((a for a in s.objects if a.type=='CAMERA' and a.name.startswith(self.key+'  ')),None)
  if ob is None:return {'CANCELLED'}
  s.camera=ob
  for area in context.screen.areas:
   if area.type=='VIEW_3D':
    v=area.spaces.active;v.camera=ob;v.region_3d.view_perspective='CAMERA'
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
 bl_label='时间与天气'
 bl_space_type='VIEW_3D'
 bl_region_type='UI'
 bl_category='潮南'
 @classmethod
 def poll(cls,context):return NAME in context.scene.objects
 def draw(self,ctx):
  s=ctx.scene;o=s.objects[NAME];ui=self.layout
  minute=round(time_at(o,s.frame_current)*60)%1440
  ui.label(text=f'{minute//60:02}:{minute%60:02}   ·   第 {s.frame_current} 帧',icon='TIME')
  for k in [HOUR,AUTO,PERIOD,CLOUD,HAZE,RAIN,WET,LAMPS,OFFICE,HOMES,STREET]:
   row=ui.row()
   if k==PERIOD:row.enabled=bool(o[AUTO])
   row.prop(o,'["'+k+'"]',text='起始时刻' if k==HOUR and o[AUTO] else k[3:],slider=k not in [AUTO,PERIOD])
  ui.separator();ui.label(text='环境预设')
  g=ui.grid_flow(columns=2,align=True)
  for key,(title,*_) in STATES.items():g.operator('chaonan.preset',text=title).key=key
  ui.separator();ui.label(text='机位')
  g=ui.grid_flow(columns=2,align=True)
  for k,v in [('01','连续航拍'),('38','向海'),('58','办公院'),('69','料棚和村庄'),('78','筒顶'),('82','北路')]:
   g.operator('chaonan.camera',text=v,depress=bool(s.camera and s.camera.name.startswith(k+'  '))).key=k
  ui.separator();ui.label(text='步行起点 · WASD 移动')
  grid=ui.grid_flow(columns=2,align=True)
  for ob in s.objects:
   if ob.type=='CAMERA' and ob.name.startswith('步行 · '):
    grid.operator('chaonan.walk',text=ob.name.split(' · ')[1]).key=ob.name
  ui.label(text='切换渲染视图查看光照')
  ui.label(text='雨丝与镜头效果见 F12 成片')
classes=(CN_OT_Walk,CN_OT_Env,CN_OT_Camera,CN_PT_Env)
def register():
 for c in classes:
  old=getattr(bpy.types,c.__name__,None)
  if old:bpy.utils.unregister_class(old)
  bpy.utils.register_class(c)
def unregister():
 for c in reversed(classes):bpy.utils.unregister_class(c)
if __name__=='__main__':register()
