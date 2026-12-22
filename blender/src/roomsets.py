"""住宅窗洞内的六种浅景。X、Z 按窗宽和净高缩放，Y 为室内进深（米）。
调用端负责实例化、玻璃和照明。这里不修改集合，也不清空当前批次。
"""
from math import sin, cos, pi
from geo import mat, mesh, box, rod


def _finish(name, colour, rough=.72, metal=0):
    return mat('窗内 · '+name, colour, metal=metal, rough=rough, weather=.09, scale=5)


def _b(x, y, z, w, d, h, m, rot=0):
    box((x,y,z), (w,d,h), m, rot)


def _turn(x, y, z, rings, material, n=12):
    # 花盆和器皿按约 1.8 米的窗宽补偿纵深，截面从下到上排列。
    v=[(x+r*cos(t*2*pi/n), y+1.8*r*sin(t*2*pi/n), z+h)
       for h,r in rings for t in range(n)]
    k=len(v)-n
    f=[tuple(reversed(range(n))),tuple(range(k,k+n))]
    for a in range(0,k,n):
        for i in range(n):
            b=a+(i+1)%n
            f.append((a+i,b,b+n,a+i+n))
    mesh(v,f,material,[False,False]+[True]*(len(f)-2))


def _curtain(side, width, count, colour, tie=0):
    # 两层布面沿四边缝合。帘顶密褶，帘脚略向室内垂出，收腰随系带改变。
    cloth=_finish('布帘 '+colour,colour,.94)
    columns=count*6+1
    rows=(0,.24,.41,.58,.81,1)
    v=[]
    for layer in (0,.008):
        for t in rows:
            pinch=tie*max(0,1-abs(t-.41)*3.75)
            for i in range(columns):
                u=i/(columns-1)
                q=u if side<0 else 1-u
                phase=2*pi*count*q+.38*sin(12*q+side)+.41*sin(t*4+q*3)
                x=side*(.557-width*q*(1-.38*pinch+.038*(1-t)*sin(4*t+.8)))
                y=.402+.046*(1-.46*pinch)*sin(phase)+.014*cos(phase*2+.7)
                y+=.025*(1-t)**2+.013*sin(q*9+t*5)+layer
                z=.023+.943*t+(.006*sin(phase+.5)+.009*sin(q*9))*(1-t)**4
                v.append((x,y,z))
    n=columns*len(rows)
    f=[]
    for j in range(len(rows)-1):
        for i in range(columns-1):
            a=j*columns+i
            ring=(a,a+1,a+1+columns,a+columns)
            f.extend([ring,tuple(b+n for b in reversed(ring))])
    edges=list(range(columns))
    edges.extend(range(2*columns-1,n,columns))
    edges.extend(range(n-2,n-columns-1,-1))
    edges.extend(range(n-2*columns,0,-columns))
    soft=len(f)
    for a,b in zip(edges,edges[1:]+edges[:1]):
        f.append((b,a,a+n,b+n))
    mesh(v,f,cloth,[True]*soft+[False]*len(edges))
    if tie:
        width*=1-.38*tie
        _b(side*(.557-.5*width),.36,.408,width+.008,.014,.029,
           _finish('帘带','8e775d'))


def _blind(n, angle, colour, iron):
    # 横百叶用封闭斜薄片，俯视仍能见到厚度和叶片之间的间隙。
    m=_finish('百叶 '+colour,colour,.48)
    v=[];f=[]
    for j in range(n):
        z=.943-.028*j
        for x in (-.547,.547):
            for u,t in ((-.028,-.002),(.028,-.002),(.028,.002),(-.028,.002)):
                v.append((x,.393+u*cos(angle)-t*sin(angle),
                           z+(u*sin(angle)+t*cos(angle))/1.8))
        k=len(v)-8
        for ring in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                     (2,3,7,6),(3,0,4,7)):
            f.append(tuple(k+i for i in ring))
    mesh(v,f,m)
    z=.946-.028*n
    _b(0,.392,z,1.095,.053,.018,m)
    for x in (-.398,.398):
        for y in (.363,.423):
            rod((x,y,z),(x,y,.962),.0019,m,5)
    rod((.448,.344,.963),(.439,.346,z-.128),.002,iron,5)
    _turn(.439,.346,z-.146,[(0,.005),(.019,.003)],iron,6)


def _plant(x,y,z,size,pot):
    def turn(t,rings,m,n=10):
        _turn(x,y,z+t*size,[(h*size,r*size) for h,r in rings],m,n)
    turn(0,[(0,.048),(.092,.066),(.093,.071),(.106,.071)],pot,14)
    turn(.105,[(0,.062),(.003,.062)],_finish('花土','493528'))
    greens=(_finish('嫩叶','75904a'),_finish('厚叶','455c36'),_finish('背光叶','374729'))
    for i in range(13):
        a=i*2.4+.3
        length=size*(.078+.055*(i%5)/4)
        height=size*(.074+.142*(i%4)/3)
        def leaf(t,d,lift):
            r=length*t
            return (x+cos(a)*r-sin(a)*d*size,
                    y+1.8*(sin(a)*r+cos(a)*d*size),
                    z+size*.106+height*t+size*lift)
        rod((x,y,z+size*.105),leaf(.43,0,.027),size*.0022,greens[1],5)
        # 有叶脉的折面，长叶的尖端自然下垂。
        v=[leaf(.43,0,.027),leaf(.78,-.022,.038),leaf(.78,0,.056),
           leaf(.78,.022,.038),leaf(1.23,0,-.023)]
        mesh(v,[(0,1,2),(0,2,3),(1,4,2),(2,4,3)],greens[i%3])

def sample(style):
    """0 阅读角，1 厨房，2 卧室，3 书桌，4 餐厅，5 生活阳台。"""
    i=int(style)%6
    tint=('c9bcaa','deddd5','b1a298','c2c3be','d7c8b2','bfcac6')[i]
    back=_finish('后墙 '+tint,tint,.88)
    ceiling=_finish('顶棚','e4e1d9',.91)
    side=_finish('侧墙','bbb6ab',.82)
    shadow=_finish('下沿遮挡','504940')
    wood=_finish('橡木','956749')
    walnut=_finish('胡桃木','5f4031')
    cream=_finish('米色木漆','d0bda1')
    iron=_finish('深灰五金','424246',.39,.51)
    milk=_finish('白瓷','ddd9cc',.32)
    clay=_finish('陶土','a55942',.65)
    blue=_finish('蓝灰布面','526570',.88)
    paper=_finish('纸页','d2c7ae',.84)
    shade=_finish('灯罩','e8d2a5',.64)
    sage=_finish('青釉','718782',.33)
    # 后墙内表面在 Y=1.419，朝向窗外。侧墙、顶棚和下沿负责斜视遮挡。
    _b(0,1.432,.5,1.246,.026,1,back)
    for sign in (-1,1):
        _b(sign*.613,.862,.5,.02,1.114,1,side)
    # 与进深 0.31 米的洞口搭接五毫米，斜上方观察时下沿没有漏光缝。
    _b(0,.862,.99,1.206,1.114,.02,ceiling)
    # 真实朝下的吸顶灯面，由房间实例上的住户开关驱动。
    offset=(.13,-.17,.22,-.08,.19,-.12)[i]
    diffuser=_finish('吸顶灯 '+str(i),('ffe3ba','e6edf5','ffdca0','e5eff7','ffe3bc','fff3cf')[i],.54)
    _b(offset,.85,.97,.413,.365,.018,cream)
    mesh([(offset+u,.85+v,.959) for u,v in ((-.195,-.164),(-.195,.164),(.195,.164),(.195,-.164))],
         [(0,1,2,3)],diffuser)
    _b(0,.862,.007,1.206,1.114,.014,shadow)
    _b(0,.395,.964,1.143,.078,.031,cream)
    _b(0,1.396,.952,1.2,.042,.042,ceiling)
    _b(0,1.403,.053,1.201,.03,.078,walnut)

    def books(x,y,z,n):
        hues=(clay,blue,cream,sage,walnut,paper)
        for k in range(n):
            w=.018+(k*7%6)*.002
            h=.094+.009*((k*3+i)%7)
            y0=y+.008*sin(k*3)
            _b(x+w/2,y0,z+h/2,w,.156,h,hues[(k+i)%6])
            if k%3!=1:
                _b(x+w/2,y0-.079,z+h*.77,w*.89,.004,.009,paper)
            x+=w+.0018

    def frame(x,z,w,h):
        _b(x,1.398,z,w,.035,h,walnut)
        _b(x,1.378,z,w-.024,.009,h-.024,paper)
        _b(x,1.372,z,w*.78,.006,h*.72,sage)
        _b(x,1.366,z-h*.176,w*.779,.007,h*.366,blue)
        rod((x+w*.192,1.36,z+h*.133),(x+w*.192,1.37,z+h*.133),h*.071,cream,14)

    def chest(x,w,height):
        _b(x,1.209,(height+.014)/2,w,.395,height-.014,walnut)
        _b(x,1.193,height-.011,w+.018,.434,.022,wood)
        for k in (-1,1):
            u=x+k*w*.244
            _b(u,1,.486*height,w*.469,.027,height-.067,wood)
            _b(x+k*.039,.978,height*.58,.016,.026,.014,iron)

    if i==0:
        _curtain(-1,.274,4,'bea48a',1)
        _curtain(1,.202,3,'bea48a',.66)
        # 低书柜后背、侧板与隔层。前缘书脊的厚度及高度各异。
        chest(.156,.706,.204)
        for u in (-.188,.501):
            _b(u,1.248,.461,.02,.332,.513,walnut)
        for j in range(3):
            z=.211+j*.246
            _b(.156,1.247,z,.675,.318,.014,wood)
            if j<2:books(-.14+.264*j,1.207,z+.008,13-j*3)
        frame(-.333,.567,.22,.313)
        _b(-.271,.767,.075,.311,.325,.121,wood)
        _plant(-.242,.795,.136,1.16,clay)
        _turn(.29,1.19,.711,[(0,.036),(.056,.049),(.093,.019),(.127,.019)],sage)

    elif i==1:
        _blind(11,.51,'d0c5ad',iron)
        # 釉面砖、吊柜、沥水台及壶嘴把手。
        for j in range(4):
            for k in range(9):
                _b((k-4)*.132,1.397,.26+j*.102,.13,.024,.1,
                   milk if (j+2*k)%7 else cream)
        for k in range(4):
            u=(k-1.5)*.296
            _b(u,1.263,.802,.29,.286,.343,cream)
            _b(u,1.109,.8,.267,.026,.311,milk)
            _b(u+.104*(-1 if k%2 else 1),1.081,.699,.009,.022,.079,iron)
        _b(0,1.123,.083,1.179,.569,.139,sage)
        _b(0,1.123,.166,1.195,.579,.028,milk)
        _b(-.178,1.14,.189,.316,.398,.018,iron)
        _turn(-.174,1.12,.198,[(0,.055),(.033,.078),(.086,.064),(.1,.042)],clay,18)
        _turn(-.174,1.12,.298,[(0,.05),(.014,.036),(.02,.01),(.033,.012)],iron)
        last=(-.242,1.12,.268)
        for k in range(1,11):
            a=k*pi/10
            p=(-.174-.068*cos(a),1.12,.268+.14*sin(a))
            rod(last,p,.0065,iron,6)
            last=p
        rod((-.115,1.12,.231),(-.044,1.12,.302),.016,clay,10)
        for k in range(3):
            x=.139+k*.107
            h=.091+.021*k
            _turn(x,1.273,.18,[(0,.042),(h,.042)],milk,10)
            _turn(x,1.273,.18+h,[(0,.044),(.016,.044)],wood,10)
        _plant(.384,.674,.014,.82,sage)

    elif i==2:
        _curtain(-1,.507,7,'66727a')
        _curtain(1,.319,5,'819094')
        chest(.158,.466,.174)
        frame(.045,.681,.347,.253)
        _turn(.12,1.191,.174,[(0,.061),(.01,.061),(.019,.03),(.026,.019)],iron)
        rod((.12,1.191,.193),(.12,1.191,.452),.006,iron)
        _turn(.12,1.191,.374,[(0,.112),(.145,.074)],shade,20)
        _turn(.12,1.191,.519,[(0,.01),(.021,.009)],iron)
        for k in range(3):
            _b(.287,1.086,.184+k*.02,.132,.143,.019,(cream,blue,paper)[k],.08*k)
        _b(-.3,1.237,.148,.389,.283,.265,blue)

    elif i==3:
        _blind(17,-.29,'a4a6a2',iron)
        chest(-.273,.582,.166)
        books(-.524,1.156,.167,15)
        _b(-.27,1.226,.454,.56,.31,.019,wood)
        books(-.401,1.233,.464,13)
        frame(.31,.684,.279,.34)
        _b(.124,.784,.073,.852,.439,.118,wood)
        _b(.124,.781,.14,.873,.452,.019,cream)
        _b(.132,.848,.157,.168,.135,.015,iron)
        _b(.132,.856,.224,.038,.045,.126,iron)
        _b(.132,.853,.34,.324,.043,.199,iron)
        _b(.132,.828,.34,.309,.009,.179,_finish('屏幕','292e34',.28))
        _b(.109,.647,.161,.219,.105,.019,iron)
        for k in range(4):
            _b(.109,.615+.021*k,.173,.207,.012,.005,blue)
        _turn(-.204,.765,.149,[(0,.044),(.013,.044)],iron)
        for a,b in [((-.204,.765,.155),(-.27,.796,.322)),
                    ((-.27,.796,.322),(-.138,.79,.454))]:
            rod(a,b,.0055,iron)
        _turn(-.139,.79,.389,[(0,.055),(.05,.028),(.077,.017)],sage)
        _turn(.398,.786,.149,[(0,.033),(.066,.041)],milk)
        for k in range(6):
            rod((.398,.786,.188),(.376+.01*k,.78+.02*sin(k),.28+.019*cos(k)),.003,
                (iron,clay,wood)[k%3],5)

    elif i==4:
        _curtain(1,.454,7,'9d9e7b',.86)
        _curtain(-1,.172,3,'9d9e7b')
        frame(-.214,.556,.306,.415)
        _b(.19,1.328,.288,.634,.131,.413,_finish('靠背','745c4d'))
        _b(-.012,.853,.104,.948,.462,.034,walnut)
        _b(-.012,.858,.128,.931,.444,.015,wood)
        _b(-.2,.692,.139,.235,.139,.006,paper,-.06)
        _turn(-.15,.723,.142,[(0,.03),(.058,.039)],milk)
        _turn(-.032,.929,.137,[(0,.052),(.075,.043),(.139,.02),(.154,.022)],sage)
        _plant(.238,.886,.136,.76,milk)
        rod((.003,.834,.664),(.003,.834,.98),.003,iron)
        _turn(.003,.834,.632,[(0,.132),(.024,.125),(.099,.036),(.126,.023)],shade,18)
        for x in (-.363,-.142):
            _b(x,.532,.139,.018,.036,.251,wood)
        for z in (.178,.246):
            _b(-.252,.532,z,.234,.029,.042,wood)

    else:
        # 阳台靠窗一侧的半开竖百叶，叶片逐片转向，花架在其后。
        m=_finish('百叶 b0b3a2','b0b3a2',.68)
        for j in range(15):
            x=-.502+j*.036 if j<10 else .332+(j-10)*.042
            a=.91+.14*sin(j)
            _b(x,.398,.502,.067,.006,.897,m,a)
            _b(x,.398,.06,.063,.009,.015,cream,a)
            rod((x,.398,.948),(x,.398,.96),.0028,iron,5)
        for x in (-.383,.392):
            _b(x,.994,.324,.018,.025,.62,iron)
            _b(x,1.287,.324,.018,.025,.62,iron)
        for z in (.106,.357,.608):
            _b(.004,1.14,z,.833,.355,.018,wood)
        for x,z,t,pot in ((-.221,.116,.61,clay),(.12,.116,.62,milk),
                          (.023,.367,.566,clay),(.248,.617,.94,sage)):
            _plant(x,1.12,z,t,pot)
        _turn(-.161,1.131,.618,[(0,.044),(.088,.065),(.133,.052)],cream,12)
        _turn(-.161,1.131,.752,[(0,.054),(.054,.071)],clay,12)
