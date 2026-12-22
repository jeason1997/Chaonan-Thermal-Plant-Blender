"""共用锥形街灯杆、铸铝灯头和庭院灯。高度均按原来发光面中心定位，光源由原场景负责。"""
from math import cos, sin, pi, hypot
from functools import lru_cache

from geo import circle, mat, mesh, cyl, rod, box


@lru_cache(None)
def metals():
    return (mat('镀锌 · 灯杆热浸锌','969a98',.62,.43,.19,5.),
            mat('铝材 · 压铸灯背','b2b4b0',.57,.38,.105,4.2),
            mat('结构钢 · 灯臂卡箍','626761',.61,.45,.16,8.),
            mat('灯壳 · 防水胶圈','242927',.04,.65,.095,14.),
            mat('不锈钢 · 灯座锚栓','b6b6ae',.83,.32,.09,9.),
            mat('混凝土 · 路灯座','8c877d',.06,.83,.24,7.))


def skin(rows,m,cap=False):
    n=len(rows[0])
    faces=[]
    for i in range(len(rows)-1):
        for j in range(n):
            a=i*n+j
            b=i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    flags=[True]*len(faces)
    if cap:
        a=(len(rows)-1)*n
        faces.extend([tuple(reversed(range(n))),tuple(range(a,a+n))])
        flags.extend([False,False])
    mesh([pt for row in rows for pt in row],faces,m,flags)


def post(x,y,foot,top,small=False,far=False):
    pole,alloy,band,seal,bolt,concrete=metals()
    k=.736 if small else 1.
    n=10 if far else 14
    cyl((x,y,foot-.127),.237*k,.388,concrete,8,.212*k)
    cyl((x,y,foot+.084),.199*k,.041,band,n)
    cyl((x,y,foot+.144),.133*k,.089,pole,n,.106*k)
    cyl((x,y,(top+foot+.18)*.5),.103*k,top-foot-.18,pole,n,.05*k)
    cyl((x,y,top-.055),.061*k,.122,band,n)
    if far:return
    for a,b in circle(4):
        u,v=x+a*.162*k,y+b*.162*k
        cyl((u,v,foot+.122),.024*k,.038,bolt,6)
        cyl((u,v,foot+.144),.012*k,.021,band,8)
    for z,r,h in ((.22,.112,.029),(.289,.104,.017)):
        cyl((x,y,foot+z),r*k,h,band,n)
    # 检修口随锥杆收分，盖板两道包边与上下紧固螺丝。
    for width,height,dr,m in ((.66,.395,.003,seal),(.553,.374,.006,band)):
        levels=[]
        for pos,w in ((-1,.71),(-.92,1),(.92,1),(1,.71)):
            h=.73+pos*height*.5
            r=(.103-.053*(h-.18)/(top-foot-.18))*k+dr
            levels.append([(x+r*sin(a),y-r*cos(a),foot+h) for a in
                           [width*w*t for t in (-1,-.5,0,.5,1)]])
        # 此处为开放面，两侧均与原杆齐平。
        mesh([p for line in levels for p in line],
             [(i,i+1,i+6,i+5) for i in range(15) if i%5!=4],m,True)
    for h in (.581,.877):
        r=(.103-.053*(h-.18)/(top-foot-.18))*k
        rod((x,y-r-.004,foot+h),(x,y-r-.011,foot+h),.009,bolt,6)


def head(x,y,z,a,b,r,far=False,short=False):
    """灯头轴向与挑臂相同。裙边围住预留的圆形散光片，背面扁平带散热肋。"""
    pole,alloy,band,seal,bolt,_=metals()
    n=12 if far else 16
    def pt(d,w,h):
        return x+a*d-b*w,y+b*d+a*w,z+h
    def ring(scale,h):
        return [pt(scale*((.344 if i<0 and not short else .186)*i-r*.08*(1-i)),
                   scale*j*(r+.045)*(1.-.09*i),h) for i,j in circle(n)]
    # 靠挑臂一侧留出恒流驱动器和快拆插口，前侧贴合透镜。
    skin([ring(1.06,-.004),ring(1.1,.023),ring(1.088,.052)],band,True)
    skin([ring(1.089,.051),ring(1.087,.065)],seal)
    skin([ring(1.087,.065),ring(1.043,.092),ring(.81,.131),ring(.44,.148)],alloy,True)
    if far:return
    for j in (-2,-1,0,1,2):
        w=j*.035
        rod(pt(-.106,w,.143),pt(.045,w,.143),.009,band,6)
    for k in (-1,1):
        cyl(pt(0,k*(r+.025),-.006),.013,.011,bolt,6)


def road(x,y,u,v,z,foot=-.075,top=.004,blank=False,twin=False,rad=.1682):
    """立杆、弯臂、灯体与活动套筒。双头灯只创建一次立杆。"""
    pole,alloy,band,seal,bolt,_=metals()
    far=hypot(x,y)>630.
    length=hypot(u-x,v-y)
    a,b=(u-x)/length,(v-y)/length
    h=z+top+.075
    shoulder=h-(.53 if twin else .814)
    post(x,y,foot,shoulder+.043,False,far)
    for k in ((-1,1) if twin else (1,)):
        A,B=a*k,b*k
        def pt(d,t):
            return x+A*d,y+B*d,t
        # 二次曲线过渡。从插接点竖向出发，末端水平进入压铸套筒。
        reach=length-(.132 if twin else .283)
        rows=[]
        n=5 if far else 8
        for i in range(n+1):
            t=i/n
            d=reach*t*t
            m=h-(h-shoulder)*(1-t)**2
            dx,dz=reach*t,(h-shoulder)*(1-t)
            norm=hypot(dx,dz)
            r=.049-.014*t
            rows.append([(x+A*(d+c*r*dz/norm)-B*s*r,
                          y+B*(d+c*r*dz/norm)+A*s*r,m-c*r*dx/norm)
                         for c,s in circle(8 if far else 10)])
        skin(rows,pole)
        rod(pt(reach-.117,h),pt(reach+.059,h),.052,band,10)
        X,Y,_=pt(length,h)
        head(X,Y,z+top,A,B,rad,far,twin)
        if blank:
            cyl((X,Y,z+top-.026),rad,.054,
                mat('路灯 · 停用灯罩','c3c8c4',.13,.22,.069,7.),16)
        if not far and not twin:
            rod(pt(.04,shoulder-.24),pt(.48,h-(h-shoulder)*(1-(.48/reach)**.5)**2),.021,band,8)
            cyl((x,y,shoulder-.235),.061,.067,band,12)


def garden(x,y,z,r,foot=-.08,wall=False):
    """村巷柱顶灯和小型雨棚壁灯，保留光源周围空腔。"""
    pole,alloy,band,seal,bolt,_=metals()
    far=hypot(x,y)>830.
    roof=z+.365*r
    if wall:
        rod((x,y,roof+.077),(x,y+2.06,z+.47),.049,pole,12)
        box((x,y+2.042,z+.47),(.169,.062,.33),band)
    else:
        post(x,y,foot,z-.8,True,far)
        cyl((x,y,z-.739),.048,.132,band,12,.162)
        for a,b in circle(3):
            rod((x+.126*a,y+.126*b,z-.69),
                (x+(r+.027)*a,y+(r+.027)*b,roof+.003),.011,band,6)
    cyl((x,y,roof+.013),r+.048,.035,band,16)
    cyl((x,y,roof+.072),r+.047,.083,alloy,16,.102)
    cyl((x,y,roof+.127),.104,.039,band,12,.067)
