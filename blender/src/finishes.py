"""扫描表面、雨蚀与金属饰面。投影单位为米；不使用相机坐标。"""
import bpy
from functools import lru_cache
from pathlib import Path
from geo import node,mathnode
root=Path(__file__).resolve().parents[1]/'materials'
@lru_cache(None)
def asset(key,slot):
 path=next((root/key).glob(slot+'*'))
 im=bpy.data.images.load(str(path),check_existing=True)
 if slot not in ['Diffuse','kloofendal']:im.colorspace_settings.name='Non-Color'
 im.pack()
 im.filepath='//materials/'+key+'/'+path.name
 im.name=key+' · '+slot
 return im
def profile(name):
 if name.startswith('背漆玻璃 · 民居'):return None
 if '行政院 · 路面'==name or '厂房外围 · 水泥'==name or '煤车接驳坪'==name:return '混凝土'
 if name.startswith('标线 ·') or '沥青' in name or name.endswith('777573'):return '铺路沥青'
 if '铺装' in name or name.endswith(('aea59a','a09077')):return '砂砾路面'
 if '屋面水泥' in name or name.endswith(('84807e','807b78')):return '水泥屋面'
 if '混凝土' in name or '压顶 ·' in name or '内衬' in name:return '混凝土'
 if '抹灰' in name or '外墙与铺面' in name or name.endswith(('bfbeb9','d9d6cf','e2c79f','aca7a3','ddd9d2','d2cdc9','aaa49d','e4dacc','b7aaa1','d4c7af','a3948e','b1aeae')):return '外墙抹灰'
 if '积锈' in name:return '深锈'
 if any(s in name for s in ('结构钢','钝化钢','镀锌板','锌铁','不锈钢','薄钢','钢板漆','镀铝','耐火层外护面','灰漆钢','保温铝皮','高温管铝箔','镀锌罩','褪色钢板','钢桁架','炉内镀锌件','镀锌板','耐候漆','雨渍')):return '镀锌钢'
 if '背漆玻璃' in name or '深色反光面' in name:return '玻璃'
 return None
settings={
 '铺路沥青':('worn_asphalt',6.9,.039,.71,.023),
 '砂砾路面':('gravel_concrete_04',8.7,.15,.9,.02),
 '水泥屋面':('concrete_floor_02',10.4,.149,.435,.025),
 '混凝土':('gravel_concrete_04',6.45,.158,.52,.018),
 '外墙抹灰':('grey_plaster_03',6.3,.244,.64,.015),
 '镀锌钢':('rusty_metal_03',5.2,.078,.397,.009),
 '深锈':('rusty_metal_03',3.9,.086,.65,.01),
 '玻璃':('grey_plaster_03',7.2,.235,.18,.002)}
@lru_cache(None)
def scan(kind):
 key,size,mid,amount,depth=settings[kind]
 t=bpy.data.node_groups.new('表面 · '+kind,'ShaderNodeTree')
 for label,typ,io in [('底色','Color','INPUT'),('粗糙','Float','INPUT'),('反射色','Color','OUTPUT'),('表面粗糙','Float','OUTPUT'),('法线','Vector','OUTPUT')]:
  t.interface.new_socket(name=label,in_out=io,socket_type='NodeSocket'+typ)
 a=t.nodes.new('NodeGroupInput');a.location=(270,850)
 b=t.nodes.new('NodeGroupOutput');b.location=(1320,100)
 l=t.links.new
 def calc(op,u,v,x,y):return mathnode(t,op,u,v,x,y)
 def mix(mode,k,f,g,x,y):
  n=node(t,'MixRGB',x,y,blend_type=mode)
  for i,val in enumerate([k,f,g]):
   if isinstance(val,(tuple,float,int)):n.inputs[i].default_value=val
   else:l(val,n.inputs[i])
  return n.outputs[0]
 def scale(k,v,x,y):
  n=node(t,'VectorMath',x,y,operation='MULTIPLY')
  n.inputs[1].default_value=k;l(v,n.inputs[0]);return n.outputs[0]
 tc=node(t,'TexCoord',-1500,360)
 co=tc.outputs['Object']
 vec=scale((1/size,1/size,1/size),co,-1220,400)
 def tex(tag,y):
  n=node(t,'TexImage',-950,y,projection='BOX',projection_blend=.12)
  n.image=asset(key,tag)
  l(vec,n.inputs[0]);return n.outputs[0]
 albedo=tex('Diffuse',820);rough=tex('Rough',470)
 isheight=key in ('concrete_floor_02','gravel_concrete_04')
 ht=tex('Displacement' if isheight else 'nor_gl',110)
 if not isheight:
  sep=node(t,'SeparateColor',-600,10);l(ht,sep.inputs[0])
  ht=sep.outputs[1]
  depth*=.19
 # 用扫描明度分离金属与石材的底色
 v=node(t,'RGBToBW',-545,780);l(albedo,v.inputs[0])
 ratio=calc('DIVIDE',v.outputs[0],mid,-335,780)
 patina=mix('MULTIPLY',amount,a.outputs[0],ratio,525,655)
 # 从毫米粗糙到大面积水痕，两者分开
 drip=kind in ('镀锌钢','深锈','外墙抹灰','玻璃')
 n=node(t,'TexNoise',-826,-312)
 l(scale((3.4,3.4,.19) if drip else (.29,.29,.33),co,-1100,-295),n.inputs[0])
 n.inputs['Scale'].default_value=1.;n.inputs['Detail'].default_value=5.5;n.inputs['Roughness'].default_value=.735
 r=node(t,'ValToRGB',-319,-271)
 r.color_ramp.elements[0].color=(.56,.526,.495,1) if drip else (.63,.60,.57,1)
 r.color_ramp.elements[0].position=.274;r.color_ramp.elements[1].position=.64
 l(n.outputs[0],r.inputs[0])
 base=mix('MULTIPLY',.75 if kind!='玻璃' else .29,patina,r.outputs[0],762,644)
 if kind=='外墙抹灰':
  # 勒脚处的返潮和沿檐口的雨渍，由各构件局部高度与条状噪声驱动
  xyz=node(t,'SeparateXYZ',-900,-720);l(tc.outputs['Generated'],xyz.inputs[0])
  z=xyz.outputs[2]
  low=calc('MULTIPLY',z,9.5,-676,-729)
  high=calc('SUBTRACT',1,z,-696,-870)
  high=calc('MULTIPLY',high,10.7,-476,-880)
  rim=calc('MINIMUM',low,high,-318,-708)
  htnoise=calc('MULTIPLY',n.outputs[0],1.56,-250,-870)
  v=calc('ADD',rim,htnoise,-48,-762)
  stain=node(t,'ValToRGB',201,-663);stain.color_ramp.elements[0].position=.49
  stain.color_ramp.elements[0].color=(.53,.50,.455,1)
  stain.color_ramp.elements[1].position=.995
  l(v,stain.inputs[0])
  base=mix('MULTIPLY',.76,base,stain.outputs[0],940,815)
  # 大块返碱和排水印痕，依据高度与流挂分布，和细抹灰纹分离
  pos=node(t,'NewGeometry',-1445,-1218)
  xyz=node(t,'SeparateXYZ',-1107,-1551);l(pos.outputs['Position'],xyz.inputs[0])
  dirt=node(t,'TexNoise',-851,-1242)
  l(scale((.57,.57,.098),pos.outputs['Position'],-1139,-1187),dirt.inputs[0])
  dirt.inputs['Scale'].default_value=1;dirt.inputs['Detail'].default_value=4.7
  rain=calc('ADD',calc('MULTIPLY',dirt.outputs[0],.69,-524,-1124),calc('MULTIPLY',n.outputs[0],.31,-521,-1351),-306,-1180)
  foot=calc('MAXIMUM',0,calc('SUBTRACT',.188,calc('MULTIPLY',xyz.outputs[2],.108,-857,-1617),-582,-1611),-311,-1592)
  soil=node(t,'ValToRGB',43,-1240)
  l(calc('SUBTRACT',rain,foot,-132,-1317),soil.inputs[0])
  for j,(val,c) in enumerate([(.266,(.38,.33,.25,1)),(.524,(1.061,1.046,1.004,1))]):
   soil.color_ramp.elements[j].position=val;soil.color_ramp.elements[j].color=c
  soil.color_ramp.interpolation='EASE'
  base=mix('MULTIPLY',.81,base,soil.outputs[0],1070,1022)
 if kind=='水泥屋面':
  grain=node(t,'ValToRGB',268,-991)
  grain.color_ramp.elements[0].position=.29
  grain.color_ramp.elements[0].color=(.45,.4,.365,1)
  grain.color_ramp.elements[1].position=.59
  l(n.outputs[0],grain.inputs[0])
  base=mix('MULTIPLY',.73,base,grain.outputs[0],964,884)
 if kind in ('镀锌钢','深锈'):
  # 只在斑驳区域带出锈点
  rx=node(t,'ValToRGB',-67,507);l(ratio,rx.inputs[0])
  rx.color_ramp.elements[0].position=.31;rx.color_ramp.elements[1].position=.616
  rx.color_ramp.elements[0].color=(.7,.41,.21,1)
  base=mix('MULTIPLY',1 if kind=='深锈' else .56,base,rx.outputs[0],1000,572)
 l(base,b.inputs[0])
 sr=calc('SUBTRACT',rough,.55,260,152)
 sr=calc('MULTIPLY',sr,.415 if kind!='玻璃' else .11,520,143)
 l(calc('ADD',a.outputs[1],sr,890,130),b.inputs[1])
 bu=node(t,'Bump',731,-243)
 bu.inputs['Distance'].default_value=depth;bu.inputs['Strength'].default_value=.42
 l(ht,bu.inputs['Height'])
 normal=bu.outputs[0]
 if kind!='玻璃':
  # 近距离的砂眼、粉刷颗粒和金属漆橘皮，尺度按米计算
  metal=kind in ('镀锌钢','深锈')
  fine=node(t,'TexNoise',410,-1860)
  l(co,fine.inputs[0])
  fine.inputs['Scale'].default_value=440 if metal else 205 if kind=='外墙抹灰' else 98
  fine.inputs['Detail'].default_value=2.4
  detail=node(t,'Bump',1030,-630)
  detail.inputs['Strength'].default_value=.36
  detail.inputs['Distance'].default_value=.00023 if metal else .00085 if kind=='外墙抹灰' else .0022
  l(normal,detail.inputs['Normal']);l(fine.outputs[0],detail.inputs['Height'])
  normal=detail.outputs[0]
 l(normal,b.inputs[2])
 return t

def apply():
 for m in list(bpy.data.materials):
  kind=profile(m.name)
  if not kind or not m.node_tree:continue
  t=m.node_tree;l=t.links.new
  p=next((a for a in t.nodes if a.type=='BSDF_PRINCIPLED'),None)
  if p is None:continue
  n=node(t,'Group',235,247,node_tree=scan(kind));n.label=kind
  for i,tag in enumerate(['Base Color','Roughness','Normal']):
   s=p.inputs[tag]
   if i<2:
    if s.is_linked:l(s.links[0].from_socket,n.inputs[i])
    else:n.inputs[i].default_value=s.default_value
   l(n.outputs[i],s)
  import wear
  wear.mount(m,kind)
  if kind=='玻璃':
   p.inputs['Metallic'].default_value=.46
   p.inputs['Coat Weight'].default_value=.41
   p.inputs['Coat Roughness'].default_value=.115
 print('内嵌扫描素材',asset.cache_info().currsize,flush=True)
