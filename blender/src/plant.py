"""中轴烟气设备、总管、输送栈桥、辅助用房和场地。"""
from geo import *
from stack import shell,ring
from boilers import rail,chute
from math import radians,hypot
from roadside import wall_run, cover, grate, cabinet, bollard, verge
R=random.Random(1413)
S=(-1,1)
wall='d2cdc9';steel='999692';black='3b4145';shade='524e4a';dark='30343a';cyan='137eac';brass='c5a358'
def b(x,y,z,a,d,h,m):
 box((x,y,z),(a,d,h),m)
def tank(x,y,r,h,c,top=False):
 from waterworks import hoop
 skin=mat('钢板漆 · 缓冲罐 '+c,c,.41,.47,.235,.62)
 rim=mat('镀锌板 · 罐体压圈','a19d91',.57,.44,.27,1.39)
 cyl((x,y,.084),r+.235,.231,mat('混凝土 · 罐座','89867f',.02,.84,.4,1.4),96)
 cyl((x,y,h*.5+.065),r,h-.13,skin,96)
 cyl((x,y,h+.23),r,.46,rim,96,r*.1)
 for a,t in circle(24):
  u,v=x+(r+.116)*a,y+(r+.116)*t
  box((u,v,.239),(.22,.141,.081),rim,rot=math.atan2(t,a))
  cyl((u,v,.313),.036,.073,dark,6)
 for i in range(1,round(h/2)):
  hoop(x,y,i*2,r,.027,rim,96)
 for s in S:
  rod((x-r-.21,y+s*.28,.19),(x-r-.21,y+s*.28,h+1.04),.036,rim,12)
  rod((x-r-.21,y+s*.28,h+1.04),(x-r+.025,y+s*.28,h+1.04),.035,brass,10)
  for j in range(1,int(h),2):
   rod((x-r-.21,y+s*.28,j),(x-r+.02,y+s*.28,j),.034,rim)
 for k in range(1,int(h/.33)+1):rod((x-r-.21,y-.28,k*.33),(x-r-.21,y+.28,k*.33),.021,rim,10)
 # 护圈从梯梁向外包住背部，在罐顶栏杆开口处收拢。
 n=round((h-1.85)/.92)
 for i in range(n+1):
  z=2.51+(h-1.85)*i/n
  ring(x-r-.21,y,z,.354,.02,brass,18,pi*.5,pi*1.5)
  for s in S:rod((x-r-.21,y+s*.28,z),(x-r-.21,y+s*.354,z),.02,brass)
 for a in (.65,.825,1,1.175,1.35):
  u,v=x-r-.21+.354*cos(pi*a),y+.354*sin(pi*a)
  rod((u,v,2.5),(u,v,h+.66),.013,rim,8)
 if top:
  gap=.365/r
  for z in (.22,.68,1.04):ring(x,y,h+z,r,.027,brass,84,pi+gap,3*pi-gap)
  for i in range(22):
   a=pi+gap+(2*pi-2*gap)*i/21
   cyl((x+r*cos(a),y+r*sin(a),h+.52),.028,1.06,brass,10)
  # 浆液罐中心另有搅拌器，避免与锥顶通气帽重叠。
  if y!=69:
   for z,rad,length,m in ((.51,.46,.127,rim),(.759,.325,.433,dark),(1.055,.471,.134,rim)):
    cyl((x,y,h+z),rad,length,m,48)
   for j in range(4):cyl((x,y,h+.63+j*.097),.4,.046,rim,48,.327)
   cyl((x,y,h+1.172),.494,.115,rim,48,.112)
   for a,t in circle(12):cyl((x+.407*a,y+.407*t,h+.585),.021,.057,dark,6)

def stairs(x,y,r,z,h,a):
 # 弧形检修梯
 n=round(h/.218)
 def P(t,dr,dz):
  u=a+1.45*t;return x+(r+dr)*cos(u),y+(r+dr)*sin(u),z+h*t+dz
 for j in range(n):
  t=j/n
  box(P(t,.52,0),(.92,.34,.072),shade,rot=a+1.45*t)
  if j%4==0:rod(P(t,.92,0),P(t,.92,1.1),.022,brass)
  for dz in (.01,.58,1.1):rod(P(t,.92,dz),P((j+1)/n,.92,dz),.031,brass,5)
def tower(i,y,connect):
 big=i>=3
 x=(7.95,7.95,9.46,9.33,10.4)[i];r=3.01 if big else 2.63
 z=38.89 if big else 36.36
 u=x-(8.34 if big else 7.57)
 group('吸收塔 %d · 筒体与环形检修梯'%(i+1))
 m=mat('吸收塔 · 灰蓝色外护板','a6adb1',.28,.489,.25,.53)
 sheet=mat('吸收塔 · 铝皮护套','b9c6cc',.263,.51,.22,.81)
 seam=mat('烟道压边 · 风蚀','817e79',.34,.47,.33,1.82)
 joint=mat('积锈 · 烟道焊点','a7866b',.19,.68,.37,1.23)
 # 顶部由圆筒、压边、分瓣锥顶和渐缩圆头组成。沿曲面保留放射状咬缝
 shoulder=z-2.1
 cyl((x,y,shoulder*.5),r,shoulder,m,64)
 for k in range(1,int(shoulder/1.42)):
  t=k*1.42
  cyl((x,y,t),r+.014,.029,steel,64)
  for q in range(10):
   a=(q+(k%2)*.5)*pi/5
   cyl((x+r*cos(a),y+r*sin(a),t-.71),.016,1.39,steel,5)
 levels=[(shoulder,r+.054),(z-1.79,r*.979),(z-.77,r*.77),(z-.12,1.6),(z+.16,1.21),(z+.21,.22)]
 for k,((az,ar),(bz,br)) in enumerate(zip(levels,levels[1:])):
  shell(x,y,az,ar,bz,br,sheet,64)
  ring(x,y,az,ar,.046 if k in [0,2] else .028,seam,48)
  for j,(dx,dy) in enumerate(circle(12)):
   rod((x+ar*dx,y+ar*dy,az),(x+br*dx,y+br*dy,bz),.032,steel if j%3 else seam,6)
 cyl((x,y,z+.178),.29,.102,seam,16)
 cyl((x,y,z+.238),.23,.047,joint,16)
 for k in (8.54,15.16,22.12,28.2,32.05):
  for a in (1.02,4.41):
   dx,dy=cos(a),sin(a)
   for dr,dv,w,c in [(-.1,.145,.447,steel),(.14,.213,.526,seam),(.21,.248,.421,sheet)]:
    rod((x+(r+dr)*dx,y+(r+dr)*dy,k),(x+(r+dv)*dx,y+(r+dv)*dy,k),w,c,16)
   for du,dw in circle(8):
    cyl((x+(r+.213)*dx+.461*du*dy,y+(r+.213)*dy-.461*du*dx,k+.461*dw),.04,.085,shade,6)
 for j,(a,d) in enumerate(circle(12)):
  v=r+.14
  rod((x+v*a,y+v*d,.15),(x+v*a,y+v*d,z-(5 if j%3 else 15)),.085 if j%2 else .14,steel,8)
  if j in [0,5,8,10]:
   w=r+1.15
   rod((x+w*a,y+w*d,.15),(x+w*a,y+w*d,22),.23,steel,10)
   rod((x+w*a,y+w*d,22),(x,y,22),.23,steel,10)
 for j,level in enumerate([4,10,16,21,26,31,34.4]):
  d=r+.96
  shell(x,y,level,d,level,r,shade,48)
  for h in (.01,.52,1.01):ring(x,y,level+h,d,.06 if h<.02 else .025,brass,32)
  for idx,(a,t) in enumerate(circle(20)):
   rod((x+d*a,y+d*t,level),(x+d*a,y+d*t,level+1.06),.026,brass,5)
   if idx%2==0:rod((x+r*a,y+r*t,level-.87),(x+d*a,y+d*t,level),.053,shade,5)
  if j<6:stairs(x,y,r,level,[6,6,5,5,5,3.4][j],-.9+j*1.51)
 group('吸收塔 %d · 方形烟道、弯头与钢架'%(i+1))
 b(u,y,(z+10.2)/2,3.15,3.13,z-15.65,sheet)
 b((x+u+2)/2,y,z-1.47,x-u-2,3.15,3.1,sheet)
 # 分段咬口的 90 度矩形弯头
 for j in range(7):
  a=pi*j/14;q=pi*(j+1)/14
  vs=[(u+2.2-d*cos(t),y+h,z-3.67+d*sin(t)) for t in [a,q] for d,h in [(3.76,-1.58),(3.76,1.58),(.62,1.58),(.62,-1.58)]]
  mesh(vs,cube,sheet)
  for k in range(4):rod(vs[k],vs[(k+1)%4],.029,seam,5)
 for j in range(1,6):
  b(x-j,y,z-1.47,.061,3.197,3.146,seam if j%2 else steel)
  b(x-j+.061,y,z-1.47,.029,3.211,3.174,steel)
 for t in (-.58,.58):b(x-2.6,y+t,z+.091,5.18,.032,.035,steel)
 for j in range(4):
  v=x-3.28+j*.133
  b(v,y,z-1.47,.079,3.294,3.225,seam if j%2 else steel)
 for s in S:
  b(x-3.1,y+1.656*s,z-1.46,.61,.085,3.53,steel)
  for j in range(8):b(x-3.1,y+1.714*s,z-2.95+j*.425,.118,.084,.089,shade)
 cyl((x-.51,y,z+.211),.41,.093,joint,16)
 cyl((x-.51,y,z+.275),.291,.063,seam,16)
 for j in range(14,round(z)-3):b(u,y,j,3.23,3.22,.076,steel)
 for s in S:
  for t in S:
   b(u+1.92*s,y+1.92*t,(z-4.5)/2,.22,.21,z-4.5,'929496')
  for j in range(6):
   h=4.96*j
   for isx in [True,False]:
    def p(f,k):return (u+(f if isx else s)*1.92,y+(s if isx else f)*1.92,h+k)
    for t in S:rod(p(t,.3),p(-t,5.1),.125,steel,4)
    rod(p(-1,.3),p(1,.3),.128,steel,4)
 for h in [7.75,14,20.8,31.35]:
  b(u,y,h,5.28,5.1,.21,shade)
  for s in S:
   rail(u-2.64,y+s*2.55,h,5.28,0);rail(u+2.64*s,y-2.55,h,0,5.1)
 if not big:
  b(u,y,22.24,5.9,5.9,.14,'058abd')
  # 顶端蓝盖上的钢架横撑
  for h in (22.39,26.28,30.98,33.31):
   for s in S:b(u,y+s*1.85,h,3.92,.18,.17,sheet)
 # 入口管由同一条连续中心线生成，避免风机、除尘器分别补出的直管相交
 from fans import inlet
 inlet(i,x,y,connect)
 from fans import fans
 fans(i,x,y,z,r,u,sheet)
 return u
def network():
 for i,(y,connect) in enumerate([(67.45,67.45),(39.65,38),(19,10.45),(-20,-20),(-51.37,-51.37)]):tower(i,y,connect)
 group('总烟道 · 加劲肋、膨胀节与支座')
 for u,y0,y1 in ((-.42,0,68.6),(1,-55,0)):
  h=10.81;l=y1-y0
  b(u,(y0+y1)/2,h,4.02,l,4.17,'aab1b6')
  for j in range(round(l/.98)):
   y=y0+.98*j
   b(u,y,h,4.17,.104,4.34,'828990')
   if j%12==4:
    for k in range(4):b(u,y+k*.25,h,4.36,.15,4.49,shade)
    b(u,y,h-2.3,6.7,.63,.68,steel)
    for s in S:b(u+s*2.7,y,4.2,.42,.42,8.46,steel)
 import yards
 yards.ducts()
 from storage import ash
 ash()
 for x,y,r,h in [(-18.2,-7,4.48,16),(-18,69,4.23,15.6)]:
  tank(x,y,r,h,steel,True)
 # 两座相邻的小型浆液缓冲罐。退让主管架，避开北侧循环泵和楼间管桥
 group('脱硫配套 · 浆液缓冲罐和罐顶搅拌机')
 for index,(x,y,r,h) in enumerate([(-14.96,42.28,2.17,11.9),(-14.94,57.66,2.19,12.56),(-18,69,4.23,15.6)]):
  if index!=2:
   cyl((x,y,.19),r+.27,.41,'a09c98',32)
   cyl((x,y,h*.5),r,h,'71777c',48)
   cyl((x,y,h+.192),r,.384,'989ea4',48,.29)
   for j in range(1,8):cyl((x,y,h*j/8),r+.018,.044,steel,48)
   for dz in (.07,.55,1.04):ring(x,y,h+dz,r,.034,brass,40)
   for dx,dy in circle(18):cyl((x+r*dx,y+r*dy,h+.51),.032,1.09,brass,6)
  for a,t in circle(18):
   rod((x+r*a,y+r*t,h+.038),(x+.23*a,y+.23*t,h+.44),.034,'6b6e71',5)
  cyl((x,y,h+.48),.41,.19,shade,16)
  cyl((x,y,h+.94),.264,.88,'61676a',12)
  cyl((x+.22,y-1.2,h+.362),.31,.3,'3b3e41',12)
  for dx in S:
   v=y+.31*dx
   rod((x+r+.212,v,.3),(x+r+.212,v,h+1.11),.048,brass,6)
   rod((x+r+.212,v,h+1.11),(x+r-.5,v,h+1.11),.048,brass,6)
  for n in range(int(h/.312)):
   rod((x+r+.211,y-.31,.31*n),(x+r+.211,y+.31,.31*n),.028,brass,6)
  for j in range(3):
   v=y+.68*(j-1)
   rod((x-2.56,v,h+1.04),(x+.124,v,h+1.04),.088,steel,8)
   rod((x+.124,v,h+1.04),(x+.124,v,h+.29),.088,steel,8)
def grounds():
 group('道路 · 混凝土及停车区')
 base=mat('厂区混凝土','948b80',weather=.43,scale=.34);asph=mat('沥青','605d5d',weather=.42,scale=.7)
 b(7.5,35,-.22,345,310,.39,base)
 def road(x,y,w,d):
  b(x,y,.004,w,d,.055,asph)
  vert=d>w
  for s in S:
   a=s*(min(w,d)*.5-.66)
   b(x+a*vert,y+a*(1-vert),.0325,.143 if vert else w,d if vert else .15,.003,mat('标线 · 边线旧漆','dcd5c6',rough=.74,weather=.31,scale=4))
  for i in range(1,int(max(w,d)/7)):
   v=-max(w,d)*.5+7*i
   b(x+v*(1-vert),y+v*vert,.0326,.15 if vert else 3.4,3.4 if vert else .148,.003,mat('标线 · 黄漆','cfad65',rough=.77,weather=.42,scale=5))
 for x,y,w,d in [(-151,2,10,220),(107,4,6,173),(150,27,13,268),(-1,-87,308,12),(75,94,135,8),(54,6,5,160)]:
  road(x,y,w,d)
 for x,y in [(-48,-87),(130,-87)]:
  for i in range(-6,7):b(x,y+i*.74,.0338,3.76,.31,.004,mat('标线 · 横道','eee9db',weather=.37,scale=4))
 for x,y in [(150,88),(-38,-74),(-151,90),(150,-71)]:
  for i in range(-6,7):b(x+i*.74,y,.0338,.31,3.41,.004,mat('标线 · 横道','eee9db',weather=.37,scale=4))
 group('绿篱、路灯和厂区围墙')
 grass=mat('草甸','77763b',weather=.58,scale=.58)
 for x,y,w,d in [(-159,11,5,202),(-140,11,5,157),(0,-102,321,17),(-17,-70,24,18),(3,189,128,4),(164,30,21,229),(63,146,6,25),(49,142,10,14),(107,152,38,3),(106,161,27,6)]:
  verge(x,y,w,d,grass)
  for k in range(int(max(w,d)/6)):
   q=k*6+3-max(w,d)/2
   tree(x+(w>d)*q,y+(w<d)*q,R.uniform(2.3,6.8),k)
 for x in (-163,172):
  wall_run(x,36,298,.29,True,range(-148,148,5),'beb6a4')
 wall_run(3,-111,334,.26,False,range(-162,167,17),wall)
 from streetlight import road as street
 for x in range(-159,170,17):
  for y in (-80,97):
   if -147<x<-15 and y>0:continue
   street(x,y,x,y-1.75,8.57,foot=-.025)
   lamps.append(('道路',x,y-1.75,8.57))
 group('北区 · 化水、配电与辅助建筑')
 # 38、48 号原片两只罐顶交会于东侧围墙内，原先白楼前的空地留出
 for x,y in [(151,173.4),(151,190.2)]:
  tank(x,y,5.46,11.9,'7aa698',True)
  for z in (.35,11.33,11.62):cyl((x,y,z),5.5,.17,'b9b7a7',48)
  for a,d in circle(16):
   rod((x+a*5.46,y+d*5.46,11.9),(x,y,12.36),.047,steel,6)
  for v in [1.84,2.47]:
   rod((x-5,y+v,7.75),(x-8,y+v,7.75),.22,'7e8581',12)
   rod((x-8,y+v,7.75),(x-8,y+v,.33),.22,'7e8581',12)
 for y in [120.7,131.3]:
  b(104,y,1.2,42,.19,2.38,'bdbbb4')
  for i in range(10):b(83.47+4.5*i,y,1.32,.4,.35,2.64,'d6d4cf')
 for x in range(85,124,8):
  for y in [126]:
   b(x,y,1.89,4.1,5.64,3.86,steel)
   for j in range(6):b(x-1.9+.75*j,y,4.23,.27,5.82,.87,'776b61')
   for j in range(3):cyl((x-1.5+1.5*j,y,5.42),.24,2.54,dark,8)
   for k in range(3):
    for n in range(9):cyl((x-1.5+1.5*k,y,5.16+n*.19),.31,.086,'827169',10)
   for j in range(18): b(x-1.9+j*.222,y,2.13,.076,6,2.58,'717275')
   for dx in (-2.29,2.29):
    b(x+dx,y,3.45,.19,.25,6.95,'929496')
    for k in range(3):rod((x+dx,y,6.46),(x-1.5+1.5*k,y,6.75),.06,dark,6)
 for x in (77,79):
  rod((x,-132,6.8),(x,-76,6.8),.59,'4c8278',12)
  rod((x,-132,5),(x,-132,6.8),.59,'4c8278',12)
 for y in range(-128,-75,10):
  b(78,y,3.14,.42,.42,6.33,steel);b(78,y,6.1,3.9,.39,.39,steel)
def detail():
 group('吊装区与道路设施')
 # 路缘石由弯道模块连续生成，进出口留通道，汇水口沿机动车道内沿放置。
 for y in (3,19,35):
  for s in S:grate(-36.8+s*5.416,y,.052,.761,.404,True)
 for y in range(-70,38,19):
  cover(-36.2,y,.052,.32,.38*sin(y))
  # 检修柜退到路缘外，弯道在负 Y 段借用与道路相同的偏移。
  cabinet(-30.32+min(y,0)*1.2/81,y,-.025)
 for x in (-47,-30):
  for a in (0,1.07,2.14):bollard(x+a,91,.054 if x==-30 else -.025)
 # 低位密集配管和雨棚
 group('机组连接 · 高架母管')
 for x in (50,):
  for n in range(4):
   rod((x+n*.61,-73,8.16),(x+n*.61,79,8.16),.18+n*.02,steel,10)
  for y in range(-72,77,7):
   b(x+.96,y,7.72,3.62,.22,.32,shade)
   for q in [-.51,2.4]:b(x+q,y,3.91,.18,.18,7.82,shade)
 for y in (-51,-20,9,38,67):
  for s in S:
   for k in range(3):
    pipey=y+s*(3.4+.43*k)
    rod((33,pipey,9.1),(62,pipey,9.1),.176,'747474',8)
    rod((61,pipey,9.1),(61,pipey,13),.176,'aaa7a7',8)
  for t in range(-3,4):
   rod((9+t*.34,y+4,4),(9+t*.34,y+4,22.23),.11,steel,8)
  for z in (12,16,19,22):
   b(9,y+4,z,2.83,.56,.132,'827e77')
 for a in (1,2,3):
  for y in [-69,54]:
   b(14+a*2,y,2.6,1.8,2.42,5.2,'8d8a86')
   cyl((14+a*2,y,5.24),.8,.13,black,16)
def build():
 import annex,yards,sitework
 grounds();network();detail();annex.build();yards.roads();sitework.build()
