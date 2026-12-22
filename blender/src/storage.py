"""双仓外壁采用圆柱展开坐标。卸料门洞、操作间、天桥及封闭提升机单独构造。"""
from geo import *
from annex import B
from boilers import rail
from stack import ring,shell
from random import Random
S=(-1,1)
steel='929496';plate='b4b2ab';iron='565653';charcoal='393b3c';gold='ddb35e'
def coating():
 w,h=1024,1024
 im=bpy.data.images.new('储灰仓 · 手绘云纹展开',width=w,height=h,alpha=False)
 rng=np.random.default_rng(865)
 x=np.arange(w,dtype='f')[None,:]/w
 z=np.arange(h,dtype='f')[:,None]/h
 def noise(k):
  q=rng.standard_normal((k+1,k))
  i=(x*k).astype('i');j=(z*k).astype('i');a=x*k-i;b=z*k-j
  def axis(t):return q[t,i]*(1-a)+q[t,(i+1)%k]*a
  return axis(j)*(1-b)+axis(j+1)*b
 f=noise(52)*.33+noise(112)*.18+noise(16)*.53+noise(396)*.1
 mask=0
 for j in range(4):
  for k in range(4):
   u=(x-.25*j-.115*k+.48)%1-.5
   v=(z-.38-.152*k-.023*((j+k)%2))* .84
   for dx,dz,a,b in [(-.032,0,.025,.012),(.022,.006,.029,.018),(0,.013,.027,.022),(.046,0,.016,.011),(0,0,.049,.012)]:
    d=((u-dx)/a)**2+((v-dz)/b)**2
    mask=np.maximum(mask,np.clip((1.06-d+f*.29)*1.84,0,1))
 c=np.ones((h,w,4),'f');y=np.clip(.9*mask+f*.094,0,1)
 for j,(a,b) in enumerate(zip([.538,.682,.854],[.988,.976,.968])):
  c[:,:,j]=(a+(b-a)*y)*(1+f*.086+rng.normal(0,.045,(1,w))*(.29+z))
 im.pixels.foreach_set(c.ravel());im.pack()
 m=mat('储灰仓 · 蓝底云纹','8399b2',0,.78,.0)
 t=m.node_tree;l=t.links.new
 p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
 uv=node(t,'TexCoord',-1250,55);sp=node(t,'SeparateXYZ',-1020,155)
 l(uv.outputs['Generated'],sp.inputs[0])
 v=[mathnode(t,'SUBTRACT',sp.outputs[i],.5,-825,250-180*i) for i in range(2)]
 a=mathnode(t,'ARCTAN2',v[1],v[0],-605,230)
 q=node(t,'CombineXYZ',-180,200)
 l(mathnode(t,'DIVIDE',a,2*pi,-410,230),q.inputs[0])
 l(sp.outputs[2],q.inputs[1])
 img=node(t,'TexImage',40,210);img.image=im;l(q.outputs[0],img.inputs[0]);l(img.outputs[0],p.inputs[0])
 return m
def ash():
 m=coating()
 x=-18.52;r=5.19;h=30.77
 for y in [-30.85,-44.2]:
  group('灰库 %.0f · 混凝土筒仓与卸灰口'%y)
  shell(x,y,9.3,r,h,r,m,96)
  for k in range(96):
   a=k*pi/48;t=(k+1)*pi/48
   def span(p,q,u,v,c):
    mesh([(x+r*cos(a),y+r*sin(a),p),(x+r*cos(t),y+r*sin(t),p),(x+r*cos(t),y+r*sin(t),q),(x+r*cos(a),y+r*sin(a),q)],[(0,1,2,3)],c,True)
   if (k+6)%24>=12:span(0,9.3,0,0,m)
   else:span(5.56,9.3,0,0,m)
  # 外墙独立成网格便于坐标展开
  flush()
  cyl((x,y,8.64),r-.095,1.36,'54585d',64)
  for i in S:
   for j in S:B(x+2.62*i,y+2.62*j,3,.66,.66,6,'929596')
   B(x+4.99*i,y,6.9,.17,3.71,2.04,'282834')
   for j in range(7):B(x+5.108*i,y,6.11+j*.247,.116,3.66,.058,'484b51')
   B(x+4.98*i,y,5.78,1.34,4.4,.18,'77787f')
   rail(x+5.58*i,y-2.17,5.81,0,4.34)
   B(x,y+4.99*i,6.94,3.69,.171,1.91,'34393d')
  cyl((x,y,6.43),1.21,3.07,iron,24,3.31)
  for z in [5.52,8.43,h-.18]:cyl((x,y,z),r+.04,.126,'818ba1',80)
  cyl((x,y,h-.06),r,.12,'9f9b98',64)
  for t in [.11,.64,1.1]:ring(x,y,h+t,r,.039,plate,48)
  for a,b in circle(28):cyl((x+r*a,y+r*b,h+.54),.037,1.11,steel,6)
  B(x,y,h+1.89,6.71,5.73,3.77,'9dacc7')
  for s in S:
   for j in range(-1,2):
    B(x+s*3.39,y+j*1.48,h+1.98,.11,1.18,1.53,'34383f')
    B(x+j*1.81,y+s*2.88,h+1.98,1.24,.119,1.53,'424952')
   B(x+s*3.43,y,h+2.34,.057,4.33,.09,plate)
   B(x,y+s*2.932,h+2.34,5.24,.043,.09,plate)
  B(x,y,h+3.82,7.02,6.03,.23,'868688')
  for j in range(1,5):B(x,y-2.97+j*1.17,h+3.95,6.96,.046,.056,'a0978d')
  for s in S:cyl((x+1.36*s,y,h+4.48),.068,1.19,steel,8)
  for i in range(2):
   u=x+5.31+i*.41
   cyl((u,y,15.76),.137,31.56,plate,12)
   rod((u,y,31.55),(x+3.25,y,31.55),.13,plate)
   for z in range(3,31,4):
    B(x+5.39,y,z,1.01,.52,.135,iron)
 group('灰库 · 连桥与封闭式提升机')
 y=-37.56
 B(x,y,31,4.52,8.07,.21,steel)
 for s in S:rail(x+2.24*s,y-4.03,31.11,0,8.06)
 B(x-2.98,y,15.64,2.09,2.76,31.37,'4a525c')
 for i in range(10):
  B(x-2.99,y,1+i*3.23,2.24,2.91,.17,plate)
  for j in S:rod((x-4.12,y-1.36*j,1+i*3.23),(x-4.12,y+1.36*j,4.23+i*3.23),.071,steel,4)
 for s in S:cyl((x-4.1,y+s*1.41,16.17),.099,32.34,steel,6)
 B(x-2.96,y,32.8,2.58,3.09,.215,'89878b')
