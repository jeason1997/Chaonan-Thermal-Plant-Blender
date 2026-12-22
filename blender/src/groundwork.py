"""厂界闲置用地、堆料场、泵站檐下的临时设施。"""
from geo import *
from random import Random
from math import atan2,hypot
rng=Random(94653)
r=rng.uniform
pick=rng.choice
def slab(x,y,w,h,z,m,d):
 box((x,y,z-d*.5),(w,h,d),m)
def bank(x,y,w,d,h,m):
 count=14
 vs=[(x+r(-.1,.1)*w,y+r(-.1,.1)*d,h)]
 fs=[]
 for k in range(3):
  for j in range(count):
   a=(j+r(-.2,.2))*2*pi/count
   radius=(.22+.42*k)*r(.72,1.17)
   z=[h*r(.72,1),h*r(.23,.69),-.268][k]
   vs.append((x+w*radius*cos(a),y+d*radius*sin(a),z))
   u=1+j+k*count;v=1+(j+1)%count+k*count
   if k:fs.extend([(u,v,v-count),(u,v-count,u-count)])
   else:fs.append((0,u,v))
 mesh(vs,fs,m,True)
def wild(x,y,radius,h):
 # 多年生杂草、枯茎和斑块，压着边上的土坡生长
 for k in range(7):
  u=x+r(-radius,radius);v=y+r(-radius,radius);g=h*r(.57,1.22)
  vs=[];fs=[]
  for j in range(11):
   a=r(0,2*pi);dx=r(.19,.88)*g;w=r(.017,.083);z=g*r(.78,1.18)
   nx=cos(a);ny=sin(a);i=len(vs)
   vs.extend([(u,v,-.18),(u+nx*dx*.36-ny*w,v+ny*dx*.36+nx*w,z*.78),(u+nx*dx*.36+ny*w,v+ny*dx*.36-nx*w,z*.78),(u+nx*dx,v+ny*dx,z)])
   fs.extend([(i,i+1,i+2),(i+1,i+3,i+2)])
  mesh(vs,fs,pick(['59582e','6f722c','726633','71613c','8e7d4b','3d5227']))
def abandoned():
 group('北区 · 撂荒空地和临时进场道')
 earth=mat('渣土与砂砾','847257',rough=.94,weather=.95,scale=.88)
 dry=mat('翻耕旧土','655740',rough=.9,weather=.89,scale=.54)
 shrub=mat('枯草与地衣','5c5d32',rough=.95,weather=.95,scale=1.64)
 # 共用起伏地表，车道下压，配电箱、混凝土井旁留空
 bottom=mat('裸地 · 风积沙土','584337',rough=.96,weather=.92,scale=.162)
 def road(y):return 3.16+4.1*sin(.067*y-.33)+.026*(y-262)
 def offset(x,y):return abs(x-road(y))
 def base(x,y):return -.115+.042*sin(x*1.41-y*.23)+.066*sin(x*.59+y*.373)+.011*cos(7*x+5*y)
 vs=[];fs=[]
 for i in range(80):
  for j in range(79):
   x=-8.49+.992*i;y=229.5+.857*j;vs.append((x,y,base(x,y)))
   n=len(vs)-1
   if i*j:fs.append((n-80,n-1,n,n-79))
 mesh(vs,fs,bottom,True)
 # 浅色压实层和内侧车轮卷出的碎石
 for q,wide,z,c in [(-.96,.46,.013,'877760'),(1.06,.49,.016,'897761'),(-1.34,.105,.018,'5f503c'),(.78,.084,.021,'594e39')]:
  v=[];f=[]
  for j in range(156):
   y=230+j*.386;u=road(y)+q+.088*sin(.63*y)
   for s in (-1,1):
    x=u+wide*r(.69,1.28)*s
    v.append((x,y,max(-.147,base(x,y))+z))
   if j:f.append((j*2-2,j*2-1,j*2+1,j*2))
  mesh(v,f,c)
 for k in range(145):
  x=r(-6.6,68.2);y=r(231.7,295)
  if offset(x,y)<3.68:continue
  a=r(.49,2.75);b=r(.44,2.17);h=r(.048,.45)
  m=pick([dry,earth,shrub,shrub])
  bank(x,y,a,b,h,m)
  if m==shrub or k%6==0:
   for n in range(3):wild(x+r(-a,a),y+r(-b,b),min(.91,a),r(.44,1.44))
  else:
   for _ in range(7):
    u=x+r(-a,a);v=y+r(-b,b)
    cyl((u,v,h*r(.12,.41)),r(.08,.29),r(.12,.26),pick(['8d8070','756354','978a77','655448']),6,.066)
 for x in range(-6,70):
  if x<=33 or x%3:wild(x,295+r(-1.2,1.29),.91,r(.53,1.43))
 for y in [239,244,277,281,283]:
  for j in range(4):wild(-5+r(-1,1),y+r(-1,1),1.23,r(.48,1.58))

 # 原片西侧土块呈片状深浅，靠楼端为枯黄矮草。
 for x,y,w,d,h,m in [(27,284,31,9,.27,dry),(15,248,14,12,.3,earth),
                     (59,268,12,27,.45,shrub),(52,247,14,12,.29,shrub),
                     (10,290,11,8,.43,shrub),(32,276,23,10,.11,'4f3c33')]:
  bank(x,y,w,d,h,m)
 for i in range(50):
  wild(r(49,68),r(243,295),1.7,r(.29,.88))
 for x in (22,46):
  cyl((x,234,5),.12,10,'aaa4a0',8)
  rod((x-2,234,9.98),(x+2,234,9.98),.12,'aea8a5')
def supplies():
 # 两座厂办之间可见浅色砂地，未能辨认成排堆料，保留不规则地表。
 group('园区 · 东侧砂地')
 slab(231,271,91,74,-.123,mat('堆场 · 砂砾铺装','b2997c',rough=.94,weather=.92,scale=.47),.25)
 for i in range(146):
  x=r(187,274);y=r(235,306)
  if 201<x<265 and 250<y<300 and i%4:continue
  bank(x,y,r(.71,3.2),r(.65,2.13),r(.12,.89),pick(('988066','957862','a58d77','b4a28b')))
  if y<245 or x>273:wild(x,y,1.1,r(.3,.97))
 # 东侧地块前缘是暗色堆积和浅色低矮轮廓，东南角有少量散树。
 for j in range(29):
  x=r(190,272)
  y=r(231,242)
  bank(x,y,r(2.1,6.7),r(.77,3.59),r(.4,1.43),pick(('645447','a99c8f','726968','655849')))
 for x,y,w,d,c in ((216,234,10,4,'928b7e'),(227,238,8,5,'847a70'),(238,235,16,5,'516566'),(258,235,11,4,'697a76')):
  slab(x,y,w,d,2.71,'65584e',2.94)
  slab(x,y,w+.51,d+.46,2.9,c,.24)
  for u in (-.33,0,.33):slab(x+u*w,y-d*.51,.42,.33,2.55,'c5b8a4',2.77)
 for i in range(19):
  bank(r(186,191),r(241,300),r(1.7,3.2),r(1,7),r(.2,.91),'827258')
 for i in range(14):
  bank(r(191,262),r(289,303),r(1.7,7.2),r(1,4),r(.2,.91),'86776d')
def build():
 abandoned();supplies()
