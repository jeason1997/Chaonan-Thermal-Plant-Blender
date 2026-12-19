"""印染厂和沿街厂办的窗棂、排水和屋顶设备。与园区主体共享开间。"""
from geo import box,rod,cyl
from math import cos,sin,pi
from random import Random
S=(-1,1)
steel='929496';dark='484849';cool='b1b8bc'
def add(x,y,w,d,n,style,h,wall):
 if abs(y)>680 or style==5:return
 r=Random(round(8703*x+4909*y))
 def b(x,y,z,w,d,h,c):box((x,y,z),(w,d,h),c)
 if style==0:
  # 圆角玻璃幕墙的直段和弧段
  for s in S:
   for i in range(-23,24):b(x+1.496*i,y+s*(d/2-.214),h*.5+1.94,.079,.124,h-4.06,cool)
   for i in range(-7,8):b(x+s*(w/2-.214),y+i*1.54,h*.5+1.94,.122,.09,h-4.06,cool)
   for j in range(13):b(x-20+2.18*j,y+s*(d/2-1.45),2.38,2.06,.17,4.46,'303c47' if j%3 else '49494c')
   b(x-6,y+s*(d/2+.69),4.49,24.1,4.5,.49,'77797a')
   for k in range(5):b(x-16.75+5.46*k,y+s*(d/2+2.23),2.22,.51,.41,4.45,wall)
  for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
   for j in [1,3,5,7]:
    a=(i+j/8)*pi/2
    cyl((x+(w/2-5)*sx+4.8*cos(a),y+(d/2-5)*sy+4.8*sin(a),h*.5+1.91),.073,h-4,cool,6)
  return
 color=r.choice(['d5cec3',cool,'999fa2','cdc5b8','afaba2'])
 for side in range(4):
  sign=1 if side in (0,3) else -1
  flip=side%2
  extent,span=(w,d) if flip else (d,w)
  if (side==0 and y>0) or (side==2 and y<0):continue
  def front(u,z,l,t,c,out=.18,th=.22):
   v=sign*(extent/2+out)
   b(x+v if flip else x+u,y+u if flip else y+v,z,th if flip else l,l if flip else th,t,c)
  count=max(2,round(span/[4,4.8,8,11,6][style]))
  step=(span-3)/count
  for j in range(count):
   mid=(j+.5-count*.5)*step
   length=step*[.7,.6,.92,.79,.67][style]
   depth=[1.4,1.86,1.63,2.24,2.73][style]
   for i in range(n):
    z=i*4.6+3.62
    if i==0 and j%5==2 and not flip:
     front(mid,2.04,length+.33,4.07,'585757',.31,.44)
     front(mid,4.09,length+1,.45,color,1.32,3.16)
     for k in range(6):front(mid,.4+.61*k,length,.078,'838180',.55,.09)
     continue
    front(mid,z-depth-.102,length+.37,.16,color,.225,.57)
    panes=4 if style==2 or style==3 else 2
    for k in range(1,panes):front(mid+length*(k/panes-.5),z-depth*.5,.094,depth,'9e9f99',.115,.149)
    if (j*7+i*5)%11==0:front(mid+length*.23,z-.39,length*.31,.69,'78858a',.35,.061)
    if style==3 and j%2==0:front(mid,z+.11,length+.43,.21,'b8b8b1',.243,.66)
   if j%4==1:
    front(mid+.45*step,h*.5,.166,h+.27,'827e7d',.68,.17)
    for zz in range(2,int(h),5):front(mid+.45*step,zz,.34,.11,cool,.54,.52)
   if j%5==0 and style in (1,3,4):
    for i in range(1,n):
     front(mid,4.6*i+.798,1.6,.86,'b4b1a8',.54,.71)
     front(mid,4.6*i+.85,1.24,.58,'747370',.909,.038)
  if style in (1,2):
   for j in range(1,n):front(0,4.6*j+.34,span,.315,color,.29,.68)
 for s in S:
  u=x+s*.33*w;v=y+d*.28
  b(u,v,h+3.54,w*.19+.16,d*.21+.16,.18,color)
  for t in S:
   b(u+t*.094*w,v,h+1.65,.54,.166*d,2.02,dark)
   for k in range(5):b(u+t*(.094*w+.29),v,h+.85+k*.39,.088,.17*d,.12,steel)
  if s==1 and style!=4:
   b(u,v,h+4.31,2.72,3.52,1.41,steel)
   for i in range(6):b(u-1.38,v,h+3.78+.21*i,.12,3.38,.101,dark)
   for f in [.62,1.47]:cyl((u+f-1,v+1.53,h+5.66),.31,1.56,steel,10)
  for j in range(2):
   v1=v+(j-.5)*1.12
   rod((u,v1,h+1.15),(x,v1,h+1.15),.22,steel,8)
   for k in range(1,4):b(u+(x-u)*k/4,v1,h+.62,.54,.56,1.03,'bdb9ae')
 if h>28 and abs(y)<550:
  u=x+w*.33;v=y+d*.28
  for s in S:rod((u+s*1.3,v,h+3.87),(u,v,h+10.74),.092,'727379',6)
  for z in [7.25,8.48,9.71]:b(u,v,h+z,2.37,.143,.129,'79797b')
  cyl((u,v,h+9.12),.115,8.57,'706e6b',8)
