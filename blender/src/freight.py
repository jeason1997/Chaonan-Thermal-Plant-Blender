"""南侧道路的三轴厢式货车。局部前向 +Y，车辆绕 Z 旋转后驶向东。
沿用原有车位和箱色，轮距与底盘、箱体的比例按中重型车补建。
"""
from math import pi, cos, sin
import bpy
from geo import color
from motion_traffic import _Parts, _wheel, _cab, _plate, _paint

SIDES=(-1,1)
REAR=(-2.97,-1.57)
FRONT=5.467
RADIUS=.492


def _append(p,part,scale=(1.,1.,1.),offset=(0.,0.,0.)):
    n=len(p.v)
    a,b,c=scale
    x,y,z=offset
    p.v.extend((x+a*i,y+b*j,z+c*k) for i,j,k in part.v)
    p.f.extend(tuple(n+i for i in f) for f in part.f)
    p.colors.extend(part.colors)
    p.smooth.extend(part.smooth)


def _lacquer(code):
    # 漆面风化沿折边向下冲刷，箱底的飞溅和挂灰更深。使用局部米制坐标。
    rgb=color(code)[:3]
    m=_paint('厢板旧漆 · '+code,rgb,.42,.27)
    m['网页类型']=12
    nt=m.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    def node(kind,x,y):
        o=nt.nodes.new('ShaderNode'+kind)
        o.location=(x,y)
        return o
    link=nt.links.new
    ob=node('TexCoord',-1250,-315).outputs['Object']
    scale=node('VectorMath',-1000,-390)
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(28.,26.,1.8)
    link(ob,scale.inputs[0])
    n=node('TexNoise',-770,-385)
    n.inputs['Scale'].default_value=1
    n.inputs['Detail'].default_value=5
    link(scale.outputs[0],n.inputs['Vector'])
    sep=node('SeparateXYZ',-970,-700)
    link(ob,sep.inputs[0])
    dirt=node('MapRange',-740,-740)
    for i,v in enumerate((1.18,2.4,.48,0.),1):dirt.inputs[i].default_value=v
    link(sep.outputs['Z'],dirt.inputs[0])
    fade=node('Math',-452,-490)
    fade.operation='MULTIPLY_ADD'
    fade.inputs[1].default_value=.49
    link(n.outputs[0],fade.inputs[0])
    link(dirt.outputs[0],fade.inputs[2])
    tint=node('MixRGB',-210,385)
    tint.inputs[2].default_value=(*(v*.54+k for v,k in zip(rgb,(.061,.044,.029))),1.)
    link(fade.outputs[0],tint.inputs[0])
    link(bs.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
    link(tint.outputs[0],bs.inputs['Base Color'])
    bump=node('Bump',-201,-410)
    bump.inputs['Strength'].default_value=.23
    bump.inputs['Distance'].default_value=.00085
    link(n.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return m


def _fairing(p):
    # 车顶导流罩，从前挡上缘向后平滑升起并收肩，后端有内衬和支架。
    rings=[]
    for i in range(19):
        t=i/18
        h=3.252+.562*sin(t*pi*.5)**1.46
        w=1.087-.072*t
        y=6.797-1.8*t
        row=[(-w,y,3.208)]
        for j in range(21):
            u=j/10-1
            row.append((w*u,y,h-(h-3.225)*(.075*u*u+.265*abs(u)**12)))
        row.append((w,y,3.208))
        rings.append(row)
    v=sum(rings,[])
    k=len(rings[0])
    f=[(i,i+k,i+k+1,i+1) for i in range(len(v)-k) if (i+1)%k]
    p.add(v,f,'车头',True)
    p.add(rings[0],[tuple(reversed(range(k)))],'车头')
    p.add(rings[-1],[tuple(range(k))],'钢')
    for s in SIDES:
        p.rod((s*.83,4.989,3.23),(s*.74,4.989,3.684),.023,'框')
        p.box((s*1.121,4.944,2.519),(.073,.23,1.65),'车头',.033)
        p.rod((s*1.155,5.324,2.144),(s*1.155,6.693,2.144),.017,'黑')
        for j in range(3):
            p.box((s*1.189,5.265,1.505+.091*j),(.031,.282,.037),'钢')
        for j in range(4):
            p.box((s*1.158,6.746,.646+j*.115),(.136,.489,.035),'框')
    p.box((0,6.982,3.092),(2.287,.325,.058),'钢',.025,.24)
    for x in (-.8,0,.8):
        p.box((x,6.991,3.135),(.131,.084,.059),'示')


def _mudguard(p,s,y,front):
    # 胎面上方留出悬架行程，轮罩两侧有卷边，后缘压住橡胶挡泥板。
    outer=1.222 if front else 1.239
    inner=.86 if front else .555
    profile=[(inner,.544),(outer,.544),(outer,.591),(outer-.023,.605),(inner,.605)]
    v=[];f=[];n=len(profile)
    for i in range(33):
        a=pi*i/32
        v.extend((s*x,y+r*cos(a),RADIUS+r*sin(a)) for x,r in profile)
        if i:
            for j in range(n):
                k=(i-1)*n
                a0,b0=k+j,k+(j+1)%n
                face=(a0,b0,b0+n,a0+n)
                f.append(face if s==1 else face[::-1])
    p.add(v,f,'钢' if not front else '车头',True)
    for row in (v[:n],v[-n:]):
        p.add(row,[tuple(range(n))],'钢')
    flap=outer-inner
    x=s*(outer+inner)*.5
    p.box((x,y-.561,.369),(flap,.044,.428),'轮',.01)
    p.box((x,y-.59,.544),(flap,.033,.061),'框')
    for a in (-.32,0,.32):
        p.rod((x+a*flap,y-.597,.546),(x+a*flap,y-.613,.546),.012,'钢',6)


def _undercarriage(p):
    b,r=p.box,p.rod
    for y in (*REAR,FRONT):
        front=y==FRONT
        r((-1.036,y,RADIUS),(1.036,y,RADIUS),.099,'钢')
        p.lathe((0,y,RADIUS),(1,0,0),[(-.29,.099),(-.17,.154),(0,.184),(.19,.154),(.28,.099)],'钢')
        for s in SIDES:
            _mudguard(p,s,y,front)
            for k in range(3):
                b((s*.481,y,.674+k*.033),(.128,1.04-k*.152,.029),'钢')
            scale=RADIUS/.435
            _append(p,_wheel(s,front),(scale,)*3,(s*1.04,y,RADIUS))
    for s in SIDES:
        for z in (.744,.971):
            b((s*.464,1.06,z),(.168,11.44,.043),'钢')
        b((s*.464,1.06,.856),(.056,11.44,.21),'钢')
        # 右侧油箱和加油盖，左侧电瓶、气罐与防护栏。
        if s==1:
            b((.832,.536,.699),(.59,1.94,.674),'框',.157)
            r((.928,.154,1.002),(.928,.154,1.068),.091,'黑',24)
            for y in (-.189,1.222):
                b((.833,y,.699),(.599,.064,.695),'钢',.012)
            b((.831,2.415,.739),(.602,1.061,.564),'钢',.024)
            for y in (2.041,2.791):
                b((1.143,y,.763),(.032,.073,.361),'框')
        else:
            for x,z in ((-.929,.714),(-.91,.453)):
                p.lathe((x,.39,z),(0,1,0),[(-.772,.078),(-.722,.129),(-.68,.141),(.663,.141),(.727,.128),(.769,.084)],'钢')
            b((-.827,2.005,.72),(.596,1.026,.648),'轮',.026)
            b((-.825,2.005,.987),(.618,1.096,.092),'钢')
            for y in (1.638,2.365):
                b((-1.123,y,.917),(.034,.106,.148),'框')
        for z in (.454,.697):
            b((s*1.175,1.984,z),(.068,5.404,.101),'框')
        for y in (-.545,1.07,2.652,4.414):
            b((s*1.126,y,.793),(.055,.096,.712),'钢')
            for z in (.454,.697):
                r((s*1.202,y,z),(s*1.216,y,z),.016,'钢',6)
    for j in range(15):
        b((0,-4.525+j*.642,1.058),(2.308,.097,.097),'钢')
    b((0,-.075,1.169),(2.438,9.428,.141),'钢',.025)
    for s in SIDES:
        b((s*.69,-4.563,.734),(.103,.169,.844),'钢')
        b((s*.873,-4.794,.827),(.662,.171,.241),'黑',.043)
        for j,key in enumerate(('日','尾','尾','示')):
            b((s*(.644+j*.151),-4.887,.851),(.143,.038,.159),key,.015)
        b((s*.917,-4.862,.497),(.328,.013,.078),'反')
    b((0,-4.792,.488),(2.377,.125,.155),'框')


def _plates(p,number):
    for front in (True,False):
        q=_Parts()
        _plate(q,front,number)
        _append(p,q,(1.1,1.11,1.04) if front else (1,1,1),
                (0,3.18,.084) if front else (0,-1.276,.124))


def _panels(p,spacing):
    b,r=p.box,p.rod
    # 每个压筋为连续折板，侧光下能分辨凹槽、焊缝、上沿滴水槽及下沿锁边。
    for s in SIDES:
        v=[];f=[]
        for j in range(spacing):
            for u,x in ((0,1.195),(.222,1.195),(.31,1.234),(.709,1.234),(.801,1.195)):
                y=-4.685+(j+u)*9.17/spacing
                v.extend([(s*x,y,1.239),(s*x,y,3.758)])
        v.extend([(s*1.195,4.485,1.239),(s*1.195,4.485,3.758)])
        for k in range(0,len(v)-2,2):
            face=(k,k+2,k+3,k+1)
            f.append(face if s==1 else face[::-1])
        p.add(v,f,'厢漆')
        x=s*1.225
        for y in (-4.735,4.536):
            b((s*1.211,y,2.475),(.105,.137,2.624),'梁漆',.016)
            for z in (1.276,3.715):
                b((s*1.223,y,z),(.109,.202,.134),'钢')
                r((s*1.277,y,z),(s*1.281,y,z),.037,'黑',12)
        for z,h,c in ((1.198,.156,'梁漆'),(3.699,.116,'梁漆'),(3.776,.053,'框')):
            b((x,-.1,z),(.073,9.32,h),c,.013)
        for j in range(23):
            b((s*1.266,-4.479+j*.397,1.193),(.012,.383,.066),'反' if j%2==0 else '白漆')
        for y in (-4.471,-2.286,.012,2.348,4.29):
            b((s*1.249,y,1.063),(.067,.159,.088),'黑')
            b((s*1.288,y,1.064),(.026,.126,.052),'示')
        b((s*1.202,-.094,3.811),(.073,9.304,.04),'梁漆')
    # 顶棚有横向压筋和排水拱度，避免俯看时只剩平面。
    v=[];f=[]
    for j in range(29):
        for off,h in ((0.,0.),(.031,.018),(.153,.018),(.181,0.),(.3,0.)):
            y=-4.768+j*.32+off
            for i in range(13):
                t=i/6-1
                v.append((t*1.217,y,3.788+.042*(1-t*t)+h))
    for i in range(len(v)-13):
        if (i+1)%13:f.append((i,i+1,i+14,i+13))
    p.add(v,f,'顶漆')
    b((0,4.541,2.504),(2.379,.105,2.546),'厢漆')
    for x in (-.94,-.47,0,.47,.94):
        b((x,4.607,2.487),(.057,.084,2.484),'梁漆')


def _tail(p):
    b,r=p.box,p.rod
    b((0,-4.758,2.489),(2.403,.116,2.513),'黑')
    for s in SIDES:
        b((s*.597,-4.824,2.491),(1.156,.073,2.417),'厢漆',.017)
        for x in (.074,1.13):
            b((s*x,-4.865,2.491),(.062,.036,2.367),'梁漆')
        for z in (1.334,3.639):
            b((s*.607,-4.869,z),(1.099,.035,.064),'梁漆')
        for x in (.268,.883):
            r((s*x,-4.943,1.191),(s*x,-4.943,3.745),.026,'框',16)
            for z in (1.215,1.487,2.49,3.49,3.721):
                b((s*x,-4.906,z),(.129,.136,.093),'钢',.014)
                for a in (-1,1):
                    r((s*x+a*.046,-4.97,z),(s*x+a*.046,-4.984,z),.009,'框',6)
            r((s*x,-4.971,1.842),(s*(x-.217),-4.971,1.767),.024,'框')
            b((s*(x-.141),-4.933,1.782),(.074,.118,.159),'钢')
        for z in (1.51,2.107,2.82,3.477):
            b((s*1.102,-4.916,z),(.304,.054,.092),'框')
            r((s*1.213,-4.918,z-.084),(s*1.213,-4.918,z+.084),.039,'钢')
            for x in (1.016,1.11):
                r((s*x,-4.939,z),(s*x,-4.952,z),.014,'钢',6)
        for j in range(8):
            b((s*1.13,-4.886,1.494+j*.286),(.047,.01,.28),'白漆' if j%2 else '反')
        for j in range(5):
            b((s*(.126+j*.234),-4.904,1.322),(.225,.016,.055),'反' if j%2 else '白漆')
        b((s*1.153,-4.829,3.736),(.158,.058,.063),'尾')


def install(sc,ctrl,shared,bays):
    col=bpy.data.collections.new('物流 · 南路三轴厢货')
    sc.collection.children.link(col)
    mats=dict(shared)
    mats.update({'光':mats['镜'],'日':mats['板'],'示':mats['黄'],'尾':mats['反']})
    variants={}
    for i,(x,y,z,code) in enumerate(bays):
        key=code,i%2
        if key not in variants:
            p=_Parts()
            cab=_Parts()
            _cab(cab,'车头',driver=False)
            _append(p,cab,(1.1,1.11,1.04),(0,3.18,.084))
            _fairing(p)
            _undercarriage(p)
            _panels(p,41 if i%2 else 33)
            _tail(p)
            rgb=color(code)[:3]
            mats['厢漆']=_lacquer(code)
            mats['梁漆']=_paint('厢梁 · '+code,tuple(v*.69 for v in rgb),.374,.41)
            mats['顶漆']=_paint('积灰顶盖 · '+code,tuple(v*.74+.064 for v in rgb),.52,.37)
            mats['车头']=_paint('驾驶室 · '+str(i),color(('ae9381','d5cdc0','c2b4a0','ab4630')[i%4])[:3],.224,.32)
            ob=p.link(col,'南路厢货',mats,ctrl)
            variants[key]=ob
        else:
            ob=variants[key].copy()
            col.objects.link(ob)
        ob.name='南路厢货 · %02d'%(i+1)
        ob.rotation_euler.z=-pi/2
        ob.location=(x,y,z)
        ob['车位地面']=z
        ob['箱体色号']=code
        # 内部编号独立于共享的车身，车头和车尾一一对应。
        number='38'+str((20,23,26,28,50,52,57)[i])
        plate=_Parts()
        _plates(plate,number)
        plate.link(col,'厢货号牌 · 厂区'+number,mats,ctrl,ob)
    return col
