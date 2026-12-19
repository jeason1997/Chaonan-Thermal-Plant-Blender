"""厂区外围的设备、通廊及接驳车，坐标接续 coast 内的厂房。"""
from geo import box,cyl,rod,mat,group,tree
from random import Random

r=Random(724)
steel='a8a8a7'
ink='34383f'
edge='cdc7bc'
S=(-1,1)


def van(x,y,swap=False):
    tone=r.choice(('b0aba4','f3eee7','77443b','4d5862','424549'))
    def block(u,v,z,w,d,h,c):
        if swap:box((x+v,y+u,z),(d,w,h),c)
        else:box((x+u,y+v,z),(w,d,h),c)
    block(0,0,.57,4.62,1.92,.74,tone)
    block(-.24,0,1.17,3.12,1.76,.59,ink)
    block(-.34,0,1.48,2.87,1.79,.12,tone)
    for i in S:
        block(0,.87*i,1.22,.14,.13,.58,tone)
        block(2.34,.64*i,.68,.09,.52,.22,edge)
        block(-2.32,.65*i,.68,.08,.41,.22,'ad4734')
        for j in S:
            block(1.48*i,.95*j,.31,.62,.23,.55,ink)


def pump(x,y,z,k):
    # 机座、排风扇、配套的短风道与支管
    box((x,y,z+.11),(2.75,3.26,.24),'716b65')
    box((x,y,z+.71),(2.3,2.76,1.17),edge)
    cyl((x,y,z+1.38),.91,.23,steel,16)
    cyl((x,y,z+1.52),.77,.09,ink,16)
    for d in range(-2,3):
        box((x+d*.244,y,z+1.594),(.046,1.14,.061),steel)
    cyl((x,y,z+1.63),.19,.21,steel,10)
    rod((x,y,z+.59),(x,y+k*2.3,z+.59),.216,steel)


def treatment():
    group('回用水 · 池岸与通廊')
    # 每栋屋顶保留大片空铺面，沿分格缝做维修带和局部防水补丁
    patch=mat('防水卷材 · 旧屋面','746e69',rough=.85,weather=.51,scale=.49)
    for x,w in ((-121,57),(-26,50)):
        h=9.93
        for s in S:
            X=x+s*(w/2-1.22)
            box((X,-191,h+.03),(.4,57,.061),'575657')
            for j in range(6):
                v=-216+j*10
                box((X,v,h+.09),(.54,.75,.08),steel)
                box((X,v,h+.144),(.41,.44,.03),ink)
        for j in (0,1,2):
            pump(x-w*.26+j*3.71,-216,h,1)
        rod((x-w*.26-1,-213.7,h+.6),(x-w*.26+12,-213.7,h+.6),.18,steel,8)
        for k in range(6):
            X=x-w/2+5+k*6
            v=r.choice((-175,-201,-190))
            box((X,v,h+.026),(r.uniform(2,4),r.uniform(3,8),.046),patch)
        for v in (-180,-207):
            X=x+w*.31
            box((X,v,h+.2),(2.36,2.69,.41),edge)
            box((X,v,h+.45),(2.28,2.58,.11),'66615c')
    for x,y,d in [(5,-183,74),(19,-244,54),(126,-179,53)]:
        box((x,y,-.143),(3.12,d,.114),'77736e')
        for i in S:
            box((x+i*1.48,y,-.075),(.085,d,.044),'e8dfbe')
        for v in (y-d*.22,y+d*.24):van(x,v,True)
    for v in (-305,-381):
        for x in (-90,36,141,261):van(x,v+1.36)
    # 曝气池外侧走线，主管及独立检修桥
    for x in (170,257):
        for i in S:
            u=x+37.5*i
            for t in range(21):
                box((u,-202+t*3,3.5),(.077,.08,1.04),steel)
            for h in (3.52,4.02):
                rod((u,-202,h),(u,-142,h),.061,'a7946f',5)
            for v in (-196,-179,-155):
                box((u-i*1.5,v,3.51),(2.96,2.11,1.09),'8c827a')
                cyl((u-i*1.5,v,4.26),.56,.47,steel,10)
                rod((u,v,3.82),(u-i*4,v,3.82),.27,steel)
                cyl((u-i*4,v,3.1),.28,1.53,steel,10)
    for v in (-308,-379):
        for x in (-109,-42,73,180,267):
            for u in (-18,18):
                tree(x+u,v-1.8,r.uniform(3.,6.2),int(x+u))
    for v in (-308,-383,-228):
        for X in range(-129,300,24):
            cyl((X,v,3.4),.128,7.3,steel,6)
            rod((X,v,6.85),(X,v+1.69,7.55),.093,steel,5)
            box((X,v+1.58,7.49),(.39,1.04,.2),'c4baa3')


def park():
    group('印染园区 · 排风设备和厂区接驳')
    # 深色连跨厂房的高窗、排风风帽，窗台及两端泄水管
    h=7*4.6
    for j in range(6):
        Y=292+24*j
        for x in (67,135):
            box((x,Y,h+.65),(3.18,11,.87),ink)
            box((x,Y,h+1.18),(3.54,11.3,.24),'77828a')
            for i in S:box((x+i*1.54,Y,h+.76),(.18,11.1,.174),edge)
        for i in S:
            X=102+i*44.41
            cyl((X,Y,h*.5),.182,h,'6e6f73',8)
            for z in (6,15,24):box((X,Y,z),(.66,.59,.25),steel)
        for t in range(2):
            x=113+t*3.8
            cyl((x,Y,h+1.17),.85,1.94,steel,10)
            cyl((x,Y,h+2.29),.99,.36,'716f71',10)
            cyl((x,Y,h+2.65),1.06,.44,edge,10,.25)
    for x in (92,115):
        for i in range(12):
            Y=276.92
            z=8.95+i*1.95
            box((x,Y,z),(16.6,.49,.26),'c2c1bd')
        for u in (-8.1,0,8.1):
            box((x+u,Y,19.75),(.43,.81,22.18),edge)
    # 不同开间的挑檐和幕墙竖框，避免遮挡原有窗洞
    for x,y,w,d,n,c in [(25,331,56,51,6,'666368'),(214,325,105,72,8,'a4a6a8'),
                         (287,263,64,39,5,'878582'),(21,419,53,97,4,'908578'),
                         (287,413,65,70,7,'6f747b'),(229,510,124,45,8,'bcb7af')]:
        z=n*4.6
        v=y-d/2-.58
        for s in S:
            X=x+s*w*.323
            box((X,v,z/2),(2.01,1.36,z+1),c)
            box((X,v-.64,z/2),(.68,.32,z+1.73),edge)
            box((x+s*(w*.5+.29),y,z-.24),(.73,d,1.23),c)
        if x!=287:
            for j in range(1,n):
                box((x,v,j*4.6),(w+.91,.84,.32),c)
        box((x,v-2,5.45),(w*.42,5.25,.58),c)
        for s in (-1,0,1):
            box((x+s*w*.192,v-4,2.6),(.43,.44,5.37),steel)
        for i in range(3):
            X=x+w*.24+i*2.7
            pump(X,y-d*.375,z+.21,1)
    for x,y,w in [(85,271,105),(29,364,49),(263,367,98),(22,483,55)]:
        box((x,y,-.144),(w,5.9,.104),'716e69')
        for s in S:box((x,y+s*2.65,-.075),(w,.14,.055),edge)
        for j in range(int(w/16)):
            X=x-w*.5+8+j*16
            van(X,y+r.choice(S)*1.22)
            tree(X+4,y-3.74,r.uniform(3.85,6.4),j)
    for y in range(248,615,43):
        van(-27,y,True)
        van(329,y+4,True)
        tree(-19,y+1,r.uniform(4,8),y)
    for x in range(-123,304,25):
        if not -24<x<2:van(x,210)
        if not -24<x<2:tree(x,220,r.uniform(3.74,7.5),x)


def build():
    treatment()
    service()
    park()



def service():
    group('南部辅房 · 进风格栅与附属堆场')
    # 与主体开间共用尺寸，卷帘门位置不设置进风百叶
    for x,y,w,d,n in [(-121,-191,57,59,2),(-26,-191,50,59,2),(-72,-178,36,79,1),
                        (27,-161,33,15,1),(73,-160,36,17,1),(62,-183,74,11,1),
                        (12,-238,11,75,1),(76,-206,96,13,1),(-50,-345,20,43,2)]:
        for side in range(4):
            i=side%2
            s=1 if side<2 else -1
            a,b=(d,w) if i else (w,d)
            def tile(q,t,z,l,v,h,c):
                off=s*(b/2+t)
                box((x+off,y+q,z) if i else (x+q,y+off,z),(v,l,h) if i else (l,v,h),c)
            bays=max(2,int(a/5.3))
            tile(0,.37,-.121,a,.79,.21,'a59d8c')
            tile(0,.103,.21,a,.14,.32,'635f58')
            if n==2:tile(0,.12,4.61,a,.21,.16,'aca6a0')
            for j in range(bays):
                q=a*((j+.5)/bays-.5)
                if (j==bays//2 and not i) or (a>28 and j%6==3):
                    for sign in S:
                        tile(q+sign*1.84,.4,1.92,.16,.26,3.71,'858488')
                        tile(q+sign*1.84,.55,.49,.144,.083,.92,'b89548')
                        for z in [.27,.62]:tile(q+sign*1.84,.601,z,.145,.033,.116,ink)
                    tile(q,1.32,-.034,4.27,2.61,.21,'958f89')
                elif (j+side)%3 or i:
                    length=(2.14 if w>=46 and d>=35 else a*.48/bays)+.05
                    tile(q,.277,2.76,length,.13,1.84,'333739')
                    for k in range(10):
                        tile(q,.38,1.93+k*.186,length,.213,.068,'7a7b7d')
                    for k in S:tile(q+k*length/2,.35,2.78,.12,.31,2.08,steel)
                    tile(q,.44,3.83,length+.3,.82,.132,'aaa7a1')
                if j%3==0:
                    for z in range(1,int(n*4.3),2):
                        tile(q-a*.5/bays+.34,.23,z,.21,.14,.083,'595c5e')
    for y in [-298.5,-312.5,-378.5]:
        for x in [-112,-37,75]:
            if x==-37 and y< -310:continue
            for j in range(5):
                u=x-24+j*12
                box((u,y,3.56),(.42,.44,7.56),steel)
                box((u,y,7.34),(.64,2.63,.27),edge)
                box((u,y,1.26),(.88,.89,2.92),'89837a')
            for j in [-1,0,1]:
                rod((x-24,y+j*.78,7.71),(x+24,y+j*.78,7.71),.25,'868a89')
