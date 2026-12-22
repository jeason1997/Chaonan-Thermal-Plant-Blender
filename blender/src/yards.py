"""道路、工艺设备和管架。与楼房分开编组，可独立换材质。"""
from geo import *
from annex import B,fan
from stack import ring,shell
from boilers import rail
from math import atan2
from random import Random
R=Random(107);S=(-1,1)
steel='929496';plate='b4b2ab';iron='565653';charcoal='393b3c';gold='e8b34e'
def roads():
 group('厂内道路 · 料棚弯道与北十字口')
 pavement=mat('沥青 · 行车带','7b736b',.025,.75,.245,.28)
 dusty=mat('沥青 · 弯道落尘','8d847b',.02,.79,.206,.31)
 shoulder=mat('沥青 · 弯道细灰','9a9087',.02,.83,.38,.74)
 worn=mat('沥青 · 车辙','817870',.027,.71,.23,.31)
 concrete=mat('混凝土 · 院落分仓','b9ad97',.01,.77,.18,.26)
 ochre=mat('标线 · 压磨黄漆','e7ae56',rough=.73,weather=.71,scale=2.94)
 chalk=mat('标线 · 过街白漆','ece6db',rough=.74,weather=.61,scale=3.4)
 grass=mat('草甸 · 护坡','726638',weather=.68,scale=.53)
 def point(y,t,z):
  f=max(0,min(1,(y-53)/31));a=atan2(11.5*6*f*(1-f),31)
  return (-36.8+min(0,y)*1.2/81+11.5*f*f*(3-2*f)+t*cos(a),y-t*sin(a),z)
 def strip(y,a,d,w,z,c):
  mesh([point(i,t,z) for i,t in [(y,d),(a,d),(a,w),(y,w)]],[(0,1,2,3)],c)
 for j in range(-81,100):
  strip(j,j+1,-5.85,5.85,.052,dusty if 34<=j<=88 else pavement)
  if 38<=j<79:
   # 靠煤棚一侧细灰顺着弯道堆积，向车行带收窄
   edge=[]
   for y in (j,j+1):
    reach=min((y-38)/8,(79-y)/7,1)
    edge.append(-5.63+reach*(2.07+.44*sin(y*.32)+.18*cos(y*2.47)))
   mesh([point(j,-5.67,.054),point(j,edge[0],.054),point(j+1,edge[1],.054),point(j+1,-5.67,.054)],[(0,1,2,3)],shoulder)
  for s in S:
   for k in (1.69,3.45):
    t=s*k
    strip(j,j+1,t-.29,t+.29,.053,worn)
   if (j>90 or 75<j<85 or -54<j<-41 or -10<j<1):continue
   d=s*5.85
   strip(j,j+1,d-.17,d+.17,.188,'b3a9a1')
   for m in (-.17,.17):
    x=d+m
    mesh([point(i,x,h) for i,h in [(j,.03),(j+1,.03),(j+1,.188),(j,.188)]],[(0,1,2,3)],'a39b94')
   if j>35:strip(j,j+1,d-.16,d+.16,.195,'bdb5ab' if j%2 else '9c968d')
  if j<85 and j not in (36,37,38):strip(j,j+1,-.108,.108,.06,ochre)
 # 路口外展弧和轮印
 for s in S:
  for t in S:
   r=8.52;cw=6.75 if t>0 else 5.85;cx=-27.8 if t>0 else -25.3
   v=cx+s*(r+cw);w=105+t*(r+5.50)
   for k in range(16):
    def p(i):return v-s*r*cos(i*pi/32),w-t*r*sin(i*pi/32),.058
    mesh([(cx+s*cw,105+t*5.5,.058),p(k),p(k+1)],[(0,1,2)],pavement if s<0 or t<0 else concrete)
    rod(p(k),p(k+1),.14,'bdb2a5',5)
 B(-90.25,105,.013,121.5,11,.072,pavement)
 B(66.8,105,.013,167.6,11,.072,concrete)
 B(-27.8,153.25,.016,13.5,85.5,.076,concrete)
 # 接缝沿摊铺机最后一条行进线渐变，保留磨碎骨料
 gravel=mat('沥青 · 灰化边缘','837a70',.01,.85,.49,1.28)
 rng=Random(150)
 points=[(-15.1-12.62*max(0,min(1,(t-.492)/.012))-.074*sin(t*5.3)+rng.uniform(-.06,.06),99.5+t*11) for t in [j/130 for j in range(131)]]
 for (x,y),(u,v) in zip(points,points[1:]):
  for a,b,c,d,m in [(-33.5,x-.095,-33.5,u-.095,pavement),(x-.095,x+.09,u-.095,u+.09,gravel),(x+.09,-13,u+.09,-13,concrete)]:
   mesh([(a,y,.066),(b,y,.066),(d,v,.066),(c,v,.066)],[(0,1,2,3)],m)
 for k in range(209):
  x,y=points[rng.randrange(131)]
  B(x+rng.gauss(0,.3),y,.071,rng.uniform(.024,.127),rng.uniform(.036,.14),.004,rng.choice([pavement,concrete,gravel]))
 for j in range(18):
  y=116.62+j*4.78
  B(-27.8,y,.059,13.5,.032,.007,'776f65')
  for s in S:
   b=-27.8+s*6.84
   if j==0:continue
   B(b,y,.124,.25,4.75,.24,'b8b3a7')
   B(b-s*.387,y,.061,.288,4.76,.012,'a39c95')
   if j%3==0:
    B(b-s*.38,y,.075,.34,.59,.025,'494549')
    for u in range(8):B(b-s*.38,y-.27+u*.069,.09,.36,.027,.014,steel)
 # 实拍十字口西面横道与北面横道跨越不同宽度的路幅
 for x,y,h,count,span,length in [(-40.8,105,0,14,11.55,3.1),(-12.3,105,0,9,7.2,3),(-134,105,0,13,10,3),(140,105,0,13,10,3),(-27.8,116,1,15,13.4,3.85),(-36.8,37.8,1,13,11,2.36)]:
  for j in range(count):
   v=span*((j+.5)/count-.5)
   B(x+v*h,y+v*(1-h),.082,.43 if h else length,length if h else .41,.012,chalk)
 for x in range(-146,-43):
  B(x,105,.074,.996,.163,.012,ochre)
  for side in S:
   B(x,105+side*5.41,.068,.998,.178,.015,'c5beb1')
 # 转向箭头、支路伸缩缝、沥青补丁的切边与汇水井
 for direction,x in [(1,-49.6),(-1,-84.24)]:
  y=105-2.51*direction
  B(x,y,.077,2.35,.19,.011,chalk)
  tip=x+1.75*direction
  mesh([(tip,y,.085),(tip-1.38*direction,y+.55,.085),(tip-1.08*direction,y,.085),(tip-1.38*direction,y-.55,.085)],[(0,1,2,3)],chalk)
 for x,y in [(-34,94),(-22.9,122),(-32.3,147),(-32.15,73),(-65,109.18),(-14.01,100.43),(-39,49),(-38.78,-4.41),(11.74,109.6),(112,108.9)]:
  cyl((x,y,.064),.462,.026,'665e56',32)
  cyl((x,y,.078),.339,.029,'504c47',30)
  ring(x,y,.095,.372,.023,'887968',24)
  for j in range(-3,4):B(x+j*.074,y,.095,.032,.485-.012*j*j,.018,'6a6157')
 for x in (-127,-106,-88,-54,-46,-3,37,56,80,112):
  for s in S:
   y=105+s*5.18
   B(x,y,.074,.876,.409,.041,'4a4944')
   for k in range(11):B(x+k*.073-.359,y,.104,.029,.406,.035,'8d8578')
 for x,y,w,d in [(-18.5,150,4.9,64),(33,114,46,3.5),(52,147,14,12),(-36.17,151,2.29,64),(5,98,23,1.9),(66,131,4.1,38)]:
  B(x,y,.07,w,d,.17,grass)
  for j in range(int(max(w,d)*1.25)):
   u=R.uniform(-.42,.42);t=R.uniform(-.48,.48)
   tree(x+w*u,y+d*t,R.uniform(.57,1.59),j)
   if j%10==0:tree(x+w*u,y+d*t,R.uniform(2.15,5.3),j)
 # 煤廊下的三角草坪和横向检修步道，南面弯道护栏处没有连续树列
 mesh([(-43.75,72,.065),(-38,72,.065),(-33.29,78.68,.065),(-31.6,91,.065),(-39.8,99.37,.065),(-45.7,99.37,.065)],[(0,1,2,3,4,5)],grass)
 B(-35.8,94.67,.079,2.25,9.35,.032,'765e55')
 B(-37.31,78,.079,6.97,2.75,.032,'7c5c55')
 mesh([(-46.6,29,.058),(-42.93,29,.058),(-42.93,54,.058),(-38.4,69,.058),(-46.6,69,.058)],[(0,1,2,3,4)],'454436')
 for j in range(16):
  tree(-45.53+.29*sin(j),31+j*2.44,.49+.17*cos(j),j)
 B(-37.4,87.8,.079,5.31,1.95,.032,'765e55')
 for j in range(33):
  x,y=R.uniform(-13,-5),R.uniform(90,98)
  tree(x,y,R.uniform(.74,2.69),j)
 for x,y in [(-45.4,113.25),(-36.3,143),(-18.5,127),(-18.5,162),(-43.45,43.9),(-32,22),(-31,-20),(-32,-57),(58,113),(60,141),(65,163),(108,130)]:
  cyl((x,y,3.48),.092,6.96,steel,10,.06)
  rod((x,y,6.92),(x-1.32,y,7.4),.054,steel)
  B(x-1.55,y,7.4,.75,.32,.12,'ddd7d0')
  lamps.append(('道路',x-1.55,y,7.34))
 for i in range(10):
  x=R.uniform(-147,-49)
  cyl((x,108,.065),.34,.02,'4c4b48',24)
  ring(x,108,.08,.275,.021,steel,14)
def ducts():
 group('高架配管 · 水汽、回水与仪表桥架')
 for j,x in enumerate([-11.95,-11.37,-10.8,-10.22,-9.83,-9.56]):
  z=6.14 if j<4 else 7.34
  c=[plate,'739082','c6beb1',steel,'93836a',steel][j]
  r=[.21,.236,.234,.185,.114,.112][j]
  for y in range(-61,70,5):
   rod((x,y,z),(x,y+5,z),r,c,12)
   rod((x,y,z),(x,y+.1,z),r+.041,iron,12)
  for y in [-61,74]:
   rod((x,y,z),(x,y,1.05),r,c,12)
   rod((x,y,1.05),(x+7,y,1.05),r,c,10)
  for y in [13,47,-31,-44]:
   a=y+j*.51
   rod((x,a,z),(x,a,z+2),r*.7,c,10)
   rod((x,a,z+2),(-18,a,z+2),r*.7,c,10)
   for u in [-14.7,-13.65]:
    rod((u,a,z+2),(u+.19,a,z+2),r*.83,iron,8)
 for i in range(24):
  y=-61+5.84*i
  for x in [-12.34,-9.19]:
   B(x,y,3.8,.17,.22,7.6,steel)
   B(x,y,.28,.51,.52,.56,'9e948b')
   rod((x,y,4.89),(-10.79,y,5.79),.089,steel,4)
  for z in [5.79,7.11]:
   B(-10.77,y,z,3.54,.32,.17,iron)
   if i%3==0:B(-10.77,y,z+.17,3,.19,.16,'a3956c')
 for x,y in [(-22,65),(-19,-10),(12,54),(13,28)]:
  for a in [0,1]:
   u=x+a*.55
   rod((u,y,1),(u,y,11.85),.162,plate,10)
   rod((u,y,11.85),(u+5.81,y,11.85),.153,plate,10)
   for h in [1.69,7.34,11.12]:
    cyl((u,y,h),.234,.172,steel,12)
    rod((u,y,h),(u-.52,y,h),.054,steel)
    rod((u-.52,y,h),(u-.67,y,h),.166,'9e4842',12)
