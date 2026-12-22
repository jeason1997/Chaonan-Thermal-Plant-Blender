"""沿主厂房南北排布的五套锅炉、除尘、输煤和汽机房。长度单位为米。"""
from geo import lamps, box, cyl, rod, mesh, group, mat
from math import hypot,pi,sin,cos
from random import Random

S=(-1,1)
dark='38393b'
frame='9b9c9b'
yellow='bf9658'
silver='c8c9c9'
iron='737578'
wall='d3cfc8'
blue='12699f'
black='24282b'


def roof(x,y,z,a,b,rise,m,t=.15):
    # 屋面、屋脊与两端山墙，a/b 是屋檐的半长、半宽
    v=[(x+i*a,y+j,z+h) for i in S for j,h in
       [(-b,-t),(b,-t),(b,0),(0,rise),(-b,0)]]
    f=[(4,3,2,1,0),(5,6,7,8,9)]
    f.extend((i,(i+1)%5,(i+1)%5+5,i+5) for i in range(5))
    mesh(v,f,m)
    box((x,y,z+rise+.035),(2*a+.04,.26,.08),m)


def rail(x,y,z,dx,dy,m=yellow):
    n=round(hypot(dx,dy)/2.2)+1
    for i in range(n+1):
        box((x+dx*i/n,y+dy*i/n,z+.54),(.05,.05,1.08),m)
    for h in (.53,1.06):
        box((x+dx*.5,y+dy*.5,z+h),(abs(dx)+.05,abs(dy)+.05,.05),m)


def pipe(r,m,*path):
    for a,b in zip(path,path[1:]):
        rod(a,b,r,m,n=10)


def rear(x,y,h,a,b,j,L,big):
    # 靠汽机房一侧伸出的蓝色封板，槽型折边、上层百叶与下层检修窗
    e=x+a
    box((e-.7,y,h-7.58),(6.84,1.56*b,4.56),panel)
    box((e-.7,y,h-5.24),(7,1.58*b,.17),iron)
    box((e-.7,y,h-9.93),(6.88,1.57*b,.18),iron)
    for d in range(-21,22):
        box((e+2.74,y+b*.0355*d,h-7.56),(.052,.046,4.44),'255a7c')
    for i in S:
        v=y+i*b*.775
        box((e+.43,v,h-7.4),(2.51,.18,1.42),black)
        for d in range(3):
            box((e-.28+.77*d,v+i*.095,h-7.4),(.66,.09,1.31),glass)
        box((e+.14,v,h-5.21),(5.5,.1,.25),'a2b3c0')
        box((e+.14,v,h-7.57),(.13,.21,4.6),blue)
        box((e-.34,y+i*b*.65,h-3.78),(.38,.36,3),frame)
    for z in [h-3.65,h-10.38]:
        box((e-1.08,y,z),(1.76,1.23*b,2.1),dark)
        for k in range(-4,5):
            box((e-.154,y+k*b*.132,z),(.11,.115*b,1.55),glass if z>h-5 else iron)
    for d in ((-1,1) if big else (-1,0,1)):
        v=y+d*b*(.355 if big else .475)
        box((e+2.77,v,h-7.43),(.13,2.32 if big else 1.28,1.53),black)
        if not big:box((e+2.86,v,h-7.43),(.08,1.21,1.44),'eee7da')
        else:
            for s in (-1,0,1):
                box((e+2.87,v+s*.728,h-7.43),(.08,.66,1.56),glass)
    for i in S:
        for k in range(5):
            u=e-.57-k*.47
            v=y+i*(j-.45)
            z=h-13-k*1.8
            pipe(.19,lining,(u,v,8.5),(u,v,z-.76),(u,v-i*.67,z),(x,v-i*.67,z))
        for k in range(4):
            z=7+k*9.2
            for v in [y-i*j*.6,y+i*(b-.52)]:
                rod((e-.32,v,z),(e-.32,v,z+8.8),.16,lining)


def front(w,y,L,h,j,big):
    # 西侧保温箱、护板边角和门孔加固条。不同容量的锅炉管路布置不同
    d=j*(.81 if big else .76)
    lo=1.33*L
    hi=h-9
    box((w+3.2,y,(lo+hi)/2),(3.65,d*2,hi-lo),lining)
    for k in range(1,7):
        z=.32+k*L
        if k==6 and not big: continue
        box((w+.91,y,z+L*.47),(.87,d*2-.19,L*.9),blanket if k==1 else lining)
        n=9 if big else 6
        for t in range(n+1):
            v=y+d*(2*t/n-1)
            box((w+.48,v,z+L*.46),(.14,.074,L*.89),iron)
        for off in ([.06,.82] if k==1 else [.06,.32,.8,.85]):
            box((w+.40,y,z+L*off),(.21,d*2+.18,.11),iron)
        if k==1: continue
        # 小炉两层集箱检修口，大炉一层折返弯头
        if big and k==3:
            box((w+.26,y,z+L*.45),(.37,d*1.83,2.97),'525258')
            for n in range(8):
                v=y+d*(n-3.5)*.186
                pipe(.199,silver,(w+.1,v,z+4.03),(w-.13,v,z+3.72),
                     (w-.13,v,z+1.96),(w-.13,v-.21,z+1.71),(w+.22,v-.51,z+1.71))
        elif k in (2,3):
            for n in range(12):
                v=y+d*(n-5.5)*.155
                box((w+.21,v,z+L*.43),(.4,.39,L*.52),lining)
                for t in (.22,.54):
                    rod((w+.17,v,z+L*t),(w-.2,v,z+L*t),.163,iron,8)
                    rod((w-.24,v,z+L*t),(w-.19,v,z+L*t),.195,silver,8)
        else:
            for i in S:
                box((w+.13,y+i*d*.52,z+L*.45),(.42,.88*d,.61*L),lining)
                box((w-.12,y+i*d*.52,z+L*.48),(.13,d*.94,.11),silver)
    for i in S:
        v=y+i*d
        for k in (1,2,3,4,5):
            z=.32+k*L
            rod((w,v,z+.39),(w,v,z+L-.49),.178,frame,8)
            for t in range(5):
                u=w+1+t*.52
                pipe(.135,iron,(u,v+i*.44,z+.1),(u,v+i*.44,z+L*.78),(u+.28,v,z+L-.4))
            box((w-.64,y+i*j,z+.41),(.56,.73,.64),iron)
            if k in (2,3,4):
                box((w-.93,y+i*(j+.36),z+.49),(1.6,1.39,.16),walk)
                rail(w-1.66,y+i*j-.51,z+.53,0,1.09)
    # 检修层伸出炉墙的连续通道、仪表和下联管。老炉下部留两排检查口
    for k in range(2,6):
        z=.3+k*L
        ex=j+1.05
        if big and k==4:continue
        rail(w-1.4,y-ex,z+.17,0,2*ex,walk)
        box((w-1.06,y,z+.01),(.91,2*ex,.25),walk)
        for i in S:
            u=w-1.12; v=y+i*j
            rod((u,v,z),(w+.1,v,z-1.18),.126,iron,4)
            if not big or k<4:
                box((u,v,z+.46),(.42,.65,.82),lining)
                box((u-.23,v,z+.54),(.08,.48,.18),'6c6764')
        for r in range(-7,8):
            box((w-1.52,y+r*ex/7,z+.56),(.069,.079,1.19),frame)
        if k==2 or (k==3 and not big):
            for t in range(4):
                box((w-.38,y,z+L*(.23+.142*t)),(.19,2*d,.071),blanket)
            for s in range(7):
                v=y+d*(s-3)*.273
                rod((w-.46,v,z+.38),(w-.46,v,z+1.73),.155,lining)
    # 灰色防雨挑檐和顶层进气窗
    box((w+2.61,y,h-5.21),(4.63,2*j,3.39),black)
    if not big:
        box((w-1.49,y,h-7.69),(1.37,4.11,1.19),lining)
        for i in S:
            u=w-2.3
            v=y+i*1.47
            pipe(.17,silver,(w-.62,v,h-4.8),(u+.28,v,h-4.8),(u,v,h-5.06),(u,v,h-7.25),(u+.17,v,h-7.42),(w-.5,v,h-7.42))
            if i>0:rod((u-.04,y+i*1.65,h-5.03),(u-.04,y-i*1.65,h-5.03),.122,silver,8)
            for n in range(4):
                box((w-1.55,v+i*.49*n,h-8.76),(.19,.14,1.53),iron)
    for n in range(8):
        box((w+.23,y+j*(n-3.5)/4,h-5.13),(.18,j*.232,2.24),glass)
    if big:
        # 中心十字撑仅覆盖中部三层，上下保留管束与下部灰斗
        for i in S:
            rod((w-.94,y+i*j,3.1*L),(w-.94,y-i*j,5.85*L),.235,frame,4)
            box((w-.61,y+i*j,4.5*L),(.29,.35,3.7*L),frame)
            for z in (3.12*L,5.82*L):
                box((w-.87,y+i*j,z),(.52,.77,.63),frame)
        box((w-1.,y,4.48*L),(.47,.92,.91),frame)
        box((w+.08,y,h-9.18),(2.22,2*j,4.5),blanket)
        # 原片 38、48 大炉围板的六个突出检查口，底部为整幅浅色板
        box((w-.04,y,L*1.54),(.16,1.91*d,L*.69),lining)
        box((w-1,y,h-11.43),(1.39,2*j+.15,.18),silver)
        for n in range(-5,6,2):
            box((w-1.123,y+n*j*.147,h-9.57),(.231,.811,.317),'deded8')
        for n in range(-13,14):
            box((w-.45,y+n*j*.074,h-12.7),(.25,.12,2.41),iron)
    else:
        box((w-1.36,y,h-8.36),(3.2,j*2,.22),silver)
        # 西立面检修层下沿为一整条浅灰色挡雨板，双立管上翻到檐底
        box((w-2.881,y,h-8.92),(.134,2*j+.25,1.28),lining)
        for i in S:
            box((w-1.12,y+i*1.33,h-5.3),(.31,.34,6.02),lining)
            box((w-1.18,y+i*1.01,h-15.89),(.252,.28,11.24),frame)
            for k in range(3):
                box((w-1.27,y+i*1.01,h-12.45-3.43*k),(.33,.34,.12),iron)
        box((w-.34,y,h-9.21),(2.12,j*1.98,1.21),lining)
        box((w-.34,y,h-10.12),(2.25,j*1.85,.49),iron)
        box((w-.24,y,h-7.63),(1.23,5.66,1.28),dark)
        for n in range(-20,21):
            box((w-.94,y+n*.132,h-7.53),(.09,.069,1.09),iron)
        rail(w-2.87,y-j,h-8.24,0,2*j,frame)
        for i in S:
            v=y+i*1.14
            pipe(.134,silver,(w+1.4,v,h-3.65),(w-1.52,v,h-3.65),
                 (w-1.81,v,h-3.95),(w-1.81,v,h-7.28),(w-1.57,v,h-7.55),(w+.03,v,h-7.55))
            v=y+i*(j+1.57);z=5*L+1.3
            pipe(.24,silver,(w+2,v,z+3.53),(w-.31,v,z+3.53),(w-.74,v,z+3.12),
                 (w-.74,v,z+.46),(w-.74,v-i*.39,z),(w-.74,y+i*2,z),(w+.57,y+i*2,z))
            pipe(.13,blanket,(w-1.67,y+i*1.74,h-8.36),(w-1.67,y+i*1.74,z-.4),
                 (w-1.44,y+i*1.74,z-.72),(w+.56,y+i*1.74,z-.72))
            box((w-1.33,y+i*1.3,z),(.16,2.26,1.21),frame)
            for q in range(3):
                box((w-1.42,y+i*(q*.6+.58),z),(.1,.43,.84),iron)
        box((w-1.38,y,z-.66),(1.19,5.15,.21),silver)


def crown(w,e,x,y,a,b,h,big):
    # 不同年代的机组。新炉为双层外沿、内陷烤漆钢板，老炉留双坡泛水和消音器支架
    if big:
        m=enamel if y>-40 else faded
        box((x,y,h-1.06),(2*a+2.28,2*b+1.93,1.31),blue)
        box((x,y,h-.39),(2*a+2.28,2*b+1.9,.14),m)
        for i in S:
            u=x+i*(a+1.16)
            v=y+i*(b+1.01)
            box((u,y,h-.72),(.14,2*b+2.14,2.21),panel)
            box((x,v,h-.72),(2*a+2.32,.14,2.21),panel)
            box((u,y,h+.41),(.19,2*b+2.14,.09),'76a1b9')
            box((x,v,h+.41),(2*a+2.46,.19,.09),'76a1b9')
            u=x+i*a*.704
            box((u,y,h-.297),(.32,b*(1.7 if i==1 else .74),.063),patina)
            for d in ((-2.48,0,2.48) if i<0 else (-4.67,4.67)):
                cyl((u,y+d,h-.132),.41,.32,dark,n=12)
                cyl((u,y+d,h+1.59),.145,3.81,dark,n=10)
                cyl((u,y+d,h+3.02),.234,1.18,dark,n=10)
                cyl((u,y+d,h+3.51),.25,.16,silver,n=10)
                cyl((u,y+d,h+1.62),.206,.19,'787168',n=10)
        for t in range(-56,57):
            box((x,y+t*(b+.92)/56,h-.312),(2*a+2.07,.035,.025),m)
    else:
        roof(x,y,h-.88,a+1,b+1.15,1.15,cap,1.16)
        for i in range(-32,33):
            for s in S:
                rod((x+i*(a+.95)/32,y,h+.272),(x+i*(a+.95)/32,y+s*(b+1.13),h-.867),.019,cap,4)
        for t in S:
            box((x,y+t*(b+1.07),h-1.8),(2*a+2.3,.26,.45),'878787')
        for d in S:
            v=y+d*1.11
            u=w+1.74
            cyl((u,v,h+.92),.171,2.2,iron,n=10)
            cyl((u,v,h+1.46),.291,1.15,dark,n=12)
            box((u,v,h+.2),(1.12,.88,.19),patina)
            for s in S:
                box((u+s*.49,v,h+.83),(.06,.075,1.14),iron)
                rod((u+s*.54,v-.38,h+.21),(u-s*.31,v-.38,h+1.47),.044,iron,4)
            box((u,v,h+1.39),(1.23,1.11,.08),iron)
            box((e-3.15,y+d*.42,h+.38),(.08,.14,.42),iron)
        cyl((e-3.15,y,h+.97),.28,1.67,dark,n=12)
        cyl((e-3.15,y,h+.45),.54,.44,iron,n=10)
        box((e-3.15,y+3.21,h-.039),(.88,.64,.16),silver)
        for i in range(-2,3):
            cyl((x+i*5,y,h+.82),.047,1.19,iron,n=6)


def furnace(x,y,h,a,b,big):
    # 钢结构主框架、水平挑台和检修梯
    w=x-a; e=x+a; j=b-3.45
    L=(h-2)/8
    box((x,y,.16),(2*a+1.8,2*b+2,.36),'a99987')
    for i in S:
        for u in (w,x-a*.38,x+a*.34,e):
            box((u,y+i*b,h*.49),(.34,.31,h*.98),frame)
            box((u,y+i*b,.75),(1.05,1.05,1.5),iron)
        for u in (w,e):
            box((u,y+i*j,h*.49),(.42,.48,h*.98),frame)
        # 两侧爬梯；每层斜梯交替换向
        for k in range(8):
            z=.32+k*L
            u1=x+(-1)**k*4
            u2=x-(-1)**k*4
            for d in (0,1.05):
                v=y+i*(b-.12-d)
                rod((u1,v,z),(u2,v,z+L),.115,iron,n=4)
                rod((u1,v,z+1),(u2,v,z+L+1),.04,yellow,n=4)
                for t in (.2,.5,.8):
                    box((u1+t*(u2-u1),v,z+t*L+.5),(.05,.05,1),frame)
            for t in range(19):
                box((u1+(t+.5)*(u2-u1)/19,y+i*(b-.68),z+L*(t+.5)/19),(.44,1.04,.09),iron)
            if k%2==0:
                for q in S:
                    u=w if q==-1 else e
                    rod((u,y+i*b,z),(u-q*a*.65,y+i*b,z+L*2),.146,frame,n=4)
                    rod((u,y+i*b,z+L*2),(u-q*a*.65,y+i*b,z),.135,frame,n=4)
            if not big:
                rod((w,y+i*b,z),(w,y+i*j,z+L),.14,frame,n=4)
            elif k%2==0:
                rod((w,y+i*b,z),(w,y+i*j,z+L*2),.2,frame,n=4)
    for k in range(1,9):
        z=.32+k*L
        for i in S:
            box((x,y+i*b,z),(2*a,.34,.43),frame)
            box((x,y+i*(b-.75),z),(2*a,1.55,.23),iron)
            box((x+i*a,y,z),(.4,2*b,.42),frame)
            box((x+i*(a-.82),y,z),(1.75,2*b,.2),iron)
        if k<8:
            box((w-.42,y,z),(.95,2*j+.34,.19),walk)
            rail(w-.88,y-j,z+.09,0,2*j)
            for i in S:
                if i==1:rail(e,y-b,z+.12,0,2*b)
                for t in range(6):
                    box((w+t*a*.39,y+i*(b+.07),z-.36),(.15,.16,.71),iron)
            for t in S:
                rod((e-1,y+t*(b-.22),z-.1),(e-1,y+t*(b-.22),z-L),.07,frame)
        if k<=6 and k%2==0:
            for i in S:
                rod((e,y+i*b,z),(e,y-i*b,z+L*2),.22,frame,n=4)
    # 主体炉膛及侧面母管，减小体积，留出桁架之间的透空
    box((x+.51,y,h*.49),(a*1.23,b*.98,h*.84),'4a4b4c')
    box((x-a*.34,y,h*.51),(.95*a,1.33*j,h*.82),iron)
    for i in S:
        v=y+i*(b-1.93)
        for k in range(7):
            z=.32+L*k
            rail(w+.34,y+i*(b-.1),z+.28,2*a-.7,0,walk)
            for t in range(3):
                box((x,v,z+L*(.41+.083*t)),(1.38*a,.18,.24),iron)
            rod((x-5,v,z+.31),(x-5,v,z+L),.28,frame)
        for k in range(12):
            u=x-a*.54+k*a/10
            v=y+i*(j+.19+.16*(k%2))
            z=h-7-(k%4)*.55
            pipe(.22 if k%3 else .31,lining,(u,v,4),(u,v,z-.58),(u,v-i*.47,z),(u,y,z))
            for t in range(1,5):
                cyl((u,v,t*L+.79),.34,.175,iron,n=8)
        u=w+2; v=y+i*(b-1.82)
        pipe(.45,silver,(x+1,v,h*.43),(x+1,v,h-10.83),(x,v,h-9.83),
             (u+1,v,h-9.83),(u,v,h-8.83),(u,v,h-3))
        for k in range(3):
            rod((x+1,v,h-15.-k*4),(x+1,v,h-14.79-k*4),.55,frame)
    front(w,y,L,h,j,big)
    rear(x,y,h,a,b,j,L,big)
    crown(w,e,x,y,a,b,h,big)


def dust(x,y,w,big,z):
    # 布袋除尘器灰斗、烟道与低位输灰栈桥
    a,b=(9.61,9.63) if big else (8.46,6.43)
    h=21.45 if big else 19.65
    skin=mat('除尘器 · 铝板护套','b1b3b2' if big else 'd3cec5',.12,.58,.225,.63)
    box((x,y,h-6),(2*a,2*b,8.85),skin)
    box((x,y,h-1.14),(2*a-1.62,2*b-1.85,1.74),dark)
    for i in S:
        for j in (-1,0,1):
            u=x+i*(a-.32)
            v=y+j*(b-.32)
            box((u,v,6.1),(.49,.47,12.2),iron)
            box((u,v,5.1),(.87,.8,.26),frame)
            box((x+j*a,y+i*b,5.26),(.52,.52,10.5),frame)
        for n in range(-4,5):
            box((x+a*n/4,y+i*b,h-5),(.11,.14,9.6),frame)
        box((x,y+i*b,5.4),(2*a,.32,.35),iron)
        rod((x-a,y+i*b,.1),(x+a,y+i*b,10),.18,frame,n=4)
        rail(x-a,y+i*b,h-1.76,2*a,0)
        for j in S:
            u=x+i*a*.48; v=y+j*b*.49
            cyl((u,v,h-12.6),4.2 if big else 3.66,5.8,iron,n=4,r2=5.2)
            cyl((u,v,h-16.8),.49,2.7,iron,n=4,r2=4.2 if big else 3.66)
            cyl((u,v,(h-18.)*.5),.28,h-17.8,frame,n=8)
    tint=min([67,38,9,-21,-53],key=lambda q:abs(q-y))
    pal={67:"226bb6",38:"3c68a5",9:"4466a4",-21:"415e98",-53:"1d61a6"}
    dustcap=mat(f"除尘顶盖 · {tint}",pal[tint],.18,.41,.25,.24)
    roof(x,y,h,a+.54,b+.62,1.18,dustcap,.17)
    for k in range(-26,27):
        for i in S:rod((x+a*k/26,y,h+1.19),(x+a*k/26,y+i*(b+.62),h+.02),.02,dustcap,5)
    box((x,y,h+1.23),(2*a+1,1.51,.117),dustcap)
    # 西侧总管法兰与风机
    # 通向吸收塔的支管以 fans.inlet 给出的同一中心线为准
    u=x-a-4.8
    # 北台风机布在接头正下方，机壳退让渐扩段
    v=65.5 if y>60 else y
    if y>60:z=15.55
    box((u,v,(z+4)/2),(3.9,3.8,z-4),frame)
    rod((u,v-2.15,z-2),(u,v+2.15,z-2),2.19,iron,n=20)
    for i in S:
        box((u+i*1.7,v,(z-1)*.5),(.34,3.95,z-1),iron)
    if not big:box((u,v,9.2),(8.5,6.8,.31),'137faf')
    box(((x+a+w)*.5,y,6.36),(w-x-a,4.3,3.6),iron)
    for t in range(1,6):
        box((x+a+(w-x-a)*t/6,y,6.36),(.16,4.52,3.84),frame)


    # 钢板折边、竖向积灰和檐下检修栏
    for i in S:
        u=x+i*a
        v=y+i*b
        for n in range(-16,17):
            t=n/16
            box((u,y+t*b,h-6),(.051,.061,8.74),walk if n%8==1 else lining)
            box((x+t*a,v,h-6),(.062,.047,8.75),walk if n%6==1 else lining)
        for n in range(-4,5):
            box((u,y+b*n/4,h-1.12),(.12,.12,2.04),frame)
        box((u,y,h-1.78),(.91,2*b,.14),walk)
        rail(u+i*.39,y-b,h-1.68,0,2*b,walk)
        for k in range(3):
            box((u,y,h-10.52-.48*k),(.46,2*b,.23),iron)
        # 主烟道防雨挡板与电机散热肋
        for k in range(12):
            box((x-a-5.78+k*.18,(65.5 if y>60 else y)+i*2.26,z-2),(.082,.42,2.31),frame)
        for j in S:
            u=x-a-4.8+3.46*j
            box((u,y+i*2.83,4.64),(.22,.22,9.2),iron)
            rod((u,y+i*2.83,7.69),(u-j*1.29,y+i*2.83,9.13),.09,silver,4)
        for k in range(3):
            v=y+i*(b-.8-k*.48)
            rod((x+a,v,7.25),(w+1,v,7.25),.16,frame,8)
    box((x-a-4.8,y,5.55),(8.6,6.79,.3),iron)
    for i in S:
        rail(x-a-8.95,y+i*3.32,5.71,8.4,0)


def turbine(x,y,l,h):
    # 连续天窗和屋面通风器
    # 原片 38 号炉间可见的银灰竖板、48 号南端白墙
    skin=mat('抹灰 · 汽机间 · 素色墙板','d3d3cb',.025,.68,.126,.64)
    box((x,y,h/2),(21,l,h),skin)
    box((x+6,y,h-.5),(21,l-.5,1.26),'b7b4ae')
    from turbine_wall import turbine_wall
    turbine_wall(x,y,l,h,skin)
    box((x-7,y,h+.18),(8,l,.42),mat('汽机间磨损地坪','bbb6ae',.09,.68,.31,.67))
    box((x-10.35,y,h-2.93),(1.31,l,5.86),mat('汽机间护板','d3d0c9',.02,.71,.18,.84))
    for z in (3.19,4.23,4.96):
        rod((x-11.3,y-l*.5,z),(x-11.3,y+l*.5,z),.23,frame)
    for t in range(48):
        v=y-l/2+(t+.5)*l/48
        box((x-11.04,v,h-3),(.17,.115,5.45),iron)
        box((x-11.04,v,11.69),(.12,.15,19.21),iron)
        if t%3==0:
            box((x-11.24,v,2.66),(.49,.46,5.31),frame)
            box((x-11.18,v,h-3.06),(.39,.28,5.88),frame)
    rail(x-10.84,y-l/2,h+.41,0,l,frame)
    for i in S:
        v=y+i*l/2
        for t in range(6):
            for k in range(1,6):
                box((x-8+4.3*t,v,k*4.2),(1.95,.17,1.9),dark)
                box((x-8+4.3*t,v+i*.095,k*4.2),(.086,.07,1.92),frame)
        box((x+2.7,v,h+.28),(28.7,.39,.65),wall)
        box((x-11,v,h*.5),(.88,.52,h),wall)
    for t in range(24):
        v=y-l/2+(t+.5)*l/24
        if t==0:
            for k in range(1,6):
                box((x-10.63,v,4.21*k),(.34,1.62,1.81),dark)
        box((x-11.11,v,h-3.11),(.32,2.05,2.02),dark)
        if t==0:box((x-10.62,v,h-8.85),(.32,1.55,1.89),dark)
        box((x-10.6,v-2.76,h*.5),(.41,.5,h),skin)
        if t%6==3 and v>46:
            box((x-3.38,v,h+.42),(1.48,2.63,.82),silver)
            box((x-3.52,v,h+.91),(1.87,2.78,.24),frame)
        from streets import put
        from math import pi as turn
        if t%3==0:
            stages=round((h-1)/3.55)
            for j in range(stages):
                put('雨管',(x+17.3,v-2.84,j*(h-1)/stages),turn/2,(1.38,1.38,(h-1)/stages))
        for k in range(1,5):
            z=4.5*k
            box((x+17.355,v,z-2.15),(.13,l/24-.015,.051),frame)
            for f in (-1,1):box((x+17.321,v+f*l/48,z),(.048,.026,4.48),iron)
        box((x+17.387,v,.44),(.21,l/24-.012,.875),mat('混凝土 · 汽机间勒脚','736e62',rough=.86))
        if t%2:
            put('外机',(x+17.308,v,2.11),turn/2,(1.35,1.36,1.35))
        if t%4==2 and v>46:
            box((x-7.2,v,h+.68),(2,3.4,.75),silver)
            for i in S:
                cyl((x-7.2,v+i*.82,h+1.2),.64,.42,iron,n=12)

    # 00 号镜头，采光高侧窗与分段退台。由 x=109 的西沿反求顶高约 37–38 米
    for a,b,top in [(-70.9,-15.1,37.86),(-14.79,13.08,36.95),(13.35,44.29,36.89)]:
        v=(a+b)/2
        u=113.71
        box((u,v,(top+h+.33)/2),(8.81,b-a,top-h-.33),skin)
        box((u,v,top+.042),(8.96,b-a+.08,.11),'868988')
        rail(u-4.36,a,top+.13,0,b-a,frame)
        rail(u+4.36,a,top+.13,0,b-a,frame)
        n=round((b-a)/3.15)
        for j in range(n):
            t=a+(b-a)*(j+.5)/n
            box((u+4.43,t,top-2.11),(.17,1.91,1.71),'41484a')
            box((u+4.54,t,top-2.11),(.068,.073,1.72),frame)
            box((u+4.43,t,top-3.04),(.41,2.02,.14),skin)
    for k in range(9):
        box((x-10.59,y-l/2+.87+.61*k,h*.48),(.119,.062,h*.93),skin)


def chute(x,y,z,end,top):
    # 平行带式输送机封闭通廊
    slope=(top-z)/(end-x)
    for d,rise,r,m in [(2.8,0,2.3,'037fb8'),(2.96,2.45,.295,'e1ddd5'),(2.935,-2.31,.295,iron),(.144,2.83,.091,'f5eee3')]:
        p=[(a,y+d*j,u+rise+r*k) for a,u in [(x,z),(end,top)] for j,k in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        mesh(p,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    for i in range(30):
        a=x+i*(end-x)/30
        b=x+(i+1)*(end-x)/30
        h=z+slope*(a-x)
        for s in S:
            c=(a+b)*.5
            box((c,y+s*2.8,h+.34),(1.49,.08,.92),black)
            box((c,y+s*2.865,h+.34),(.071,.08,.92),frame)
            box((c,y+s*2.867,h-.137),(1.53,.078,.069),frame)
        if i%9==5:
            box((a,y,h-2.3),(1,6,.49),wall)
            for j in S:
                box((a,y+j*2.6,(h-2.35)/2),(.59,.62,h-2.35),wall)
                rod((a,y+j*2.6,h-2.4),(a,y-j*2.6,h-9),.17,wall,n=4)
    box((end,y,(top+3.5)/2),(7,7,top+3.5),wall)
    for j in range(7):
        box((end-3.51,y,4+j*4.3),(.1,1.5,1.9),dark)


def flash(x,y,a,b,h,big,n):
    # 雨篷泛水与压折。向阳坡的换板、纵向折缝及密封条让各片的高光略有区别
    rng=Random(n*673+13)
    for s in S:
        if big:
            v=y+s*(b+.76)
            box((x,v,h-.264),(2*a+1.89,.34,.116),gutter)
            box((x,v-s*.165,h-.22),(2*a+1.88,.038,.146),iron)
            for t in S:
                u=x+t*(a+.83)
                box((u,y,h-.25),(.36,2*b+1.52,.126),gutter)
                box((u,v,h-.173),(.46,.47,.05),dark)
                for r in range(-2,3):
                    box((u+r*.08,v,h-.134),(.033,.46,.045),iron)
                pipe(.113,iron,(u,v,h-.18),(u,v,h-2.24),(u-1.13*t,v-.53*s,h-2.74),
                     (u-1.13*t,v-.53*s,h-17.1))
                for z in range(3,16,3):
                    cyl((u-1.13*t,v-.53*s,h-z),.149,.118,frame,8)
            for j in range(5):
                u=x+rng.uniform(-.92,.92)*a
                box((u,v,h-.199),(rng.uniform(.57,1.78),.21,.024),wet)
        else:
            # 单片咬合板的边缘略翘，轻微改变每片法线
            for k in range(64):
                u=x+(k-32)*(a+.95)/32
                q=u+(a+.95)/32
                c=cap if rng.random()>.12 else recoat
                h1=h+.289+rng.uniform(.0,.013)
                h2=h-.858+rng.uniform(-.005,.01)
                v=y+s*(b+1.12)
                vs=[(t,y,j) for t,j in [(u,h1),(u+.034,h1+.036),(u+.07,h1+.036),(u+.107,h1),(q,h1-.005)]]
                vs+=[(t,v,h2+j-h1) for t,_,j in vs]
                mesh(vs,[(i,i+1,i+6,i+5)[::s] for i in range(4)],c)
            v=y+s*(b+1.16)
            box((x,v,h-.945),(2*a+2.11,.214,.191),gutter)
            for k in range(13):
                box((x-a+2*k,v,h-.949),(.052,.282,.226),iron)
            for t in S:
                u=x+a*t
                pipe(.092,iron,(u,v,h-.92),(u,v,h-2.04),
                     (u+t*.32,y+s*(b+.18),h-2.83),(u+t*.32,y+s*(b+.18),h-19.52))
            for j in (0,1):
                u=x+(-a+1.74 if j==0 else a-3.15)
                vv=y+(1.11*s if j==0 else 0)
                if j and s==-1:continue
                cyl((u,vv,h+.29),.404,.112,wet,14,.37)
                for dz in (.4,.74,1.78):
                    cyl((u,vv,h+dz),.344,.089,iron,12)
                if not j:
                    rod((u,vv,h+1.95),(u+.71,vv,h+.24),.022,frame,5)
    if big:
        for k in range(10):
            u=x+(-a*.704 if k%2 else a*.704)
            v=y+rng.choice((-2.48,2.48,0) if k%2 else (-4.67,4.67))
            # 密封胶周围污水积灰，受女儿墙排水沟约束
            v+=rng.uniform(-.87,.87)
            cyl((u,v,h-.288+k*.001),rng.uniform(.22,.49),.013,wet,13)
        for i in S:
            u=x+i*a*.704
            for d in ((-2.48,0,2.48) if i<0 else (-4.67,4.67)):
                cyl((u,y+d,h-.196),.498,.166,gutter,16,.341)
                cyl((u,y+d,h+.13),.266,.094,iron,12)
                for k in range(4):
                    t=pi/2*k
                    cyl((u+.301*cos(t),y+d+.301*sin(t),h+.038),.034,.107,iron,6)
                rod((u-.3,y+d,h-.14),(u-.14,y+d,h+.49),.041,iron,6)


def process(x,y,h,a,b,big,n):
    """西侧检修走道、动力缆、仪表柜、起重机和外置落灰管。"""
    w=x-a
    L=(h-2)/8
    rng=Random(113+n)
    j=b-3.45
    for i in S:
        v=y+i*(j+1.3)
        # 两侧采用不同颜色与管径；在平台转角向内绕开斜撑
        for k,r0 in enumerate((.163,.115,.081) if i==1 else (.201,.086)):
            u=w+.46+k*.427; vv=v+i*.52
            m=[iron,lining,gutter][k]
            h1=h-5.75-k*1.14
            pipe(r0,m,(u+2,vv,8.27),(u,vv,8.27),(u,vv,h1-.36),(u+.36,vv,h1),
                 (u+4.25,vv,h1),(u+4.25,vv-i*4.4,h1))
            for z in range(10,int(h1),4):
                cyl((u,vv,z),r0+.052,.092,frame,10)
                if rng.random()<.31:cyl((u,vv,z+.171),r0+.022,.172,rng.choice(('8a7353','a99f73','787f70')),8)
        for k in range(2,7):
            z=.32+k*L
            box((w+.66,v,z+.47),(1.83,.2,.17),iron)
            box((w+.34,v,z-.27),(1.16,2.13,.23),gutter)
            if (k+n+(i==1))%3==0:
                box((w-.54,v,z+.83),(.41,.92,1.37),blanket)
                box((w-.76,v,z+1.08),(.063,.54,.263),dark)
                for q in range(5):
                    box((w-.778,v,z+.37+q*.081),(.071,.63,.037),iron)
                rod((w-.54,v,z+1.55),(w+.41,v,z+1.98),.056,dark,6)
            else:
                # 保温短接、阀芯与红色手轮
                rod((w+.56,v,z+.67),(w-.81,v,z+.67),.137,frame,10)
                rod((w-.74,v,z+.67),(w-.86,v,z+.67),.272,iron,10)
                rod((w-.86,v,z+.67),(w-1.14,v,z+.67),.086,iron,6)
                rod((w-1.14,v,z+.67),(w-1.2,v,z+.67),.209,'a84934',10)
            # 灰尘附着的防滑花纹板和平台踢脚
            if not (k==4 and big):
                box((w-1.54,y+i*(j+.98)*.5,z+.202),(.062,j+.98,.156),gutter)
                for u in range(int(j)):
                    box((w-1.014,y+i*(u+.72),z+.134),(.81,.047,.026),frame)
            t=x+i*a*.7
            for q in (0,.57):
                pipe(.099,iron,(t,y+i*(b+.29),z-1.47),(t,y+i*(b+.29),z-.75-q*.3),
                     (w,y+i*(b+.29),z-.75-q*.3),(w,v,z-.75-q*.3))
        # 外置电缆托盘，法兰和检修灯
        for q in range(2):
            u=w+4+q*.29
            box((u,y+i*(b+.24),h*.46),(.209,.12,h*.75),dark)
            for z in range(5,int(.82*h),3):
                box((u,y+i*(b+.12),z),(.32,.41,.122),frame)
        for z in (L*2+3,L*4+3,L*6+2):
            rod((w,y+i*b,z),(w-.93,y+i*b,z+.3),.061,iron,6)
            box((w-.94,y+i*b,z+.28),(.58,.44,.191),iron)
            lamps.append(('检修',w-.94,y+i*b,z+.184))
            box((w-.94,y+i*b,z+.16),(.49,.38,.055),'f1dfb7')
    # 起吊悬臂按机组交错布置
    sign=(-1 if n%2 else 1)
    v=y+sign*(b-1.39)
    z=.32+5*L
    cyl((w+.24,v,z+1.51),.155,3,iron,12)
    box((w-1.02,v,z+3.05),(3.07,.28,.29),frame)
    rod((w+.23,v,z+1.57),(w-1.69,v,z+2.99),.088,frame)
    box((w-2.16,v,z+2.78),(.51,.52,.41),yellow)
    for d in S:
        rod((w-2.16,v+d*.114,z+2.78),(w-2.16,v+d*.036,z+1.34),.023,dark,6)
    box((w-2.16,v,z+1.29),(.22,.31,.36),gutter)


def ash(x,y,w,big,n):
    # 气力输送仓泵、卸灰阀与落地输灰母管，检修栈道有青蓝色弧形雨篷
    a,b=(9.61,9.63) if big else (8.46,6.43)
    h=21.45 if big else 19.65
    for s in S:
        v=y+s*b
        for i in S:
            u=x+i*a*.48
            vv=y+s*b*.49
            cyl((u,vv,.97),.76,1.25,frame,12)
            cyl((u,vv,1.75),.77,.41,iron,12,.35)
            cyl((u,vv,.37),.82,.13,patina,12)
            rod((u,vv,.93),(u,v,.93),.161,iron,8)
            box((u,vv+.67,1.42),(.54,.63,.36),'8c623a')
            rod((u,vv,1.4),(u+.99,vv,1.4),.094,frame,8)
        rod((x-a,v,.93),(x+a+4.7,v,.93),.234,iron,10)
        for q in range(10):
            u=x-a+q*2
            rod((u,v,.93),(u+.106,v,.93),.291,frame,8)
        # 钢板错缝反光和竖向接缝下方的氧化
        for k in range(15):
            u=x+a*(k-7)/8
            height=1.14+.118*((n+19*k)%13)
            box((u,v+s*.025,h-1.91-height*.5),(.09,.055,height),rust if (k+n)%4==0 else iron)
            box((u,v+s*.14,h-1.82),(.31,.27,.11),iron)
        box((x,v+s*.47,h-.19),(a*2+1,.22,.23),gutter)
        for i in S:
            u=x+i*(a-.24)
            pipe(.09,iron,(u,v+s*.52,h-.08),(u,v+s*.52,h-1.9),(u,v+s*.32,h-2.19),(u,v+s*.32,.45))
            for m in range(4):
                box((u,v+s*.25,1.6+4*m),(.31,.42,.096),frame)
    u=w-1.86 if not big else 66.34
    # 低跨输灰间屋面、伸缩缝、负压风机管道
    box(((67.45+w)*.5,y,8.49),(w-67.38,b*2+.85,.49),floor)
    for s in S:
        v=y+s*(b-.4)
        q=w-.66 if big else u
        box((q,v,4.21),(.58,.57,8.45),wall)
        rod((q,v,7.94),(q+1.7,v,6.29),.16,iron,4)
    m=mat('雨棚 · 青蓝'+str(n),'289ebb' if n%3 else '368ec3',.12,.44,.31,.7)
    for k in range(10):
        def arch(j,q):
            t=j*pi/10
            return u+1.36*cos(t),y+q*(b-.92),9.46+1.34*sin(t)
        mesh([arch(k,-1),arch(k+1,-1),arch(k+1,1),arch(k,1)],[(0,3,2,1)],m)
        for j in range(-4,5):
            rod(arch(k,j/4),arch(k+1,j/4),.041,frame,4)
    for i in S:
        box((u+i*1.36,y,9.081),(.11,2*b-1.84,.81),m)


def build():
    global wet,rust,gutter,recoat,floor
    wet=mat('泛水 · 旧密封胶','59575a',.27,.226,.32,.63)
    rust=mat('积锈 · 雨水缝','96755d',.22,.67,.46,.95)
    gutter=mat('镀锌板 · 沟槽','7d8386',.36,.48,.36,.74)
    recoat=mat('浅灰聚酯 · 局部换板','b9b3b2',.4,.235,.19,.31)
    floor=mat('混凝土 · 输灰平台','c2ad9c',.05,.69,.34,.45)
    global enamel,cap,faded,blanket,lining,panel,glass,walk,patina,frame,iron,silver
    enamel=mat('锅炉四 · 烤漆钢板','188cce',metal=.21,rough=.25,weather=.12)
    faded=mat('锅炉五 · 旧漆面','598bc3',metal=.21,rough=.253,weather=.225)
    cap=mat('锅炉浅灰铝皮屋面','b3b0ae',metal=.41,rough=.218,weather=.135)
    panel=mat('锅炉罩 · 海蓝彩钢','007dca',.09,.44,.27,.92)
    blanket=mat('锅炉 · 灰色隔热板','c7c6c4',.15,.57,.217,1.3)
    lining=mat('锅炉 · 炉墙银灰护板','bac2c8',.15,.45,.195,1.14)
    glass=mat('车间烟灰玻璃','8795a3',.16,.38,.21,.9)
    walk=mat('检修平台积灰','a28d77',.21,.58,.5,1.16)
    patina=mat('烟道雨渍','706668',.26,.58,.47,1.07)
    frame=mat('锅炉 · 浅灰型材','b6b9bb',.172,.53,.27,1.37)
    iron=mat('锅炉 · 灰色支架','8c8d90',.21,.51,.25,1.17)
    silver=mat('高温管铝箔','e0dfdf',.41,.41,.24,.8)
    rows=[67,38,9.8,-21,-53]
    group('汽机间与输煤廊道')
    # 38 与 48 号西立面角点交会，南墙止于 y=-73
    turbine(120,5.25,156.5,32.65)
    chute(37.2,84,16.7,114,35.7)
    box((62,2,4.26),(11,156,8.52),wall)
    box((62,2,8.63),(11.31,156,.25),'b1a699')
    # 低位输灰间两层外立面，出入口侧雨棚和沿墙电缆槽
    for z in (3.65,7.84):
        box((56.36,2,z),(.29,156.31,.28),lining)
    for t in range(28):
        v=-73+t*5.5
        box((56.34,v-2.61,4.06),(.39,.41,8.12),lining)
        box((56.32,v,5.76),(.087,.136,2.27),frame)
        if t%5==2:
            box((56.42,v,1.64),(.27,3.24,3.21),iron)
            for j in range(7):
                box((56.27,v,.29+j*.44),(.056,3.24,.075),dark)
            box((55.45,v,3.31),(2.1,4.3,.16),'547c9a')
        else:
            box((56.40,v,2.21),(.28,2.11,1.92),black)
        box((56.46,-73+t*5.5,5.76),(.24,2.89,2.21),dark)
    for i in S:
        rod((62+i,-76,9),(62+i,80,9),.29,silver)
        rail(62+i*5.4,-76,8.77,0,156)
    for n,y in enumerate(rows):
        big=n>=3
        x,h,a,b=(84,57.85,15.1,11.46) if big else (87.38,50.93,11.98,8.18)
        group(f'锅炉 {n+1:02} ｜钢结构、炉体与排气口')
        furnace(x,y,h,a,b,big)
        flash(x,y,a,b,h,big,n)
        process(x,y,h,a,b,big,n)
        group(f'烟道 {n+1:02} ｜除尘与风机')
        # 各除尘器位置单独交会；北三台并未与南两台共用同一纵轴
        u,v=[(47.2,67.45),(48,38),(48,10.45),(43.7,-20),(43.7,-51.37)][n]
        dust(u,v,x-a,big,14.29 if big else 16.5 if n==0 else 14.22)
        ash(u,v,x-a,big,n)
        for i in S:
            u=x+a-2
            pipe(.42,silver,(u,y+i*4,h-13),(u,y+i*4,18),(112,y+i*4,18))
        # 原片中台面至除尘器上段是灰色斜接风管，青蓝弧棚只在炉前
        A=u+(9.61 if big else 8.46)
        pts=[(xx,v+i*1.83,zz+j*1.52) for xx,zz in [(A-.12,14.1),(A+2.34,14.1),(62.1,10.3),(64.45,10.3)] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        mesh(pts,[(k+j,k+(j+1)%4,k+4+(j+1)%4,k+j+4) for k in (0,4,8) for j in range(4)]+[(12,13,14,15)],iron)
