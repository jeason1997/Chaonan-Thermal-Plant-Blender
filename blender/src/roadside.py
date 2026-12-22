"""厂区围护、排水、低压箱和路口防护。按铺装实际标高放置，多个街区共用。"""
from functools import lru_cache
from math import cos, sin, pi, sqrt
from random import Random
from geo import box, cyl, rod, mesh, mat
from stack import ring
from corners import chamfer


@lru_cache(None)
def stock():
    return {
        'base':mat('混凝土 · 水渍墙基','847e72',.01,.84,.49,.76),
        'cap':mat('混凝土 · 预制滴水檐','b7b2a6',.01,.79,.32,1.67),
        'joint':mat('嵌缝 · 旧水泥','625b51',0,.89,.18,3.5),
        'wet':mat('抹灰 · 围护地脚返潮','968f80',0,.91,.59,1.16),
        'case':mat('钢板漆 · 户外低压箱','adafa5',.34,.46,.2,2.59),
        'cast':mat('积锈 · 排水铸铁','4e4c46',.58,.54,.31,4.17),
        'edge':mat('铸铁 · 磨亮边','817b71',.63,.38,.23,2.3),
        'trim':mat('镀锌板 · 折边','898784',.62,.5,.23,3.75),
        'dark':mat('密封橡胶 · 机柜','292c2c',.06,.69,.08,3.4),
        'amber':mat('耐候漆 · 防撞黄','e0a63c',.17,.43,.23,2.95),
    }


def wall_run(x,y,length,width,along_y,posts,paint):
    # 保持墙身走向与柱距。墙帽按预制节段放样，两侧出沿，底部留滴水线。
    m=stock()
    def p(u,v,z):return (x+v,y+u,z) if along_y else (x+u,y+v,z)
    def part(u,v,z,w,d,h,c):
        box(p(u,v,z),(d,w,h) if along_y else (w,d,h),c)
    part(0,0,1.25,length,width,2.54,paint)
    part(0,0,.088,length,width+.094,.249,m['base'])
    part(0,0,.296,length,width+.023,.166,m['wet'])
    part(0,0,.388,length,width+.031,.031,m['cap'])
    half=width*.5
    count=round(length/2.25)
    span=length/count
    for i in range(count):
        u=-.5*length+i*span
        ends=[u+.005,u+span-.005]
        profile=[(-half-.047,2.506),(half+.047,2.506),(half+.047,2.562),
                 (half+.032,2.575),(0,2.598),(-half-.032,2.575),(-half-.047,2.562)]
        n=len(profile)
        pts=[p(q,v,z) for q in ends for v,z in profile]
        faces=[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        faces.extend([tuple(range(n-1,-1,-1)),tuple(range(n,2*n))])
        mesh(pts,[f[::-1] for f in faces] if along_y else faces,m['cap'])
        if i and i%4==0:
            part(u,0,1.456,.014,width+.004,2.113,m['joint'])
        for s in (-1,1):
            if i%3==1:
                tube=width*.5+.05
                rod(p(u+.27,s*(tube-.005),.126),p(u+.27,s*(tube+.012),.126),.046,m['joint'],14)
                rod(p(u+.27,s*(tube+.012),.126),p(u+.27,s*(tube+.014),.126),.033,m['dark'],14)
    for s in (-1,1):
        part(0,s*(half+.029),2.502,length,.011,.012,m['joint'])
    for u in posts:
        w,d,h=(.51,.52,2.7) if along_y else (.45,.55,2.9)
        part(u,0,h/2-.017,w,d,h+.034,'d2cdc9')
        part(u,0,.149,w+.085,d+.085,.348,m['base'])
        part(u,0,h-.061,w+.036,d+.03,.079,m['wet'])
        part(u,0,h+.018,w+.107,d+.101,.087,m['cap'])
        part(u,0,h+.075,w+.043,d+.04,.032,m['cap'])


def cover(x,y,z,r=.34,angle=0.):
    """检修孔的座圈、咬合边缘、起盖槽及防滑凸纹。z 是完成路面。"""
    m=stock()
    def p(u,v,h):return (x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),z+h)
    cyl(p(0,0,.001),r*1.105,.009,m['joint'],44)
    cyl(p(0,0,.005),r*1.025,.012,m['cast'],48)
    cyl(p(0,0,.011),r*.915,.007,m['dark'],48)
    cyl(p(0,0,.013),r*.885,.011,m['cast'],48)
    for k in (.78,.976):
        ring(x,y,z+.016,r*k,.006,m['edge'],36)
    for s in (-1,1):
        box(p(0,s*r*.675,.019),(.077,.029,.006),m['dark'],angle)
    cyl(p(0,0,.02),r*.2,.006,m['edge'],24)
    cyl(p(0,0,.024),r*.16,.004,m['cast'],24)
    for i in range(-4,5):
        for j in range(-3,4):
            u,v=i*r*.144,j*r*.175
            if not .23*r<sqrt(u*u+v*v)<.65*r:continue
            box(p(u,v,.02),(.047,.011,.006),m['edge'],angle+(-1 if (i+j)%2 else 1)*.74)


def grate(x,y,z,length=.876,width=.409,turn=False):
    m=stock()
    def b(u,v,h,l,w,d,c):
        box((x+v,y+u,z+h) if turn else (x+u,y+v,z+h),(w,l,d) if turn else (l,w,d),c)
    b(0,0,.002,length,width,.011,m['dark'])
    b(0,0,.012,length-.015,.037,.012,m['cast'])
    for s in (-1,1):
        b(0,s*(width*.5-.019),.01,length,.038,.019,m['cast'])
        b(s*(length*.5-.019),0,.01,.038,width,.019,m['cast'])
        for t in (-1,1):
            a=s*(length*.5-.026)
            d=t*(width*.5-.027)
            cyl((x+d,y+a,z+.021) if turn else (x+a,y+d,z+.021),.012,.009,m['edge'],6)
    n=round(length/.074)
    for i in range(1,n):
        b(length*(i/n-.5),0,.014,.028,width-.062,.013,m['edge'])


def cabinet(x,y,z):
    m=stock()
    def b(u,v,h,d,w,l,c,bevel=.003):
        chamfer((x+u,y+v,z+h),(d,w,l),c,min(bevel,d*.28,w*.28,l*.28),0.,mesh)
    b(0,0,.07,.65,1.426,.192,m['base'],.02)
    b(0,0,.18,.563,1.32,.044,m['trim'])
    b(0,0,.495,.515,1.273,.622,m['case'],.012)
    b(-.263,0,.485,.014,1.247,.584,m['dark'])
    b(0,0,.811,.615,1.391,.059,m['trim'],.013)
    b(.008,0,.849,.567,1.343,.028,m['case'])
    for s in (-1,1):
        v=s*.314
        b(-.282,v,.485,.031,.616,.574,m['case'],.009)
        b(-.307,s*.066,.497,.023,.043,.146,m['dark'])
        b(-.319,s*.066,.519,.017,.025,.098,m['trim'])
        for h in (.29,.68):
            cyl((x-.285,y+s*.615,z+h),.016,.104,m['trim'],12)
        for side in (-1,1):
            cyl((x+side*.262,y+s*.636,z+.206),.015,.021,m['trim'],6)
        for i in range(5):
            h=.249+i*.028
            b(-.299,v,h,.006,.322,.014,m['dark'])
            b(-.31,v,h+.008,.032,.337,.008,m['trim'])
        for j in range(6):
            h=.291+j*.037
            b(.006,s*.639,h,.283,.009,.021,m['dark'])
            b(.006,s*.65,h+.01,.31,.029,.009,m['case'])
    # 绝缘警示贴及铆接铭牌，位于朝道路一面。
    for u,size,c in ((-.3,.111,m['dark']),(-.302,.093,m['amber'])):
        mesh([(x+u,y-.314+a*size,z+.572+t*size) for a,t in ((1,-.6),(-1,-.6),(0,1.1))],[(0,1,2)],c)
    mesh([(x-.305,y-.314+a,z+.579+h) for a,h in ((.02,.061),(-.026,-.003),(.001,-.003),(-.016,-.05),(.033,.013),(.005,.013))],
         [(0,1,2,5),(2,3,4,5)],m['dark'])
    b(-.303,.328,.643,.011,.216,.084,m['trim'])
    for i in range(3):b(-.31,.311,.666-i*.021,.006,.124+i*.016,.007,m['dark'])


def bollard(x,y,z):
    m=stock()
    cyl((x,y,z+.014),.168,.036,m['trim'],28)
    cyl((x,y,z+.434),.096,.835,m['amber'],28)
    for h in (.278,.669):cyl((x,y,z+h),.097,.121,m['dark'],28)
    for h in (.061,.781):cyl((x,y,z+h),.101,.021,m['edge'],28)
    cyl((x,y,z+.852),.099,.044,m['amber'],28,.077)
    for i in range(4):
        a=i*pi/2+.785
        cyl((x+.135*cos(a),y+.135*sin(a),z+.041),.017,.023,m['cast'],6)


def verge(x,y,w,d,grass,level=.111):
    """土面略高于铺地，内侧受雨水沉降。独立随机源不改变原片校准后的树列。"""
    rng=Random(round(193*x+1999*y))
    r=rng.uniform
    width=.137
    a,b=w*.5-width,d*.5-width
    def height(u,v):
        edge=min(a-abs(u),b-abs(v))
        rise=.019*sin(.65*u+.92*v)+.011*cos(u*1.31-.148*v)+.009*sin(.33*u-.71*v)
        return level-.045+(.063+rise)*min(1.,max(0.,edge/.67))
    rows=max(3,round(d/1.08))
    cols=max(3,round(w/1.08))
    us=[-a]+[(-a+.22)+(2*a-.44)*i/cols for i in range(cols+1)]+[a]
    vs=[-b]+[(-b+.22)+(2*b-.44)*i/rows for i in range(rows+1)]+[b]
    pts=[(x+u,y+v,height(u,v)) for v in vs for u in us]
    n=len(us)
    faces=[(i,i+1,i+n+1,i+n) for i in range(len(pts)-n) if i%n<n-1]
    mesh(pts,faces,grass,True)
    curb=mat('混凝土 · 花基侧石','a79e8b',.04,.82,.49,2.15)
    worn=mat('混凝土 · 花基旧石','928d80',.04,.84,.44,2.63)
    soil=mat('土面 · 冲蚀','60513b',.0,.96,.4,2.1)
    leaves=[mat('草甸 · 护缘 '+k,k,0,.83,.14,4.24) for k in ('6d7534','83813b','4f6327','989249','594f29')]
    for along in (False,True):
        span,margin=(d-width*2,a) if along else (w,b)
        count=max(1,round(span/1.19))
        for sign in (-1,1):
            def point(u,v,z):
                return (x+v*sign,y+u,z) if along else (x+u,y+v*sign,z)
            for i in range(count):
                k=span/count
                u=-span*.5+(i+.5)*k
                h=level+.033+r(-.006,.006)
                dims=(width,k-.008,h+.061) if along else (k-.008,width,h+.061)
                chamfer(point(u,margin+.5*width,(h-.061)/2),dims,
                        curb if rng.random()>.21 else worn,.011,0.,mesh)
            for i in range(int(span*1.95)):
                u=r(-span*.5+.27,span*.5-.27)
                v=margin-r(.066,.51)
                zz=height(v,u) if along else height(u,v)
                # 沿石积土与断续的草丛，叶尖弯曲、宽度收窄。保留局部秃斑。
                if sin(.37*u+y)+cos(.89*u-x)<-.76:
                    if i%2:continue
                    px,py,_=point(u,v,0)
                    patch=[(px,py,zz+.015)]
                    for j in range(7):
                        f=r(.039,.113)
                        patch.append((px+f*cos(j*.898),py+f*sin(j*.898),zz+.002))
                    mesh(patch,[(0,j+1,(j+1)%7+1) for j in range(7)],soil)
                    continue
                for j in range(rng.randrange(3,8)):
                    px,py,_=point(u+r(-.064,.064),v+r(-.04,.04),0)
                    q,t,f,h=r(.006,.017),r(0,2*pi),r(.044,.173),r(.071,.221)
                    dx,dy=cos(t)*f,sin(t)*f
                    nx,ny=-q*sin(t),q*cos(t)
                    mesh([(px-nx,py-ny,zz-.03),(px+nx,py+ny,zz-.03),
                          (px+.41*dx+nx*.58,py+.41*dy+ny*.58,zz+.71*h),
                          (px+.41*dx-nx*.58,py+.41*dy-ny*.58,zz+.71*h),
                          (px+dx,py+dy,zz+h)],[(0,1,2,3),(3,2,4)],rng.choice(leaves))
