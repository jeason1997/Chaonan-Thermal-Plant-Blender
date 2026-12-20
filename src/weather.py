"""时间、天气与照明均使用 Blender 简单驱动器。加载文件无需执行脚本。"""
from pathlib import Path
import math,re,bpy
import geo,weather_panel as ui
from geo import node,collection,mathnode
sources={}
def drive(target,path,expr,index=-1):
 # 变量均直接引用对象自定义属性，不依赖 Python 驱动命名空间
 assert len(expr)<250,expr
 fc=target.driver_add(path,index)
 d=fc.driver;d.type='SCRIPTED'
 for var in sorted(set(re.findall(r'\b[a-z]+\b',expr)) & sources.keys()):
  ob,key=sources[var]
  v=d.variables.new();v.name=var;v.type='SINGLE_PROP'
  v.targets[0].id=ob;v.targets[0].data_path='["'+key+'"]'
 d.expression=expr
 assert d.is_simple_expression,expr
def setval(socket,expr):drive(socket,'default_value',expr)
def setrgb(socket,channels):
 for i,ch in enumerate(channels):drive(socket,'default_value',ch,i)
def controls():
 col=collection('00 · 天气与照明')
 ctrl=bpy.data.objects.new(ui.NAME,None);col.objects.link(ctrl)
 ctrl.empty_display_size=2;ctrl.location=(-10,0,115)
 for code,(key,val,lo,hi,hint) in zip('tapchrwlojs',ui.PROPS):
  ctrl[key]=val
  prop=ctrl.id_properties_ui(key)
  if isinstance(val,bool):prop.update(default=val,description=hint)
  else:prop.update(min=lo,max=hi,soft_min=lo,soft_max=hi,default=val,description=hint)
  sources[code]=(ctrl,key)
 # 气象中间值独立存放，避免依赖环。参考时刻还原原片光照方向。
 data=bpy.data.objects.new('光照计算 · 只读',None);col.objects.link(data)
 data.empty_display_size=.01;data.hide_select=True
 angle='((t-12)*pi/12+a*(frame-1)*2*pi/max(p,24))'
 elev='cos('+angle+')'
 for var,key,expr in [
  ('b','太阳时角',angle),
  ('u','太阳高度系数',elev),
  ('d','散射光','min(1,max(0,('+elev+'+.174)*2.65))'),
  ('g','曙暮光','pow(max(0,1-abs('+elev+'-.025)*3.6),1.6)'),
  ('n','厂灯','l*min(1,max(0,(.078-'+elev+')*7.5))'),
  ('k','阴云','min(1,max(0,(c-.16)/.84)+.48*r)'),
  ('m','水膜','max(w,r*.95)')]:
  data[key]=0.
  drive(data,'["'+key+'"]',expr)
  sources[var]=(data,key)
 txt=bpy.data.texts.new('潮南 · 天气面板.py')
 txt.write(Path(ui.__file__).read_text(encoding='utf8'));txt.use_module=False
 bpy.context.view_layer.objects.active=ctrl;ctrl.select_set(True)
def lights():
 ob=bpy.data.objects['西南 · 午后']
 # 参考方位在 13.4 时校准，正午向南。角度全天连续，日出和日落在六点附近。
 ob.rotation_mode='XYZ'
 drive(ob,'rotation_euler','pi/2-.9402*u',0)
 drive(ob,'rotation_euler','-b-.039*sin(b)',2)
 s=ob.data
 drive(s,'energy','3.36*sqrt(max(0,u)/.93358)*(1-.976*k)*(1-.976*k)*(1-.86*r)*(1-.26*max(0,h-.2))')
 drive(s,'angle','.02496+.268*k*k+.075*r')
 for i,ch in enumerate(['1','.35+.56*min(1,max(0,u*2.24))','.12+.731*min(1,max(0,u*1.98))']):
  drive(s,'color',ch,i)
 moon=bpy.data.lights.new('夜间 · 冷色漫射','SUN');moon.color=(.46,.625,1.);moon.angle=.174
 drive(moon,'energy','.276*(1-d)*(1-.58*k)')
 m=bpy.data.objects.new(moon.name,moon);collection('日照').objects.link(m)
 m.rotation_euler=(.72,0,2.36)
def sky(sc):
 t=sc.world.node_tree;l=t.links.new
 tint=t.nodes['天空分流'];sun=t.nodes['向光'];noise=t.nodes['云纹']
 # 顺着航拍中相对偏亮的方向旋转天空梯度与远景散射
 for s,sign in [(sun,1),(geo.fog.nodes['向光'],-1)]:
  setrgb(s.inputs[1],[f'{-sign*.995}*sin(b+.075)',f'{-sign*.995}*cos(b+.075)',str(-sign*.06)])
 setval(geo.fog.nodes['空气密度'].inputs[1],'-.000435*(.84+.16*max(d,k))*(.70+1.5*h+9.5*pow(max(0,h-.20),2)+2.1*r)')
 # 暮色的暖带随太阳移向天际，夜间保留低亮度蓝色天空
 skycolor=['(.093+.907*d+1.47*g*(1-k))*(1-.245*k-.30*r)',
           '(.128+.872*d+.26*g)*(1-.27*k-.29*r)',
           '(.187+.813*d-.195*g)*(1-.335*k-.31*r)']
 envcolor=['(.096+.904*d+.531*g*(1-k))*(1+.46*k-.645*r)',
           '(.133+.867*d)*(1+.43*k-.56*r)',
           '(.195+.805*d-.093*g)*(1+.40*k-.53*r)']
 def tinting(tree,socket,colors,x,y):
  mix=node(tree,'MixRGB',x,y,blend_type='MULTIPLY');mix.label='天光色温和强度';mix.inputs[0].default_value=1
  tree.links.new(socket.links[0].from_socket,mix.inputs[1]);setrgb(mix.inputs[2],colors)
  tree.links.new(mix.outputs[0],socket)
 tinting(geo.fog,geo.fog.nodes['空气散射'].inputs[0],skycolor,413,-276)
 tinting(t,tint.inputs[1],envcolor,330,-372)
 # 云层形态由三维方向定义，阴天增强云底明暗差，启用循环后云层缓慢移动
 offset=node(t,'VectorMath',-1091,995,operation='ADD')
 l(noise.inputs[0].links[0].from_socket,offset.inputs[0])
 drive(offset.inputs[1],'default_value','a*(frame-1)*.00048',0)
 l(offset.outputs[0],noise.inputs[0])
 dense=node(t,'ValToRGB',-505,1018);l(noise.outputs[0],dense.inputs[0])
 for i,c in enumerate([(.125,.157,.196,1),(.52,.54,.565,1)]):
  elem=dense.color_ramp.elements[i];elem.position=(.325,.66)[i];elem.color=c
 height=mathnode(t,'ABSOLUTE',t.nodes['天顶高度'].outputs[2],0,-670,1352)
 high=mathnode(t,'MULTIPLY',height,5.57,-438,1313);high.node.use_clamp=True
 level=mathnode(t,'MULTIPLY',high,0,-230,1332);setval(level.node.inputs[1],'k*.89')
 over=node(t,'MixRGB',76,698);l(level,over.inputs[0])
 l(tint.inputs[2].links[0].from_socket,over.inputs[1]);l(dense.outputs[0],over.inputs[2])
 # 靠近地平线的天空匹配远景散射颜色。
 horizon=node(t,'MixRGB',155,1005);l(high,horizon.inputs[0])
 l(t.nodes['天空渐变'].outputs[0],horizon.inputs[1]);l(over.outputs[0],horizon.inputs[2])
 warm=node(t,'MixRGB',363,1002)
 intensity=mathnode(t,'MULTIPLY',high,0,11,1405)
 setval(intensity.node.inputs[1],'g*.73*(1-.65*k)')
 l(intensity,warm.inputs[0]);l(horizon.outputs[0],warm.inputs[1])
 warm.inputs[2].default_value=(.029,.107,.384,1)
 # 仅相机射线可见的日盘，方向与投影光源保持一致
 disc=node(t,'VectorMath',-1105,1803,operation='DOT_PRODUCT')
 l(t.nodes['天顶高度'].inputs[0].links[0].from_socket,disc.inputs[0])
 setrgb(disc.inputs[1],['sin(b+.039*sin(b))*cos(.9402*u)','cos(b+.039*sin(b))*cos(.9402*u)','-sin(.9402*u)'])
 dot=mathnode(t,'MAXIMUM',disc.outputs['Value'],0,-872,1805)
 halo=mathnode(t,'POWER',dot,310,-642,1741)
 core=mathnode(t,'GREATER_THAN',dot,.999987,-651,1905)
 discval=mathnode(t,'ADD',halo,mathnode(t,'MULTIPLY',core,19,-427,1920),-205,1801)
 power=mathnode(t,'MULTIPLY',discval,0,-12,1801)
 setval(power.node.inputs[1],'max(0,min(1,50*(u+.01)))*(1-k)*(1-r)*(1-h*.6)')
 solar=node(t,'MixRGB',489,1422,blend_type='ADD')
 l(power,solar.inputs[0]);l(warm.outputs[0],solar.inputs[1])
 solar.inputs[2].default_value=(1.45,.873,.372,1)
 l(solar.outputs[0],tint.inputs[2])
 tinting(t,tint.inputs[2],skycolor,325,641)
 tint.location=(578,265);t.nodes['背景'].location=(799,266);t.nodes['世界输出'].location=(1002,277)
 for m in bpy.data.materials:
  if m.name.startswith(('向阳鱼塘','山林 · 远岫')):
   for item in m.node_tree.nodes:
    if item.type=='EMISSION':setval(item.inputs[1],'(.095+.905*d)*(1-.85*k)' if m.name.startswith('山林') else 'd*max(0,u)*(1-k)*(1-k)/.93358')
def drops(sc):
 # 移动的双层雨丝叠在成片上，方向及速度不同。合成开关对三维灯光没有影响。
 import numpy as np
 t=sc.compositing_node_group;link=t.links.new
 end=next(n for n in t.nodes if n.type=='GROUP_OUTPUT');base=end.inputs[0].links[0].from_socket
 def add(src,fx,expr,x):
  n=t.nodes.new('ShaderNodeMixRGB');n.location=(x,378);n.blend_type='ADD'
  setval(n.inputs[0],expr);link(src,n.inputs[1]);link(fx,n.inputs[2]);return n.outputs[0]
 lamp=t.nodes.new('CompositorNodeGlare');lamp.location=(1240,91)
 lamp.inputs['Type'].default_value='Fog Glow';lamp.inputs['Threshold'].default_value=.54
 lamp.inputs['Quality'].default_value='High';lamp.inputs['Strength'].default_value=.75
 link(base,lamp.inputs[0]);base=add(base,lamp.outputs['Glare'],'min(1,n)*(.43+.55*r)',1460)
 rng=np.random.default_rng(733);w,h=1920,1080
 for i,(count,length,speed) in enumerate([(8520,10,31),(1940,23,74)]):
  pixels=np.ones((h,w,4),dtype='f');grey=np.zeros((h,w),dtype='f')
  x=rng.uniform(0,w,count);y=rng.integers(0,h,count)
  a=rng.uniform(.052,.37,count);lean=rng.normal(.269,.054,count)
  for j in range(length):
   u=x+j*lean;k=np.floor(u).astype(int);f=u-k
   alpha=np.sin((j+.5)*np.pi/length)**.7*a
   for m,s in [(0,1-f),(1,f)]:np.add.at(grey,((y-j)%h,(k+m)%w),s*alpha)
  pixels[:,:,:3]=np.minimum(1.,grey[:,:,None])
  im=bpy.data.images.new('雨丝 · '+str(i+1),width=w,height=h,alpha=False)
  im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(pixels.ravel());im.update();im.pack()
  tex=t.nodes.new('CompositorNodeImage');tex.image=im;tex.location=(1501+i*439,-116-i*189)
  move=t.nodes.new('CompositorNodeTranslate');move.location=(1712+i*439,12-i*171)
  move.inputs['Extension X'].default_value='Repeat';move.inputs['Extension Y'].default_value='Repeat'
  setval(move.inputs['X'],f'{speed*.269}*frame-1920*floor({speed*.269}*frame/1920)')
  setval(move.inputs['Y'],f'1080*floor({speed}*frame/1080)-{speed}*frame')
  link(tex.outputs[0],move.inputs[0]);base=add(base,move.outputs[0],'r*(.037+.158*d)',1924+i*439)
 end.location=(2600,413);link(base,end.inputs[0])
def install(sc):
 controls();lights();sky(sc)
 import nightshift
 nightshift.install()
 drops(sc)
 sc.frame_set(1)
