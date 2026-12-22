"""潮南园区外围。坐标接续厂区内部的米制坐标，远景取自环拍中的轮廓。"""
from geo import box, cyl, rod, mesh, group, mat, tree
from math import sin, cos, pi, hypot
from random import Random

rng = Random(206)
r, pick = rng.uniform, rng.choice
ivory, steel, glass = 'ddd9d2', 'aaaeb2', '424952'
dirt, paving = 'a09077', 'aea59a'


def slab(x, y, w, d, z, c, thickness=.1):
    box((x,y,z-thickness*.5),(w,d,thickness),c)


def wood(x,y,h):
    seed=rng.randrange(100000)
    if -188<x<380 and -1210<y<1130 and h<=12:
        if seed%5==1:return
        x+=sin(seed)*.9
        y+=cos(seed)*2.12
        h*=.56+.56*(seed%17)/16
    tree(x,y,h,seed)


def grove(x0,y0,w,d,n,lo,hi):
    for _ in range(n):
        wood(r(x0,x0+w),r(y0,y0+d),r(lo,hi))


def road(x,y,w,d):
    slab(x,y,w+2,d+2,-.11,'aba59e')
    slab(x,y,w,d,-.075,'777573')
    v=d>w
    for sign in (-1,1):
        a=sign*(min(w,d)*.5-.7)
        slab(x+a*v,y+a*(1-v),.17 if v else w,d if v else .17,-.058,'dddad4',.025)
    for a in range(0,int(max(w,d))-4,10):
        slab(x if v else x-w/2+a+2,y-d/2+a+2 if v else y,.15 if v else 4,4 if v else .15,-.055,'d8cfac',.02)



def works(x,y,w,d,stories,roof=None,colour=None):
    """南侧泵房、仓库和地块边缘平房。按开间制作墙基、窗套、百叶与雨棚。"""
    h=4.3*stories+1.1
    metal=roof in ('8da6b8','768391')
    hall=w>=46 and d>=35
    tone=colour or pick(('c5c2c0','d2cdc9','dad6d3','b4b1ab'))
    wall=mat('抹灰 · 水处理区 '+tone,tone,weather=.37,scale=.37)
    roof=roof or pick(('797575','86827d','999897'))
    top=mat(('压型板 · ' if metal else '屋面水泥 · ')+roof,roof,metal=.24 if metal else 0,rough=.55 if metal else .82,weather=.3 if metal else .6,scale=.14)
    slab(x,y,w,d,h,wall,h+.36)
    slab(x,y,w+.18,d+.18,.67,'737578',.91)
    slab(x,y,w+.63,d+.63,h+.23,top,.25)
    for side in range(4):
        swap=side%2
        s=1 if side<2 else -1
        L=d if swap else w
        def trim(u,z,l,t,c,ext=.12,out=.03):
            v=s*((w if swap else d)/2+out)
            slab(x+v if swap else x+u,y+u if swap else y+v,ext if swap else l,l if swap else ext,z,c,t)
        bays=max(2,int(L/5.3))
        P=L/bays
        if not metal:trim(0,h+.94,L,.94,'b4b1ab',.29)
        trim(0,h-.24,L,.22,'b4b1ab',.26)
        for j in range(bays):
            a=P*(j+.5-bays*.5)
            for i in range(stories):
                if i==0 and ((j==bays//2 and not swap) or (L>28 and j%6==3)):
                    trim(a,3.78,3.9,3.83,'434445',.21)
                    trim(a,3.56,3.31,3.56,'575d61',.1,.14)
                    for k in range(1,10):trim(a,k*.34,3.3,.044,'747779',.08,.21)
                    trim(a,4.12,4.88,.17,'aab2ba',2.8,1.24)
                    for k in (-1,1):trim(a+2*k,3.91,.16,.63,'6a6865',1,.35)
                else:
                    z=i*4.3+3.67
                    dx=2.14 if hall else .48*P
                    trim(a,z+.16,dx+.24,2.17,'b4b1ab')
                    trim(a,z,dx,1.82,pick(panes),.14,.1)
                    trim(a,z-1.83,dx+.29,.15,'d2cdc9',.36)
                    trim(a,z,.083,1.83,'999692',.13,.17)
                    trim(a,z-.59,dx,.082,steel,.12,.15)
                    if j%4==2:
                        trim(a+1.85,z-.35,1.05,.74,'d3cfc8',.54,.31)
                        trim(a+1.84,z-.45,.65,.54,'797c7e',.11,.58)
            if j%3==0:
                trim(a-P/2,h,.33,h,'b4b1ab',.42)
                trim(a-P/2+.34,h,.14,h,steel,.19,.16)
    if metal:
        # 压型金属板接缝
        for i in range(1,int(w*1.4)):
            slab(x-w/2+i/1.4,y,.06,d+.4,h+.27,'8297ac',.07)
    elif not hall and roof!='be5e50':
        for i in range(int(w/14)):
            X=x-w/2+7+i*11
            slab(X,y,2.9,2.3,h+1.3,'b4b1ab',1.15)
            cyl((X,y,h+1.46),.82,.32,'535759',10)
            rod((X,y+1,h+.52),(X,y+d*.37,h+.52),.14,steel)
    else:
        for i in range(1,int(w/9)):
            slab(x-w/2+i*9,y,.072,d,h+.244,'615e59',.025)
        for i in range(1,int(d/9)):
            slab(x,y-d/2+i*9,w,.07,h+.244,'5b5854',.027)


def basin(x,y,w,d,c,depth=3.6):
    slab(x,y,w,d,depth,'aaa299',depth+.25)
    slab(x,y,w-1,d-1,depth+.02,c)
    for k in (-1,1):
        slab(x+k*w*.5,y,.5,d,depth+.7,'b7b1a9',1.1)
        slab(x,y+k*d*.5,w,.5,depth+.7,'b7b1a9',1.1)
    if y==-172:
        for k in (-1,1):
            rod((x-w*.5,y+k*d*.5,depth+1.55),(x+w*.5,y+k*d*.5,depth+1.55),.095,steel)
            for i in range(0,int(w),3):slab(x-w*.5+i,y+k*d*.5,.09,.09,depth+1.55,steel,1)
        slab(x,y,w,1.2,depth+.7,'897868',.7)
        return
    if x==187:
        slab(x,y,w,d,depth+.9,'b3a797',.94)
        for k in range(3):
            for j in range(3):
                X,Y=x+18*k-18,y+19*j-19
                cyl((X,Y,depth+1.6),4.6,1.2,'cac2b7',20)
                cyl((X,Y,depth+2.24),3.82,.15,'726c66',20)
                cyl((X,Y,depth+2.45),1,.4,'d3ccc2',10)
        return
    pitch=4 if x in (-37,75) else 7
    for i in range(1,int(w/pitch)):
        X=x-w*.5+i*pitch
        rod((X,y-d/2,depth+1.3),(X,y+d/2,depth+1.3),.12,steel)
        for j in range(7):
            slab(X,y-d*.5+2+j*d/7,.13,.13,depth+1.3,steel,1.1)
    for j in range(1,int(w/pitch)):
        slab(x-w*.5+j*pitch,y,.5,d,depth+.62,'b3aba5',.6)
    for j in range(1,int(d/14)):
        Y=y-d*.5+j*14
        slab(x,Y,w,1.2,depth+.74,'ccc6be',.7)
        for s in (-1,1):
            rod((x-w/2,Y+s*.54,depth+1.6),(x+w/2,Y+s*.54,depth+1.6),.06,steel,5)
        for i in range(0,int(w),6):
            slab(x-w/2+i,Y,.11,.11,depth+1.6,steel,.9)


def treatment():
    group('南区 · 中水回用与调节池')
    slab(85,-273,486,287,-.2,paving)
    for x in (-126,-26):
        for dx in (-8,8):
            X=x+dx
            cyl((X,-149,6.9),7.11,14,'4d7ab3',48)
            cyl((X,-149,14.4),7.14,1.1,'739dd0',48,.45)
            for h in (.35,7,13.8):
                cyl((X,-149,h),7.16,.12,'7896bf',48)
            cyl((X,-149,15.18),.45,.5,'434650')
            for a in (-.2,.2):
                rod((X+a,-141.82,0),(X+a,-141.82,14.5),.06,steel)
            for i in range(29):
                rod((X-.2,-141.82,i*.5),(X+.2,-141.82,i*.5),.04,steel)
    for x,y,w,d,n in [(-121,-191,57,59,2),(-26,-191,50,59,2),(-72,-178,36,79,1),(-73,-228,153,11,1)]:
        works(x,y,w,d,n,'84807e')
    for x,y,w,d in [(27,-161,33,15),(73,-160,36,17),(62,-183,74,11),(12,-238,11,75),(76,-206,96,13)]:
        works(x,y,w,d,1,'8da6b8')
    # 转运棚及箱体，罐前料场和泵房两侧装卸区
    for x in (-144,-89,-11,27,74,103):
        y=-143 if x<0 else -146
        slab(x,y,11,6,-.095,'816f5d')
        if x in (-89,-11,103):
            slab(x,y,7,5,2.9,'657067',3.1)
            slab(x,y,7.7,5.9,3.28,'7a8e87',.4)
            slab(x,y+2.52,4,.2,2.53,'39383b',2.55)
        else:
            for j in range(5):
                slab(x+j*1.6-3,y,1.53,2.1,1.5,'d2cdc9',1.65)
                rod((x+j*1.6-3,y-1.1,1.47),(x+j*1.6-3,y+1.1,1.47),.72,'d3cfc8',10)
    for X in (-133,-118,-34,-18):
        for j in range(3):
            rod((X+j*.4,-141.72,.55),(X+j*.4,-138,.55),.12,steel)
            rod((X+j*.4,-138,.55),(X+j*.4,-138,2.7),.12,steel)
            cyl((X+j*.4,-138,2.74),.29,.28,'944132',8)
    for x in (53,60):
        cyl((x,-149,7),2.7,14.5,ivory,24)
        cyl((x,-149,14.65),2.7,.82,ivory,24,.88)
        rod((x+2.72,-149,.2),(x+2.72,-149,14),.12,steel)
        slab(x,-149,7.4,6.3,.3,'969390',.53)
    dark=mat('曝气沟','212622',rough=.21,weather=.42)
    mud=mat('均化池','6f4230',rough=.23,weather=.58)
    for x in (-112,-37,75,187,273):
        for y in (-265,-345):
            if x==-37 and y==-345:
                slab(x,y,62,64,-.09,'866e59')
                works(x-13,y,20,43,2)
            else:basin(x,y,85 if x==75 else 64,66,dark if x!=273 else '3b2925',r(3.2,5.6))
    for x in (170,257):
        basin(x,-172,75,60,mud,2.3)
    for x in (240,274):
        basin(x,6,27,129,'5d6561')
        basin(x,130,29,86,'9b9d98')
    works(302,72,43,18,3,'be5e50','e4cca4')
    mesh([(279,61,14.5),(325,61,14.5),(325,83,14.5),(279,83,14.5),(288,72,18),(316,72,18)],[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],'b94c43')
    for x in (206,274):
        for j in range(3):
            X=x+j*11
            cyl((X,187,5),4.8,10,'8e8986',20)
            cyl((X,187,10.5),4.9,.9,'d1c8b9',20,1)
            for h in (1,9):cyl((X,187,h),4.89,.24,'635e5b')
    for y in (-387,-304,-220,-140,-98,-62,108):
        for x in range(143,323,11):
            slab(x,y,.46,.5,6.3,steel,6.6)
            slab(x,y,1,3,5.1,steel,.4)
        for k in (-1,0,1):
            rod((143,y+k,5.54),(322,y+k,5.54),.35,'83948c')
    for x in range(-143,-10,9):
        slab(x,-241,.44,.5,9,steel,9.2)
        for k in (-1,1):
            rod((x,-241,7),(x+k*3,-241,9),.15,steel,4)
        slab(x,-241,9,.8,9.4,'938f8b',.56)
    for x,y,w,d in [(204,10,20,120),(200,131,28,45),(304,160,36,21)]:
        works(x,y,w,d,2,'768391')
    for x in (222,249):
        cyl((x,85,5),7,10,'899292')
        cyl((x,85,10.2),7.25,.4,'535c5a')
    group('调节池 · 巡检通道与泵棚')
    for x in (-151,-75,1,124,227,313):
        road(x,-309,6,153)
        for j in range(7):
            wood(x+4,-375+j*20,r(3.8,6))
    for y in (-226,-305,-381):
        road(82,y,465,6)
        for j in range(0,443,14):
            slab(-143+j,y-4,.35,.55,4,steel,4.3)
        rod((-143,y-4,4),(298,y-4,4),.32,'57716c')
    for x in (-111,-40,66,267):
        for y in (-258,-348):
            if x==-40 and y==-348:continue
            for j in range(4):
                X=x+(j-2)*11
                slab(X,y,3,2.5,5.6,'c4b9a9',1.6)
                cyl((X,y,5.95),.87,.75,'76746a',10)
    for y in (-81,81,175):
        road(256,y,144,8)
        for x in range(192,324,9):wood(x,y+6,r(4,8))
    for x in (187,288,325):
        for y in range(-89,176,12):
            wood(x,y,r(4,8))
    for x in (208,240,272):
        works(x,-96,19,14,1)
    group('南区 · 蒸汽管廊和绿化带')
    for y in (-132.7,-131.4):
        rod((-158,y,5),(95,y,5),.53,'478e82',12)
        rod((-158,y,5),(-158,-405,5),.5,'478e82',12)
    for x in range(-158,96,10):
        slab(x,-132,.45,.45,5.8,steel,6)
        slab(x,-132,.5,3,4.5,steel,.33)
    for y in range(-136,-407,-10):
        slab(-158,y,.55,.55,5.6,steel,5.9)
    for x in range(-154,319,9):
        wood(x,-129.6,r(3.8,6))
        wood(x,-407,r(5,8))
    works(23,-395,62,16,3)
    works(113,-397,40,12,1)
    works(-103,-391,41,12,2)
    for x in (167,203,251):
        for i in range(4):
            slab(x+i*5,-395,4.2,8,1.4,'aca197',1.6)
            for y in (-398,-396,-394,-392):
                slab(x+i*5,y,3.6,1.5,1.47,'3f444a')
    for x in range(-145,307,52):
        for y in (-124,-117):
            if r(0,1)<.5:
                slab(x,y,10,2.65,2.85,pick(('b64531','864133','e8e4da')),2.45)
                slab(x+6.3,y,2.5,2.58,2.45,'786251',2.1)
                for dx in (-3,3,6):
                    rod((x+dx,y-1.4,.42),(x+dx,y+1.4,.42),.5,'282829')


def pylon(x,y,H):
    pts=[]
    for fac in (.04,.18,.31,.39,.47,.58,.69,.81,.93,1):
        z=H*fac
        a=H*(.018+.083*(1-fac)**2)
        q=[(x+a*i,y+a*j,z) for i,j in ((-1,-1),(-1,1),(1,1),(1,-1))]
        for i in range(4):
            rod(q[i-1],q[i],.224,'88878b',4)
            if pts:
                rod(pts[i],q[i],.278,'878589',4)
                rod(pts[i-1],q[i],.134,'827f7d',4)
                rod(pts[i],q[i-1],.134,'827f7d',4)
            else:
                rod(q[i],(q[i][0],q[i][1],0),.278,'878589',4)
        pts=q
    for frac in (.69,.81,.93):
        for s in (-1,1):
            end=(x+s*H*.1,y+s*H*.105,H*frac)
            for dz in (-.046,.046):
                rod(end,(x,y,H*(frac+dz)),.224,'88878b',4)
            rod(end,(end[0],end[1],H*frac-2),.15,glass,5)


def inside_bend(y):
    # 北段厂区扩至东侧，防护林随堤内道路外移。
    return (59*max(0,min(1,(y-182)/125,(1050-y)/246))
            +201*max(0,min(1,(y-733)/235,(1710-y)/316)))


def coastal():
    group('海堤 · 潮滩与海面')
    # 31、38、48 秒的海陆交界按海平面反投影。南端过岬角后转缓。
    def shore(y):
        return 1374+.442*max(-415,min(y,1690))+.26*max(-1390,min(0,y+415))
    for a,b,z,c in ((-15000,-71,-.36,mat('郊野','655f48',weather=.55,scale=.027)),
                    (-156,-83,-.1,'797778'),(-125,-118,.05,steel)):
        for y in (-5400,-1805,-415,1690):
            t={-5400:-1805,-1805:-415,-415:1690,1690:5400}[y]
            mesh([(shore(v)+q,v,z) for v,q in ((y,a),(y,b),(t,b),(t,a))],[(0,1,2,3)],c)
    beach=mat('潮滩','b7a48d',weather=.51,scale=.036)
    # 潮汐线和碎浪
    for j in range(-540,540):
        y=j*10
        def edge(t,d,z):
            return (shore(t)+15*sin(t/136)+4*sin(t/56)+1.2*cos(t*.13)+.7*sin(.89*t)+d,t,z)
        for a,b,z,c in [(-100,0,-.28,beach),(-16,1,-.24,'97887a'),(-.8,2,-.21,'d5d2bf'),(3,21,-.58,'596d6a')]:
            mesh([edge(y,a,z),edge(y,b,z),edge(y+10,b,z),edge(y+10,a,z)],[(0,1,2,3)],c)
        if j%3!=1:
            n=6+4*sin(.7*j)
            mesh([edge(y,n,-.31),edge(y,n+2,-.31),edge(y+10,n+1,-.31)],[(0,1,2)],'b7bcc0')
    for j in range(-360,360):
        y=j*8
        x=shore(y)-123
        wood(x+11*sin(j*2.77),y,5+3*cos(j))
        if j%7==2:slab(x+20,y,7,12,3,steel,3.5)
    slab(7400,0,15000,30000,-.65,mat('近岸海面','446475',rough=.4,weather=.17,scale=.08))
    for _ in range(280):
        y=r(-3500,3500)
        slab(shore(y)+r(14,97),y,3,r(8,70),-.48,'a9b8b8')
    group('海湾远岬')
    for k in range(2):
        vs=[];fs=[]
        for i in range(128):
            y=1090+i*13
            x=3020-315*k+89*sin(i*.064)
            h=(sin(pi*i/127)**.7)*(101-18*k+18*cos(i*.084+k)+5*sin(i*.32)+2*sin(i*1.29))-.5
            vs.extend([(x-230,y,-1),(x,y,h),(x+214,y,-1)])
            if i:
                j=3*i
                fs.extend([(j-3,j-2,j+1,j),(j-2,j-1,j+2,j+1)])
        mesh(vs,fs,mat('山林 · 远岫','485047',weather=.31,scale=.035),smooth=True)
    group('沿海输电走廊')
    # 以能够跨帧对应的塔尖为锚点，外段只延伸同一走廊。
    def line(points):
        for i,(x,y,H) in enumerate(points):
            pylon(x,y,H)
            if not i:continue
            u,v,Z=points[i-1]
            for f in (.69,.81,.93):
                for s in (-1,1):
                    for j in range(9):
                        t=j/8
                        h=Z+(H-Z)*t
                        m=(u+(x-u)*t+s*h*.1,v+(y-v)*t+s*h*.105,h*f-2-25*t*(1-t))
                        if j:rod(p,m,.04,'47494a',4)
                        p=m
    line([(643,-1817,63),(665,-1472,66),(670,-1124,67),(651,-754,65),
          (662,-379,62),(643,-136,73),(682,126,64),(695,298,73),(684,568,73),
          (690,849,73),(685,1112,73),(699,1398,73),(721,1676,73),(732,1991,73)])
    line([(703,-1752,78),(741,-1430,77),(764,-1061,74),(772,-731,67),
          (763,-478,63),(712,-192,73)])
    line([(802,-138,84),(865,28,109),
          (830,480,109),(862,873,110),(911,1240,107),(946,1646,106),(972,2018,103)])
    line([(724,-1698,87),(795,-1265,92),(893,-786,99),(881,-310,133)])
    group('海岸防护林')

    # 东部林冠从路边灌丛逐渐过渡到常绿乔木，再向滨海盐滩降低
    for j in range(-128,129):
        y=j*23
        a=401+inside_bend(y)+12*sin(.032*y)+4*sin(y*.12)
        b=shore(y)-168
        for _ in range(9):
            u=r(-11,18)
            wood(a+u,y+r(0,23),r(4,19)*(1-.42*cos(.04*y)**4))
        for i in range(0,int(b-a),21):
            x=a+i
            h=8+2.1*sin(.032*x+.018*y)+1.3*sin(.094*y)
            for _ in range((5 if x<766 else 2) if abs(j)<42 else 1):
                X=x+r(0,21)
                wood(X,y+r(0,23),h+r(1,10))
    crown_belt(shore)


def crown_belt(shore):
    rnd=Random(2605)
    under=mat('沿海小叶林 · 林冠','34412a',weather=.93,rough=.9,scale=.98)
    # 非均匀网格，起伏连贯，保留林间检修通道
    v=[];f=[]
    for j in range(1141):
        y=j*5-2850
        a=393+inside_bend(y)+10*sin(.032*y)+5*cos(y*.094)
        b=max(a+12,shore(y)-168+8*cos(y*.038))
        for i in range(83):
            t=i/82
            X=a+(b-a)*t+rnd.uniform(-1,1)
            Y=y+rnd.uniform(-1.8,1.8)
            h=6.7+2.3*sin(X*.032+Y*.018)+1.9*cos(X*.08-Y*.057)+sin(.282*X)*sin(.24*Y)
            h+=rnd.uniform(-2.45,2.25)
            lane=Y-.07*X+24+6*sin(X*.066)
            k=min(1,20*t,28*(1-t),max(0,(abs(lane)-2.1)/11))
            v.append((X,Y,k*h-.68))
            idx=len(v)-1
            if i and j:f.append((idx-84,idx-83,idx,idx-1))
    mesh(v,f,under,smooth=True)
    for k in range(1910):
        x=rnd.uniform(400,1100)
        y=rnd.uniform(-656,656)
        if abs(y-.07*x+24+6*sin(x*.066))>5 and 400+inside_bend(y)<x<shore(y)-170:
            for j in range(2):
                wood(x+rnd.uniform(-8,8),y+rnd.uniform(-6,6),rnd.uniform(9,17))
    # 防护林内侧的检修路与护栏
    road(388,-876,9,2198)
    for k in range(-132,132):
        y=k*16
        for x in ([383,393] if y<222 else []):
            slab(x,y,.28,.28,1.16,steel,1.32)
            slab(x,y,.17,16,.9,'83807b',.33)
        x=shore(y)-130
        t=shore(y+16)-130
        slab(x,y,6,1.42,5,'a09a91',5.45)
        mesh([(X+q,Y,z) for z in (4.6,5.8) for X,Y in ((x,y),(t,y+16)) for q in (-6,6)],
             [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],'787574')
        rod((x+6,y,6.1),(t+6,y+16,6.1),.26,ivory)
    # 对岸岬角按原岸线排列，撞在一起时向后排退让，留出沿街通道和烟囱占地。
    headland=[(3088.,1169.)]
    for i in range(42):
        y=rnd.uniform(1070,1398)
        x=2810+.25*y
        original_bays=3 if hypot(x,y)>3300 else 4
        if any(abs(x-u)<26 and abs(y-v)<18 for u,v in headland):
            x,y=next((x+dx,y+dy) for r0 in range(1,50)
                     for dx,dy in ((27*r0,0),(0,-5*r0),(0,5*r0),(27,-5*r0),(27,5*r0),(54,-5*r0),(54,5*r0))
                     if 1066<y+dy<1402 and all(abs(x+dx-u)>=26 or abs(y+dy-v)>=18 for u,v in headland))
        headland.append((x,y))
        h=rnd.uniform(5,17)
        dwelling(x,y,24,16,h,finish='bab5ae',levels=max(1,round(h/3.75)),
                 style='天际线',bays=original_bays,sides=(2,3),light=i%9==3)
    cyl((3088,1169,41),3.1,82,'bebeb8',12,1.2)
    for k in range(95):
        y=rnd.uniform(-1180,1280)
        x=shore(y)-18
        box((x,y,-.106),(rnd.uniform(.8,3),rnd.uniform(8,51),.07),'e5e2d9',.13)


def park_block(x,y,w,d,n,style,roof=None):
    """按环拍分为圆角办公楼、混凝土车间、轻钢连跨厂房、竖向条窗和宿舍。"""
    h=n*(3.85 if style==5 else 4.6)
    wall=['ede9df','cbcaca','d5d2cc','ece9e5','e2e1df','666568'][style]
    palette=Random(round(273.8*x-37.1*y))
    if abs(y)>520:
        wall=palette.choice(['ddd9d2','9e9c97','d0cfc9','c2bfbd','e1d8c2','acaea7','b9bac2']) if style!=5 else '65656a'
    elif style==1 and x<45:wall='bfb9ac'
    elif style==4 and y>260:wall='d0c7b9'
    if x==104 and y==247:wall='dfd8ce'
    if x==287 and y==263:wall='d8d4cf'
    if x==214 and y==325:wall='dad9d2'
    if x==25 and y==331:wall='bfbdbc'
    if x==102 and y==385:wall='c6beb1'
    wall=mat('抹灰 · 厂办 '+wall,wall,weather=.28,scale=.4)
    roof=roof or pick(('767173','c7bdb0','928985','a2988e'))
    roof=mat('屋面水泥 · 园区 '+roof,roof,weather=.36,scale=.21) if style!=2 else mat('金属大跨盖板',roof,metal=.31,rough=.38,weather=.24,scale=.14)
    def course(offset,z,t,c):
        vs=[]
        for sx,sy,start in [(1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)]:
            for i in range(9):
                a=(start+i/8)*pi/2
                vs.append((x+(w/2-5)*sx+(5+offset)*cos(a),y+(d/2-5)*sy+(5+offset)*sin(a),z))
        m=len(vs)
        mesh(vs+[(X,Y,z-t) for X,Y,Z in vs], [tuple(range(m)),tuple(reversed(range(m,2*m)))]+[(i,i+m,(i+1)%m+m,(i+1)%m) for i in range(m)],c)
    if style==0:
        course(-1.5,5,5.3,'605d5a')
        course(-.25,h,h-5,'383a40')
        for i in range(1,n):
            course(.25,i*4.6+1.55,2.16,wall)
            course(.07,i*4.6+2.91,.3,wall)
        course(.32,h+.4,1.16,wall)
        course(-.4,h+.46,.15,roof)
    else:
        slab(x,y,w,d,h,wall,h+.32)
        slab(x,y,w+.5,d+.5,h+.2,roof,.25)
    near=abs(y)<530
    for side in range(4):
        s=1 if side in (0,3) else -1
        swap=side%2
        span=d if swap else w
        def front(u,z,l,t,c,out=.1,th=.25):
            v=s*((w if swap else d)*.5+out)
            slab(x+v if swap else x+u,y+u if swap else y+v,th if swap else l,l if swap else th,z,c,t)
        if style==0:
            if swap:continue
            for u in (-31,-24,-16,-8,1,7,16,27,32):
                front(u,h,1.2 if u!=16 else 4,h-4.6,wall if u!=16 else 'd7c297',.07,.99)
                front(u,5,.9,5,wall,0,1.2)
            for u in (-25,13):
                front(u,h+1.6,22,1.1,wall,-5,.4)
            continue
        front(0,h+1.2,span,1.3,wall,0,.55)
        front(0,1,span,1,'706d69')
        k=max(2,round(span/[4,4.8,8,11,6,4][style]))
        pitch=(span-3)/k
        for j in range(k):
            u=(j+.5-k*.5)*pitch
            if style in (2,3,4,5) and j%2==0:
                front(u-pitch/2,h,2 if style==3 else .8,h,wall,.35,.8)
            if style==5:
                front(u,h-2,pitch*.68,h-5,'35353b')
                if j%3==1:front(u,h+1,1,h+1,'888587',.8,1.7)
                if not j:
                    for floor in range(1,n):
                        front(0,3.85*floor,span,.42,'99918d',.31,.6)
                continue
            # 窗洞嵌在框架面上，各跨透光色略有差别
            for i in range(n):
                z=i*4.6+3.62
                col=pick(panes)
                l=pitch*[.7,.6,.92,.79,.67][style]
                t=[1.4,1.86,1.63,2.24,2.73][style]
                a,b=x+u-l/2,x+u+l/2
                Y=y+s*(d/2+.046)
                if swap:
                    X=x+s*(w/2+.046)
                    a,b=y+u-l/2,y+u+l/2
                    vs=[(X,a,z-t),(X,b,z-t),(X,b,z),(X,a,z)]
                else:vs=[(a,Y,z-t),(b,Y,z-t),(b,Y,z),(a,Y,z)]
                mesh(vs,[(0,1,2,3) if s==(1 if swap else -1) else (3,2,1,0)],col)
        if style==1 and not swap:
            for u in (-.44*span,.43*span):
                front(u,h+1,.15*w,h+1,'656365',.2,.54)
        if style==2:
            for i in range(1,int(span/37)+1):front(-span/2+i*35,h,3.5,h,wall,.7,2)
            front(0,h+.75,span+2,1.45,roof,.55,1.75)
        if style==3:
            for u in (-.26*span,.23*span):
                front(u,h+1,3.8,h+1,'666469',.1,.33)
                front(u,h+1,.92,h+1,wall,.42,.6)
        if style==4 and not (x==287 and y==263):
            front(0,h,span*.46,h-5,'52535a',.13,.41)
            for j in range(-3,4):front(span*.066*j,h+1,1.32,h-4,wall,.63,.82)
        if side==2 and near:front(0,5,min(26,span*.5),.56,'898b89',2,4)
    for sign in (-1,1):
        slab(x+sign*w*.33,y+d*.28,w*.19,d*.21,h+(1.56 if style==0 else 3.2),wall,1.5 if style==0 else 3.15)
        slab(x+sign*w*.33,y+d*.28,w*.19+.56,d*.21+.56,h+(1.67 if style==0 else 3.32),roof,.22)
    occupancy(x,y,w,d,h,n,style,wall)
    from parktrim import add
    add(x,y,w,d,n,style,h,wall)
    # 风机房分布随屋面长宽变化
    roofs=Random(int((x*75+y*31)*100))
    for j in range(max(1,int(w/43))):
        X=x+w*((j+.5)/max(1,int(w/43))-.5)
        Y=y+roofs.uniform(-.35,.14)*d
        if style==0:Y=y+2
        for k in range(roofs.randint(2,5)):
            U=X+k*3-4
            slab(U,Y,2.52,3.2,h+2,'a59f97',1.5)
            for off in (-.72,.72):
                cyl((U,Y+off,h+2.24),.67,.52,'525150',8)
                cyl((U,Y+off,h+2.48),.27,.15,steel,8)
            rod((U,Y+1.5,h+1.1),(U,Y+4,h+1.1),.21,steel)
        rod((X-5,Y+4,h+1.1),(X+6,Y+4,h+1.1),.29,steel)
        if style not in (0,2):
            X=x-w*.31
            for k in range(4):
                slab(X+k*2.5,y-d*.24,2.35,7,h+.94,'35414e',.29)
    for sign in (-1,1):
        if style==2:continue
        X=x+sign*w*.33
        Y=y+d*.28
        slab(X,Y,w*.16,d*.17,h+(1.86 if style==0 else 3.55),'777573',.24)
        for i in range(3):
            slab(X+(i-1)*2,Y-2,1.62,1.8,h+(2.3 if style==0 else 4.5),steel,1)
    if style==0:return
    if style==1:
        rod((x-w*.35,y-d*.5-2,.5),(x+w*.21,y-d*.5-2,h*.78),.7,steel,4)
    if style==2:
        for j in range(1,int(d/2)):
            slab(x,y-d/2+2*j,w,.09,h+.28,'585a5f',.08)
    if near:
        for j in range(max(1,int(d/39))):
            Y=y-d*.32+j*39
            for i in range(4):
                X=x-8+i*4
                slab(X,Y,3.6,4,h+1.8,steel,1.6)
                cyl((X,Y,h+2.1),1.41,.64,'59585b',12)
                cyl((X,Y,h+2.44),.47,.11,steel,10)
                if i==0:cyl((X,Y-4,h+3),.75,6,steel,12)
            rod((x-8,Y-4,h+1.4),(x+6,Y-4,h+1.4),.5,steel)



# 窗玻璃与窗套分开。每个窗洞有自己的顶点，夜景可逐个房间采样。
# 所有新增细节只取决于地块坐标，绝不推进原有村落和林地的随机序列。
def dwelling(x,y,w,d,h,*,finish,skirt=None,bays=None,angle=0,levels=1,style='民宅',
             tones=(),sides=(0,1,2,3),light=False):
    a,b=w*.5,d*.5
    c,s=cos(angle),sin(angle)
    key=round(41.3*x+197.5*y)
    dist=hypot(x,y)
    near=dist<1000
    country=style=='农舍'
    small=style=='民宅'
    tower=style=='住宅'
    far=style=='天际线'
    step=h/levels
    # 只在少数单层旧院使用木门瓦檐。平顶自建楼、街屋及多层住宅各用现代入口。
    legacy=country and round(x) in (-474,-588) and w>15
    def pt(u,v,z):
        return (x+c*u-s*v,y+s*u+c*v,z)
    # 沿街灯依附低层门楣或外墙，候选点统一在最后剔除相邻楼体的遮挡。
    homes.append((x,y,a,b,c,s))
    if light:
        sign=-1 if y*c-x*s>0 else 1
        u=(1 if key%2 else -1)*(a+.44)
        alley.append(pt(u,sign*(b+.58),min(h-.17,3.32+(key%7)*.16)))
    holes={}
    batches={}
    def panel(q,colour):
        vs,fs=batches.setdefault(colour,([],[]))
        i=len(vs)
        vs.extend(q)
        fs.append((i,i+1,i+2,i+3))
    from streets import put
    for side in sides:
        yaw=angle+pi-side*pi*.5
        sign=1 if side<2 else -1
        span=b if side%2 else a
        def loc(u,z,out=0):
            if side%2:return pt(sign*(a+out),sign*u,z)
            return pt(-sign*u,sign*(b+out),z)
        if small:cols=3
        elif country:cols=max(1,round(2*span/4.1))
        elif far:cols=bays or (3 if dist>3300 else 4)
        elif tower:cols=max(3,round(span*.44))
        else:cols=max(3,round(span*.38))
        pitch=2*span/cols
        if not far:
            for j in range(levels):
                put('雨管',loc(-span+.25,j*step),yaw,(1,1,step))
        base=tones[side] if tones else (key+side*3)%len(house_panes)
        # 开洞和窗组共用精确边界，分区切换不会改动开间。
        n=loc(0,0)
        reveal=near and ((n[0]-x)*x+(n[1]-y)*y<0)
        for j in range(levels):
            bottom=step*j+min(.98,step*.26)
            top=min(h-.36,bottom+min(1.87,step*.53))
            for k in range(cols):
                centre=(k+.5-cols*.5)*pitch
                half=min(1.72,pitch*(.285 if small else .254+.036*(key%3)))
                if country:half=min(half,1.03)
                elif small:half=min(half,.77+.079*(key%4))
                # 避开天际线楼体的居中管井
                if far and h>15 and cols%2:
                    if k==cols//2:continue
                    half=min(half,1.47)
                if far and h>15 and cols==4:half=min(half,1.05 if not side%2 else 1.13)
                left=centre-half
                right=centre+half
                tint=(key+17*k+23*j+side*47+7*j*k)%13
                entry=(not far and j==0 and k==cols//2 and side==(2 if 2 in sides else sides[0]) and pitch>2.55)
                if entry:
                    if small or country:
                        put('盆栽',loc(centre+1.59,.017,.52),yaw+key%7)
                    sx=min(1.22,pitch/3.25)
                    sz=min(1,step/3.21)
                    halfdoor=1.05*sx
                    holes.setdefault((side,j),[]).append((centre-halfdoor,centre+halfdoor,.12,sz*2.87,True))
                    put(('入户' if legacy else '楼门'+str(key%3)),loc(centre,0),yaw,(sx,1,sz))
                    continue
                cage=not country and not far and (key+side*5+k)%7 in (0,1,4)
                holes.setdefault((side,j),[]).append((left,right,bottom,top,False))
                anchor=loc(centre,bottom)
                size=(2*half,1,top-bottom)
                # 窗、内室及外笼共用一次实例变换，避免几十万个独立实例的同步负担。
                seed=(key*193+side*281+j*823)**2 % 65521
                # 同一开间序列轮换房间类型，避免门两边出现一模一样的室内陈设。
                seed+=k*(1 if (key+j+side)%2 else -1)
                frame=3 if cage else (key+side+k//2)%3
                put(f'窗{frame}室{seed%6}',anchor,yaw,size)
                if not far:
                    if j and k==cols//2 and side in (0,2) and (key+side)%3!=0:
                        put('阳台',loc(centre,step*j,.015),yaw,(min(1.4,pitch/3.75),1,1))
                    elif (key+j+3*k+side)%7==0 and pitch>3:
                        put('外机',loc(centre,bottom-.73,.025),yaw)
                    elif (tint==2 or country and k==0) and step-top+j*step>.25:
                        put('棚檐',loc(centre,top+.18,.01),yaw,(half*.81,.76,1))
                glass_id=(base+tint)%len(house_panes) if tint<4 else base
                # 铝窗内收 115 毫米，玻璃四周嵌入胶条。窗侧墙、上下翻边与门洞交给实墙生成器。
                panel([loc(left,bottom,-.115),loc(right,bottom,-.115),
                       loc(right,top,-.115),loc(left,top,-.115)],house_panes[glass_id])
            if near and not country and j and side==1 and key%4==0:
                panel([loc(-span,step*j),loc(span,step*j),
                       loc(span,step*j+.17,.19),loc(-span,step*j+.17,.19)],'bdb5aa')
        if country and reveal:
            # 短挑檐下的滴水线和上口阴影。
            panel([loc(-span,h-.21),loc(span,h-.21),
                   loc(span,h-.17,.31),loc(-span,h-.17,.31)],'605c58')
            panel([loc(-span,h-.17,.31),loc(span,h-.17,.31),
                   loc(span,h-.03,.31),loc(-span,h-.03,.31)],'aca49b')
        if (small and near) or style=='街屋':
            # 保留既有平顶，细女儿墙只在近景做内外两片与压顶。
            z=h+(.36 if small else .41)
            u=loc(-span,z+.21,0);v=loc(span,z+.21,0)
            p=loc(-span+.24,z+.21,-.24);q=loc(span-.24,z+.21,-.24)
            panel([loc(-span,z,0),loc(span,z,0),v,u],'b4aea3')
            panel([u,v,q,p],'d0c8bc')
            if near:
                panel([p,q,loc(span-.24,z,-.24),loc(-span+.24,z,-.24)],'8e857c')
    from masonry import envelope
    envelope(x,y,w,d,h,angle,levels,holes,finish,skirt)
    for colour,(vs,fs) in batches.items():mesh(vs,fs,colour)


def lane_markers():
    import geo
    # 按每格 64 米筛除楼内及相距不足 22 米的灯点，亮度由夜景模块决定。
    lots={}
    for x,y,a,b,c,s in homes:
        i,j=int(x//64),int(y//64)
        lots.setdefault((i,j),[]).append((x,y,a,b,c,s))
    chosen=[]
    for x,y,z in alley:
        i,j=int(x//64),int(y//64)
        occupied=False
        for u in (i-1,i,i+1):
            for v in (j-1,j,j+1):
                for X,Y,a,b,c,s in lots.get((u,v),()):
                    if (abs((x-X)*c+(y-Y)*s)<a+.25 and
                        abs((y-Y)*c-(x-X)*s)<b+.25):
                        occupied=True
                        break
        if occupied or any((x-X)**2+(y-Y)**2<22**2 for X,Y in chosen):continue
        chosen.append((x,y))
        geo.lamps.append(('村巷',x,y,z))
    homes.clear()
    alley.clear()


def town():

    rng.seed(5081)
    group('环厂道路')
    road(-174,-201,14,806)
    road(85,-121,494,16)
    road(-287,212,1260,16)
    road(-30,376,21,314)
    # 西侧干道在远端向西让位于第二排厂办。
    box((-46,596,-.125),(21,135,.1),'777573',.25)
    road(-62,885,21,444)
    road(356,-476,29,1398)
    box((395,269,-.126),(24,148,.1),'777573',-.635)
    road(434,576,26,490)
    road(85,-423,490,21)
    for x in (-163,338,375):
        for y in range(-431,206,8):
            wood(x-.5 if x>0 else -183,y,r(4,8))
    for x in range(-740,-180,10):wood(x,201,r(4,7))
    for x in range(-180,354,26):
        cyl((x,204,5),.13,10,'a8a6a1',6)
        slab(x,205,.38,2.4,10,steel,.25)
    group('印染园区 · 北区厂房')
    slab(193,670,452,900,-.23,'a6a09a')
    from parktrim import surveyed_north
    surveyed_north()
    # 跳过旧北厂房序列消耗的随机数，保留原有南区和村落布局。
    rng.getrandbits(32*5779)
    for y in (306,308):
        rod((-18,y,5.5),(97,y,5.5),.5,'629285')
        for i in range(-18,98,9):slab(i,y,.52,.52,5.45,steel,5.5)
    group('南区 · 综合厂房')
    for spec in [(-104,-466,42,47,7,4),(-48,-484,32,61,6,3),(31,-491,63,66,6,3),
                 (156,-483,127,79,5,3),(261,-473,57,55,4,2),(311,-468,20,38,4,4)]:
        park_block(*spec)
    rng.getrandbits(32*8097)
    group('印染园区 · 南区楼群')
    for j in range(6):
        x=-130
        y=-581-j*104
        while x<273:
            w=min(317-x,r(38,104))
            park_block(x+w/2,y+r(-7,7),w,r(42,72),rng.randint(3,9),pick([1,2,3,4]))
            x+=w+r(9,22)
    for x in (-31,50):park_block(x,-1270,64,43,22,5)
    for j,x in enumerate((127,172,213)):park_block(x,-1300+17*j,34,48,14+j%2,4)
    rng.getrandbits(32*1493)
    group('外围园区 · 街巷绿化')
    for i in range(6):
        y=-425-104*i
        road(89,y,485,8)
        for j in range(22):
            wood(r(-135,325),y+5,r(5,11))
    rng.getrandbits(32*690)
    road(331,-541,12,1528)
    road(-175,-919,14,604)
    for y in range(-1180,-593,13):
        wood(-185,y,r(7,15))
    saved=rng.getstate()
    for x,y0,y1 in ((-10,233,300),(21,326,462),(233,345,488),(415,350,530)):
        for y in range(y0,y1,11):wood(x,y,r(4,9))
    for x in range(0,324,9):
        if not 75<x<181:wood(x,225,r(4,8))
    for x in range(-530,-39,22):wood(x,223,r(3,8))
    for y in range(230,535,18):wood(-42,y,r(4,10))
    road(222,429,12,204)
    road(100,412,7,222)
    road(13,385,10,152)
    road(119,314,213,7)
    road(326,320,198,8)
    road(246,528,280,8)
    road(248,616,302,7)
    # 58、64 秒的南墙一侧是低矮的绿篱，向西转为输送管边的散树。
    for j in range(258):
        x=r(1,299)
        if 74<x<91 or 160<x<179:continue
        wood(x,r(220.7,224.7),r(1.4,4.5))
    for u,v,n in ((8,300,13),(61,300,9),(202,228,13),(265,228,12),(282,237,16),(15,462,13)):
        grove(u-6,v-4,12,8,n,3.1,8.4)
    for j in range(81):
        y=r(230,542)
        wood(-47+r(-1.7,2.3),y,r(1.15,3.4))
    # 西边小厂房与输送廊，保留两楼之间能见的水泥地。
    for y in range(507,578,12):
        for x in (-19,-18):
            slab(x,y,.48,.48,6.6,'a2a39c',6.77)
            rod((x,y,6.6),(x,y+12,6.6),.35,'658e88')
        slab(-18.5,y,3,.48,6.46,steel,.35)
    rng.setstate(saved)
    rng.getrandbits(32*828)
    distant_wards()
    group('村镇')
    def village(X,Y,n,m,angle):
        cx,sy=cos(angle),sin(angle)
        from streets import put
        # 宅间道路沿原有村落旋转，单独建巷道、宅前散水和路面接缝
        def lane(u,v,z):return (X+u*cx-v*sy,Y+u*sy+v*cx,z)
        fill=mat('铺装 · 村落夯土','877e65',rough=.98,weather=.5,scale=.46)
        concrete=mat('混凝土 · 巷道','a29683',rough=.9,weather=.32,scale=.38)
        box(lane((n-1)*9,(m-1)*11.5,-.245),(18*n+7,23*m+9,.334),fill,angle)
        for j in range(m):
            for k in range(n*4):
                box(lane(4.5*k-7,23*j-11.5,-.083),(4.49,5.8,.143),concrete,angle)
        for j in range(m):
            for i in range(n):
                u,v=18*i+r(-2.3,2.3),23*j+r(-3,3)+2*sin(.48*i)
                x,y=X+cx*u-sy*v,Y+sy*u+cx*v
                if r(0,1)<.24 or j==5 or (i<2 and j%4==0):
                    wood(x,y,r(5,14))
                    # 巷道之间的空地按原有植被落点长草，沿混凝土路留出路肩
                    gen=Random(round(871*x-y*139))
                    for clump in range(39):
                        q=18*i+gen.uniform(-6.85,6.85)
                        v0=23*j+gen.uniform(-7.9,7.9)
                        size=gen.uniform(.39,1.24)
                        put('草甸',lane(q,v0,-.08),gen.uniform(-pi,pi),(size,size,gen.uniform(.58,1.56)))
                    continue
                # 骑楼墙肢与窗洞，楼梯间和水箱突出屋面
                floors=pick((1,1,2,2,2,3,3,4,5,6,8))
                if X<-800 and (i+2*j)%19==3:floors+=4
                if X>-780 and j<3:floors=min(floors,2)
                h=floors*3.37
                a,b=r(4.8,6.8),r(6.3,9.5)
                c=pick(('b98573','9e9584','b7aaa1','d4c7af','e4dacc','a3948e','cbad8d'))
                def pos(l,t,z):return (x+l*cx-t*sy,y+l*sy+t*cx,z)
                box(pos(0,0,-.064+i*.00013),(2*a+2.03,2*b+2.47,.162),concrete,angle)
                for sign in (-1,1):
                    box(pos(sign*(a-.32),-b-.628,.043),(.34,1.17,.042),'716b59',angle)
                    for bar in range(8):
                        box(pos(sign*(a-.32),-b-.134-bar*.14,.071),(.31,.046,.016),'565349',angle)
                from newhomes import tilewall
                family=round(x*51+y*63)
                if floors>1 or family%3:
                    tone=('dddcd6','dfd7cb','c7c3bd','d6c8ba','dfd8d1','bbb9b6','dbd9ce')[family%7]
                    c=tilewall(tone,angle,family%3)
                else:c=mat('抹灰 · 村屋'+c,c,rough=.84,weather=.32,scale=.47)
                for level in range(1,floors):
                    box(pos(0,0,level*3.37),(2*a+.17,2*b+.17,.127),'b7aaa1',angle)
                box(pos(0,0,h+.15),(2*a+.6,2*b+.6,.42),pick(('987464','877b76','b8b4ac','726962')),angle)
                # 住户自行装设的入户表箱、线槽与墙边花盆
                if family%5!=0:
                    put('表箱',pos(-a*.333,-b,0),angle)
                if family%4 in (1,2):
                    for k0 in range(1+family%3):
                        f0=.54+.21*((family+k0)%4)
                        put('盆栽',pos(a-.86-.58*k0,-b-.56,.017),angle+k0*1.21,(f0,f0,f0))
                if family%4==3:
                    # 入口上方的通长檐板和收边只用于部分楼栋
                    box(pos(0,-b-.45,3.18),(2*a+.18,1.012,.135),'b7aaa1',angle)
                    box(pos(0,-b-.964,3.21),(2*a+.256,.085,.143),'574e49',angle)
                if floors>=3:
                    # 屋面女儿墙、压边和内侧泛水，留出晾晒平台
                    for f in (-1,1):
                        for z,dz,off,m in [(h+.635,.59,.0,c),(h+.963,.075,.046,'a09077')]:
                            box(pos(f*(a-.077),0,z),(.154+off,2*b+off,dz),m,angle)
                            box(pos(0,f*(b-.077),z),(2*a-.308,.154+off,dz),m,angle)
                    if family%3==1:
                        # 转角竖向分色控制线，避开窗扇
                        for f in (-1,1):
                            box(pos(f*(a-.163),-b-.025,h*.5),(.196,.073,h),'a09077',angle)
                if r(0,1)<.67:
                    box(pos(1,-2,h+1.6),(a,b,3),c,angle)
                    if hypot(x,y)<1350:
                        # 楼梯间压顶及背阴的通气格栅，格栅不发光。
                        mesh([pos(1+u,-2+v,h+3.12) for u,v in
                              ((-a*.51,-b*.51),(a*.51,-b*.51),(a*.51,b*.51),(-a*.51,b*.51))],
                             [(0,1,2,3)],'827974')
                        mesh([pos(1+a*.5+.04,-2+u,h+z) for u,z in
                              ((-.85,1.63),(.85,1.63),(.85,2.34),(-.85,2.34))],
                             [(0,1,2,3)],'555354')
                if i%3==0:
                    from streets import put
                    put('水塔',pos(-a*.6,b*.5,h+.36),angle)
                # 原来四面各取一次防晒窗颜色，保留同样的随机采样次数。
                tones=[pick(range(4)) for _ in range(4)]
                dwelling(x,y,2*a,2*b,h,finish=c,skirt=tilewall('6d6a68',angle,1),
                         angle=angle,levels=floors,tones=tones,
                         light=(i+3*j+int(X))%6==0)
                if X>-1420 and (i*j)%5<2:
                    # 自建房一层遮阳棚及屋顶防雨棚
                    box(pos(a+.91,0,3.13),(2.08,b*1.44,.22),'6b7877' if i%3 else 'a47957',angle)
                    for sign in (-1,1):
                        box(pos(a+1.7,b*sign*.67,1.52),(.16,.16,3.1),'7a7671',angle)
                    if i%3==1:
                        for m in (-1,1):
                            for l in (-1,1):
                                box(pos(a*.62*m,b*.63*l,h+1.9),(.2,.2,3.43),steel,angle)
                        box(pos(0,0,h+3.58),(a*1.45,b*1.45,.28),('69717c','6e5450')[j%2],angle)
                if j%3==1:
                    for k in range(1,floors):
                        box(pos(a+.45,0,3.37*k),(1.5,b,.32),ivory,angle)
    for loc in ((-866,28,13,13,.13),(-1325,681,15,14,-.08),(-973,915,11,11,.28),
            (-1580,-625,16,12,-.21),(-2340,-160,13,11,.46),(-420,1780,18,12,-.32),
            (-1140,230,9,9,.35),(-1655,-110,14,12,-.18),(-625,1875,10,7,.45),(-250,1860,14,6,.12),(-842,-104,9,6,-.11),(-641,802,8,5,.31)):
        village(*loc)
    for x in (-1180,-1120,-1000):
        grove(x,160,91,290,113,5,16)
    road(-605,371,7,282)
    for x in range(-696,-169,50):
        slab(x,216,.27,.27,8,steel,8.3)
    for y in range(220,520,25):
        slab(-41,y,.28,.28,10,steel,10.25)
        for z in (8,9,10):
            slab(-41,y,3.8,.2,z,steel,.22)
        for k in (-1,1):
            rod((-41+k*1.6,y,9.8),(-41+k*1.6,y+25,9.8),.052,'4e4f4b',4)
    # 北侧荒地与围墙带
    for x in range(-6,76,3):
        slab(x,297,2.98,.25,1.9,'a69e92',2.1)
        slab(x,297,.42,.5,2.35,ivory,2.55)
        for j in range(7 if x<53 else 0):
            for _ in range(5):rng.random()
            rng.randrange(3)
    for y in range(303,500,12):
        slab(-18,y,3,.5,5.3,steel,.32)
        for k in (-1,1):
            slab(-18+k,y,.33,.33,5.4,steel,5.6)
            rod((-18+k,y,5.7),(-18+k,y+12,5.7),.33,'539088')


def fields():
    rng.seed(17360)
    group('耕地与水网')
    colours=['476526','32521f','475f23','695c47','897b5c','615542','776d5b','4b5e2c']
    paddies={c:mat("田垄 "+c,c,weather=.40,scale=.058) for c in colours}
    def plot(x0,x1,y0,y1,c):
        w=x1-x0
        d=y1-y0
        x,y=(x0+x1)/2,(y0+y1)/2
        slab(x,y,w,d,-.24,'5b5639')
        slab(x,y,w-3,d-3,-.17,paddies.get(c) or mat("田垄 "+c,c,weather=.40,scale=.058))
        if r(0,1)<.28:
            slab(x0+w*.23,y0+6,w*.42,7,-.13,'6c7d76')
        if abs(x)<1500 and abs(y)<1280:
            for j in range(6):
                X=r(x0+12,x1-12)
                Y=r(y0+11,y1-11)
                tint=pick((c,c,'696347'))
                dx=r(10,22);dy=r(8,19)
                if abs(x)>750:
                    box((X,Y,-.158),(dx,dy,.018),tint,.03*sin(X))
                else:
                    for a in range(3):
                        slab(X+a*.96,Y,.42,dy,-.15,tint,.016)
            for j in range(rng.randrange(11)):
                wood(r(x0,x1),y0+r(-2,2),r(3,9))

        if abs(x)<830 and abs(y)<650:
            for i in range(2,int(w)-2,3):
                slab(x0+i,y,r(.04,.09),r(.3,.94)*d,-.143,pick(('554b35','453d31')), .03)
    for j in range(-23,24):
        y=j*166+52
        for i in range(-10,2):
            x=i*332
            if -665<=x<=0 and -657<y<810:continue
            if x>0 and abs(y)<1550:continue
            mid=r(x-247,x-86)
            if r(0,1)<.55:
                plot(x-330,mid,y-81,y+81,pick(colours))
                plot(mid,x-2,y-81,y+81,pick(colours))
            else:
                plot(x-330,x-2,y-81,y+81,pick(colours))
    for j in range(9):
        y=-690+j*56
        plot(-849,-236,y,y+56,colours[[1,4,1,3,0,1,2,0,5][j]])
    plot(-660,-277,-186,-37,'526623')
    plot(-660,-485,-36,146,colours[3])
    plot(-485,-268,-36,146,'837762')
    for x,y,w,d in [(-636,-170,35,19),(-615,-440,21,63),(-355,-330,15,44),(-326,534,22,36)]:
        slab(x,y,w+5,d+5,-.104,'968268')
        slab(x,y,w,d,-.096,'435050')
        grove(x-w/2,y-d/2,3,d,12,2,6)
    # 田块之间的土路、渠沟和路边草带
    for x0,y0,x1,y1 in [(-693,-621,-660,34),(-636,-56,-260,-44),(-830,-264,-248,-271),(-648,436,-284,412),(-662,-354,-241,-367)]:
        for j in range(30):
            def edge(k,l,z):
                t=k/30
                xt=x0+(x1-x0)*t
                yt=y0+(y1-y0)*t
                dev=2*sin(t*6)+1.1*cos(t*14)+l
                if abs(x1-x0)>abs(y1-y0):yt+=dev
                else:xt+=dev
                return xt,yt,z
            for a,b,c in [(-5,3,'797346'),(-1.8,1.8,'b59d7c'),(-4,-2.8,'4e5141')]:
                z=-.053 if a==-5 else -.037
                mesh([edge(j,a,z),edge(j+1,a,z),edge(j+1,b,z),edge(j,b,z)],[(0,1,2,3)],c)
            if j%4==1:
                X,Y,_=edge(j,-6,0)
                grove(X,Y,7,3,4,1.4,4.3)
    for i,x in enumerate((-652,-544,-412,-296,-149)):
        plot(x,[-544,-412,-296,-149,-42][i],223,580,['42622e','ac967a','b09a80','376124','3d6527'][i])
    # 从 58、69 秒能看见近处两块绿田与北侧裸地的分界。
    slab(-96,500,106,160,-.117,paddies[colours[4]])
    slab(-96,527,100,4,-.098,'937c65')
    slab(-221,492,141,73,-.119,'917c64')
    plot(-652,-390,580,802,colours[1])
    plot(-390,-42,580,802,colours[3])
    for y in range(-1540,-675,160):
        plot(-338,-188,y,y+158,pick(colours))
    # 零散乔木主要生长在田埂及河堤上
    for i in range(18):
        x=pick((-663,-551,-413,-307))
        y=r(-722,855)
        grove(x,y,8,16,10,2,8)
    for x in (-414,-626):
        for y in range(254,953,198):
            cyl((x,y,17),.58,34,steel,8,.22)
            for h in (30,32,34):
                slab(x,y,7,.24,h,steel,.24)
            for u in (-3,3):
                for j in range(6):
                    a=j/6
                    b=(j+1)/6
                    rod((x+u,y+a*198,33-16*a*(1-a)),(x+u,y+b*198,33-16*b*(1-b)),.04,glass,4)
    slab(-152,274,39,43,-.06,'a18c75')
    slab(-152,274,35,39,-.04,'424348')
    for sign in (-1,1):
        slab(-152,274+19.8*sign,36,.52,.4,'b4b1ab',.45)
        slab(-152+17.7*sign,274,.65,40,.42,'b4b1ab',.48)
    for x,y in ((-1090,0),(-1650,-400),(-2020,350),(-2550,100)):
        slab(x,y,70,2460,-.12,'778c95')
    ponds=mat('鱼塘反光','93aebf',rough=.115,weather=.095)
    for j in range(87):
        X,Y=r(-2570,-1170),r(-1970,1710)
        slab(X,Y,r(72,170),r(42,103),-.025,ponds)
    for x,y in [(-95,518),(-318,472),(-474,573),(-588,575),(-690,383)]:
        slab(x,y,36,21,-.11,'61553f')
        slab(x,y-6,22,12,.014,mat('混凝土 · 院落分仓','938879',rough=.88,weather=.38,scale=.59),.21)
        for j in range(5):
            slab(x-9+j*4,y-6,.013,11.9,.016,'554b3f',.012)
        for yy in (-4.91,-8.16):
            slab(x,y+yy,21.96,.016,.017,'64554a',.011)
        slab(x+7,y-7,7.8,8.3,2.8,'7a513a',.34)
        slab(x-14,y,5.6,11.5,3.11,'446069',.39)
        for k in range(3):
            xx=x-8+3*k;yy=y-9
            # 院中水槽留空，内壁、压沿、进水嘴和沉积物分离
            from courtyard import basin_wall
            curb=basin_wall(k)
            slab(xx,yy,2.38,1.5,.39,curb,.43)
            slab(xx,yy,2.25,1.38,.48+.19*k,mat('蓄水 · 青灰','344239',.14,.136,.28,2.37),.08)
            for f in (-1,1):
                slab(xx+f*1.18,yy,.135,1.59,1.31,curb,1)
                slab(xx,yy+.734*f,2.29,.115,1.31,curb,1)
                slab(xx,yy+.734*f,2.54,.169,1.35,'a09077',.052)
            rod((xx-1,yy+.86,0),(xx-1,yy+.86,1.59),.019,steel,28)
            rod((xx-1,yy+.86,1.59),(xx-1,yy+.498,1.59),.019,steel,28)
        slab(x,y-12,32,.32,1.25,mat('抹灰 · 田舍877b67','877b67',rough=.89,weather=.32,scale=.67),1.4)
        slab(x-5,y+6,25,.36,1.65,mat('抹灰 · 田舍8c7f6f','8c7f6f',rough=.89,weather=.32,scale=.67),2)

        # 沿田单层院落，正屋和两座附房分别开窗。
        def plaster(tone):
            return mat('抹灰 · 田舍'+tone,tone,rough=.89,weather=.32,scale=.67)
        dwelling(x,y,21,8,4,finish=plaster('a29988'),skirt=mat('混凝土 · 田舍墙基','706454',rough=.86),style='农舍',light=True)
        dwelling(x+7,y-7,7,8,2.6,finish=mat('抹灰 · 田舍c1b39c','c1b39c',rough=.89,weather=.27,scale=.67),style='农舍',sides=(1,2,3))
        dwelling(x-14,y,5,11,2.85,finish=mat('抹灰 · 田舍8e8170','8e8170',rough=.89,weather=.27,scale=.67),style='农舍',sides=(0,2,3))
        slab(x-7,y-5,5,2,3.9,'979087',.18)
        from courtyard import yard
        yard(x,y)
        tint=pick(('743931','506471'))
        roof=mat('耐候漆 · 农舍屋面'+tint,tint,.26,.58,.37,1.21)
        for xx,yy,w,d,z,cap in [(x,y,22,9,4.04,roof),(x+7,y-7,7.91,8.5,2.823,roof),(x-14,y,5.75,11.6,3.144,roof)]:
            slab(xx,yy,w,d,z,cap,.117)
            rod((xx-w/2,yy,z+.51),(xx+w/2,yy,z+.51),.09,cap,16)
            for sign in (-1,1):
                rod((xx-w/2,yy+sign*d*.49,z),(xx+w/2,yy+sign*d*.49,z),.079,'929496',20)
                from courtyard import roof as tile_roof
                if x in (-474,-588) and w>15:
                    tile_roof(xx,yy,z+.515,w,d*.5,sign,.435,0 if tint=='743931' else 1)
                else:
                    # 轻钢板屋面为缓坡，中间起拱并以折板收边
                    v=[];f=[]
                    for k in range(round(w/.195)*8+1):
                        frac=k/(round(w/.195)*8)
                        u=xx+(frac-.5)*w
                        t=z+.043+(.027 if k%8 in (1,2) else .0)
                        v.extend([(u,yy,t+.43),(u,yy+sign*d*.5,t),(u,yy+sign*d*.5,t-.075)])
                        if k:
                            for b0 in (0,1):
                                g=k*3+b0;f.append((g-3,g,g+1,g-2)[::sign])
                    mesh(v,f,cap)
                for rafter in range(round(w/.46)):
                    dx=xx-w*.5+.235+.46*rafter
                    slab(dx,yy+sign*(d/2-.27),.076,.603,z-.047,'654537',.113)
            for f in (-1,1):
                mesh([(xx+f*w*.5,yy+t,z+dz) for t,dz in ((-d*.5,0),(d*.5,0),(0,.5))],[(0,1,2)],cap)
        grove(x-14,y+5,25,8,14,2,9)
    for x,y in [(-260,531),(-643,81),(-539,-485),(-197,-770)]:
        grove(x,y,54,161,104,4,14)
    state=rng.getstate()
    group('西侧耕地 · 局部翻耕和机耕道')
    for j in range(158):
        v=-28+j*1.035+sin(.35*j)*.21
        x=-412+13*sin(.33*j)
        slab(x,v,102+27*cos(j*.47),.07+.03*cos(j),-.075,'766151' if j%7 else '917966',.017)

    for X,Y,w,h in [(-225,172,26,20),(-212,186,18,20),(-206,171,16,21),(-182,192,12,8)]:
        slab(X,Y,w,h,-.046,'8f7a60')
        slab(X,Y,w*.69,h*.48,3.65,'737d79',.23)
        dwelling(X,Y,w*.66,h*.43,3.44,finish=mat('抹灰 · 田舍bab4a2','bab4a2',rough=.89,weather=.27,scale=.67),style='农舍',light=X==-212)
        for l in range(8):wood(X+r(-10,10),Y+r(-11,8),r(4.4,10.1))
    for x,y in [(-273,180),(-261,171),(-278,167),(-305,168),(-315,155),(-335,153)]:
        slab(x,y,9.5,7.48,4.11,'5788a0' if x%2==0 else 'ae8875',.3)
        dwelling(x,y,9,7,3.8,finish=mat('抹灰 · 田舍b5a89b','b5a89b',rough=.89,weather=.27,scale=.67),style='农舍',light=x in (-273,-315))
        wood(x+6,y-3,6)
    rng.setstate(state)
    group('田边杂木')
    # 砍伐带、田埂及道路一侧的次生林，林冠起伏沿通道变化
    for _ in range(850):
        x,y,h=r(-272,-187),r(-210,195),r(6,21)
        k=.94+.21*sin(y*.091+x*.035)+.19*cos(x*.14-y*.04)
        wood(x+6*sin(.075*y),y,max(1.8,h*k*(.64 if x>-198 else .92)))
    grove(-237,-657,49,447,480,5,16)
    grove(-647,143,380,50,260,1,9)
    for _ in range(220):
        x,y,h=r(-481,-397),r(32,152),r(5,12)
        wood(x,y,h*max(.14,1.7*sin(.045*y+.12*x)))
    grove(-710,-155,53,380,220,5,14)
    for _ in range(125):
        grove(r(-2200,-700),r(-1800,1800),r(35,140),r(18,54),30,6,17)
    prev=rng.getstate()
    village_edges()
    suburbs()
    woodland()
    rng.setstate(prev)
    group('远山与天际线')
    # 只纠正推定组团中相互穿插的占地。按距离选取相邻的空地，原随机序列不变。
    lots={}
    def free_site(x,y):
        def test(u,v):
            i,j=int(u//32),int(v//32)
            for ii in range(i-1,i+2):
                for jj in range(j-1,j+2):
                    for a,b in lots.get((ii,jj),()):
                        if abs(a-u)<23 and abs(b-v)<24:return False
            lots.setdefault((i,j),[]).append((u,v))
            return True
        if test(x,y):return x,y
        for radius in range(2,129,2):
            for k in range(16):
                t=k*pi/8
                u,v=x+radius*cos(t),y+radius*sin(t)
                if test(u,v):return u,v
        raise ValueError(('远景占地冲突',x,y))
    for a in range(130):
        x,y=r(-5500,67),r(-4900,4550)
        if hypot(x,y)<1600:continue
        for n in range(19):
            h=r(6,28)
            X,Y=x+r(-170,170),y+r(-120,120)
            c=pick(('927567','c9b39a','aa9e92','b9ac9d','d6c0a1'))
            if y<-1150 and x<-1240 and .59<Y/X<1.67:continue
            X,Y=free_site(X,Y)
            slab(X+3,Y,10,12,h+2,c,2.2)
            if h>15:
                slab(X+10.24,Y,1.1,2.5,h,'b4b1ab',h)
                slab(X,Y,2.6,21.55,h,'b4b1ab',h)
            # 四公里外，仅面向航线的两面占据有效像素。窗井之间留实墙。
            dwelling(X,Y,20,21,h,finish=c,levels=max(1,round(h/4.1)),style='天际线',
                     sides=(1 if X<0 else 3,2 if Y>0 else 0),
                     light=n==1 and 2000<hypot(X,Y)<3000)

    # 保留过往版本其余建筑的伪随机取样顺序，单独调整远山
    import geo,relief
    for _ in range(1301*4):rng.random()
    relief.terrain(geo)

def build():
    rng.seed(206)
    global panes,house_panes,homes,alley
    homes=[];alley=[]
    house_panes=[mat('背漆玻璃 · 民居 '+c,c,metal=.25,rough=.34)
                 for c in ('34363c','414347','4e565b','585655','555058','695e58','454548')]
    panes=[mat('背漆玻璃 · 防晒窗 '+c,c,metal=.42,rough=.26) for c in ('2b2e34','35373a','485157','585655')]
    coastal()
    fields()
    town()
    treatment()
    service()
    lane_markers()





def service():
    group('园区接驳 · 配电与检修')
    for x,y,w,d in ((-11,-318,10,138),(210,-213,198,9),(109,-169,9,68),(294,-5,7,103),(310,117,15,37)):
        slab(x,y,w,d,-.058,'777573')
        for side in (-1,1):slab(x+side*(w/2-.15),y,.18,d,-.026,ivory)
    for y in range(-498,186,63):
        cyl((342,y,13),.43,26,'adaeab',10,.22)
        for k in range(3):
            h=22+k*1.5
            slab(342,y,6,.34,h,steel,.24)
            for sign in (-1,1):
                a=342+2.8*sign
                cyl((a,y,h+.4),.18,.8,glass,8)
                rod((a,y,h+.8),(a,y+31.5,h-.54),.056,'37383a',5)
                rod((a,y+31.5,h-.54),(a,y+63,h+.8),.056,'37383a',5)
    for y in (-421,-122,211):
        for i in range(23):
            slab(345+i,y-12,.44,4,-.02,ivory)
        for x in (344,369):slab(x,y-12,.16,27,-.013,ivory)
    for i in range(19):
        slab(-39+i,225,.5,4,-.014,ivory)
    for x,y in ((-47,-345),(289,118)):
        for j in range(3):
            X=x+j*3
            slab(X,y,2.4,4.6,2.1,'969795',2.36)
            for k in range(7):slab(X,y-2.31,1.98,.17,.41+k*.21,'45494d',.074)
            cyl((X,y,2.41),.64,.56,steel,8)
        for j in range(4):
            slab(x-2+4*j,y-4,.14,.14,1.2,'d7ac54',1.4)
    for y in (-298,-363):
        for x in (48,274):
            for i in range(3):
                Y=y+i*.72
                rod((x-33,Y,7),(x+32,Y,7),.29,'8c8c89')
            for X in range(x-32,x+32,8):
                slab(X,y,.42,.42,7,steel,7.3)
                slab(X,y+.6,.43,3.8,6.74,steel,.45)
    for x,y in ((299,121),(-39,-331),(296,-227)):
        for i in range(8):
            slab(x+2.74*i,y,.12,5.2,-.008,ivory)
        slab(x+9.59,y+2.6,19.34,.12,-.008,ivory)
    for x,y in ((300,121),(311,121),(-34,-331),(299,-227),(363,103),(349,-208),(353,322),(-33,313),(327,-222),(354,-506),(334,-81)):
        c=pick(('a55231','dadad7','404346','dbdad7','526375'))
        slab(x,y,1.92,4.55,.93,c,.73)
        slab(x,y+.15,1.78,2.76,1.46,glass,.58)
        slab(x,y+.15,1.62,2.23,1.57,c,.16)
        for a in (-1.53,1.53):
            rod((x-1,y+a,.32),(x+1,y+a,.32),.34,'242529',10)
        for a in (-.66,.66):slab(x+a,y-2.3,.42,.06,.77,ivory,.22)


def village_edges():
    group('沿河鱼塘 · 水面与堤埂')
    glare=mat('向阳鱼塘','c2d1d4',rough=.167,weather=.07,scale=.13)
    # 首帧塘群：海拔取场地零高，按分区布置明水与暗色堤埂。
    def pools(x,y,cols,rows,w,d):
        a=.58
        for j in range(rows):
            for i in range(cols):
                X=x-i*w*cos(a)+j*d*sin(a)
                Y=y+i*w*sin(a)+j*d*cos(a)
                box((X,Y,.094),(w-.5,d-.6,.14),'514d42',-a)
                box((X,Y,.18),(w-6,d-7,.083),glare,-a)
    pools(-2112,-3050,7,4,189,149)
    pools(-2784,-2290,3,3,164,124)
    pools(-1891,-2200,5,2,145,136)
    pools(-1360,-1693,2,1,121,109)
    pools(-1406,-1012,4,2,133,90)
    water=mat('水渠倒影','8ea4ad',rough=.135,weather=.12,scale=.22)
    for x0,y0,n,d in [(-2040,-2470,3,137),(-1510,-1790,3,125),(-1520,-885,2,96),(-1820,-320,2,96),(-1670,-1350,2,134),(-1390,-1000,1,107),(-935,-1460,2,98),(-601,1276,3,91),
                       (-1700,1090,3,95),(-1190,1260,3,101),(-709,923,2,86),(-543,1590,3,134)]:
        for j in range(n):
            for i in range(3):
                X,Y=x0+i*158+j*4,y0+j*d
                w=r(118,152)
                if i==0 and j==0:continue
                slab(X,Y,w+5,d-1,.015,'474833')
                slab(X,Y,w,d-9,.044,glare if (y0<-1480 or (y0==-1350 and i!=0 and j==0)) else water)
                for k in range(10):
                    wood(X+r(-.52,.52)*w,Y-d/2+r(-2,3),r(4,13))
    # 逆光下略高出水面的堤埂切断镜面反光
    for x,y in [(-1327,-1594),(-1435,-1813),(-1542,-1657),(-1414,-1580),(-1320,-1781),(-1472,-1501),(-1263,-1407),(-1762,-1111)]:
        slab(x,y,99,64,.036,'655c49')
        slab(x,y,93,60,.07,glare)
    # 北侧灌渠与引桥
    for j in range(75):
        x=-1250+j*17
        def corner(X,v):return (X,983+23*sin(X*.006)+v,.025)
        mesh([corner(x,-14),corner(x+17,-14),corner(x+17,14),corner(x,14)],[(0,1,2,3)],water)
        wood(*corner(x,-20)[:2],r(7,14))
        if j<55:
            y=1190+.41*x
            if j==0:
                box((x+459,y+188.19,11.45),(993,14,1.1),'858585',.38909723)
                for k in (-1,1):
                    rod((x,y+7*k,12.3),(x+918,y+376.38+7*k,12.3),.32,steel,5)
            slab(x,y,1.8,6,11,'898781',11.5)
    group('西线 · 杂木林与村道')
    for i in range(65):
        x,y=r(-1190,-675),r(-1510,1150)
        grove(x,y,72,38,15,7,18)
    for x0,y0,n in [(-586,222,2),(-673,447,4),(-866,-300,6),(-894,516,6),(-382,595,3),(-265,170,3)]:
        for i in range(n):
            x=x0+i*21
            y=y0+r(9,31)
            slab(x,y,21,20,-.019,'776552')
            dwelling(x,y,15,9,4,finish=mat('抹灰 · 田舍a59d93','a59d93',rough=.89,weather=.27,scale=.67),style='农舍',light=i%3==0)
            mesh([(x+u,y+v,h) for u in (-8,8) for v,h in ((-5,4),(0,5.4),(5,4))],
                 [(0,3,4,1),(1,4,5,2),(0,1,2),(3,5,4)],pick(('605b54','7e4737','435059')))
            rod((x-8,y,5.4),(x+8,y,5.4),.096,'79736f',5)
            grove(x-10,y-9,14,4,5,2,6)
    group('北线 · 田间绿篱与高压线')
    for j in range(112):
        y=309+j*2.15
        x=-151+9*sin(.045*y)+5*cos(.079*y)
        w=6+17*(1+sin(.041*y))
        for k in range(3):
            wood(x+r(-.5,.5)*w,y,r(1,12)*(.66+.45*sin(y*.08)))
    for j in range(140):
        x,y=r(-580,-190),r(118,196)
        wood(x,y,r(1,6))
    for k in range(5):
        x=-1008+192*k
        y=1072+.16*x
        pylon(x,y,61)
        if k<4:
            for i in range(12):
                for sign in (-1,1):
                    def pt(t):
                        return (x+t*192+sign*6.1,y+t*30.72+sign*6.405,54.73-25*t*(1-t))
                    rod(pt(i/12),pt((i+1)/12),.062,glass,4)
    for j in range(140):
        wood(r(-545,-165),222+r(-.7,1),r(1,4))
    for j in range(95):
        y=r(-127,174)
        wood(r(-192,-182),y,r(1,5))
    for j in range(58):
        wood(-43+r(-1,1),r(233,847),r(2,5))


def suburbs():
    group('村界 · 荒坡草甸与灌木带')
    rng.seed(892)
    terrain=mat('坡土','70604e',rough=.95,weather=.78,scale=.37)
    brush=mat('阔叶灌丛','485036',rough=.93,weather=.89,scale=1.16)

    def rough_bank(x,y,w,d,h,cover,material):
        # 坡脚埋入地面，边界随土坡走向起伏
        count=max(14,int((w+d)*.43))
        vs=[(x,y,h)]
        fs=[]
        a=r(0,pi)
        for k in range(1,6):
            for i in range(count):
                t=i*2*pi/count
                dist=k*.205*(1+.13*sin(5*t+a)+.11*sin(t*3-a))
                X=x+w*.5*dist*cos(t)
                Y=y+d*.5*dist*sin(t)
                z=h*(1-.89*dist**1.5)+r(-.19,.25) if k<5 else -.36
                vs.append((X,Y,z))
                j=1+(k-1)*count+i
                m=j+1 if i<count-1 else j-count+1
                if k==1:fs.append((0,j,m))
                else:fs.append((j-count,j,m,m-count))
                if k==4 and r(0,1)<cover:wood(X,Y,r(1,6))
        mesh(vs,fs,material,smooth=True)

    for x,y,w,d in [(-215,-30,53,99),(-229,68,72,96),(-343,158,97,35),(-249,133,74,40),(-393,179,62,41),(-440,171,49,56),(-623,187,105,29),(-598,431,55,61),(-148,346,38,84),(-167,444,51,63),(-95,540,43,35)]:
        rough_bank(x,y,w,d,r(1.2,2.9),.19,terrain)
        for j in range(17):
            X=x+r(-.49,.49)*w
            Y=y+r(-.45,.45)*d
            rough_bank(X,Y,r(3,19),r(4,17),r(.6,3.9),.048,brush if j%4 else terrain)
    for a,b,w,d in [(-740,-1950,527,1210),(-1140,-1270,263,1948),(-1910,613,1810,780),(-1460,-2360,1056,669)]:
        for k in range(51):
            x=r(a,a+w)
            y=r(b,b+d)
            if -1520<y<-820 and -1520<x<-990:continue
            rough_bank(x,y,r(34,101),r(24,66),r(2,9),.23,brush)
    # 南部园区尽头的二排街巷和园区空地
    for sign in (-1,1):
        footprints=[]
        for i in range(164):
            X=r(-155,311) if sign==-1 else r(-13,321)
            Y=r(1350,2100)*sign
            if sign==1 and X<25:continue
            h=r(10,32)
            w=r(22,53)
            d=r(19,54)
            if any(abs(X-a)<(w+c)*.5+6 and abs(Y-b)<(d+e)*.5+7 for a,b,c,e in footprints):
                continue
            footprints.append((X,Y,w,d))
            walltone=pick(('c1b7a4','b0a5a2','e3ddcf','b4b1ab'))
            slab(X,Y,w+.64,d+.5,h+.41,pick(('69686a','807775','515159')),.51)
            # 原长条窗不直接作为发光面。面向场地的走廊两侧分开开窗。
            visible=(0 if sign<0 else 2,3)
            if X<180:visible+=(1,)
            dwelling(X,Y,w,d,h,finish=mat('抹灰 · 街屋'+walltone,walltone,rough=.78),levels=max(1,round(h/4)),style='街屋',
                     sides=visible,light=i%7==0)
            for k in (-1,1):
                slab(X+k*w*.3,Y-sign*d/2,.84,.47,h,ivory,h)
            slab(X+2,Y+3,11,10,h+2.7,'b4b1ab',2.49)
    for i in range(4):
        street=-803-155*i
        park_block(-277-31*sin(4*i),street,66+9*i,47+6*i,4+i%3,1+i%3)
    # 林缘垂直断面加入细密杂草、排水槽与人行道
    group('西侧排水沟与护栏')
    for k in range(178):
        y=-333+3*k
        slab(-182,y,.88,3.03,-.009,'58514a',.22)
        slab(-181.51,y,.25,3.04,.19,'b4b1ab',.39)
        if y<185:
            slab(-182.7,y,.082,.081,1.63,steel,1.83)
            for h in (.46,1.54):slab(-182.7,y,.071,3.01,h,'525f54',.091)
            for j in range(9):
                X=r(-192,-183)
                Y=r(y-1.5,y+1.5)
                if j%3==1:wood(X,Y,r(.8,4))
                for i in range(4):
                    angle=r(0,2*pi)
                    l=r(.08,.41)
                    h=r(.14,.91)
                    mesh([(X-l*cos(angle),Y-l*sin(angle),-.4),(X+l*cos(angle),Y+l*sin(angle),-.4),
                          (X+r(-.42,.42),Y+r(-.37,.37),h)],[(0,1,2)],pick(('544d28','776d44','334320','695646')))
    for y in range(-238,196,33):
        cyl((-181.33,y,4.98),.13,10,'a7a4a0',8,.083)
        rod((-181.33,y,9.5),(-179.12,y,10.49),.088,steel)
        slab(-178.85,y,1.15,.39,10.56,steel,.23)
    for x,y in [(-180,132),(-198,199),(-40,229)]:
        slab(x,y,.12,.12,4.8,steel,5)
        slab(x,y,.14,3.63,4.85,'296e9e',1.59)
        for k in range(3):slab(x+.086,y,.045,1.9,3.55+k*.41,ivory,.1)


def woodland():
    group('西缘 · 灌木坡地')
    soil=mat('林下落叶与泥土','594a3c',weather=.92,rough=.96,scale=.94)
    low=mat('稀疏林带蕨丛','3a4024',weather=.83,rough=.9,scale=1.62)
    rng.seed(4119)
    def rib(x0,y0,x1,y1,w,material,height,phase):
        length=hypot(x1-x0,y1-y0)
        dx=(x1-x0)/length
        dy=(y1-y0)/length
        m=int(length/1.8)
        n=max(8,int(w*.5))
        vs=[];fs=[]
        for j in range(m+1):
            a=j*length/m
            k=.94+.095*cos(a*.061+phase)+.09*sin(a*.177+phase)
            for i in range(n+1):
                t=i/n
                h=max(0,min(1,(1-abs(2*t-1))*4,j/5,(m-j)/5))
                u=(t-.5)*w*k+r(-.6,.6)
                x=x0+dx*a+dy*u
                y=y0+dy*a-dx*u
                b=.76+.26*sin(.33*x+.076*y)+.23*cos(.28*y+.18*x)+r(-.36,.46)
                z=h*height*b-.39*(1-h)
                vs.append((x,y,z))
                k0=len(vs)-1
                if i and j:fs.append((k0-n-2,k0-n-1,k0,k0-1))
        mesh(vs,fs,material,smooth=True)
    rib(-232,-308,-232,199,87,soil,1.52,.4)
    rib(-213,-653,-218,-191,47,low,2.14,1.7)
    rib(-270, 149,-548,163,62,soil,.91,3)
    rib(-151,273,-161,427,27,soil,1.21,.5)
    rib(-258,3,-253,166,40,low,2.6,1.2)
    for x0,y0,w,d,n in [(-270,-352,79,480,1140),(-234,-626,39,330,466),
                      (-261,102,52,76,185),(-458,127,195,60,295),
                      (-809,-918,72,870,489),(-846,355,143,362,245),
                      (-620,557,240,61,239),(-262,551,209,28,99)]:
        for _ in range(n):
            x=r(x0,x0+w)
            y=r(y0,y0+d)
            mask=sin(x*.082+y*.068)+cos(.16*y-.039*x)
            if mask<-1.3:continue
            h=r(8,19) if mask>-.45 else r(4,9)
            wood(x,y,h)
            if x>-277 and x<-190 and y<185:wood(x+r(-2,2),y+r(-2,2),r(2,8))
    for _ in range(620):
        y=r(-480,466)
        wood(r(397,441),y,r(6,18))
    group('农田 · 地头路与村界')
    # 曲折土路连接农舍和外侧公路
    def track(x0,y0,x1,y1,w,a):
        vx=x1-x0
        vy=y1-y0
        length=hypot(vx,vy)
        def point(u,k,z):
            q=w*(k+.38*sin(u*9+a)+.14*sin(u*18))
            return x0+vx*u+q*vy/length,y0+vy*u-q*vx/length,z
        for j in range(60):
            for l,h,z,c in [(-1,.96,.029,'51512d'),(-.55,.55,.041,'938268'),(-.16,.1,.055,'716347')]:
                mesh([point(j/60,l,z),point(j/60,h,z),point((j+1)/60,h,z),point((j+1)/60,l,z)],[(0,1,2,3)],c)
            if r(0,1)<.4:
                X,Y,Z=point(j/60,-1.18,.05)
                for _ in range(rng.randint(1,5)):
                    wood(X+r(-3,3),Y+r(-2,2),r(.9,4.4))
    for x0,y0,x1,y1,w in [(-510,215,-543,720,3),(-685,578,-40,565,4),
            (-253,371,-40,387,2.1),(-164,461,-39,472,2.4),(-230,442,-41,440,2.2),
            (-703,-80,-889,-609,3),(-280,-258,-766,-248,2.9),(-293,227,-286,583,2.4)]:
        track(x0,y0,x1,y1,w,r(0,6))
    for x,y,w,d,c in [(-222,416,127,68,'856e57'),(-101,409,110,62,'a38972'),
                        (-272,463,111,24,'4b671d'),(-201,356,24,16,'5b7135')]:
        slab(x,y,w,d,.006,c)
        for j in range(45):
            U=r(x-w*.48,x+w*.48)
            slab(U,y,.08,d*r(.78,.96),.012,pick(('846e59','594c38','957f66')),.015)
    for j in range(96):
        y=r(237,833)
        x=r(-49,-43)
        wood(x,y,r(1,3.8))
    # 村边道路的树丛与阳光下不规则小型土坡
    for j in range(355):
        x=r(-666,-242)
        wood(x,r(196,204),r(1.2,3.9))
    for j in range(27):
        x=r(-892,-434)
        y=r(583,894)
        for i in range(28):
            wood(x+r(-21,21),y+r(-11,11),r(5,16))


def occupancy(x,y,w,d,h,n,style,wall):
    # 沿街车间有排风井、局部封窗及后置机位。背街屋面以维修补片、改造管道和电缆桥架为主。
    if abs(y)>960 or style==5:return
    gen=Random(round(x*153.2-y*37))
    pane=gen.choice(('556164','4d585c','515661'))
    sheet=gen.choice(('8d8985','878689','a59b8f'))
    dark='555553'
    east_office=x==287 and y==263
    for s,swap in [(-1,False),(-1,True),(1,False),(1,True)]:
        L=d if swap else w
        if x>210 and swap and s==1:continue
        def fit(u,z,l,t,c,v=.18,th=.16):
            a=s*((w if swap else d)*.5+v)
            slab(x+a if swap else x+u,y+u if swap else y+a,th if swap else l,l if swap else th,z,c,t)
        if east_office and not swap:
            # 临海侧研发楼的三道水平长窗和退台
            fit(2,h-1,49,17.5,wall,1.12,.61)
            for j in range(3):
                z=h-2.7-j*4.9
                fit(2,z,43,3.1,'333941',1.47,.17)
                for i in range(16):
                    fit(-19+2.8*i,z,.09,3.11,'757677',1.59,.15)
                fit(2,z-.23,44,.39,steel,1.89,.94)
                if j:
                    fit(2,z-3.11,44,.62,'b7b1aa',1.8,.75)
            fit(2,5,51,.44,'898786',2.5,5)
            for i in range(-3,4):
                fit(2+i*8,4.86,.5,5,wall,3.9,.45)
            continue
        if style==0:
            if swap:continue
            for i in range(n-1):
                for u in (-12,4,23):
                    if gen.random()<.56:fit(u,4.6*(i+1)+2.6,1.9,1,gen.choice((sheet,'747578')),0,.26)
            continue
        k=max(2,round(L/[4,4.8,8,11,6,4][style]))
        pitch=(L-3)/k
        for j in range(k):
            u=(j+.5-k*.5)*pitch
            for level in range(n):
                z=4.6*level+3.62
                prob=gen.random()
                if prob<.09 and level!=0:
                    # 室内半卷遮阳帘
                    fit(u,z,pitch*.45,gen.uniform(.45,1.55),gen.choice(('999993','b3ac96','87837b')),.073,.03)
                elif prob<.19:
                    fit(u,z-.28,pitch*.35,.87,pane,.15,.12)
                elif prob<.26 and level>0:
                    fit(u,z,2.2,1.7,dark,.09,.06)
                    for g in range(6):
                        fit(u,z-g*.28,2.34,.1,sheet,.24,.24)
            if gen.random()<.17:
                fit(u+pitch*.45,h,.29,h,'746e66',.62,.42)
                for i in range(n):
                    fit(u+pitch*.45,4.6*i+.9,.47,.19,'9e9484',.63,.53)
        if style in (1,3) and swap and s<0:
            u=gen.uniform(-.25,.25)*L
            fit(u,h+3,1.33,h+3,'968e83',.94,1.37)
            for i in range(n):
                fit(u,4.6*i+2.2,1.49,.34,steel,1.01,1.56)
            fit(u,h+3.49,1.83,.4,'726965',1.2,1.87)
        if style in (2,3) and not swap and s==-1:
            fit(-L*.32,5.08,min(19,.28*L),.25,'78858a',2.71,4.28)
            for dx in (-.1,.1):fit((- .32+dx)*L,5,.31,5,steel,4.37,.32)

    # 接缝、补漆和配电管路随每座楼的平面变化
    top=h+(.46 if style==0 else .2)
    if style!=2:
        for i in range(1,int(w/7)):
            slab(x-w*.5+7*i,y,.085,d-3,top+.04,'726c67',.058)
        for i in range(1,int(d/8)):
            slab(x,y-d*.5+8*i,w-2,.092,top+.046,'7b736d',.06)
        for i in range(int(w*d/360)):
            c=gen.choice(('8a8177','aca799','807a73','a49f96'))
            slab(x+gen.uniform(-.36,.36)*w,y+gen.uniform(-.36,.36)*d,gen.uniform(1,6),gen.uniform(.85,4),top+.076,c,.064)
    if east_office:
        for i in range(12):
            slab(x-24+4.1*i,y+5,4,15,h+5.6,'363f4c',.38)
            for s in (-1,1):slab(x-24+4.1*i,y+5+s*6,.22,.24,h+5.55,steel,5.33)
        return
    if h>18 and w>37:
        for i in range(3):
            Y=y-d*.37+i*.45
            rod((x-w*.33,Y,top+.6),(x+w*.31,Y,top+.6),.17,sheet)
            rod((x-w*.33,Y,top+.6),(x-w*.33,Y+d*.49,top+.6),.15,sheet)
        for j in range(9):
            slab(x-.32*w+j*w*.078,y-d*.37+.42,.19,1.36,top+.47,dark,.46)
    if style==2:
        for j in range(1,int(d/49)+1):
            Y=y-.45*d+(j-.55)*43
            slab(x+w*.15,Y,5.7,4.1,h+2.4,'89837d',2.13)
            for m in (-1,1):
                cyl((x+w*.15+1.2*m,Y,h+4.2),.71,4.14,steel,12)
                cyl((x+w*.15+1.2*m,Y,h+6.16),.93,.39,dark,12)


def distant_wards():
    # 村镇天际线、窗洞阴影及突出的水箱
    group('山麓 · 村镇与远处住宅')
    gen=Random(317)
    def row(X,Y,n,step,angle,hi=False):
        c,s=cos(angle),sin(angle)
        for i in range(n):
            if not hi and gen.random()<.16:continue
            x=X+step*c*i
            y=Y+step*s*i
            def p(u,v,z):return (x+c*u-s*v,y+s*u+c*v,z)
            a=step*gen.uniform(.27,.39)
            b=a*gen.uniform(.65,1.22)
            nfloor=gen.choice((16,17,18)) if hi else gen.randrange(2,8)
            h=3.24*nfloor
            tint=gen.choice(('b59c8a','b7b3a9','c2b39e','a8a59e','cac1b1','dbbe9f'))
            box(p(0,0,h+.37),(2*a+.66,2*b+.66,.78),'8a7b74',angle)
            box(p(a*.4,-b*.37,h+1.18),(a*.68,b*.6,2.6),tint,angle)
            tones=[gen.choice((4,5,6)) for _ in range(4)]
            dwelling(x,y,2*a,2*b,h,finish=mat('抹灰 · 住宅'+tint,tint,rough=.79),angle=angle,levels=nfloor,style='住宅',
                     tones=tones,light=i%3==1)
            if hi:
                # 装饰壁柱只落在窗间墙上，避免贯穿每层玻璃。
                for span,swap in ((a,False),(b,True)):
                    count=max(3,round(span*.44))
                    divisions=sorted(set([1,count-1,count//2,count-count//2]))
                    for index in divisions:
                        u=span*(2*index/count-1)
                        for sign in (-1,1):
                            pt=p(sign*(a+.16),u,h*.5) if swap else p(u,sign*(b+.16),h*.5)
                            box(pt,(.76,.76,h),tint,angle)
    row(-2065,1152,5,44,.54,True)
    row(-1989,1085,12,32,.58)
    row(-2040,986,9,29,.79)
    row(-876,2846,17,39,-.51)
    row(-590,2151,22,28,-.16)
    row(-533,2217,14,27,-.19)
    row(-402,2346,6,43,-.21,True)
    row(-2354,-1052,12,28,.72)
    row(-2101,-690,6,32,.08)
