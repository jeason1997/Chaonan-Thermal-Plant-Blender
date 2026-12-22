"""南区中水设施。以池壁和罐基为基准，复用同一套金属、涂层和混凝土。"""
from functools import lru_cache
from math import cos, sin, pi, tau
from geo import mat, mesh, box, cyl, rod


@lru_cache(None)
def paint(key):
    return mat(*{
        '铝': ('铝材 · 水厂镀锌件','abaeaa',.66,.41,.25,1.71),
        '钢': ('结构钢 · 潮湿机架','575e60',.54,.48,.38,1.24),
        '壳': ('结构钢 · 玻璃钢风筒','bab3a9',.07,.59,.35,.69),
        '泵': ('结构钢 · 电机烤漆','4c706d',.32,.42,.29,1.46),
        '池': ('混凝土 · 池岸挑台','a89f95',.01,.82,.54,.72),
        '蓝': ('结构钢 · 罐体蓝漆','4d7ab3',.34,.39,.27,.46),
        '罩': ('结构钢 · 罐顶旧漆','739dd0',.28,.46,.36,.4),
        '黄': ('结构钢 · 旧警示漆','cb9236',.27,.43,.34,1.07),
        '铁': ('结构钢 · 阀轮','9e473a',.29,.52,.34,1.4),
    }[key])


def shell(x,y,z,profile,m,n=48,start=0,angle=tau):
    # 按半径和相对高度旋压截面，外侧从下向上走，内侧反向收口。
    full=angle==tau
    ring=n if full else n+1
    path=[(cos(start+i*angle/n),sin(start+i*angle/n)) for i in range(ring)]
    verts=[(x+r*a,y+r*b,z+h) for r,h in profile for a,b in path]
    faces=[]
    for j in range(len(profile)-1):
        for i in range(n):
            a=j*ring+i
            b=j*ring+(i+1)%ring
            faces.append((a,b,b+ring,a+ring))
    mesh(verts,faces,m,True)


def hoop(x,y,z,r,t,m,n=32,half=False):
    profile=[(r+t*cos(i*pi/3),t*sin(i*pi/3)) for i in range(7)]
    shell(x,y,z,profile,m,n,angle=pi if half else tau)


def exhaust(x,y,z,phase):
    # 原九联布置。空心喉口、收分风筒、格栅和真正有攻角的扭转叶片。
    steel,al=paint('钢'),paint('铝')
    cyl((x,y,z+.055),4.61,.11,steel,56)
    shell(x,y,z,[(4.58,.06),(4.58,.23),(4.36,.3),(4.06,.65),(4,1.04),
                 (4.06,1.29),(4.16,1.36),(4.16,1.43),(3.92,1.43),(3.88,1.29),
                 (3.82,.94),(3.88,.51),(4.14,.09)],paint('壳'),56)
    hoop(x,y,z+1.41,4.1,.045,al,56)
    for k in range(8):
        angle=(k+.17*phase)*pi/4
        blade=[]
        for r,w,t in ((.5,.14,.13),(1.36,.47,.18),(2.34,.52,.13),(3.71,.33,.076)):
            a=angle+.022*r*r
            for u,v in ((-w,t),(-.57*w,t+.04),(w,-t),(w,-t-.045),(-w,t-.07)):
                blade.append((x+r*cos(a)-u*sin(a),y+r*sin(a)+u*cos(a),z+.81+v))
        f=[(i*5+j,(i+1)*5+j,(i+1)*5+(j+1)%5,i*5+(j+1)%5) for i in range(3) for j in range(5)]
        mesh(blade,f+[tuple(range(5)),tuple(range(19,14,-1))],al)
    for a in (0,pi/2):
        rod((x-4*cos(a),y-4*sin(a),z+1.24),(x+4*cos(a),y+4*sin(a),z+1.24),.069,steel,8)
    for r in (1.25,2.05,2.96,3.8):
        hoop(x,y,z+1.31,r,.023,steel,32)
    cyl((x,y,z+.85),.59,1.48,steel,24)
    cyl((x,y,z+1.55),.72,.29,paint('壳'),24,.56)


def tank(x,y):
    steel,al=paint('钢'),paint('铝')
    cyl((x,y,.035),7.35,.49,paint('池'),72)
    cyl((x,y,7.06),7.11,13.64,paint('蓝'),80)
    cyl((x,y,14.4),7.14,1.1,paint('罩'),80,.45)
    for k in range(7):
        hoop(x,y,.35+k*2.24,7.11,.057 if k%3==0 else .018,al,80)
    # 环形护栏、锥顶压缝和泄压帽
    for i in range(20):
        a=tau*i/20
        dx,dy=cos(a),sin(a)
        rod((x+.45*dx,y+.45*dy,14.95),(x+7.06*dx,y+7.06*dy,13.88),.027,al,6)
        if i!=5:
            rod((x+6.94*dx,y+6.94*dy,13.85),(x+6.94*dx,y+6.94*dy,14.96),.04,al,8)
    for h in (14.43,14.95):
        shell(x,y,h,[(6.94+.035*cos(i*pi/3),.035*sin(i*pi/3)) for i in range(7)],
              al,80,pi/2+.065,tau-.13)
    cyl((x,y,15.12),.45,.51,steel,24)
    cyl((x,y,15.41),.67,.18,al,24,.36)
    # 直梯与护笼离开罐壁，落至外挑基础。护笼留出进入和上罐空间。
    v=y+7.43
    box((x,v,.015),(1.55,1.16,.42),paint('池'))
    for s in (-1,1):
        rod((x+s*.3,v,.19),(x+s*.3,v,14.95),.038,al,10)
        for k in range(6):
            h=.84+k*2.5
            rod((x+s*.3,y+7.06,h),(x+s*.3,v,h),.04,steel)
        rod((x+s*.3,v,14.95),(x+s*.45,y+6.92,14.95),.038,al)
    for j in range(45):
        h=.42+j*.305
        rod((x-.3,v,h),(x+.3,v,h),.023,al)
    for j in range(11):
        h=2.72+j*1.21
        hoop(x,v,h,.43,.025,al,12,True)
        for s in (-1,1):
            rod((x+s*.3,v,h),(x+s*.43,v,h),.023,al)
    for j in (1,3,5):
        u,vv=x+.43*cos(j*pi/6),v+.43*sin(j*pi/6)
        rod((u,vv,2.7),(u,vv,14.85),.02,al,6)


def manifold(x,y):
    steel,al=paint('钢'),paint('铝')
    # 进出水支管从梯侧沿罐壁接入，法兰与阀杆均落在支管中心线上。
    for j in range(3):
        u=x+1.15+j*.85
        v=y+11
        rod((u,y+6.3,.77),(u,v,.77),.125,al,16)
        rod((u,v,.77),(u,v,2.21),.125,al,16)
        for h in (1.18,1.79):
            cyl((u,v,h),.21,.095,steel,16)
        cyl((u,v,1.46),.226,.46,paint('泵'),16)
        cyl((u,v,2.24),.24,.17,paint('泵'),16,.106)
        cyl((u,v,2.49),.047,.39,steel,12)
        hoop(u,v,2.67,.26,.029,paint('铁'),20)
        for a in (0,pi/2):
            rod((u-.26*cos(a),v-.26*sin(a),2.67),(u+.26*cos(a),v+.26*sin(a),2.67),.019,paint('铁'))
        box((u,v-1.1,.227),(.42,.34,.854),paint('池'))
        rod((u,v,1.49),(u,v+.92,1.49),.126,al,12)
    rod((x+.92,y+11.92,1.49),(x+3.15,y+11.92,1.49),.186,steel,16)
    for u in (x+.92,x+3.15):
        cyl((u,y+11.92,.69),.18,1.78,steel,16)


def bank(x,y,z,w):
    # 机位夹在原有纵向风管之间。跨池检修桥搭上两侧池壁，梁底让出配气干管。
    steel,al=paint('钢'),paint('铝')
    v=y+(7 if y==-265 else -3)
    deck=z+1.64
    box((x,v,deck-.1),(w,2.66,.2),paint('池'))
    for s in (-1,1):
        box((x+s*(w/2-.12),v,z+1.07),(.45,2.67,.76),paint('池'))
        for h in (.51,1.06):
            rod((x-w/2,v+s*1.26,deck+h),(x+w/2,v+s*1.26,deck+h),.031,paint('黄'))
        count=round(w/2.8)
        for k in range(count+1):
            u=x-w/2+k*w/count
            rod((u,v+s*1.26,deck),(u,v+s*1.26,deck+1.06),.032,steel)
    pitch=4 if x in (-37,75) else 7
    for j in range(4):
        target={-112:-111,-37:-40,75:66,273:267}[x]+(j-2)*11
        u=x-w/2+(int((target-x+w/2)/pitch)+.5)*pitch
        for s in (-1,1):
            box((u+s*1.15,v,z+.76),(.26,2.41,1.48),paint('池'))
        cyl((u,v,z+.81),.23,1.61,steel,16)
        cyl((u,v,deck+.094),.85,.19,al,24)
        cyl((u,v,deck+.38),.61,.46,steel,20,.48)
        cyl((u,v,deck+.66),.53,.16,al,24)
        cyl((u,v,deck+1.08),.4,.75,paint('泵'),24)
        for i in range(16):
            a=tau*i/16
            box((u+.42*cos(a),v+.42*sin(a),deck+1.07),(.084,.034,.63),paint('泵'),a)
        cyl((u,v,deck+1.48),.47,.16,steel,24)
        cyl((u,v,deck+1.59),.47,.089,al,24,.38)
        for k in range(-3,4):
            box((u,v+.084*k,deck+1.637),(.59-.028*k*k,.038,.011),steel)
        box((u+.52,v,deck+1.05),(.26,.45,.37),paint('泵'))
        rod((u+.56,v,deck+.91),(u+.95,v,deck+.19),.047,steel)
        rod((u+.95,v,deck+.19),(u+.95,v+.99,deck+.19),.047,steel)
    box((x,v+.97,deck+.117),(w,.18,.18),steel)
