"""脱硫塔二次配管、风机楼、消声器与高架检修通道。"""
from geo import *
from annex import B,fan
from boilers import rail,pipe,roof
from stack import ring
S=(-1,1)
steel='929496';plate='b4b2ab';iron='565653';charcoal='393b3c';gold='e8b34e'
def fans(i,x,y,z,r,u,sheet):
 group('脱硫 %d · 排风机平台、消声器、风机房'%(i+1))
 for j in range(5):
  a=pi*(.01+.085*j)
  v=x+(r+1.21)*cos(a);w=y+(r+1.21)*sin(a)
  t=z-6.63-j*2.73
  pipe(.182 if j%2 else .125,plate,(v,w,.26),(v,w,t),(v-(r*.73)*cos(a),w-(r*.73)*sin(a),t))
  for n in range(2,round(t),5):
   cyl((v,w,n),.236,.21,iron,10)
   rod((v,w,n),(v-1.26*cos(a),w-1.26*sin(a),n),.056,iron,6)
 for j in range(15):
  B(u,y,13.5+1.512*j,3.224,3.218,.07,iron if j%5==2 else plate)
 for s in S:
  for d in [-.81,.67]:
   B(u+1.58*s,y+d,z*.61,.044,.035,z*.61,'85857f')
   B(u+d,y+1.573*s,z*.61,.034,.044,z*.61,'85857f')
 for a,b in [(1,1),(-1,-1)]:
  B(u+a*2.21,y+b*1.74,18,.6,.49,21.2,'787677')
  for j in range(17):B(u+a*2.22,y+b*1.74,8+j*1.25,.67,.56,.064,plate)
 # 设备夹层
 for t in S:
  v=19.5;w=y+5.78*t
  a=3.76;d=2.65;h=14.2 if i<3 else 16.6
  for k in S:
   for m in S:
    B(v+a*k,w+d*m,h*.5,.314,.34,h,'b2a999')
    B(v+a*k,w+d*m,.54,.64,.65,1.09,'86827d')
  for j in range(2):
   level=4.28+4.83*j
   B(v,w,level,a*2+.4,d*2+.38,.32,'9e9890')
   for k in S:
    B(v+a*k,w,level-.27,.34,d*2,.45,plate)
    B(v,w+d*k,level-.26,a*2,.34,.47,plate)
    rail(v-a,w+k*d,level+.11,2*a,0)
    rail(v+k*a,w-d,level+.11,0,d*2)
   for m in S:rod((v+a*m,w+t*d,level-4.17),(v-a*m,w+t*d,level-.36),.109,steel,4)
  roof(v,w,h,a+.33,d+.34,.45,'1587ba' if i!=3 else '3a81ae')
  B(v+.53,w,10.94,4.15,4.34,3.51,'899291')
  B(v+.53,w,7.11,4.02,3.92,3.68,'817972')
  B(v+.53,w,2.14,3.82,3.32,4.26,'6f7473')
  for j in range(11):B(v+.53,w+t*2.21,9.58+j*.272,3.86,.092,.127,plate)
  pipe(.89,sheet,(v-2.52,w,4.29),(v-2.52,w,h-.52),(v-2.52,y,h-.52))
  for j in range(6,14,2):cyl((v-2.52,w,j),.954,.09,iron,16)
  pipe(.49,sheet,(v+3.04,w,4.32),(v+3.04,w,12.39),(v+2.49,w,12.39))
  if i in [0,2,4] and t==1:
   B(v,w,h+.5,1.32,1.32,.51,steel)
   fan(v,w,h+.78,.58)
 for j in range(3):
  a=12.73+j*.53
  pipe(.153,plate,(a,y-4,1),(a,y-4,11.87),(a,y-8.81,11.87),(a,y-8.81,4.1))
  for n in [1.41,4.22,7.08,11.33]:cyl((a,y-4,n),.23,.18,iron,12)
 # 除尘器与吸收塔之间的保温板大烟道
 B(27,y,16,17,3.41,3.26,sheet)
 for j in range(16):
  B(19.36+j,y,16,.076,3.48,3.36,iron if j in [3,4,13] else plate)
 for w in S:
  rail(20,y+w*1.94,17.65,14.94,0)
  B(27.5,y+w*1.82,17.61,15,.66,.13,plate)
