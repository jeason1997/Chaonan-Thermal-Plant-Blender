"""潮南民居的釉面砖、嵌缝砂浆和勒脚水印。坐标和凹凸深度均以米计。"""
from functools import lru_cache
import bpy
from geo import node,mathnode

@lru_cache(None)
def tiles():
 t=bpy.data.node_groups.new('自建房 · 面砖与勒脚','ShaderNodeTree')
 for key in ('原色','反向转角','砖宽','砖高','釉面粗糙度','下缘标高','返潮强度'):
  t.interface.new_socket(name=key,in_out='INPUT',socket_type='NodeSocketColor' if key=='原色' else 'NodeSocketFloat')
 for key,typ in (('饰面','Color'),('粗糙度','Float'),('法线','Vector')):
  t.interface.new_socket(name=key,in_out='OUTPUT',socket_type='NodeSocket'+typ)
 a=t.nodes.new('NodeGroupInput');a.location=(-2500,780)
 b=t.nodes.new('NodeGroupOutput');b.location=(1880,485)
 tone,angle,w,h,gloss,foot,absorb=a.outputs[:7]
 l=t.links.new
 def put(v,s):
  if isinstance(v,(int,float,tuple)):s.default_value=v
  else:l(v,s)
 def op(mode,u,v,x,y):return mathnode(t,mode,u,v,x,y)
 def remap(v,low,high,left,right,x,y,title):
  n=node(t,'MapRange',x,y,clamp=True);n.label=title
  for i,k in enumerate((v,low,high,left,right)):put(k,n.inputs[i])
  return n.outputs[0]
 def mix(k,base,overlay,x,y,mode='MULTIPLY'):
  n=node(t,'MixRGB',x,y,blend_type=mode)
  for i,v in enumerate((k,base,overlay)):
   if i and isinstance(v,(int,float)):v=(v,v,v,1)
   put(v,n.inputs[i])
  return n.outputs[0]
 g=node(t,'NewGeometry',-2500,390)
 pos=g.outputs['Position']
 def noise(freq,detail,y,title):
  v=node(t,'VectorMath',-2030,y,operation='MULTIPLY')
  l(pos,v.inputs[0]);v.inputs[1].default_value=freq
  n=node(t,'TexNoise',-1810,y);n.label=title
  l(v.outputs[0],n.inputs[0]);n.inputs['Scale'].default_value=1
  n.inputs['Detail'].default_value=detail
  return n.outputs['Fac']

 # 在村落的水平轴上展开四壁。高程由世界坐标取得，避免跨楼层、门洞或墙角错缝。
 rot=node(t,'VectorRotate',-2190,770,rotation_type='Z_AXIS')
 l(angle,rot.inputs['Angle']);l(pos,rot.inputs['Vector'])
 xyz=node(t,'SeparateXYZ',-1960,735);l(rot.outputs[0],xyz.inputs[0])
 u=op('ADD',xyz.outputs[0],xyz.outputs[1],-1760,772)
 z=xyz.outputs[2]
 uv=node(t,'CombineXYZ',-1540,714);l(u,uv.inputs[0]);l(z,uv.inputs[1])
 tile=node(t,'TexBrick',-1320,805);tile.label='同一批次的烧制色差'
 tile.offset=0;tile.offset_frequency=2
 for k,v in (('Vector',uv.outputs[0]),('Scale',1),('Brick Width',w),('Row Height',h),
             ('Mortar Size',.00185),('Mortar Smooth',.78),('Color1',(.12,.12,.12,1)),
             ('Color2',(.88,.88,.88,1)),('Mortar',(.5,.5,.5,1))):put(v,tile.inputs[k])
 cam=node(t,'CameraData',-1580,155)
 near=remap(cam.outputs['View Distance'],24,105,1,0,-1320,166,'远景降低细缝对比')
 joint=op('MULTIPLY',tile.outputs['Fac'],near,-1090,198)
 fired=mix(near,.5,tile.outputs['Color'],-1080,774,'MIX')
 albedo=remap(fired,0,1,.835,1.045,-857,823,'瓷胎明度')
 ceramic=mix(1,tone,albedo,-604,856)
 grout=mix(joint,ceramic,(.418,.395,.365,1),-350,856)

 # 竖向水印在层间挑边下方最明显，先由宽的汇水区限制，再分成窄流。
 broad=noise((1.04,1.04,.335),3.6,-310,'立面汇水区')
 streak=noise((13.7,13.7,.52),3.3,-792,'局部流挂')
 patch=remap(broad,.422,.646,0,1,-1480,-288,'雨淋面')
 trail=remap(streak,.507,.707,0,1,-1480,-770,'挂水线')
 runoff=op('MULTIPLY',patch,trail,-1245,-453)
 height=op('MODULO',z,3.37,-1265,-781)
 apron=remap(height,1.54,3.32,.15,1,-1010,-757,'挑檐下缘')
 rain=op('MULTIPLY',runoff,apron,-774,-513)

 # 散水边缘受潮呈不规则的低矮带。墙裙以上只保留轻微溅水，灰缝吸水更深。
 fleck=noise((37,37,34),2.5,-1260,'雨水飞溅')
 stain=mix(.29,broad,fleck,-1420,-1190,'MIX')
 lift=remap(stain,.25,.75,-.07,.134,-1195,-1180,'毛细水线起伏')
 dz=op('SUBTRACT',z,foot,-1210,-1506)
 gap=op('SUBTRACT',dz,lift,-972,-1204)
 edge=remap(gap,-.016,.311,1,0,-761,-1184,'勒脚潮气')
 wet=op('MULTIPLY',edge,absorb,-522,-1176)
 soak=op('MULTIPLY',wet,joint,-284,-1176)
 # 窗台两端水量大，细流到墙身下半段逐渐中断。缝中吸附粉尘，釉面仅有轻微色差。
 mark=node(t,'Attribute',-1511,-2241,attribute_name='窗台排水')
 coord=node(t,'SeparateXYZ',-1284,-2234);l(mark.outputs['Vector'],coord.inputs[0])
 uabs=op('ABSOLUTE',coord.outputs[0],0,-1050,-2242)
 ends=remap(uabs,.67,.974,.24,1,-830,-2207,'窗角汇水')
 length=op('ADD',coord.outputs[1],op('MULTIPLY',fleck,.12,-1055,-2480),-820,-2440)
 fall=remap(length,.092,.85,1,0,-603,-2471,'窗台向下的雨迹')
 water=op('MULTIPLY',ends,fall,-333,-2398)
 water=op('MULTIPLY',water,coord.outputs[2],-113,-2344)
 water=op('MULTIPLY',water,remap(streak,.38,.679,.17,1,-442,-2678,'滴水分叉'),110,-2491)
 dust=mix(.66,streak,fleck,337,-2563,'MIX')
 grime=remap(dust,.334,.714,.995,.87,580,-2517,'瓷面蒙尘')
 grout=mix(near,grout,grime,-198,1094)
 grout=mix(water,grout,(.448,.396,.316,1),20,1153)
 aged=mix(rain,grout,(.609,.564,.515,1),18,850)
 aged=mix(wet,aged,(.568,.543,.474,1),255,842)
 aged=mix(soak,aged,(.735,.712,.667,1),484,816)

 # 只在近处给实际转角做窄圆边，法线偏移同时限制棱角处的轻微积尘。
 radius=op('MULTIPLY',near,.007,-564,-1588)
 bevel=node(t,'Bevel',-311,-1585,samples=3);l(radius,bevel.inputs['Radius'])
 dot=node(t,'VectorMath',-61,-1581,operation='DOT_PRODUCT')
 l(bevel.outputs[0],dot.inputs[0]);l(g.outputs['True Normal'],dot.inputs[1])
 corner=remap(dot.outputs['Value'],.89,1,1,0,157,-1550,'阳角与收边')
 aged=mix(corner,aged,(.873,.854,.813,1),931,823)
 l(aged,b.inputs[0])

 # 光面砖的逐片反射差、粗糙的砂浆与受潮后的水膜分别计算。
 temper=remap(fired,0,1,.11,-.084,-784,290,'釉面光泽差')
 ceramic_r=op('ADD',gloss,temper,-521,301)
 grime=op('MULTIPLY',rain,.094,-304,260)
 ceramic_r=op('ADD',ceramic_r,grime,-68,310)
 ceramic_r=op('ADD',ceramic_r,op('MULTIPLY',water,.198,-180,51),35,142)
 rough=mix(joint,ceramic_r,.809,196,309,'MIX')
 rough=op('SUBTRACT',rough,op('MULTIPLY',wet,.104,484,83),730,315)
 l(rough,b.inputs[1])
 # 下陷的灰缝和轻微釉面橘皮分别控制，不用深噪声扰乱平整的砖面。
 pore=noise((218,218,218),1.8,-1782,'釉面微纹')
 gain=remap(joint,0,1,.000113,.00062,150,-858,'砂浆颗粒')
 fine=op('MULTIPLY',pore,gain,405,-812)
 # 微弱的批次翘曲和铺装高度差，打断整片墙上连续的镜面高光。
 bow=noise((5.2,5.2,11.8),2,-2854,'釉面起伏')
 fine=op('ADD',fine,op('MULTIPLY',bow,.00078,241,-993),430,-934)
 fine=op('ADD',fine,op('MULTIPLY',fired,.00053,345,-1160),526,-1012)
 recess=op('MULTIPLY',joint,.00196,423,-574)
 detail=op('SUBTRACT',fine,recess,655,-650)
 bump=node(t,'Bump',1056,-674)
 bump.inputs['Distance'].default_value=1
 bump.inputs['Strength'].default_value=.63
 l(detail,bump.inputs['Height']);l(bevel.outputs[0],bump.inputs['Normal'])
 l(bump.outputs[0],b.inputs[2])
 return t
