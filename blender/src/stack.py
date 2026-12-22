"""云纹烟囱。筒壁为沿轴线旋转的带厚度曲面，白云和雨痕由展开坐标生成。"""
from geo import *
H=102.12
iron='686362';rust='564137';silver='afafb0'
def R(z):
 return 2.765+.0198*(H-z)+max(0,z-100.38)*.17
def ring(x,y,z,r,d,c,n=80,start=0,end=2*pi):
 for i in range(n):
  a=start+(end-start)*i/n;b=a+(end-start)/n
  rod((x+r*cos(a),y+r*sin(a),z),(x+r*cos(b),y+r*sin(b),z),d,c,6)
def shell(x,y,z1,r1,z2,r2,c,n=128,inside=False):
 v=[(x+r*i,y+r*j,z) for r,z in ((r1,z1),(r2,z2)) for i,j in circle(n)]
 f=sides(n)[0][:n]
 mesh(v,[tuple(reversed(a)) for a in f] if inside else f,c,abs(z2-z1)>.1)
def texture():
 # 每次重新构建会得到相同的云彩，立面图直接存进工程
 w,h=1280,5120
 rng=np.random.default_rng(19)
 im=bpy.data.images.new('筒身展开 · 褪色漆与流挂',width=w,height=h,alpha=False)
 z=np.arange(h,dtype='f')[:,None]*H/h
 x=np.arange(w,dtype='f')[None,:]/w
 def noise(a,b,hh=h):
  m=rng.standard_normal((b+1,a)).astype('f')
  u=np.arange(w)/w*a;v=np.arange(hh)/hh*b
  i=u.astype(int);j=v.astype(int)
  s=m[:,i]*(1-u+i)+m[:,(i+1)%a]*(u-i)
  f=(v-j)[:,None].astype('f')
  return s[j].astype('f')*(1-f)+s[j+1].astype('f')*f
 # 以宽的漆层色差为主，减少竖向水渍；环向留施工缝和积灰
 dust=noise(24,76)*.044+noise(103,16)*.027+noise(450,69)*.021+noise(9,31)*.042+noise(540,1670)*.031
 dust-=.119*((z%1.53)<.035)+.032*((x*27%1)<.021)
 dirt=np.clip((z-99.5+noise(18,72)*.31)*.43,0,1)
 dust-=np.maximum(noise(266,13),0)*(.039+.2*dirt)
 dust-=np.clip((z-101.94)*4.7,0,1)*.38
 dust-=np.exp(-((z-97.22)/.52)**2)*.119
 dust-=np.exp(-((z-95.9)/1.65)**2)*np.maximum(0,noise(99,24))*.142
 dust-=np.exp(-((z-92.84)/.166)**2)*.055
 pixels=np.ones((h,w,4),dtype='f')
 pixels[:,:,:3]=np.array([.478,.671,.837])+(noise(8,36)*.028)[:,:,None]*np.array([1,.5,0])
 for k in range(3):pixels[:,:,k]*=1+dust
 # 筒口风蚀后露出的底漆、烟灰和锈水，局部补涂的蓝漆
 drips=noise(173,24)
 band=noise(19,135)
 d=np.clip((z-101.05+.174*drips+.15*band)*3.9,0,.915)
 rim=np.clip((z-101.82+.072*drips)*4.6,0,1)
 patch=np.exp(-((z-100.26-band*.11)/.42)**2)
 chip=np.clip(band*1.6-.15,0,.83)*patch
 u=((x-324/360+.5)%1-.5)*2*pi*R(100)
 blue=np.exp(-((u/1.16)**2+((z-100.02-.09*u)/.37)**2))
 for k,c in enumerate([.725,.685,.609]):
  f=pixels[:,:,k]
  f[:]=(f*(1-chip)+.64*chip)*(1-.18*patch)
  f[:]=f*(1-blue*.7)+blue*.7*(.17,.48,.71)[k]
  f[:]=f*(1-d)+d*c*(1+dust)*(1-rim*.41)
 del drips,band,chip,blue,d,rim,patch,dirt
 # 由多方位画面反投影得出。横向一周 432 格，纵向每米 15 格。
 clouds=[
  (142,104,74,24),(274,101,59,20),(380,111,76,25),(15,167,73,21),(97,145,24,13),
  (157,166,53,20),(210,141,32,12),(267,164,58,17),(107,197,28,15),(319,209,51,18),
  (379,219,28,12),(181,252,78,26),(429,282,54,19),(106,316,39,17),(268,335,36,11),
  (51,369,30,15),(327,374,44,17),(99,413,38,16),(383,398,44,20),(154,433,47,17),
  (223,454,80,24),(344,474,63,19),(152,518,46,17),(381,577,35,16),(41,586,42,18),
  (122,646,56,21),(350,681,49,17),(245,712,65,20),(155,732,45,17),(205,757,33,11),
  (386,772,48,15),(426,814,31,15),(101,866,35,20),(46,887,30,19),(233,893,51,16),
  (340,909,30,14),(153,967,49,15),(181,1043,64,22),(341,1062,47,18),(406,1058,39,21),
  (372,1092,28,16)]
 for i,(px,py,pw,ph) in enumerate(clouds):
  alt=102-py/15
  rows=slice(max(0,int((alt-3)*h/H)),int((alt+3)*h/H))
  u=((x-px/432+.5)%1-.5)*864/pw
  v=.146+(z[rows]-alt)*13.69/ph
  v=v+.031*noise(27,7,len(v))+.031*np.sin(4*u+i*3)+.049*np.sin(i*7.5)*u
  u=(-1 if i%3==1 else 1)*u+.035*noise(19,8,len(v))+.065*np.sin(i*1.61)*v
  k=np.maximum.reduce([1-((u-du)/su)**2-((v-dv)/sv)**2 for du,dv,su,sv in [(-.58,-.02,.43,.235),(-.21,.10,.42,.32),(.08,.21,.314,.392),(.35,.153,.21,.224),(.58,.116,.386,.19),(0,-.07,.84,.24)]])
  alpha=np.clip(.56+k*4+noise(330,k.shape[0]//2,k.shape[0])*.135,0,.99)
  pixels[rows,:,:3]=pixels[rows,:,:3]*(1-alpha[:,:,None])+alpha[:,:,None]*(.984+dust[rows]*.47)[:,:,None]
 import wear
 stained=wear.source['stack'].astype('f')/255.
 layer=pixels[-len(stained):,:,:3]
 layer+=.646*stained[:,:,3:]*(stained[:,:,:3]-layer)
 im.pixels.foreach_set(np.clip(pixels,0,1).ravel());im.update();im.pack()
 m=mat('海蓝云纹 · 外涂层','75a9ce',weather=0)
 t=m.node_tree;n=node(t,'TexImage',-170,140);n.image=im
 b=node(t,'Bump',169,-178);b.inputs['Strength'].default_value=.15;b.inputs['Distance'].default_value=.011
 p=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED')
 t.links.new(n.outputs[0],p.inputs[0]);t.links.new(n.outputs[0],b.inputs['Height']);t.links.new(b.outputs[0],p.inputs['Normal'])
 return m

def build():
 group('烟囱 · 钢筋混凝土外筒')
 m=texture()
 silver=mat('平台 · 漫反射银漆','bec3c6',.34,.48,.35,1.7)
 steel=mat('烟囱 · 旧钢桁架','716b6c',.33,.6,.39,1.3)
 zs=[0,34,96.2,100.38,101.87,102.12]
 n=192
 for a,b in zip(zs,zs[1:]):shell(0,0,a,R(a),b,R(b),m,n)
 ob=flush();me=ob.data
 uv=me.uv_layers.new(name='筒身 · 展开')
 uv.uv.foreach_set('vector',np.array([((i+di)/n,z/H) for a,b in zip(zs,zs[1:]) for i in range(n) for di,z in [(0,a),(1,a),(1,b),(0,b)]],dtype='f').ravel())
 group('烟囱 · 内衬和压顶圈')
 coal=mat('积碳耐火内衬','35333a',weather=.52,scale=2)
 shell(0,0,0,3.64,H,2.57,coal,n,True)
 cyl((0,0,2),4,.42,'121115',96)
 for a,b,c in [(3.06,2.92,'554e49'),(2.92,2.61,'494546'),(2.61,2.57,'272428')]:
  shell(0,0,H,a,H,b,mat('压顶 · '+c,c,weather=.41,scale=4),n)
 for z,r,s,c in [(H,3.04,.038,'5b4b42'),(H+.015,2.92,.017,'2c2824'),(H-.073,3.054,.031,'4b4240'),(101.31,R(101.31),.018,iron),(98.99,R(98.99)+.035,.026,silver)]:
  ring(0,0,z,r,s,c,128)
 # 压顶拼缝，筒口耐火砖的环向接缝
 for i in range(36):
  x,y=circle(36)[i]
  rod((2.58*x,2.58*y,H+.002),(3.04*x,3.04*y,H+.002),.009,'292422',5)
 for h in (.32,.81,1.52,2.9,4.45):
  ring(0,0,H-h,2.568+.01048*h,.006,'231f21',128)
 for i in range(4):
  a=i*pi/2+.985
  x,y=cos(a),sin(a)
  rod((2.77*x,2.77*y,H),(2.77*x,2.77*y,H+1.44),.019,'756c67')
  a=i*pi/2+.575
  x,y=cos(a),sin(a)
  rod((2.8*x,2.8*y,98.99),(3.04*x,3.04*y,98.99),.055,iron)
  for z,r,h,c in [(99.01,.139,.115,iron),(99.13,.112,.16,'ffceaa'),(99.24,.092,.105,'cc5b30')]:
   cyl((3.04*x,3.04*y,z),r,h,c)
  lamps.append(('航标',3.04*x,3.04*y,99.23))
  rod((2.85*x,2.85*y,98.61),(3.04*x,3.04*y,98.98),.034,steel)
  cyl((3.04*x,3.04*y,99.33),.064,.086,'f8ceb5',12,.016)
  for j in range(6):
   t=j*pi/3
   u=3.04*x+.115*cos(t);v=3.04*y+.115*sin(t)
   rod((u,v,99.03),(u,v,99.23),.009,silver,5)
 for k,lvl in enumerate([34.45,97.38]):
  group('烟囱 · %d 米检修平台'%lvl)
  r=R(lvl);d=r+.93;count=16 if k else 26
  for i in range(count):
   a=i*2*pi/count;b=(i+1)*2*pi/count
   def p(t,u,h):return (u*cos(t),u*sin(t),lvl+h)
   if i==0:
    for j in (-.125,0):shell(0,0,lvl+j,d,lvl+j,r-.06,'878686',count)
    shell(0,0,lvl-.125,d,lvl+.073,d,silver,count)
    for j in (.18,.45,.72):
     ring(0,0,lvl+.008,r+j,.012,steel,count)
   rod(p(a,d,0),p(b,d,0),.086,silver,6)
   for l in range(2):
    u=a+(b-a)*l/2
    rod(p(u,d,0),p(u,d,1.13),.041,silver)
    rod(p(u,r,-.87),p(u,d,-.09),.066,steel)
    rod(p(u,r,-.12),p(u,d,-.12),.055,iron)
    box(p(u,r+.014,-.51),(.083,.133,.85),steel,rot=u)
    rod(p(u,r+.27,-.12),p(u,r+.27,-.64),.032,steel)
   for j in (.16,.4,.66,.9,1.13):
    rod(p(a,d,j),p(b,d,j),.034 if j<1 else .045,silver)
   for j in range(7):
    u=a+(b-a)*j/7
    rod(p(u,d,0),p(u,d,1.11),.017,silver,5)
    rod(p(u,r,0),p(u,d,0),.018,iron,4)
 group('烟囱 · 外爬梯与护笼')
 a=.96
 def p(h,t=0,dd=.21):return ((R(h)+dd)*cos(a)-t*sin(a),(R(h)+dd)*sin(a)+t*cos(a),h)
 for z,h in ((.15,34.45),(34.45,97.38),(97.38,100.38),(100.38,102.12),(102.12,103.41)):
  for t in [-.29,.29]:rod(p(z,t),p(h,t),.033,rust)
  for q in np.arange(z,h,.304):rod(p(q,-.29),p(q,.29),.019,rust,6)
  for q in np.arange(z+1,h,1.13):
   for t in [-.29,.29]:rod(p(q,t,-.08),p(q,t),.037,iron,6)
   x,y,_=p(q)
   ring(x,y,q,.359,.016,rust,12,a-pi/2,a+pi/2)
  for t in (-1.25,0,1.25):rod(p(z,.387*sin(t),.21+.387*cos(t)),p(h,.387*sin(t),.21+.387*cos(t)),.014,rust,5)
 # 登顶扶手、平台活门与检查口
 for t in (-.29,.29):
  rod(p(103.41,t),p(103.41,t,-.17),.033,rust)
  rod(p(103.41,t,-.17),p(102.32,t,-.045),.024,iron)
 for z in (34.45,97.38):
  box(p(z+.044,0,.46),(.79,.77,.077),steel,rot=a)
  for t in (-.4,.4):
   box(p(z+.124,t,.46),(.8,.043,.081),silver,rot=a)
   rod(p(z+.12,t,.81),p(z+1.1,t,.81),.032,silver)
   rod(p(z+1.1,t,.81),p(z+1.1,t,.25),.031,silver)
 group('烟囱 · 升降通道与低区检查口')
 a=4.042
 for z in (.9,34.49):
  box(p(z+1.11,0,.067),(.21,1.26,2.22),steel,rot=a)
  box(p(z+1.11,0,.178),(.087,1.06,2.03),'979997',rot=a)
  box(p(z+1.47,0,.23),(.046,.62,.38),'373435',rot=a)
  rod(p(z+.93,.34,.26),p(z+1.12,.34,.26),.034,iron)
  box(p(z+2.3,0,.31),(.75,1.55,.11),silver,rot=a)
 for t in (-.72,.72):
  rod(p(1,t,1.75),p(40,t,1.75),.101,steel)
  for k in range(10):
   z=1+3.75*k
   rod(p(z,t),p(z,t,1.75),.093,steel)
   rod(p(z,t,1.75),p(z+3.75,t),.067,steel)
   rod(p(z,t,1.75),p(z,-t,1.75),.072,iron) if t>0 else None
 for z in (34.35,36.99):
  box(p(z,0,1.47),(1.95,1.83,.14),silver,rot=a)
 for t in (-.81,.81):
  box(p(35.6,t,1.63),(1.47,.11,2.7),iron,rot=a)
 box(p(35.6,0,2.33),(.09,1.52,2.59),steel,rot=a)
 box(p(36.1,0,2.39),(.08,1.36,.85),'222429',rot=a)
 cyl((0,0,.42),6.3,.86,'9a9287',96)
