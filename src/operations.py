"""设备间的低位设施和检修现场。沿厂房摆放，预留消防道路。"""
from geo import *
from stack import ring
from boilers import pipe
from annex import B
from random import Random
from math import atan2
rng=Random(835)
pick=rng.choice
S=(-1,1)
steel='999692';dark='373b3e';metal='adabaa';stainless='c8c9c9';iron='6b6b6c';ink='3a3b3b';rubber='242527'
amber='d8a93a';fire='b74737';paint='d2cdc3'
def flange(x,y,z,r,c,axis=0):
 a=cos(axis);b=sin(axis)
 for t in (-.068,.068):
  rod((x+a*(t-.039),y+b*(t-.039),z),(x+a*(t+.039),y+b*(t+.039),z),r,c,12)
 for j in range(6):
  h=(j*pi/3);w=r*.82*cos(h);v=z+r*.82*sin(h)
  u=x-w*b;q=y+w*a
  rod((u-.147*a,q-.147*b,v),(u+.147*a,q+.147*b,v),r*.092,ink,5)
def bank(x,y,n,theta=0,offset=0):
 # 双层总管、泵体、接线盒和手轮。各支管的高度由阀门位置决定
 a=cos(theta);b=sin(theta)
 def p(u,v,z):return x+u*a-v*b,y+u*b+v*a,z+offset
 def rect(u,v,z,w,d,h,c):box(p(u,v,z),(w,d,h),c,theta)
 body=mat('钢板漆 · 泵组深绿','56766c',.33,.53,.26,2.41)
 steel=mat('钢板漆 · 仪表蓝','426a84',.22,.49,.23,2.98)
 for i in range(n):
  u=2.13*i
  rect(u,0,.124,1.56,2.58,.33,'989286')
  rect(u,0,.34,1.23,2.4,.12,iron)
  for s in S:rect(u+s*.38,.21,.49,.134,1.6,.21,iron)
  c=body if i%3!=1 else steel
  rod(p(u,-.43,.83),p(u,.84,.83),.377,c,18)
  rod(p(u,.78,.83),p(u,1.01,.83),.344,iron,12)
  for k in range(12):
   f=pi*k/6
   rod(p(u+.384*sin(f),-.39,.83+.384*cos(f)),p(u+.384*sin(f),.69,.83+.384*cos(f)),.038,c,4)
  rect(u-.31,.32,1.2,.368,.39,.23,ink)
  rod(p(u,-.38,.81),p(u,-.64,.81),.454,c,18)
  pipe(.14,metal,p(u,-.64,.81),p(u,-1.46,.81),p(u,-1.46,1.3))
  pipe(.134,metal,p(u+.36,-.49,.86),p(u+.52,-.49,.86),p(u+.52,-.49,2.3),p(u+.52,1.43,2.3))
  for v in (-.24,.98):
   q=p(u+.52,v,2.3)
   flange(*q,.219,iron,theta+pi/2)
  for j in [0,1]:
   zz=1.78 if j==0 else 2.41
   q=p(u+.52,j*.92-.43,zz)
   cyl(q,.204,.29,c,12)
   cyl((q[0],q[1],q[2]+.22),.032,.36,stainless,6)
   ring(*q[:2],zz+.412+offset,.186,.021,fire if j else amber,12)
   for s in S:
    rod((q[0]-.172,q[1]+.038*s,q[2]+.412),(q[0]+.172,q[1]-.038*s,q[2]+.412),.014,iron,5)
  rect(u+.86,1.42,1.1,.123,.15,2.22,ink)
  rect(u+.86,1.42,.25,.41,.37,.46,'a69e94')
  rect(u-.78,-1.46,.531,.166,.165,1.068,iron)
 for v,z in ((-1.46,1.3),(1.43,2.3)):
  end=(n-1)*2.13+1.1
  pipe(.223,metal,p(-.94,v,z),p(end,v,z),p(end,v,.04))
  for u in (-.83,end-.37):flange(*p(u,v,z),.335,iron,theta)
def cage(x,y,count=2):
 # 钢托架上的周转箱和带箍化工桶
 for i in range(count):
  u=x+i*1.36
  for s in [-.44,0,.44]:B(u+s,y,.11,.135,.89,.192,'6e6861')
  for k in range(5):B(u,y-.43+k*.212,.22,1.22,.19,.056,'ad8d60')
  if i%3:
   for j in S:
    for k in S:
     q=u+.297*j;v=y+.23*k
     cyl((q,v,.673),.229,.896,pick(['365e77','6b7475','696360','838e90']),20)
     for z in (.28,.55,.91,1.109):cyl((q,v,z),.238,.027,steel,20)
     cyl((q+.138,v,1.14),.046,.045,ink,8)
     B(q,v-.228,.735,.17,.013,.159,'dfd6bf')
  else:
   B(u,y,.757,1.086,.864,1.038,'c4bfad')
   cyl((u,y,1.301),.124,.093,fire,12)
   for j in S:
    for z in [.33,.65,.93,1.21]:
     B(u,y+.465*j,z,1.17,.045,.037,iron)
     B(u+.574*j,y,z,.043,.97,.037,iron)
    for k in range(8):
     B(u-.566+.161*k,y+.46*j,.77,.038,.04,1.04,iron)
     B(u+.569*j,y-.45+.129*k,.77,.04,.034,1.07,iron)
   B(u,y-.491,.81,.374,.032,.23,'e2e0d2')
   B(u,y-.514,.857,.246,.017,.06,'925444')
def cableyard(x,y):
 for j in range(4):
  u=x+(j%2)*1.34;v=y+1.84*(j//2);r=.67-.084*(j%2)
  rod((u-.45,v,r),(u+.45,v,r),r*.79,'59524e',20)
  for i in range(12):
   t=u-.433+i*.071
   rod((t,v,r),(t+.047,v,r),r*.831,'383737',20)
  for s in S:
   rod((u+.45*s,v,r),(u+.51*s,v,r),r,'997951',20)
   rod((u+.51*s,v,r),(u+.547*s,v,r),.21,'665447',12)
   for k in range(8):
    h=pi*k/4
    rod((u+.519*s,v,r),(u+.519*s,v+r*.92*sin(h),r+r*.92*cos(h)),.021,'796245',4)
def motor_room(x,y):
 # 接入控制柜的铠装电缆、百叶和遮阳檐
 for i in range(3):
  u=x+i*1.18
  B(u,y,.154,1.18,.96,.3,'918f88')
  B(u,y,1.39,1.108,.78,2.21,'8c928e')
  B(u,y-.406,1.39,1.043,.065,2.14,'a2a5a0')
  B(u+.328,y-.462,1.26,.065,.076,.27,ink)
  B(u,y-.452,1.894,.63,.077,.32,dark)
  for k in range(7):B(u,y-.461,.546+k*.065,.76,.063,.032,'656966')
  for j in range(3):B(u-.174+j*.175,y-.498,1.902,.09,.037,.089,[fire,'77945a',amber][j])
  for k in range(3):
   v=u-.26+k*.243
   pipe(.038,ink,(v,y+.31,1.43),(v,y+.58,1.43),(v,y+.58,.03))
 B(x+1.18,y,2.78,4.15,1.83,.139,'557c81')
 for u in (x-.61,x+2.97):B(u,y+.56,1.35,.087,.095,2.72,metal)
def verges():
 from geo import plants
 # 林脚与绿篱边缘残存的野草、枯叶和种穗。叶片沿斜面展开，较长的老叶贴近地面
 group('地被 · 林缘草簇和落叶')
 r=rng.uniform
 leaf=['66652e','6c7540','938745','4d5828','90825a','a5965c']
 for batch in plants:
  for x,y,h in batch:
   if not (-210<x<158 and -184<y<218 and h>2.3) or r(0,1)>.48:continue
   for j in range(rng.randrange(2,7)):
    a=r(0,2*pi);d=r(.17,.89)
    u,v=x+d*cos(a),y+d*sin(a)
    g=r(.16,.43)*(.85 if x>-140 else 1.22)
    for k in range(10):
     b=r(0,2*pi);f=r(.04,.31);q=r(.012,.032)
     dx,dy=f*cos(b),f*sin(b)
     z=g*r(.54,1.21);z0=.021
     nx,ny=-sin(b)*q,cos(b)*q
     p=(u+dx*.39,v+dy*.39,z*.83)
     verts=[(u-nx,v-ny,z0),(u+nx,v+ny,z0),(p[0]+nx,p[1]+ny,p[2]),(p[0]-nx,p[1]-ny,p[2]),(u+dx,v+dy,z)]
     mesh(verts,[(0,1,2,3),(3,2,4)],pick(leaf))
     if k==2 and g>.32:
      rod((u,v,z0),(p[0],p[1],z*1.61),.005,leaf[1],4)
      rod((p[0],p[1],z*1.58),(p[0]+dx*.2,p[1]+dy*.2,z*1.94),.014,'bfab73',4)
def build():
 group('检修 · 循环泵阀组和低压供水')
 for x,y,n,theta in [(10.66,129.98,4,0),(34.16,130.84,3,0),(45.7,140.1,3,pi/2),(68,132.1,3,pi/2),(73.85,158.93,3,0),(98.46,125.34,3,0),(-16.16,32.33,3,pi/2),(-27.45,-47.8,3,pi/2),(-16.92,-17.4,3,0),(-26.53,64.27,2,0),(13,-33.5,3,pi/2),(29,60.19,4,pi/2),(26,-58.6,3,0)]:
  bank(x,y,n,theta)
 group('检修 · 控制柜和遮檐')
 for x,y in [(11,118.14),(48,118.15),(67.4,113.52),(-18.1,-14.72),(66,156.8),(29,-19.88),(-30.61,63.82),(83,162.06),(111,124)]:motor_room(x,y)
 group('检修 · 材料托盘与收线轮')
 for x,y,n in [(-9.8,117.56,3),(1.06,132,2),(14.55,152.09,3),(31.61,152.39,2),(28.4,118.74,2),(50,129.13,2),(2.31,159.79,4),(56.93,159.56,3),(-32.31,10,1),(-27.6,-17.8,3),(-23,-60.85,3),(24,70.68,2),(91,125.66,2),(-44.41,63.38,1)]:cage(x,y,n)
 for x,y in [(6.44,117.21),(43.8,125.13),(41.13,151),(120.55,116.93),(-28.4,-59.6),(-43.91,59.8)]:cableyard(x,y)
 verges()
