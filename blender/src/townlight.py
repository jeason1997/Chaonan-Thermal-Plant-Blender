"""道路灯具以实景干道、巷道和檐口为参照。灯色和亮度按夜景设想分区。"""
from random import Random
from math import hypot
import geo,bpy
from weather import drive
def install():
 from nightshift import glow
 rng=Random(2306)
 col=geo.collection('村镇 · 路灯与沿街照明')
 geo.group('村镇 · 街灯灯杆和反光罩')
 bulbs={}
 for tag,color,watts,rad,cd in [('街道',(1.,.512,.199),941,.43,74.),('巷尾',(1.,.614,.337),270,.23,43.),
   ('村道',(.696,.898,1.),315,.22,51.),
   ('路口',(.671,.842,1.),744,.4,62.),('檐下',(1.,.746,.446),214,.23,16.),('园区',(.827,.95,1.),340,.31,38.)]:
  power=bpy.data.lights.new('沿街 · '+tag,'POINT')
  power.color=color;power.shadow_soft_size=rad
  zone='j' if tag in ('巷尾','村道') else 's'
  drive(power,'energy',f'n*{zone}*{watts}')
  m=geo.mat('灯具 · '+tag,'efe4cf',rough=.41,weather=0)
  glow(m,color,f'{zone}*{cd}')
  bulbs[tag]=(power,m)
 count=0
 def source(tag,x,y,z,disk,real=True):
  nonlocal count
  light,m=bulbs[tag]
  geo.cyl((x,y,z),disk,disk*.73,m,8)
  if real:
   o=bpy.data.objects.new('沿街 · '+tag,light);col.objects.link(o);o.location=(x,y,z-.51)
   count+=1
 # 已有灯杆的位置，对齐北侧厂界
 for i,x in enumerate(range(-180,354,26)):
  source('路口' if i in (0,5,6,19,20) else '街道',x,205.81,9.7,.19)
 def line(x,y,dx,dy,n,width,tag,height=9.5,both=False):
  for i in range(n):
   side=1 if not both or i%2 else -1
   a=side*(dy!=0);b=side*(dx!=0)
   p=x+dx*i+a*width;q=y+dy*i+b*width
   u=p-a*1.56;v=q-b*1.56;h=height
   geo.cyl((p,q,h/2-.28),.091,h-.46,'8f8b83',6,.053)
   geo.rod((p,q,h-.65),(u,v,h+.17),.059,'929496',5)
   geo.box((u,v,h+.17),(.39+.45*abs(a),.39+.45*abs(b),.16),'777578')
   if rng.random()<.058:continue
   source(tag if rng.random()>.09 else '路口',u,v,h,.184)
 line(-174,-560,0,37,21,6.74,'街道',9.35,True)
 line(-147,-121,36,0,14,7.8,'路口')
 line(-30,239,0,33.6,9,10.3,'街道',10.3,True)
 line(-62,677,0,42,10,10.4,'街道',10.3,True)
 line(356,-1054,0,41,31,14.28,'街道',11.35,True)
 line(-225,212,-42,0,15,7.6,'街道')
 line(-118,-423,36,0,13,10,'园区')
 line(434,349,0,44,11,12.35,'路口',10.1,True)
 for x,y,d,n in [(13,249,27,6),(100,317,37,6),(222,346,31,6)]:
  line(x,y,0,d,n,3.35,'园区',7.8)
 # 北区底层雨棚和出入口，地面形成不连续的反光
 for i,(x,y,z) in enumerate([(113,245,4.59),(125,245,4.59),(142,245,4.59),(158,245,4.59),
                            (30,333,5.1),(30,372,5.1),(49,318.5,5.4),(77,318.5,5.4),
                            (103,345,6.2),(103,425,6.2),(103,473,6.2),(69,296,3.84),
                            (83,275,3.7),(202,337,4.92),(198,474,4.92),(24,293,3.52)]):
  if i<4:
   geo.rod((x,y,z+.1),(x,y+2.06,z+.47),.049,'8b8885',6)
  else:geo.cyl((x,y,z*.5),.079,z,'797674',6,.052)
  geo.cyl((x,y,z+.14),.19,.128,'777578',8)
  source('檐下' if i<8 else '园区',x,y,z,.149)
 # 巷灯用各自住宅布局生成的坐标，保留无路的黑暗田野
 for tag,x,y,z in geo.lamps:
  if tag!='村巷':continue
  far=hypot(x,y)>1100.
  geo.cyl((x,y,z*.5),.061,z,'817d78',18,.037)
  for h,r in ((.064,.134),(.138,.108),(.39,.079),(z-.075,.081)):
   geo.cyl((x,y,h),r,.111,'737578',24)
  for dx in (-.075,.075):
   for dy in (-.075,.075):geo.cyl((x+dx,y+dy,.127),.013,.049,'929496',6)
  geo.cyl((x,y,z+.139),.237,.083,'746d62',8)
  source('巷尾' if rng.random()>.24 else '村道',x,y,z,.177 if not far else .215,not far or rng.random()<.36)
 geo.flush()
 print('道路、巷灯及檐下点光源',count,flush=True)
