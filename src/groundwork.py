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
 bottom=mat('裸地 · 风积沙土','8a7964',rough=.96,weather=.92,scale=.162)
 def road(y):return 7.44+9.2*sin(.067*y-.33)+.026*(y-262)
 def offset(x,y):return abs(x-road(y))
 def base(x,y):return -.117+.042*sin(x*1.41-y*.23)+.066*sin(x*.59+y*.373)+.011*cos(7*x+5*y)
 vs=[];fs=[]
 for i in range(80):
  for j in range(79):
   x=-8.49+.746*i;y=229.5+.777*j;vs.append((x,y,base(x,y)))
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
 for k in range(175):
  x=r(-6.6,49.2);y=r(231.7,289)
  if offset(x,y)<3.68 or (12<x<29 and 249<y<272):continue
  a=r(.49,2.75);b=r(.44,2.17);h=r(.048,.45)
  m=pick([dry,earth,shrub,shrub])
  bank(x,y,a,b,h,m)
  if m==shrub or k%6==0:
   for n in range(3):wild(x+r(-a,a),y+r(-b,b),min(.91,a),r(.44,1.44))
  else:
   for _ in range(7):
    u=x+r(-a,a);v=y+r(-b,b)
    cyl((u,v,h*r(.12,.41)),r(.08,.29),r(.12,.26),pick(['8d8070','756354','978a77','655448']),6,.066)
 for x in range(-6,51):
  if x<=33 or x%3:wild(x,289+r(-1.2,1.29),.91,r(.53,1.43))
 for y in [239,244,277,281,283]:
  for j in range(4):wild(-5+r(-1,1),y+r(-1,1),1.23,r(.48,1.58))
 for x in (35,36.58,38.13):
  y=246+r(-.25,.25)
  n=pick([1,2,3])
  for j in range(n):cyl((x,y,.32+j*.824),.62,.806,'817e75',20)
  cyl((x,y,.742+(n-1)*.824),.48,.05,'3b3830',20)
def supplies():
 group('园区 · 钢管堆垛与临时围挡')
 slab(198,256,89,47,-.079,mat('堆场 · 砂砾铺装','95866c',rough=.83,weather=.87,scale=.67),.25)
 # 纵向便道分隔料垛，厚木枕支撑排管，端面留黑色内孔
 for y in (240,252,268):
  for x in (170,186,208,228):
   if (x==186 and y==252) or (x==228 and y==240):continue
   dia=pick([.58,.66,.72,.81])
   finish=pick(['94836a','766658','8b6352','999692','636568'])
   for t in [-3.06,0,3.06]:slab(x+t,y,.35,dia*5.7,.17,'45392e',.33)
   for k in range(pick([2,3,4])):
    for j in range(5-k):
     v=y+dia*(j-2+k*.5);z=.18+dia*(.5+k*.88)
     u=x+r(-.44,.44);a=r(4.06,5.06)
     rod((u-a,v,z),(u+a,v,z),dia*.49,finish,10)
     for s in (-1,1):
      rod((u+s*a,v,z),(u+s*(a+.029),v,z),dia*.41,'242326',10)
     for t in (-2.88,2.88):rod((u+t,v,z),(u+t+.081,v,z),dia*.504,'565453',10)
 for x in range(158,242,3):
  if 189<x<204:continue
  slab(x,234,2.987,.12,1.81,'4c7785',2.08)
  slab(x-1.42,234,.131,.18,1.91,'757779',2.19)
 for j in range(42):
  x=r(158,238);y=r(275,278)
  bank(x,y,r(.64,2),r(.53,1.42),r(.1,.77),'756048')
  if j%2:wild(x,y,1.3,.82)
def build():
 abandoned();supplies()
