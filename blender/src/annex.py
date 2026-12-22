"""北区厂院、小型泵房、变配电、过路栈桥。按收幅与侧面两组机位量取。"""
from geo import *
from hardware import pull,skin
from math import atan2,hypot
from random import Random
R=Random(7854)
S=(-1,1)
al='aaa7a0';steel='929496';ivory='dfded8';dark='3c4043'
def B(x,y,z,w,d,h,c,theta=0):
 box((x,y,z),(w,d,h),c,rot=theta)

def fan(x,y,z,r):
 # 风机口内的百叶和扇叶
 cyl((x,y,z),r,.1,'444749',24)
 for j in range(6):
  a=j*pi/3
  B(x+.55*r*cos(a),y+.55*r*sin(a),z+.068,.88*r,.32*r,.025,'77787b',a+.31)
 cyl((x,y,z+.098),.16*r,.095,al,12)
 for t in range(-4,5):
  B(x+t*.194*r,y,z+.123,.026,2*r*(1-(t*.194)**2)**.5,.027,al)
def vent(x,y,z,u=1):
 for h,w,c in [(0,.76,'8c8984'),(.36,.62,'7a8689'),(.48,.84,'9fa3a1')]:
  cyl((x,y,z+h),u*w,.19,c,24)
 cyl((x,y,z+.63),u*.86,.31,'8cb8c6',32,.32*u)

def block(label,x,y,w,d,n,kind='office',high=4.6,col='dedbd4',flat='787574',deck=True):
 """分开砌筑墙裙、窗间墙和过梁，窗扇退入洞口。"""
 group('辅房 · '+label)
 h=n*high
 pump=kind=='pump';factory=kind=='mill';shaft=kind=='shaft'
 # 分期翻修的白灰墙、旧水泥找平层、勒脚和补漆都有不同底色
 wall=mat('抹灰 · '+label,col,rough=.84,weather=.22,scale=.38)
 old=mat('抹灰 · 旧粉刷层','bcb8ac',rough=.88,weather=.29,scale=.74)
 patch=mat('抹灰 · 修补层','c9c7c0',rough=.87,weather=.25,scale=.55)
 damp=mat('抹灰 · 水垢','998f7e',rough=.91,weather=.39,scale=.76)
 skirt=mat('抹灰 · 水泥砂浆勒脚','857e74',rough=.95,weather=.36,scale=.57)
 zinc=mat('锌铁 · 外挂线槽','85837b',.28,.53,.24,.54)
 cap=mat('屋面水泥 · '+label,flat,rough=.8,weather=.18,scale=.35)
 glass=[mat('背漆玻璃 · '+c,c,.37,.24,.24,2) for c in ['444947','25292d','464d51','333b42','767778','2b3439']]
 B(x,y,.2,w,d,.38,'787774')
 for story in range(n):
  B(x,y,story*high+.18,w-.4,d-.4,.23,'747272')
  # 内部隔墙，防止外墙在斜视下透亮
  B(x,y,story*high+high*.5,w-.94,d-.94,high-.2,'2a2927')
 for side in [0,1]:
  length,breadth=(w,d) if side==0 else (d,w)
  for s in S:
   def at(q,o,z):
    l=(breadth/2+o)*s
    return (x+q,y+l,z) if side==0 else (x+l,y+q,z)
   def tile(q,o,z,a,b,c,m):
    box(at(q,o,z),(a,b,c) if side==0 else (b,a,c),m)
   def trim(q,o,z,a,b,c,m):
    if c>.001:tile(q,o,z+c/2,a,b,c,m)
   front=side==0 and s==-1
   back=side==0 and s==1
   # 贴邻的西端气闸、南北配套楼中缝不放外机与挑檐
   shared=(side and ((factory and s<0) or (label=='西端气闸' and s>0))) or (label=='脱硫配套北楼' and front) or (label=='脱硫配套南楼' and back)
   weather=Random(round(1479*x+531*y+37*side+256*s))
   def mark(q,z,wid,fall,m,o=.009):
    # 台边局部水痕，按重力方向收窄，不平规则边界
    vs=[]
    for ix in range(8):
     zz=z-ix*fall/7
     half=wid*weather.uniform(.28,.56)*(1-ix/8)
     u=q+wid*weather.uniform(-.105,.105)
     vs.extend([at(u-half,o,zz),at(u+half,o,zz)])
    ff=[(i,i+2,i+3,i+1) for i in range(0,14,2)]
    if (side==1)!=(s>0):ff=[tuple(reversed(f)) for f in ff]
    mesh(vs,ff,m)
   count=max(1,round(length/(10.68 if factory else 6.04 if pump else 3.85)))
   if label=='化验室' and side:count=3
   if '脱硫配套' in label:count=5 if side else 2
   if label=='取样间' and side:count=2
   if label=='输煤转接楼' and not side:count=2
   if label=='配电间' and side:count=2
   if label=='循环水泵房' and not side:count=8
   pitch=length/count
   tile(0,.026,h-.085,length+.1,.27,.17,'b1aba3')
   tile(0,-.024,h+.3,length+.05,.24,.62,wall)
   tile(0,-.016,h+.63,length+.12,.31,.09,'c2beb8')
   for j in range(count):
    mid=-length*.5+pitch*(j+.5);left=mid-pitch*.5
    # 引下线跟随间墙，分段管夹固定，末端接入接地测试盒
    if not side and not shared and j in (1,count-1) and j%4 and pitch>3:
     q=left-.12
     out=.198 if j%2==0 else .089
     rod(at(q,out,.064),at(q,out,h+.66),.013,zinc,12)
     rod(at(q,out,h+.66),at(q,-.13,h+.66),.013,zinc,12)
     for k1 in range(1,int(h*1.25)):
      tile(q,out*.5,k1*.8+.31,.061,out+.038,.029,zinc)
     tile(q,out*.5,.62,.182,out+.074,.248,dark)
     tile(q,out+.047,.62,.167,.023,.231,zinc)
     for f in S:
      rod(at(q+f*.067,out+.058,.62),at(q+f*.067,out+.067,.62),.009,steel,6)
    # 个别墙跨修复过水泥面层
    renew=weather.random()<.21 and not shaft
    if j%2==0:
     tile(left,.063,.5*h,.31,.17,h,wall)
     tile(left,.154,.5*h,.024,.008,h-.1,'ada69e')
    if (j+(2 if back else 0))%4==0 and not shared:
     u=left+.23
     tile(u,.158,.51*h,.15,.12,h*.996,zinc)
     tile(u,.148,h-.014,.37,.245,.29,'8d887d')
     tile(u,.153,h+.136,.413,.268,.052,steel)
     tile(u,.164,.82,.19,.166,1.24,'716f64')
     mark(u+.102,h-.15,.39,min(h*.4,2.7),old)
     mark(u+.088,1.85,.145,1.19,damp,.012)
     for k in range(1,int(h),2):tile(left+.23,.17,k,.191,.169,.068,al)
     tile(left+.23,.287,.4,.15,.32,.14,'8b8177')
    for k in range(n):
     z=high*k
     rng=Random(int((x+50)*45231+(y+74)*797.4+j*163+k*313+side*434+s*53))
     finish=patch if renew and (k==0 or pump) else wall
     door=(not shared and k==0 and ((front and ((j==count//2 and kind!='office' and not factory) or (factory and j in (0,2,4,6)))) or (back and j==0) or (side==1 and j==count//2 and not shaft and not factory) or (factory and back and j%3==1)))
     if side and label in ('化验室','取样间'):door=False
     unit='脱硫配套' in label
     if unit and side and s<0:door=k==0 and j==3 and label=='脱硫配套北楼'
     if label=='输煤转接楼' and front:door=False
     if not k:
      # 墙脚只到门垛，卷门与推拉门留出真正的通行净空
      clear=(3.98 if factory and j!=4 else 5.89 if factory else min(2.8,pitch*.79+.08)) if door else 0
      for f in S:
       u=mid+f*(pitch+clear)/4
       tile(u,.018,.47,(pitch-clear)*.5,.061,.46,skirt)
       tile(u,.032,.202,(pitch-clear)*.5,.105,.26,mat('混凝土 · 基脚','726c64',rough=.91))
     # 照片中配电长边的窗较高，转运塔的中间层封闭，保留外墙留缝
     solid=shared or (shaft and k in (1,n-2) and side==1) or (pump and side and k==0 and j%2==0) or (factory and side and j>0)
     if unit and side:
      solid=(j in (1,3) and (k==n-1 or s>0)) or (k==0 and j in (1,4))
     if side and label=='化验室' and s<0:solid=j!=1
     if side and label=='取样间':solid=False
     if side and label=='配电间' and s<0:
      solid=False
      door=j==0
     if label=='输煤转接楼' and front:solid=k in (1,2,3)
     if solid and not door:
      tile(mid,-.145,z+.5*high,pitch,.29,high,finish)
      if not shared and (pump or (shaft and side)) and (j+side+k)%3==0 and pitch>2.5:
       # 通风口防雨罩、叶片和旧封堵边框
       ht=z+high*.6
       tile(mid,.014,ht,1.72,.018,1.39,old)
       tile(mid,.052,ht,1.45,.092,1.16,dark)
       for i in range(9):tile(mid,.15,ht-.49+i*.122,1.39,.19,.046,zinc)
       tile(mid,.21,ht+.603,1.63,.497,.086,steel)
       mark(mid-.67,ht-.64,.33,.69,old,.032)
      if shaft:
       tile(mid,.007,z+.25,pitch,.012,.044,'b8b2ab')
      if factory:
       tile(mid,.13,high*.77,pitch,.24,.24,'c1bdb2')
      continue
     if door:
      a=min(pitch*.79,(5.82 if j==4 else 3.92) if factory else 2.72);b=min(high-.72,4.82 if factory else 3.37);base=.16
     elif unit:
      a,b=(.64,.75) if j==1 and side else (1.83,1.42 if k==1 else 2.12)
      base=high*.37
     elif factory:
      a=min(pitch*.62,3.79);b=2.87;base=1.64
     elif shaft:
      a=min(pitch*.4,1.25);b=1.71;base=1.57
     elif pump:
      a=min(pitch*.56,2.11);b=1.29 if n>1 else 1.66;base=min(high-b-.42,1.84 if n>1 else 2.05)
      if label=='配电间' and side and s<0:a,b,base=2.12,1.84,2.35
     else:
      a=min(pitch*.56,1.73);b=1.86;base=1.30
     for f in S:
      tile(mid+f*(pitch+a)*.25,-.145,z+.5*high,(pitch-a)*.5,.29,high,finish)
     trim(mid,-.145,z,a,.29,base,finish)
     trim(mid,-.145,z+base+b,a,.29,high-base-b,finish)
     zz=z+base+b/2
     if door:
      # 车间使用推拉大门，泵房为铝合金卷门。开门时的暗部与绿色防腐漆地面
      tile(mid,-.305,zz,a,.061,b,'201f20')
      tile(mid,-.25,.183,a,.44,.036,'516455')
      tile(mid,.26,.131,a+.18,.68,.156,mat('混凝土 · 防滑踏步','968f83',rough=.85))
      if factory:
       opens=.34 if front and j==4 else (.17 if back else 0)
       if opens:
        tile(mid,-.256,.83,a,.028,1.32,'2a594b')
       for f in S:
        q=mid+f*a*(.247+.5*opens)
        tile(q,.056,zz,a*.5,.104,b,'696e71' if opens else 'd2d1c8')
        skin(at,q,base,a*.495,b,mat('耐候漆 · 折板'+str(bool(opens)),'646462' if opens else 'bebfba',.28,.51,.16,.52),True)
        pull(at,q-f*a*.21)
       tile(mid,.22,base+b+.03,a*(1.46 if opens else 1.14),.43,.16,steel)
      else:
       gap=rng.choice([0,0,0,.32,1.22]) if back else 0
       tile(mid,-.153,zz+.5*gap,a,.097,b-gap,mat('耐候漆 · 卷帘'+str(n),'757976' if n>1 else '87888a',.45,.43,.2,.8))
       skin(at,mid,base+gap+.062,a-.086,b-gap-.064,mat('耐候漆 · 帘片','838381',.46,.39,.25,1.1))
       for f in S:
        tile(mid+f*(a-.09)*.5,-.062,zz,.086,.15,b,steel)
       tile(mid,-.077,base+gap+.032,a,.14,.064,'535452')
      cover=rng.choice([zinc,'bcbbb3','969791','b1aca4']) if not factory else 'c5c5be'
      tile(mid,.58,base+b+.19,a+.69,1.47,.148,cover)
      for i in range(1,int((a+.69)/.31)):
       tile(mid-(a+.69)*.5+i*.31,.62,base+b+.278,.032,1.33,.038,steel)
      for f in S:
       mark(mid+f*(a*.5+.22),base+b+.19,.41,rng.uniform(.77,1.76),old)
       mark(mid+f*(a*.5+.19),base+b+.17,.075,.64,damp,.018)
      tile(mid,1.285,base+b+.197,a+.73,.076,.207,steel)
      for f in S:
       rod(at(mid+f*a*.44,.016,min(high-.08,base+b+.96)),at(mid+f*a*.44,1.12,base+b+.21),.028,steel,6)
      from hardware import entry
      entry(tile,at,mid,a,b,base,pitch-a>1 and not (factory and opens),abs(round(x*13+y*17)+side*37+s*11+j),factory)
     else:
      # 分离上悬窗、明窗、纱扇和室内卷帘，不同房间反射及开合度各异
      tile(mid,.02,z+base-.045,a+.17,.21,.089,'b1ada7')
      tile(mid,.114,z+base-.072,a+.17,.025,.056,'88817b')
      if rng.random()<.39:
       f=rng.choice(S)
       mark(mid+f*a*.49,z+base-.066,.26,rng.uniform(.34,.92),old)
       mark(mid+f*a*.49,z+base-.066,.09,.33,damp,.013)
      for f in S:
       tile(mid+f*(a-.062)*.5,-.131,zz,.059,.103,b,'9c9e9b')
       tile(mid,-.131,zz+f*(b-.058)*.5,a,.11,.058,al)
      r=4 if factory else 3 if pump or shaft else 2
      blind=(label=='配电间' and (k+j)%3!=0) or (pump and not front and j%2==0) or (shaft and back)
      frame='565b60' if label in ('配电间','取样间') or shaft else '959896'
      if blind:
       tile(mid,-.193,zz,a-.086,.056,b-.1,'292c2f')
       for i in range(round((b-.14)/.116)):
        t=z+base+.084+i*.116
        tile(mid,-.091,t,a-.081,.149,.038,frame)
        tile(mid,-.013,t-.012,a-.075,.016,.041,'7c7d79')
       tile(mid,-.035,zz,.041,.11,b,frame)
      else:
       dz=b*.264 if not pump else b*.196
       h1=b*.5+dz-.094
       for pane in range(r):
        u=mid-a/2+a/r*(pane+.5);width=a/r-.057
        if k==0:
         # 胶条、下导轨泄水孔与执手
         for f in S:
          tile(u+f*(width*.5-.009),-.113,zz,.018,.021,b-.11,'242628')
          tile(u+f*width*.31,-.074,base+.03,.041,.019,.011,'363733')
         tile(u,-.077,base+.073,width,.038,.013,zinc)
         if pane==0:
          tile(u+width*.5,-.054,base+.42,.043,.028,.145,frame)
          rod(at(u+width*.5,-.027,base+.48),at(u+width*.5,-.027,base+.36),.012,zinc,12)
        slide=rng.uniform(.17,.45) if rng.random()<.22 and pane==0 and r==2 else 0
        tile(u,-.255,zz,width,.026,b-.1,'1c1e21')
        paint=rng.choice(glass)
        tile(u+slide*width*.5,-.178,zz+dz-h1*.5,width*(1-slide),.044,h1,paint)
        if slide:
         tile(u+width*(slide-.5),-.122,zz+dz-h1*.5,.048,.07,h1,frame)
        if r==2 and (rng.random()<.34 or (label=='化验室' and j in (2,3,4,8))):
         size=h1*rng.choice([.26,.57,.88,.94])
         color=rng.choice(['969792','82847b','b0aaa1','6f7b7d'])
         tile(u,-.148,zz+dz-size/2,width,.008,size,color)
         tile(u,-.133,zz+dz-size,width,.028,.038,frame)
        tile(u-a/(2*r),-.116,zz,.05,.09,b,frame)
        hh=b*.5-dz-.077
        top=zz+dz+.034+hh*.5
        tile(u,-.143,top,width,.034,hh,rng.choice(glass))
        if rng.random()<.27:
         # 上悬扇有倾角，侧边开口在斜视角下可见
         q=zz+b*.5-.053;t=zz+dz+.09
         pts=[at(u+f*width/2,o,v) for o,v,f in [(-.096,q,-1),(-.096,q,1),(.094,t,1),(.094,t,-1)]]
         mesh(pts,[(0,1,2,3)],paint)
         for i in range(3):rod(pts[i+1],pts[(i+2)%4],.025,frame,4)
       tile(mid,-.089,zz+dz,a,.104,.055,frame)
      if factory:
       tile(mid,.39,zz+b*.5+.18,a+.44,.91,.166,ivory)
       for f in S:
        tile(mid+a*.44*f,.171,zz+b*.5-.008,.061,.45,.25,steel)
      if not pump and not shaft and not factory and ((front and k==1 and label=='化验室' and j in (6,7,8,10,12)) or (back and rng.random()<.23)):
       # 外机，排水管，立面金属托架
       tile(mid+.13,.28,z+base-.52,1.03,.45,.63,'c7c2b7')
       t=mid+.034;hh=z+base-.524
       rod(at(t,.49,hh),at(t,.528,hh),.254,'53585b',16)
       rod(at(t,.52,hh),at(t,.551,hh),.065,'999a96',10)
       for kk in range(-4,5):tile(t,.547,hh+.05*kk,.498*(1-(kk*.193)**2)**.5,.027,.018,'a4a49e')
       tile(mid+.492,.526,hh+.14,.17,.04,.067,'414f61')
       for f in S:tile(mid+.13+.38*f,.27,z+base-.864,.044,.61,.052,steel)
       rod(at(mid+.62,.24,z+base-.66),at(mid+.91,.24,z+base-.66),.047,al)
       rod(at(mid+.91,.24,z+base-.66),at(mid+.91,.24,.19),.042,'918a7d')
     if factory:
      tile(mid,.13,high*.77,pitch,.24,.24,'c1bdb2')
      tile(mid,.05,high*.77+.26,pitch,.144,.27,'e7e2d6')
    if j%5==1 and not shaft and not shared:
     tile(mid+.92,.16,h-.68,.42,.28,.14,'aaa598')
   # 二次敷设的电缆有轻微垂度，在旧锚点间布设，端头下引至防雨箱
   trunk=(label=='化验室' and back) or (pump and h>5 and back) or (shaft and side and s<0)
   if trunk and length>7:
    line=high+.25 if n>1 else high-.8
    start=-length*.5+(.54 if not (label=='化验室' and front) else 6*pitch+.56)
    end=length*.5-.69
    sections=max(2,round((end-start)/2.64))
    for i in range(sections+1):
     u=start+(end-start)*i/sections
     tile(u,.173,line,.063,.367,.079,zinc)
     tile(u,.321,line+.088,.059,.057,.232,'706c68')
     if not i:continue
     span=(end-start)/sections
     for c in range(2):
      sag=weather.uniform(.064,.17)
      pts=[at(u-span*(1-t/4),.25+.065*c,line+.081+c*.066-sag*t*(4-t)*.25) for t in range(5)]
      for p,q in zip(pts,pts[1:]):rod(p,q,.033 if not c else .024,'514c47',6)
    for i in range(2):
     u=end-.092*i
     rod(at(end,.258+i*.065,line+.081+i*.066),at(u,.224,line-.15),.035,shade)
     rod(at(u,.224,line-.15),at(u,.224,2.23),.041,zinc)
    tile(end-.05,.186,1.91,.59,.38,.79,'757571')
    tile(end-.05,.39,1.91,.541,.057,.713,'a19e93')
    tile(end-.05,.235,2.32,.687,.521,.053,'535652')
    tile(end+.125,.429,1.94,.032,.059,.114,dark)
    mark(end-.28,1.54,.22,.84,damp)
    for dh in (2.55,3.88):
     tile(end-.05,.134,dh,.29,.291,.056,steel)
   # 楼板水平缝、墙基防潮层和靠墙积灰线
   for k in range(1,n):
    tile(0,.021,k*high,length,.055,.067,'a59f98')
    tile(0,.042,k*high+.073,length,.134,.097,'c6c3bd')
   if pump or shaft:
    tile(0,.04,h-.32,length,.06,.049,'aaa79f')
   if not shaft and not shared and back:
    # 配电管线仅设在山墙和背立面
    z=h-.58
    for ofs in (0,.12):
     rod(at(-length*.45,.17,z+ofs),at(length*.45,.17,z+ofs),.036,'737570',6)
    for k in range(count):
     tile((k+.5)*pitch-length*.5,.121,z+.056,.074,.221,.256,steel)
 B(x,y,h-.065,w,d,.25,cap)
 # 女儿墙内防水卷材、泛水板、收边和屋顶管线
 for s in S:
  B(x+s*(w/2-.21),y,h+.18,.16,d-.3,.27,'646364')
  B(x+s*(w/2-.42),y,h+.069,.58,d-.63,.016,'696461')
  B(x,y+s*(d/2-.42),h+.068,w-.73,.49,.015,'686260')
  B(x,y+s*(d/2-.21),h+.18,w-.3,.16,.27,'646364')
 for i in range(1,max(2,round(w/5.64))):
  B(x+w*(i/max(2,round(w/5.64))-.5),y,h+.071,.073,d-.3,.017,'555450')
 for i in range(1,max(2,round(d/6.41))):
  B(x,y+d*(i/max(2,round(d/6.41))-.5),h+.072,w-.4,.074,.017,'656059')
 for k in range(round(w*d/11)):
  u=x+R.uniform(-.43,.43)*w;v=y+R.uniform(-.42,.42)*d
  B(u,v,h+.08+k*.0001,R.uniform(.03,.28),R.uniform(.08,.41),.006,R.choice(['847e75','635f5d','a09d98']))
 for j in range(max(1,int(w/7))):
  u=x-w/2+1.96+6.91*j
  cyl((u,y+d*.5-.31,h+.76),.026,1.44,al,6)
  if j%2==0:
   cyl((u,y+d*.5-.78,h+.41),.117,.72,steel,8)
   cyl((u,y+d*.5-.78,h+.81),.16,.11,'aeaca8',10)
 if deck:
  for i in range(1+int(w/23)):
   u=x+w*.33-i*3.25;v=y+d*.26
   B(u,v,h+.66,1.64,2.76,1.19,'aeaba5')
   for f in S:
    fan(u,v+.671*f,h+1.3,.584)
    for k in range(8):B(u+.826*f,v,h+.26+.113*k,.028,2.56,.054,shade)
   for f in S:rod((u+.268*f,v-1.3,h+.46),(u+.268*f,y-d*.5+.31,h+.46),.088,steel)
 return h
shade='5b5b5a'
def transfer(x1,y1,h1,x2,y2,h2):
 group('运输 · 分段式输煤廊桥')
 length=hypot(x2-x1,y2-y1);a=atan2(y2-y1,x2-x1)
 def p(f,o,z):
  return (x1+(x2-x1)*f-sin(a)*o,y1+(y2-y1)*f+cos(a)*o,h1+(h2-h1)*f+z)
 def panel(t0,t1,q1,z1,q2,z2,c):
  pts=[p(t0,q1,z1),p(t1,q1,z1),p(t1,q2,z2),p(t0,q2,z2)]
  mesh(pts,[(0,1,2,3)],c)
 roof=mat('输煤廊浅色聚酯漆','dbd6d2',.14,.49,.16)
 plates=mat('输送机海蓝彩钢','008ccc',.08,.48,.18,.59)
 count=round(length/2.49)
 for s in S:
  panel(0,1,0,2.34,s*3.08,2.02,roof)
  panel(0,1,s*2.9,2.05,s*2.9,-1.94,plates)
  for q,z,r,c in [(3.04,2,.091,al),(2.87,-1.93,.149,shade),(2.81,-2.17,.116,steel),(.09,2.36,.124,ivory)]:
   rod(p(0,s*q,z),p(1,s*q,z),r,c,5)
  for j in range(count):
   t=(j+.5)/count
   for m in [-1,1]:
    box(p(t,s*2.94,.12),(1.33,.12,.92),'7794a5',rot=a)
    box(p(t+m*.284/length,s*3.018,.12),(.49,.049,.67),'2d3f4a',rot=a)
   rod(p(j/count,s*2.914,-1.83),p(j/count,s*2.914,2.01),.039,'16608c',4)
   rod(p(j/count,0,2.37),p(j/count,s*3.08,2.043),.023,'c9c8c4',4)
  for i in range(1,round(length/.35)):
   rod(p(i/(length/.35),s*2.91,1.99),p(i/(length/.35),s*2.91,-1.79),.016,'248eb5',5)
  for f in [.54]:
   q=p(f,s*2.68,-2.15)
   B(q[0],q[1],q[2]/2,.44,.44,q[2],ivory,a)
   rod(p(f,s*2.68,-6),p(f,-s*2.68,-2.21),.13,al,4)
   rod(p(f,s*2.68,-2.17),p(f,-s*2.68,-2.17),.21,'9f9792',4)
 panel(0,1,-2.83,-2.01,2.83,-2.01,shade)
def workshop():
 # 东西向的水处理车间，两条冷却水干管通向天面机组
 h=block('化水车间',33.5,174,75,25,1,'mill',10.85,'dbdad6','806864',False)
 block('西端气闸',-8,174,7.94,24.95,1,'pump',8.69,'cfc9c0','876f6b',False)
 group('化水车间 · 冷却水机组与检修道')
 for x in (-2.5,20,41,67):
  B(x,174,h+.16,.43,24,.19,'aaa6a1')
 for k in range(3):
  v=167+k*6.52
  B(59,v,h+.27,7.18,5.89,.34,steel)
  B(59,v,h+2.41,6.02,5.54,4.05,'acaaa4')
  for s in S:
   for j in range(10):B(59+s*3.05,v,h+.89+j*.28,.09,5.19,.148,shade)
   fan(59,v+s*1.3,h+4.46,1.16)
  for u in (54.6,55.16):
   rod((u,v,h+.53),(u,v,h+3.44),.23,'75736d')
   rod((u,v,h+3.44),(59,v,h+3.44),.23,'6a6a64')
 for v in (173.53,174.47):
  rod((9,v,h+.52),(55,v,h+.52),.33,'35373a',16)
  for k in range(10):
   B(9+4.78*k,v,h+.19,.39,1.1,.36,'bcb7b1')
  cyl((9,v,h+.26),.48,.6,al)
 block('化验室',14.55,142,56,17,2,'office',5.4,'e1e0da','797876',False)
 h=block('取样间',-3.45,120.45,20,13.1,2,'pump',4.92,'e0ddd6','747474',False)
 vent(-8,119.9,h,.99)
 # 38、48 两帧交会，白墙长房两端和泵房天窗均沿东西轴展开
 block('配电间',105.25,139,45,11.9,1,'pump',9.98,'deded9','807d75',False)
 block('循环水泵房',111.4,173.5,49.4,8.61,1,'pump',9.48,'e1dfd8','807d7b',False)
 for j in S:
  B(82.687,139+j*2.975,6.35,.146,2.46,1.27,'303435')
  for k in range(-1,2):B(82.592,139+j*2.975+k*.62,6.35,.062,.055,1.27,steel)
 B(82.07,136.02,4.38,1.62,4.2,.23,'aeafa9')
 for i in range(5):vent(90.4+7.38*i,139,9.98,.83)
 # 48 号可辨认的四个风机，位于第二长房北面
 B(112,190,4.13,28,7.6,8.25,'b2afa4')
 B(112,190,8.36,28.2,7.76,.27,'bdb7ab')
 B(112,186.15,4.93,27,.11,2.22,'363536')
 for i in range(4):
  fan(101.5+7*i,190,8.58,2.47)
  for t in S:B(101.5+7*i+t*3.29,186.07,4.91,.37,.31,2.26,steel)
 block('管廊值班间',36,121,5.2,4.36,1,'pump',3.5,'e1dcd5','655f5a',False)
 group('设备小院 · 变压器围墙和雨棚')
 for x,y,w,d in [(24.6,116.2,30.2,.24),(50.5,116.2,16,.24),(9.8,122,.24,11.89),(58.42,124,.25,15.63),(25,127.76,30.54,.24),(50.94,131.5,15.17,.24)]:
  B(x,y,1.59,w,d,3.21,mat('抹灰 · 院墙','d2cfc4',rough=.88,weather=.31,scale=.76))
  B(x,y,.29,w+.057,d+.057,.58,mat('抹灰 · 围墙墙基','a59f8f',rough=.94,weather=.37,scale=.58))
  B(x,y,3.24,w+.19,d+.19,.21,'b8b4aa')
 for x,y,w,d in [(19.1,123,15,5.3),(54.4,124,6.54,13.82)]:
  B(x,y,3.12,w,d,.195,'1388b0')
  for k in range(round(w/.19)):
   B(x-w*.5+.19*k,y,3.223,.042,d,.027,'36a0c0')
  for s in S:
   for t in S:B(x+(w*.5-.15)*s,y+(d*.5-.25)*t,1.57,.172,.18,3.1,steel)
  for k in range(-1,2):
   B(x+k*(w>d)*4,y+k*(d>w)*4,1.03,2.5,2.5,2.08,'7c8280')
 for i in range(14):
  if i==8 or i==9:continue
  B(10+i*3.7,116.05,1.56,.29,.35,3.12,'c2c1b8')
 for j in range(6):
  x=-18.05+R.uniform(0,1.45);y=121+j*12
  tree(x,y,R.uniform(2.8,4.8),j)
def build():
 workshop()
 # 三座小跨工作间和两座过路转运塔
 # 53、64 两机位量得相邻屋檐为 16.59 与 21.58 米
 block('脱硫配套南楼',-22.58,20.83,10.94,20,3,'office',5.33,'e8e6e1','767170',False)
 block('脱硫配套北楼',-22.55,44.24,10.65,26.56,4,'office',5.23,'e5e2dc','797672',False)
 group('脱硫配套 · 低屋面开敞蓝棚')
 B(-22.36,22.97,20.89,4.55,6.57,.17,'188fc0')
 for i in S:
  for j in S:
   B(-22.36+2.15*i,22.97+3.13*j,18.45,.113,.122,4.86,steel)
  B(-22.36+2.15*i,22.97,17.12,.139,6.36,.18,steel)
  B(-22.36+2.15*i,22.97,20.71,.152,6.36,.26,al)
 for z in (17.43,17.95):B(-22.36,19.87,z,4.34,.083,.076,'af863e')
 for j in range(9):B(-24.51+j*.54,19.87,17.56,.046,.076,1.02,steel)
 vent(-18.96,27.1,15.99,.62)
 # 58、82 收幅过路廊桥下的低檐白房，车辆卷门朝向罐侧
 B(-12.05,84.35,3.35,13.41,9.18,6.7,mat('抹灰 · 廊下用房','e3ded3',rough=.84,weather=.19))
 B(-12.05,84.35,6.71,13.55,9.3,.23,'87857e')
 B(-9.47,79.73,1.87,4.3,.11,3.74,'75716d')
 B(-9.47,79.51,3.88,4.59,.63,.24,steel)
 for j in range(15):B(-9.47,79.659,.17+j*.23,4.28,.041,.038,shade)
 B(-16.92,79.71,1.96,1.97,.144,1.26,dark)
 B(-16.92,79.62,1.96,.091,.057,1.25,steel)
 block('转运楼',9,84,12.7,12.8,5,'shaft',4.72,'dad8d4','757070',False)
 block('输煤转接楼',37.2,84,9,10.9,5,'shaft',4.25,'ebe9e5','868282',False)
 # 转接楼正面两列高窗下可见的连续落线
 for j in S:
  for i in S:
   u=37.2+j*2.25+.17*i
   rod((u,78.45,3.31),(u,78.45,18.61),.046,'777980',6)
 transfer(-42,81.4,8.9,6.6,84,18.52)
 transfer(11.5,84,14.6,37.2,84,16.5)
 group('转运楼 · 天面接闪带与通讯箱')
 for x,y in [(5,80),(12,88)]:
  for j in range(3):
   a=2*pi*j/3
   rod((x+.91*cos(a),y+.91*sin(a),23.7),(x,y,30.55),.062,'555b62',6)
   rod((x+3*cos(a),y+3*sin(a),23.7),(x,y,28.65),.018,'5f5855',5)
  cyl((x,y,27.75),.061,8.45,'747477',6)
 B(6.5,86,24.27,2,1.09,1.03,ivory)
 for u,v,w,d,h in [(22.5,53.7,22.1,11.1,6.38)]:
  block('风机值班室 %d'%round(v),u,v,w,d,1,'pump',h,'c7c2bd','777370',False)
