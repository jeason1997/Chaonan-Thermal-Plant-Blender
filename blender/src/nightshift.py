"""灯位来自建筑和厂区的灯具模型。夜班开灯比例和色温为推演。"""
import bpy,geo
from geo import node,mathnode
from weather import drive,setval
def glow(m,color,strength):
 p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 p.inputs['Emission Color'].default_value=(*color,1.)
 setval(p.inputs['Emission Strength'],f'n*{strength}')
def fixtures():
 group=geo.collection('灯具 · 夜间光源')
 # 塔身检修平台与除尘机走道。灯罩位于护栏内侧，夜间形成连续的局部光池
 for i,(x,y,r) in enumerate([(7.95,67.45,2.63),(7.95,39.65,2.63),(9.46,19,2.63),(9.33,-20,3.01),(10.4,-51.37,3.01)]):
  for j,h in enumerate((10.,21.,31.,34.4)):
   a=2.6+j*1.51+i*.78
   geo.lamps.append(('平台',x+(r+.93)*geo.cos(a),y+(r+.93)*geo.sin(a),h+.94))
 for y in [67,38,9,-21,-53]:
  for x in [33.8,54.7]:
   for s in [-1,1]:geo.lamps.append(('作业',x,y+6.2*s,17.8))
 geo.group('厂区 · 灯罩散光片')
 for tag,color,watts,radius in [('道路',(1.,.552,.251),428,.29),('院灯',(1.,.758,.483),245,.24),('壁灯',(1.,.756,.48),108,.17),
   ('平台',(1.,.59,.275),308,.196),('作业',(.765,.89,1.),795,.257),
   ('检修',(.788,.891,1.),647,.35),('航标',(1.,.018,.003),11,.145)]:
  bulb=bpy.data.lights.new('灯具 · '+tag,'POINT')
  bulb.color=color;bulb.shadow_soft_size=radius;drive(bulb,'energy',f'n*{watts}')
  mat=geo.mat('照明 · '+tag,'d9d7d2',rough=.36,weather=0)
  glow(mat,color,21. if tag!='检修' else 38.)
  for kind,x,y,z in geo.lamps:
   if kind!=tag:continue
   o=bpy.data.objects.new('灯 · '+tag,bulb)
   group.objects.link(o);o.location=(x,y,z-radius*1.2 if tag!='航标' else z+.1)
   if tag!='航标':geo.cyl((x,y,z-.018),radius*.58,.044,mat,12)
 geo.flush()
 for code in ['cc5b30','ffceaa','f8ceb5']:
  m=bpy.data.materials.get('色样 · '+code)
  if m:glow(m,(1.,.024,.002),63.)
 print('灯具',len(geo.lamps),flush=True)
def wet(m,p):
 t=m.node_tree;l=t.links.new
 # 根据世界坐标和表面坡向分配水膜，干燥时保留原始粗糙度网络
 pos=node(t,'NewGeometry',-1335,-1030)
 noise=node(t,'TexNoise',-1118,-1031);noise.inputs['Scale'].default_value=.44;noise.inputs['Detail'].default_value=6
 l(pos.outputs['Position'],noise.inputs[0])
 ramp=node(t,'ValToRGB',-839,-1028)
 for e,v,c in zip(ramp.color_ramp.elements,[.366,.588],[.28,.98]):e.position=v;e.color=(c,c,c,1)
 l(noise.outputs[0],ramp.inputs[0])
 norm=node(t,'SeparateXYZ',-1100,-794);l(pos.outputs['True Normal'],norm.inputs[0])
 top=mathnode(t,'ABSOLUTE',norm.outputs[2],0,-843,-735)
 weight=mathnode(t,'MULTIPLY',ramp.outputs[0],top,-537,-785)
 amount=mathnode(t,'MULTIPLY',weight,0,-364,-789);setval(amount.node.inputs[1],'m')
 for i,(name,v,blend) in enumerate([('Roughness',.102,'MIX'),('Base Color',.444,'MULTIPLY')]):
  sock=p.inputs[name];mix=node(t,'MixRGB',-83,-547-i*282,blend_type=blend)
  l(amount,mix.inputs[0]);mix.inputs[2].default_value=(v,v,v,1)
  if sock.is_linked:l(sock.links[0].from_socket,mix.inputs[1])
  elif i:mix.inputs[1].default_value=sock.default_value
  else:mix.inputs[1].default_value=(*([sock.default_value]*3),1)
  l(mix.outputs[0],sock)
 l(amount,p.inputs['Coat Weight']);p.inputs['Coat Roughness'].default_value=.087
def install():
 import finishes
 fixtures()
 import interiors,townlight
 townlight.install();interiors.install()
 for m in bpy.data.materials:
  if not m.node_tree:continue
  p=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
  if not p:continue
  if finishes.profile(m.name) in ('铺路沥青','砂砾路面','水泥屋面') or m.name in ('厂区混凝土','行政院 · 路面','厂房外围 · 水泥','混凝土 · 院落分仓','煤车接驳坪'):wet(m,p)
