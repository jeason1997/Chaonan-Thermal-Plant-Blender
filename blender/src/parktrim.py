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

def surveyed_north():
    """北区。坐标为 CN_38/48/53/58/64/69 多视角交会的屋顶西南角。
    可见外轮廓优先；遮挡面的进深、内院与远楼简化。
    """
    from geo import mesh,group,mat
    wall=mat('抹灰 · 北区暖白','ddd8d0',weather=.23,scale=.39)
    ash=mat('抹灰 · 侧墙深灰','888583',weather=.29,scale=.25)
    concrete=mat('屋面水泥 · 厂办平顶','b7ada4',weather=.3,scale=.38)
    roof=mat('屋面水泥 · 北区深色屋顶','4c4c52',weather=.16,scale=.27)
    glass=mat('背漆玻璃 · 印染园区横窗','484849',rough=.36,metal=.16)
    pale=mat('背漆玻璃 · 北园浅窗','848384',rough=.44,metal=.12)
    mid=mat('背漆玻璃 · 北园灰窗','66676c',rough=.36,metal=.2)
    shade=mat('背漆玻璃 · 北园背阴','535156',rough=.31,metal=.22)
    trim=mat('抹灰 · 窗肋与女儿墙','e3ded4',weather=.12,scale=.29)
    # 玻璃为独立竖向面。窗套、勒脚、层间背板和女儿墙不参加夜间亮窗。
    alloy=mat('北区 · 灰铝合金窗框','848583',metal=.4,rough=.49,weather=.19,scale=1.1)
    satin=mat('北区 · 浅色铝合金窗框','b6b6b3',metal=.32,rough=.42,weather=.14,scale=1.1)
    gasket=mat('北区 · 密封压边','414344',metal=.06,rough=.72,weather=.13)
    reveal=mat('北区 · 窗洞侧边','b1aca6',rough=.83,weather=.24)
    spandrel=mat('北区 · 深灰幕墙背板','56575a',metal=.19,rough=.56,weather=.21)
    flashing=mat('北区 · 深灰泛水板','676769',metal=.26,rough=.47,weather=.27)
    def b(x,y,z,w,d,h,c):
        box((x,y,z),(w,d,h),c)
    def quad(a,b,c,d,m):
        mesh([a,b,c,d],[(0,1,2,3)],m)
    def opening(x,y,z,w,h,nx,ny,c,depth=.215,level=2,cols=None):
        # 法线沿街，窗台稍向室外倾斜。深度由墙面向内量至玻璃面。
        def p(u,v,r):
            return x-ny*u+nx*r,y+nx*u+ny*r,z+v
        def loop(W,H,r):
            return [p(k*W,t*H,r) for k,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
        def band(a,b,m):
            mesh(a+b,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
        a=w/2;t=h/2
        f=min(.068,t*.135)
        if level:
            band(loop(a,t,0),loop(a-.021,t-.024,-depth+.053),reveal)
            band(loop(a-.021,t-.024,-depth+.053),loop(a-f,t-f,-depth),alloy if level<2 else satin)
        else:
            band(loop(a,t,0),loop(a-f,t-f,-depth),reveal)
        a-=f;t-=f
        if cols is None:
            cols=max(1,round(w/(1.39 if level==2 else 1.66))) if level else 1
        pitch=2*a/cols
        for i in range(cols):
            lo=-a+pitch*i
            hi=lo+pitch
            if i:
                # 三面料条在侧视时仍有端面阴影，远楼保留立面与断开的玻璃
                q=lo-.034;r=lo+.034
                quad(p(q,-t,-depth+.052),p(r,-t,-depth+.052),p(r,t,-depth+.052),p(q,t,-depth+.052),alloy)
                if level==2:
                    for j,s in ((q,-1),(r,1)):
                        vs=[p(j,-t,-depth),p(j,t,-depth),p(j,t,-depth+.052),p(j,-t,-depth+.052)]
                        mesh(vs,[(0,1,2,3)[::s]],gasket)
                lo=r
            if i<cols-1:hi-=.034
            if h>4.2:
                for bottom,top in ((-t,.126),(.223,t)):
                    quad(p(lo,bottom,-depth),p(hi,bottom,-depth),p(hi,top,-depth),p(lo,top,-depth),c)
                quad(p(lo,.126,-depth+.024),p(hi,.126,-depth+.024),p(hi,.223,-depth+.024),p(lo,.223,-depth+.024),alloy)
            else:
                quad(p(lo,-t,-depth),p(hi,-t,-depth),p(hi,t,-depth),p(lo,t,-depth),c)
        if level==2:
            # 飘窗滴水条和上悬气窗的水平料
            quad(p(-a,-h/2-.08,.087),p(a,-h/2-.08,.087),p(a,-h/2-.02,.087),p(-a,-h/2-.02,.087),alloy)
            quad(p(-a,-h/2-.02,.087),p(a,-h/2-.02,.087),p(a,-h/2,0),p(-a,-h/2,0),satin)
            if h>1.75:
                quad(p(-a,t-.54,-depth+.061),p(a,t-.54,-depth+.061),p(a,t-.468,-depth+.061),p(-a,t-.468,-depth+.061),satin)
    def ribbon(x,y,z,w,d,h,c,cols=None):
        # 原有幕墙带外边界不动，向墙背退入，竖梃在楼层处断开
        r=min(.165,d*.64)
        opening(x,y-d*.5,z,w,h,0,-1,c,r,2,cols)
        for s in S:
            b(x+s*w*.5,y,z,.084,d+.022,h+.094,alloy)
            b(x,y,z+h*.5*s,w+.084,d+.024,.078,alloy)
    heights={}
    def block(x,y,w,d,h,top=concrete):
        heights[x,y]=h
        # 内衬退至洞口背后，外圈窗间墙和过梁在 bays 按开间砌筑。
        b(x+w/2,y+d/2,h/2-.54,w-.72,d-.72,h-.42,wall)
        b(x+w/2,y+d/2,h-.76,w,d,.38,top)
        for u in (x+.21,x+w-.21):b(u,y+d/2,h-.36,.42,d,.72,wall)
        for v in (y+.23,y+d-.23):b(x+w/2,v,h-.36,w-.84,.46,.72,wall)
        if y<660:
            for s in S:
                b(x+w/2,y+d/2+s*(d/2-.21),h+.018,w+.15,.56,.086,satin)
                b(x+w/2+s*(w/2-.21),y+d/2,h+.018,.56,d-.62,.086,satin)
                b(x+w/2,y+d/2+s*(d/2-.59),h-.48,w-.92,.28,.2,flashing)
    def bays(x,y,w,d,h,n,m,a,frac=.6,high=.52,panes=None):
        full=heights[x,y]
        for side,count,span in ((0,m,w),(1,a,d)):
            for sign in S:
                nx,ny=(sign,0) if side else (0,sign)
                def p(u,z,q=0.):
                    return (x+w*.5+nx*(w*.5+q)-ny*(u-span*.5),
                            y+d*.5+ny*(d*.5+q)+nx*(u-span*.5),z)
                def strip(left,right,lo,hi,c=wall):
                    quad(p(left,lo),p(right,lo),p(right,hi),p(left,hi),c)
                if w==29 and y==372 and side==0:continue
                if not count:
                    strip(0,span,-.75,full-.95)
                    continue
                step=span/count
                pitch=(h-1)/n
                lo=-.75
                palette=panes or (glass,shade,mid,shade)
                level=2 if y<460 and sign<0 else 1 if y<=660 and sign<0 else 0
                for j in range(n):
                    z=pitch*(j+.56)
                    q=pitch*high*.5
                    t=step*frac*.5
                    strip(0,span,lo,z-q)
                    lo=z+q
                    for i in range(count):
                        u=step*(i+.5)
                        strip(0 if not i else u-step+t,u-t,z-q,z+q)
                        hue=palette[(i//2+int(y)+side+(j*7+i*j)//4)%len(palette)]
                        X,Y,Z=p(u,z)
                        # 避开首排连体厂房的共墙和深色屋檐下的外挑高窗
                        joined=(not side and x==243 and ((y==333 and sign>0) or (y==434 and sign<0))
                                and (X<272 or X>381))
                        masked=(x==108 and y==299 and not side and sign==-1 and j==n-1 and 115.5<X<195.5)
                        if joined or masked:strip(u-t,u+t,z-q,z+q)
                        else:opening(X,Y,Z,2*t,2*q,nx,ny,hue,.23 if level else .145,level)
                    strip(span-step*.5+t,span,z-q,z+q)
                strip(0,span,lo,full-.95)
                if y<645:
                    X,Y,Z=p(span*.5,.34,.023)
                    b(X,Y,Z,.092 if side else span,span if side else .092,.68,ash)
                    for j in range(1,n):
                        X,Y,Z=p(span*.5,pitch*j,.038)
                        b(X,Y,Z,.13 if side else span,span if side else .13,.065,reveal)


    def rails(x,y,z,dx,dy):
        # 检修平台的踢脚、扶手和两端立柱
        n=max(1,round((abs(dx)+abs(dy))/1.84))
        for j in range(n+1):
            b(x+dx*j/n,y+dy*j/n,z+.556,.063,.063,1.11,alloy)
        for i,t,c in ((.084,.149,flashing),(.52,.042,alloy),(1.09,.061,satin)):
            b(x+dx/2,y+dy/2,z+i,abs(dx)+.068,abs(dy)+.068,t,c)
    def duct(x,y,z,h,r):
        # 风帽与圈箍
        cyl((x,y,z+h/2),r,h,satin,14)
        for a in (.1,.84,.95):
            cyl((x,y,z+h*a),r+.063,.094,alloy,14)
        cyl((x,y,z+h+.021),r*.93,.048,gasket,14)
    def ledge(x,y,z,w,d):
        # 上人屋面分缝、边带与泛水，各楼尺寸不同
        for j in S:
            b(x+(w*.5-.34)*j,y,z+.016,.396,d-.48,.046,'938d88')
            b(x,y+(d*.5-.34)*j,z+.018,w-.48,.396,.047,'938d88')
        for m in range(1,round(w/6.3)):
            b(x-w/2+w*m/round(w/6.3),y,z+.009,.049,d-.95,.025,'928f8b')
        for m in range(1,round(d/6.4)):
            b(x,y-d/2+d*m/round(d/6.4),z+.013,w-.95,.044,.026,'928f8b')
    def grille(x,y,z,w,h,side=False):
        # 不透光的设备百叶，金属片前沿与后壁分开
        b(x,y,z,.124 if side else w,w if side else .124,h,gasket)
        n=max(4,round(h/.203))
        for k in range(n):
            b(x-.095*side,y-.095*(not side),z+h*((k+.5)/n-.5),
              .182 if side else w,w if side else .182,.086,alloy)

    group('北区 · 前排转角窗带')
    # 前排厂办。两端转角连续，西侧五层细横带，南面三组复合窗。
    def curve(z,h,c,e=0):
        pts=[]
        for x,y,k in ((94,254,2),(170,254,3),(170,286,0),(94,286,1)):
            for i in range(10):
                a=(k+i/9)*pi/2
                pts.append((x+(7+e)*cos(a),y+(7+e)*sin(a)))
        n=len(pts)
        vs=[(x,y,t) for t in (z,z+h) for x,y in pts]
        fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        fs.extend([tuple(range(n))[::-1],tuple(range(n,n*2))])
        mesh(vs,fs,c)
    curve(-.42,5.8,spandrel)
    curve(.08,.31,flashing,.096)
    curve(5.08,.29,reveal,.133)
    curve(5.38,22.72,wall)
    curve(28.1,.34,concrete)
    curve(28.44,.56,wall)
    b(132,270,29,78,43,.15,concrete)
    ledge(132,270,29.075,77.36,42.1)
    # 弧面只保留立面玻璃，取消原来贯穿楼体的整层玻璃顶面和底面
    outline=[]
    for X,Y,k in ((94,254,2),(170,254,3),(170,286,0),(94,286,1)):
        for i in range(10):
            a=(k+i/9)*pi/2
            outline.append((X+7.155*cos(a),Y+7.155*sin(a)))
    for j,z in enumerate((8.4,12.4,16.4,20.4,24.4,27.6)):
        for i,((a,b0),(u,v)) in enumerate(zip(outline,outline[1:]+outline[:1])):
            if i==9:continue
            width=((u-a)**2+(v-b0)**2)**.5
            nx=(v-b0)/width;ny=(a-u)/width
            opening((a+u)/2,(b0+v)/2,z+.365,width,.73,nx,ny,glass if (j+i)%5 else shade,.091,1)
            if i%10!=9:
                b(a,b0,z+.36,.056,.056,.78,alloy)
        curve(z-.058,.055,alloy,.171)
        curve(z+.731,.089,trim,.174)
    b(133.5,247,16.72,79,.34,22.68,wall)
    for i in range(7):
        u=100.7+i*9.43
        for j in range(3):
            z=8.6+6.48*j
            for a in (-1.26,0,1.26):
                ribbon(u,246.74,z+a,7.83,.21,.87,(glass,shade,glass)[j],4)
            b(u,246.54,z-1.82,8.02,.53,.156,trim)
            if i==5:
                # 南面右侧几跨窗列的三段外挑薄檐
                for dh in (-1.26,0,1.26):
                    b(u+1.1,246.26,z+dh+.493,6.21,.94,.133,trim)
                    b(u+1.1,245.816,z+dh+.425,6.24,.064,.075,satin)
            for offset in (-3.99,3.99):b(u+offset,246.51,z,.128,.61,3.79,trim)
    b(159,246.48,16.8,4.96,.38,20.82,'b2a58b')
    for z in (6.44,12.77,19.33,25.68):
        b(159,246.223,z,5.11,.241,.29,trim)
    for v in (254,262.5,271.2,279.5,286.1):
        b(86.961,v,2.61,.153,.138,5.12,alloy)
    for u in (111,141,163):
        b(u,246.88,28.23,.31,.48,1.14,trim)
    ribbon(130,246.96,3.34,57,.38,3.64,glass,36)
    b(130,246.78,.72,57,.61,1.44,spandrel)
    b(139,245.99,5.37,58,2.8,.42,trim)
    for u in (123.5,141.5):
        ribbon(u,246.33,2.17,4.22,.41,4.31,shade,4)
        for i in range(3):b(u,245.5-i*.38,.24-i*.09,5.07,.42,.19,'87827b')
        for s in S:b(u+.19*s,246.04,1.46,.067,.119,.95,alloy)
    for u in (119,128,137,146,155,164):
        b(u,246.2,2.6,1.06,1.18,5.74,wall)
    for z in range(7,27,3):ribbon(167.6,246.61,z,9,.19,1.02,mid)
    b(153,246.4,17.36,1.33,.37,21.24,trim)
    b(123,246.61,27.3,58,.52,.52,trim)
    for u in (103,155):
        b(u,272,29.76,17,16,1.45,wall)
        b(u,272,30.51,17.44,16.44,.32,concrete)
        ledge(u,272,30.67,17.36,16.37)
        for s in S:
            grille(u-8.516,272+s*4.15,29.83,6.63,.709,True)
            b(u,272+s*8.19,30.676,17.55,.211,.231,trim)
            b(u+8.71*s,272,30.676,.188,16.44,.225,trim)
        for j in range(4):b(u-7.8+j*5.2,280.16,29.81,.29,.38,1.38,wall)
        ribbon(u,263.94,29.91,15.42,.33,.72,mid,10)
        for off in (-7,-3.5,0,3.5,7):b(u+off,263.7,29.75,.27,.32,1.56,wall)
    for v in (249,291):
        b(132,v,29.49,78,.47,.93,trim)
        for u in range(95,170,7):b(u,v-.38,29.37,.68,.34,1.02,trim)
    for u in (89,175):
        b(u,270,29.44,.36,42,.94,trim)
        b(u,270,29.95,.52,42.3,.081,satin)
    for v in (249,291):
        b(132,v,29.99,78.94,.61,.094,satin)
        for u in (105,131,157):b(u,v-.31,29.51,.086,.11,.84,reveal)
    for v in (253.8,257.2):
        b(132,v,29.48,58,.14,.16,alloy)
        for u in range(103,163,5):b(u,v,29.25,.54,.44,.36,reveal)
    for u in (154,157,160):
        duct(u,283.67,29.08,1.42,.259)
        rod((u,283.67,29.75),(u,280.13,29.75),.198,satin,8)

    group('北区 · 灰色车间和输送廊')
    block(31,320,59,76,29.7,roof)
    bays(31,320,59,76,29,5,8,13,.59,.28,(glass,mid,shade,glass))
    for x in (34.78,86):
        b(x,319.9,14.55,9.35,.5,29.57,ash)
        for j in range(6):ribbon(x,319.58,2.96+4.56*j,3.65,.18,.88,glass)
    for y in (326,357,388):b(30.79,y,14.68,.48,12,29.8,ash)
    for x in (50,67):
        b(x,319.85,14.58,4.6,.48,29.67,wall)
        for j in range(4):b(x,319.54,8.38+j*5.36,4.49,.17,3.93,'96928d')
    for x in (45,73):
        for j in range(22):b(x,325+j*1.57,29.59,24,1.48,.46,'454751')
    b(62,378,30.83,31,10,3.94,'aca7a3')
    b(62,378,32.89,32,11,.32,roof)
    for u in (36,53,67,82):
        b(u,319.28,27.15,5.53,1.21,1.16,wall)
        ribbon(u,318.68,27.15,5.16,.25,.75,mid)
        b(u,387,31.29,4,4,4.83,'96918f')
        cyl((u,387,34.19),1.3,1.24,'535157',8)
    b(60,319.74,4.93,56,.34,1.07,flashing)
    for x in (35,86):
        b(x,319.49,28.61,9.66,.76,.166,flashing)
        for s in S:b(x+s*4.48,319.52,14.69,.18,.46,29.33,reveal)
    # 斜廊的咬缝、封头、侧面连接板
    for j in range(1,18):
        x=29+37*j/18
        z=4.52+19.72*j/18
        rod((x-.39,314.97,z+.251),(x-.39,318.87,z+.251),.046,satin,5)
        rod((x-.44,314.91,z+.236),(x+.43,314.91,z-1.49),.065,alloy,4)
    for x in (50,67):
        for j in range(4):
            grille(x,319.391,8.38+j*5.36,4.09,3.28)
    for y in (326,357,388):
        for i in S:
            cyl((30.35,y+5.75*i,14.7),.128,29.4,alloy,8)
            for z in range(1,29,4):b(30.41,y+i*5.75,z,.4,.34,.096,steel)
    for x in (45,73):
        for i in range(37):b(x+(i-18)*.65,341.49,29.852,.063,34.5,.069,'585c67')
        for s in S:b(x+s*11.97,341.49,29.79,.19,34.54,.22,flashing)
    for x in (36,53,67,82):
        b(x,387,33.75,4.16,4.21,.204,satin)
        grille(x,384.95,31.79,3.51,2.56)
        rod((x,385,30.48),(x,382,30.48),.49,satin,8)
    for u in (0,1.79):
        rod((29,316+u,3.84),(66,316+u,23.56),1.2,'aaa6a3',4)
    rod((29,316.88,4.52),(66,316.88,24.24),.88,'d7d3cd',4)
    b(66,317.91,23.06,4.55,4.6,3.27,'999393')
    for y,d,h in ((313,47,25),(382,73,27)):
        block(-16,y,14,d,h)
        bays(-16,y,14,d,h,6,2,round(d/4),.42,.4,(mid,mid,pale,shade))
        for t in range(3,d-1,12):b(-16.4,y+t,h*.49,.88,1.41,h,wall)
        b(-10,y+d*.64,h+1.8,11,16,4,concrete)
        b(-10,y+d*.64,h+4.02,11.7,16.6,.53,'7c7774')
        b(-8,y-.11,h*.49,2.6,.84,h,ash)
        for j in range(1,6):
            # 窄楼临内院一面的外挑检修阳台，雨水管贴端墙落地
            v=y+d*.42
            z=j*(h-1)/6
            b(-1.19,v,z,1.67,7.32,.27,concrete)
            rails(-.39,v-3.6,z+.13,0,7.2)
            for t in S:rails(-1.98,v+3.6*t,z+.13,1.59,0)
        cyl((-.46,v+3.57,h*.5),.102,h,alloy,10)
        for z in range(3,24,4):b(-6.17,y-.19,z,5.08,.25,2.72,ash)

    group('北区 · 深色长屋面')
    block(108,299,95,217,38.3,roof)
    bays(108,299,95,217,37.9,8,21,47,.85,.392,(mid,pale,pale,mid))
    for v in (320,382,447,502):
        b(107.43,v,18.98,1.22,6.3,38.5,wall)
    for u in (141,183):
        b(u,298.49,18.98,2.64,1.17,38.61,wall)
    # 长屋面按原片两组排风机位置分段。彩钢板咬合棱、拼接缝和檐口各自成面
    plate=mat('印染车间 · 低光泽彩钢板','494d58',metal=.25,rough=.54,weather=.113,scale=.22)
    fold=mat('印染车间 · 锁边','545863',metal=.32,rough=.398,weather=.139,scale=.38)
    b(155.5,407.5,38.28,95.93,217.83,.42,plate)
    for i in range(147):
        b(108.05+i*.65,407.5,38.519,.063,217.45,.078,fold)
    for i in range(18):
        v=299.2+12.76*i
        b(155.5,v,38.53,95.84,.138,.094,fold)
        if i in (4,9,14):b(155.5,v,38.577,95.92,.488,.158,plate)
    for s in S:
        u=155.5+s*47.96
        b(u,407.5,38.16,.28,218.13,.72,plate)
        b(u,407.5,38.48,.38,218.23,.149,fold)
        b(155.5,407.5+108.91*s,38.12,95.96,.31,.81,plate)
        b(155.5,407.5+108.91*s,38.49,96.22,.44,.13,fold)
    # 三层顶部横窗的外挑窗楣、檐下暗缝和竖向雨水管
    for i in range(3):
        b(155.5,298.38,36.84+i*.26,94.46,.24,.181,spandrel)
    for u in range(117,199,12):
        b(u,298.18,37.28,.233,.51,1.22,trim)
    for z in (29.12,33.72):
        b(155.5,298.76,z,94.44,.61,.24,trim)
        b(155.5,298.43,z-.096,94.46,.08,.109,satin)
    for v in (320,382,447,502):
        for s in S:
            u=v+s*3.035
            cyl((105.29,u,23.1),.184,29.51,satin,8)
            for z in range(9,38,3):b(105.29,u,z,.506,.491,.11,alloy)
            rod((105.28,u,37.79),(107.91,u,37.79),.184,satin,8)
        for j in range(6):
            z=8.2+j*4.59
            grille(105.37,v,z,2.26,1.15,True)
        b(105.32,v,37.88,.46,6.62,.19,satin)
        for i in (0,1):
            z=8.01+i*13.69
            b(104.69,v,z,1.48,6.31,.235,alloy)
            rails(104.01,v-3.1,z+.114,0,6.2)
            for t in S:rails(104.01,v+t*3.1,z+.114,1.34,0)
    for v in (351,415,475):
        b(107.76,v,36.98,.62,49.42,.24,satin)
        b(107.81,v,31.62,.45,49.42,.151,alloy)
        b(107.73,v,13.77,.53,49.42,.43,trim)
    b(155.5,298.61,35.46,80.8,.81,2.37,spandrel)
    ribbon(155.5,298.18,35.46,80,.4,2.15,pale,40)
    for u in range(116,196,4):b(u,297.83,35.46,.36,.42,2.3,wall)
    for v in (320,382,447,502):
        b(106.51,v,22.9,2.18,6.45,30.79,wall)
        b(106.5,v,38.34,3.4,7.1,.67,roof)
    for u in (130,132,167,169):
        cyl((u,297.97,29.9),.41,15.5,'b3aea4',8)
        rod((u,297.97,37.7),(u,300,37.7),.41,steel)
    for v in (337,404):
        b(154,v,39.05,16,9,1.14,'7e7b7b')
        for i in S:
            b(154,v+i*4.82,38.624,17.2,.79,.147,flashing)
            b(154+i*8.24,v,38.625,.62,9.83,.147,flashing)
            b(154,v+i*4.43,39.5,16.11,.21,.28,alloy)
        for u in (146.75,161.43):duct(u,v+2.59,39.62,3.28,.29)
        rails(146.2,v+4.37,39.61,15.59,0)
        for u in (150,158):
            b(u,v,40.36,3.36,4.6,2.24,steel)
            cyl((u+2.8,v,41.41),.89,6.33,'b5b4ae',10)
            rod((u,v,41.73),(u+2.8,v,42.56),.8,'a6a8a8',8)
            grille(u,v-2.26,40.43,2.95,1.68)
            cyl((u+2.8,v,44.572),.804,.082,gasket,16)
            for z in (39.82,41.19,43.87,44.42):
                cyl((u+2.8,v,z),.962,.116,satin,16)
            # 机组上翻管，两个短直段之间为分段弯管
            p=(u-1.26,v,41.27)
            pts=[p,(u-1.26,v,42.2),(u-1.04,v,42.62),(u-.61,v,42.83),
                 (u+1.81,v,42.83),(u+2.26,v,42.62),(u+2.67,v,42.38)]
            for p,q in zip(pts,pts[1:]):rod(p,q,.405,satin,9)
    group('北区 · 东侧围合厂房')
    for x,y,w,d in ((243,333,167,39),(243,372,29,62),(381,372,29,62),(243,434,167,30)):
        block(x,y,w,d,39)
        bays(x,y,w,d,38,8,round(w/3),round(d/3),.952,.46,(shade,mid,glass,shade))
    for x in (248,288,315,341,366,402):
        b(x,332.43,19.15,3.67,1.24,39.2,wall)
    for u in (244,307,335,375,408):
        b(u,332.48,20.55,4.1,1.48,36.74,trim)
        b(u-.87,331.6,20.88,.59,1.12,36.38,'b8b6b1')
    # 东立面大开间和临街转角的深窗楣，阴影在竖向楼梯核两侧收头
    for k in range(1,8):
        z=37*k/8
        for t in (0,1):
            u=(243.5,326.5)[t];v=(398.5,332.96)[t]
            b(u if t else 242.97,v,z,165.71 if t else .36,.36 if t else 130.43,.142,trim)
        b(326.5,332.78,z-.096,165.72,.116,.064,satin)
    for i in (248,288,315,341,366,402):
        for s in S:
            b(i+1.61*s,331.78,19.62,.154,.52,38.65,trim)
        b(i,331.72,38.74,3.86,.69,.33,trim)
        if i in (288,366):
            for s in S:
                u=i+s*.69
                cyl((u,331.06,24.41),.24,25.77,satin,12)
                for z in range(12,38,4):
                    cyl((u,331.06,z),.273,.15,alloy,10)
                    b(u,331.41,z,.33,.87,.094,alloy)
                rod((u,331.06,37.17),(u,333.07,37.17),.24,satin,10)
                rod((u,331.06,11.6),(u,333.07,11.6),.24,satin,10)
    for y in (346,361,382,417,443,458):
        b(242.61,y,19.6,.96,1.29,38.78,wall)
        b(242.07,y,19.84,.32,.86,38.19,trim)
    for u in (255,290,370,396):
        b(u,341,39.91,10,12,2.29,wall)
        b(u,341,41.2,10.54,12.4,.43,concrete)
        for s in S:
            grille(u+s*2.28,334.91,39.91,3.79,1.29)
            b(u+s*4.94,341,41.51,.17,12.21,.31,alloy)
    for u in (262.5,302.5,352.5,392.5):
        b(u,331.44,5.27,10.31,3.37,.51,trim)
        b(u,329.76,5.18,10.33,.13,.22,satin)
        b(u,331.81,.17,9.34,3.51,.34,reveal)
        for s in S:
            b(u+3.76*s,330.58,2.67,.441,.518,5.09,trim)
            ribbon(u+1.86*s,332.55,2.39,3.36,.64,4.13,shade,2)
    for v in (352.5,449.08):ledge(326.5,v,38.43,165.83,37.8 if v<400 else 28.49)
    for u in (257.5,395.5):ledge(u,403,38.43,27.81,60.87)

    for u in range(255,404,5):
        b(u,332.76,2.85,1.31,.54,5.86,wall)
    for u in (288,365):
        b(u,331.66,25.87,1.42,.59,24.82,'9d9997')
    for v in (372,403,434):b(242.68,v,19.13,1.4,3.13,38.96,wall)

    group('北区 · 沿海厂办')
    block(283,244,77,61,32)
    bays(283,244,77,61,31,6,0,14,.48,.401,(shade,mid,glass,shade))
    for v in (257,274,292):b(282.67,v,15.8,.75,1.68,32.16,wall)
    for u in (289,351):
        b(u,243.63,18.85,4,.98,20.8,wall)
        for z in (13,16,19,22):ribbon(u,243.08,z,3.66,.35,.79,pale)
    b(282.36,248,15.88,.72,.85,32.05,spandrel)
    for j in range(3):
        z=11.95+6.22*j
        ribbon(320,243.85,z,56,.53,3.79,shade,38)
        for u in range(295,347,3):b(u,243.53,z,.19,.25,4.09,'7a7a76')
        ribbon(355,243.89,z,5,.32,3.61,glass,3)
    ribbon(321.5,243.73,3.65,69,.65,4.63,glass,46)
    for u in range(292,354,5):b(u,241.72,3.49,1.19,1.31,7.69,wall)
    b(321.5,241.75,7.15,71,5.83,1.06,'a29e98')
    for v in (260,288):
        for i in range(14):
            b(321.5,v+i*1.62-10.5,32.04,66,1.56,.64,'414248')
    b(294,270,32.26,12,7,1.65,wall)
    # 厂办是三道横向通窗，首层有挑檐下的门斗
    for z in (11.95,18.17,24.39):
        for s in S:
            b(320,243.49,z+s*1.97,56.39,.93,.198,trim)
            b(320,243.001,z+s*1.97,56.51,.128,.092,satin)
        b(320,243.36,z+.77,55.97,.26,.139,alloy)
    for u in (294.62,314.42,344.65):
        b(u,242.29,2.97,4.92,2.36,5.93,spandrel)
        ribbon(u,241.004,2.81,4.64,.43,5.22,glass,4)
        for s in S:
            b(u+s*.21,240.73,1.74,.067,.13,1.36,satin)
            b(u+s*2.44,242.29,2.97,.179,2.75,6,trim)
        for j in range(3):b(u,240.84-.41*j,.26-.101*j,5.49,.59,.177,'a1998d')
    for v in (257,274,292):
        cyl((282.16,v,15.92),.147,31.85,alloy,10)
        for j in range(1,32,4):b(282.16,v,j,.39,.32,.128,steel)
    for v in (260,288):
        for j in range(1,38):
            b(288.5+j*1.72,v+.4,32.39,.078,22.92,.082,fold)
        for j in S:
            b(321.5,v+.4+11.23*j,32.36,66.23,.289,.158,flashing)
    for u in (297,303,309,315):
        b(u,247.26,32,4.44,2.96,1.47,alloy)
        grille(u,245.74,32.07,3.67,.99)
        cyl((u,247.26,32.79),1.23,.13,flashing,20)
    for j in range(8):
        v=247.43+j*6.81
        b(282.63,v,31.81,.54,.149,.74,trim)

    group('北区 · 后排厂房与远端天际线')
    # 中景遮挡的建筑以可见的檐线、立面窗列为界，保留楼间通道。
    for x,y,w,d,h,n in [
        (-15,468,27,73,23,5),(21,409,70,99,32,6),(2,557,98,54,34,6),
        (113,538,106,76,32,6),(251,489,122,98,27,5),
        (-40,656,74,100,31.5,5),(51,651,77,102,25,5),
        (148,643,83,79,32,6),(260,623,113,138,41.5,7),
        (-37,786,114,83,26,5),(98,792,127,131,36,7),
        (237,804,133,88,40,8),(254,915,113,112,38,8),
        (8,932,194,128,27,5),(64,1433,87,69,38,8),
        (441,1208,109,109,51,10),(474,1048,77,129,55,11),
        (410,851,81,96,34,7),(-19,1121,211,123,29,6),
        (239,1154,112,96,44,8),(204,1346,210,117,32,6)]:
        block(x,y,w,d,h,roof if y==656 else concrete)
        bays(x,y,w,d,h,n,round(w/5),round(d/5),
             .75 if y in (409,792,915) else .436,.46 if y in (409,623,792,804) else .568)
        # 后排可见竖向分隔、灰色楼梯间、突出檐口与屋顶排气筒
        if y in (409,557,538,656,623,1208,1048,851,468):
            for u in range(x+4,x+w-1,17):
                b(u,y-.52,h/2,2.79,1.32,h+1,trim)
            for v in range(y+5,y+d-1,24):
                b(x-.43,v,h/2,1.28,3.76,h+1,trim)
            b(x+w*.86,y-1,h*.531,6.34,2.35,h*1.1,ash)
            for j in range(n):ribbon(x+w*.86,y-2.26,(j+.63)*(h/n),4.4,.28,1.67,mid)
            b(x+w*.37,y+d*.31,h+1.33,w*.49,14,3.42,'9d9896')
            b(x+w*.37,y+d*.31,h+3.23,w*.5,15,.6,roof)
            for i in range(3):
                u=x+7+4*i
                cyl((u,y+d*.63,h+2.63),1.54,5.99,steel,8)
                cyl((u,y+d*.63,h+6.36),1.55,1.66,'bdbdb8',8,.61)
        if y in (656,557,1208,1048):
            for u in range(x+6,x+w-4,11):
                b(u,y-.41,h*.52,6.91,1,h*.58,spandrel)
                for j in range(n-2):
                    ribbon(u,y-.97,h*.52+h*.58*((j+.5)/(n-2)-.5),6.84,.22,h*.52/(n-2),mid,6)
                for k in (-1,1):b(u+k*1.28,y-1,h*.52,.79,.56,h*.59,wall)
            b(x+w*.55,y-1.54,h*.19,w*.34,5.33,1.3,'706e6d')
        if y==409:
            b(x+w*.41,y-1,h+1.4,57,10,3.75,ash)
            b(x+w*.41,y-5,h+2.4,54,3.12,.67,roof)
            b(x+w*.18,y-3,h+1.12,10,4.6,2.85,'b78742')
            b(x+w*.36,y-3,h+1,11,4.6,2.55,'565452')
        if y in (623,656,915):
            for u in range(x+3,x+w-1,11):b(u,y-.43,h*.49,2.16,1.03,h,wall)
            for i in range(3):cyl((x+w*.34+4*i,y+d*.53,h+3),1.65,7.6,'b4b4ae',8)
    b(316,622.71,19.1,88,1.16,35.5,spandrel)
    for j in range(7):
        for u in range(276,360,5):ribbon(u+.5,622.06,3.85+j*5.07,2.46,.28,4.6,glass,2)
    for u in range(274,360,5):b(u,621.95,19.2,2.67,1.28,35.7,wall)
    b(316,621.88,39.04,94,1.44,4.76,wall)

    # 左侧窄楼后方长条立面与北面远排低矮白色厂房
    for x,y,w,d,h in ((-18,553,17,61,19),(19,518,78,24,30),(-35,1073,127,38,28)):
        block(x,y,w,d,h)
        bays(x,y,w,d,h,5,round(w/4),round(d/4),.4,.45,(shade,mid,pale))
        for u in range(x+4,x+w-2,12):b(u,y-.47,h*.51,1.72,1.28,h,trim)
    for u in range(13,95,5):
        b(u,518,31.58,1.45,4,3.55,ash)
    b(77,549,33.82,42,9,3.82,wall)
    b(77,549,35.81,43,10,.49,roof)
    # 后排只在看得清的西侧和朝南面保留楼梯间百叶、板缝与检修廊
    for x,y,w,d,h,n in ((21,409,70,99,32,6),(-15,468,27,73,23,5),(2,557,98,54,34,6),
                         (113,538,106,76,32,6),(251,489,122,98,27,5)):
        ledge(x+w*.5,y+d*.5,h-.57,w-.91,d-.97)
        for i in range(1,n):
            z=i*(h-1)/n
            b(x+w*.5,y-.18,z,w,.42,.14,trim)
            b(x-.18,y+d*.5,z,.42,d,.14,trim)
        for j in range(5,d-1,24):
            for k in S:
                v=y+j+1.68*k
                cyl((x-1.26,v,h*.5),.156,h,alloy,8)
                for z in range(2,h,5):b(x-1.21,v,z,.49,.44,.137,satin)
        for i in (1,2):
            v=y+d*.31-7.09
            grille(x+w*.37+(i-1.5)*w*.194,v,h+1.59,w*.159,2.06)
