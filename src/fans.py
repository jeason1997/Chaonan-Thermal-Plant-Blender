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
 for j in range(13):
  B(u,y,13.5+1.512*j,3.224,3.218,.07,iron if j%5==2 else plate)
 for s in S:
  for d in [-.81,.67]:
   B(u+1.58*s,y+d,z*.61,.044,.035,z*.61,'85857f')
   B(u+d,y+1.573*s,z*.61,.034,.044,z*.61,'85857f')
 for a,b in [(1,1),(-1,-1)]:
  B(u+a*2.21,y+b*1.74,18,.6,.49,21.2,'787677')
  for j in range(17):B(u+a*2.22,y+b*1.74,8+j*1.25,.67,.56,.064,plate)
 # 设备夹层
 for t in ((-1,1) if i==0 else (-1,) if i<3 else ()):
  v=24.03 if i==0 else 20.51
  w=(y+4.29*t if not i else (35.1 if i==1 else 15.31))
  a=3.76;d=2.46;h=14.05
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
  roof(v,w,h,a+.33,d+.34,.25,'038aba')
  B(v+.53,w,10.94,4.15,4.34,3.51,'899291')
  B(v+.53,w,7.11,4.02,3.92,3.68,'817972')
  B(v+.53,w,2.14,3.82,3.32,4.26,'6f7473')
  for j in range(11):B(v+.53,w+t*2.21,9.58+j*.272,3.86,.092,.127,plate)
  pipe(.89,sheet,(v-2.52,w,4.29),(v-2.52,w,h-.52),(v-2.52,y,h-.52))
  for j in range(6,14,2):cyl((v-2.52,w,j),.954,.09,iron,16)
  pipe(.49,sheet,(v+3.04,w,4.32),(v+3.04,w,12.39),(v+2.49,w,12.39))
 for j in range(3):
  a=12.73+j*.53
  pipe(.153,plate,(a,y-4,1),(a,y-4,11.87),(a,y-8.81,11.87),(a,y-8.81,4.1))
  for n in [1.41,4.22,7.08,11.33]:cyl((a,y-4,n),.23,.18,iron,12)

def inlet(i,x,y,connect):
 # 26、38、58 折返烟道顶面交点 (37.19,37.95,19.82) 和 (37.99,10.68,19.61)
 # 82 北端支管绕过蓝棚，朝南错开后进入除尘器
 m=mat('烟道 · 浅色外护板','d2d3d0' if i==0 else 'ebe3d5' if i<3 else '979391',.12,.59,.19,.8)
 trim='a9a198' if i else 'a7afb1'
 def run(z,points,w=1.47,h=1.36):
  path=[points[0]]
  def unit(a,b):
   dx=b[0]-a[0];dy=b[1]-a[1];r=(dx*dx+dy*dy)**.5
   return dx/r,dy/r
  # 相交直线在转角处用同心圆弧接续，保温外护板按实际弯曲方向咬合
  for a,b,c in zip(points,points[1:],points[2:]):
   p,q=unit(a,b);r,s=unit(b,c)
   R=1.72
   for j in range(8):
    t=pi*j/14
    path.append((b[0]+R*(p*(sin(t)-1)+r*(1-cos(t))),b[1]+R*(q*(sin(t)-1)+s*(1-cos(t)))))
  path.append(points[-1])
  loops=[]
  for j,(a,b) in enumerate(path):
   p,q=unit(path[max(0,j-1)],path[min(len(path)-1,j+1)])
   loops.append([(a-q*w*u,b+p*w*u,z+h*v) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]])
  for j,(a,b) in enumerate(zip(loops,loops[1:])):
   mesh(a+b,[(k,(k+1)%4,(k+1)%4+4,k+4) for k in range(4)],m)
   n=max(1,round(((path[j][0]-path[j+1][0])**2+(path[j][1]-path[j+1][1])**2)**.5/1.09))
   for k in range(n):
    pts=[tuple(v+(t-v)*k/n for v,t in zip(A,B)) for A,B in zip(a,b)]
    for u in range(3):rod(pts[u],pts[u+1],.037,trim,5)
 if i==0:
  run(16.5,[(x,y),(26.8,y),(26.8,63.45),(30.4,63.45)])
  # 北端风机上方的曲顶渐扩段。82 号俯视可见转角、蓝棚和靠近除尘器的灰色短管
  span=[(30.4,63.45,16.5),(30.98,63.45,16.6),(32.1,64.6,17.05),(33.4,65.5,17.3),(35.2,65.5,17.31),(37.1,65.5,16.63),(39.74,65.5,16.5)]
  for j,((a,b,c),(d,e,f)) in enumerate(zip(span,span[1:])):
   loops=[(X,Y+1.47*u,Z+1.36*v) for X,Y,Z in ((a,b,c),(d,e,f)) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
   mesh(loops,[(k,(k+1)%4,(k+1)%4+4,k+4) for k in range(4)],'a1aaac')
   for k in range(4):rod(loops[k],loops[(k+1)%4],.054,'908d84',5)
  for v in (-1,1):
   B(32.88,65.42+2.71*v,6.17,.38,.38,12.34,plate)
  B(32.88,65.42,11.2,.56,5.78,.42,plate)
  # 罩顶脊线上的暗斑
  for j in range(10):
   B(15.3+j*.91,y,17.871,.17,.663,.026,'9d9e98')
  roof(17.74,65.09,14.52,3.1,1.02,.19,'0a8ab8')
  for j in S:
   B(17.74+3.03*j,65.67,7.28,.172,.176,14.56,'bba26e')
 elif i in (1,2):
  if i==1:
   run(16.6,[(x,y),(30.1,38.47)])
   run(18.27,[(29.61,38),(37.49,38),(37.49,10.49),(29.61,10.49)],1.27,1.32)
   for v in (38,10.49):
    B(29.79,v,16.1,2.76,3.05,6.96,m)
    for k in S:
     for u in (27.86,32.37):
      B(u,v+k*2.36,8.34,.27,.26,16.68,steel)
     B(30.08,v+k*2.36,16.38,4.86,.25,.37,steel)
    for u in (27.86,32.37):
     B(u,v,12.37,.38,5.14,.39,steel)
    B(29.79,v,19.67,1.76,1.51,.191,iron)
    B(29.79,v,19.88,.76,.89,.37,'6096a5')
    B(29.79,v,14.31,3.04,3.27,.19,steel)
    B(35.07,v,14.22,10.79,3.11,2.91,m)
    for j in range(5):B(30.5+j*2,v,14.22,.082,3.16,3.03,trim)
  else:
   run(16.49,[(x,y),(22.7,y),(22.7,connect),(29.75,connect)])
 else:
  run(14.29,[(x,y),(35.22,y)],1.77,1.73)
  for j in S:
   B(26.17,y+j*2.46,6.56,.39,.47,13.12,steel)
  B(26.17,y,12.51,.53,5.47,.39,steel)
