"""现代门楼和门厅。X 沿墙，Y 正值朝街，Z 为相对地坪高度，单位米。"""
from functools import lru_cache
from geo import mat, mesh, node
from corners import chamfer
from courtyard import timber


@lru_cache(None)
def granite(tone, rough):
    # 同一批石料，破面和抛光面的反射不同；细晶与斑块分频叠加。
    m = mat('门楼 · 花岗岩 ' + tone, tone, .015, rough, .24, 2.6)
    t = m.node_tree
    link = t.links.new
    p = next(v for v in t.nodes if v.type == 'BSDF_PRINCIPLED')
    uv = node(t, 'TexCoord', -1360, -550)
    src = p.inputs['Base Color'].links[0].from_socket
    for k, (scale, contrast) in enumerate(((86, .52), (380, .82))):
        y = -410 - k * 340
        n = node(t, 'TexNoise', -1060, y)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 2.5
        link(uv.outputs['Object'], n.inputs[0])
        ramp = node(t, 'ValToRGB', -824, y)
        for e, x, v in zip(ramp.color_ramp.elements, (.33, .66), (.16, 1.84)):
            e.position = x
            e.color = (v, v, v, 1)
        link(n.outputs['Fac'], ramp.inputs[0])
        mix = node(t, 'MixRGB', -474 + k * 240, y, blend_type='MULTIPLY')
        mix.inputs[0].default_value = contrast
        link(src, mix.inputs[1])
        link(ramp.outputs[0], mix.inputs[2])
        src = mix.outputs[0]
    link(src, p.inputs['Base Color'])
    bump = node(t, 'Bump', 64, -640)
    bump.inputs['Distance'].default_value = .0007 if rough > .4 else .00014
    bump.inputs['Strength'].default_value = .39
    link(n.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], p.inputs['Normal'])
    return m


@lru_cache(None)
def glazing():
    m = mat('门楼 · 夹胶压花玻璃', 'bac8c8', 0, .158, 0)
    p = next(v for v in m.node_tree.nodes if v.type == 'BSDF_PRINCIPLED')
    p.inputs['Transmission Weight'].default_value = .91
    p.inputs['IOR'].default_value = 1.51
    return m


def profile(x, y, z, w, h, sections, material):
    # 依次扫出外沿、斜切面、凸筋和内止口。四角作 45 度拼接。
    verts, faces = [], []
    for d, depth in sections:
        start = len(verts)
        verts.extend((x + i * (w * .5 - d), -y - depth, z + j * (h * .5 - d))
                     for i, j in ((-1,-1), (1,-1), (1,1), (-1,1)))
        if start:
            for i in range(4):
                a, b = start + i, start + (i + 1) % 4
                faces.append((a-4, b-4, b, a))
    mesh(verts, faces, material)


def door(B, R, style, steel, iron):
    def c(x, y, z, w, d, h, m, bevel=.002):
        chamfer((x, -y, z), (w, d, h), m, min(bevel, .36 * min(w,d,h)), 0, mesh)

    def stud(x, y, z, r, length, m, n=16):
        R(x, y, z, x, y + length, z, r, m, n)

    trim = granite(('65534a', '524644', '565b5f')[style], .265)
    step = granite('747372', .51)
    seal = mat('门楼 · 密封胶条', '292727', 0, .69, .18, 17)
    brush = mat('门楼 · 拉丝铬', 'a49d8e', .82, .255, .08, 22)
    metal = mat('门楼 · 烤漆铝 ' + str(style), ('735649','68402e','52595d')[style], .39, .335, .15, 5.6)
    edge = mat('门楼 · 阳极氧化 ' + str(style), ('c1a686','a88557','929b9b')[style], .77, .27, .14, 17)
    pane = glazing()
    # 背面是实际的玄关。侧亮、上亮的反射和透射看到不同进深的门厅。
    lining = mat('门厅 · 浅灰涂料', 'b5aa99', rough=.84, weather=.16, scale=3.1)
    B(0,-1.08,1.6,2.25,.08,2.68,lining)
    B(0,-.647,2.871,2.22,.84,.042,lining)
    B(0,-.674,.28,2.22,.80,.087,step)
    for f in (-1,1):
        B(f*1.079,-.643,1.61,.064,.84,2.61,lining)
        B(f*.86,-.996,1.56,.074,.11,2.54,metal)
    B(0,-.92,2.52,1.81,.29,.08,lining)

    # 花岗岩门套，挡水台阶、分块铺面与防滑条。
    for z, y, w, d in ((.149,.588,2.507,.406), (.313,.084,2.33,.706)):
        for f in (-1,1):
            c(f*(w*.25+.001),y,z,w*.5-.002,d,.036,step,.005)
        for i in range(3):
            c(0,y+d*.5-.029-.023*i,z+.018,w-.056,.006,.003,iron,.0007)
    B(0,-.193,.196,2.09,.15,.236,step)
    c(0,-.143,.339,2.074,.116,.021,brush)
    # 入户下轨略高于石材面，门槛前方留排水缝，后唇与扇底压紧。
    for y in (-.058,-.038):
        c(0,y,.334,2.04,.011,.007,brush,.001)
    for f in (-1,1):
        c(f*.351,-.132,.352,.694,.015,.01,seal,.001)
    for f in (-1,1):
        c(f*1.035,-.125,1.598,.031,.29,2.544,trim,.003)
        c(f*1.148,.056,1.516,.224,.12,2.811,trim,.006)
        c(f*1.148,.079,.322,.246,.17,.397,trim,.005)
        c(f*1.148,.106,.526,.232,.098,.016,edge)
        for u in (-1,1):
            c(f*1.148+u*.083,.117,1.657,.006,.006,2.222,seal,.001)
    c(0,-.135,2.855,2.08,.279,.034,trim,.003)
    c(0,.067,2.874,2.551,.167,.154,trim,.005)
    c(0,.157,2.931,2.56,.024,.009,edge)
    c(0,.303,2.992,2.622,.689,.094,step,.006)
    c(0,.614,2.945,2.561,.019,.012,trim)
    if style==1:
        # 雨檐下固定的一体式明装灯，乳白灯罩下表面向下方台阶出光。
        c(0,.344,2.932,.751,.154,.033,metal,.004)
        c(0,.344,2.912,.692,.123,.012,seal,.002)
        lightmat=mat('门厅 · 乳白灯罩','f3e4c9',rough=.38,weather=0)
        mesh([(-.334,-.394,2.905),(-.334,-.294,2.905),(.334,-.294,2.905),(.334,-.394,2.905)],
             [(0,1,2,3)],lightmat)
        for f in (-1,1):
            c(.356*f,.342,2.917,.019,.139,.008,brush)
    if style != 1:
        for f in (-1,1):
            R(f*1.105,.016,3.237,f*1.105,1.049,2.993,.013,steel,16)
            c(f*1.105,.569,2.9,.042,1.142,.051,steel)
            stud(f*1.105,0,3.237,.041,.028,steel,24)
        c(0,.899,2.933,2.67,.531,.02,pane)
        c(0,1.16,2.931,2.682,.025,.039,steel)
    # 窄边中梃、上下压线、胶条。钢制竖杆在玻璃外，留出擦窗间距。
    lip = ((0,0),(.002,.008),(.004,.011),(.012,.011),(.016,.006),(.018,.006),(.019,0))
    def light(x,z,w,h):
        B(x,-.158,z,w,.012,h,pane)
        profile(x,-.152,z,w,h,lip,metal)
        profile(x,-.152,z,w-.036,h-.036,((0,0),(.001,.004),(.005,.004),(.007,0)),seal)
    for f in (-1,1):
        c(f*.994,-.129,1.58,.052,.112,2.507,metal)
        c(f*.73,-.125,1.35,.058,.122,2.028,metal)
        c(f*.73,-.064,1.35,.027,.009,2.001,edge)
        c(f*.864,-.121,.365,.211,.081,.06,metal)
        light(f*.864,1.358,.213,1.937)
        for j in (-1,0,1):
            x = f*.864+j*.063
            R(x,-.089,.394,x,-.089,2.328,.009,brush,14)
            # 侧亮竖杆通过焊接套管接入上横梁和底座。
            for z in (.395,2.326):
                R(x,-.089,z-.012,x,-.089,z+.012,.014,metal,16)
        for z in (1.194,1.353):
            c(f*.864,-.083,z,.224,.025,.021,metal)
    light(0,2.582,1.945,.405)
    for z in (2.353,2.81):
        c(0,-.119,z,1.941,.104,.058,metal)
        c(0,-.068,z,1.924,.012,.009,edge)
    for j in range(-7,8):
        R(j*.122,-.089,2.377,j*.122,-.089,2.782,.008,brush,16)
        for z in (2.383,2.78):
            R(j*.122,-.089,z-.009,j*.122,-.089,z+.009,.012,metal,12)

    # 分扇门芯、收口扣条与防撬搭边。门板在外墙后方约 100 毫米。
    c(0,-.154,1.336,.045,.057,1.974,seal)
    for f in (-1,1):
        x = f*.351
        c(x,-.147,1.338,.694,.069,1.972,metal,.003)
        profile(x,-.113,1.338,.69,1.966,((0,0),(.005,.006),(.013,.006),(.016,.003),
                                       (.026,.003),(.031,.014),(.05,.014),(.057,.004)),metal)
        profile(x,-.107,1.338,.66,1.936,((0,-.004),(.002,.002),(.005,.002),(.006,-.004)),edge)
        if style == 1:
            for j in range(9):
                wood = timber(('976443','8a5538','905c3f','946142')[(j*j+f*j+3*j+f)%4])
                c(x+(j-4)*.064,-.104,1.338,.062,.022,1.848,wood,.002)
        else:
            for j in range(13):
                c(x,-.106,.486+j*.142,.575,.022,.14,metal,.002)
            c(x+f*.211,-.094,1.338,.018,.007,1.842,edge,.001)
        c(x,-.101,.391,.66,.019,.062,brush)
        # 合页门扇、套筒和压帽分开，螺钉连接门扇与边梃。
        for z in (.558,1.36,2.121):
            for k in (-1,1):
                c(f*.699+k*.021,-.089,z,.041,.046,.12,metal)
                for dz in (-.041,.041):
                    stud(f*.699+k*.027,-.066,z+dz,.0047,.003,brush,10)
            for j in (-1,0,1):
                a = z+.041*j
                R(f*.699,-.056,a-.02,f*.699,-.056,a+.02,.014,brush,20)
            for k in (-1,1):
                a = z+k*.061
                R(f*.699,-.056,a,f*.699,-.056,a+k*.005,.015,edge,16)
        # 圆管拉手、垫圈、止动螺钉和分色端帽。
        for z in (.923,1.751):
            stud(f*.158,-.102,z,.037,.016,seal,24)
            stud(f*.158,-.087,z,.033,.009,edge,24)
            stud(f*.158,-.078,z,.017,.088,brush,24)
            R(f*.158,-.031,z-.019,f*.158,-.031,z-.016,.003,iron,10)
        R(f*.158,.01,.832,f*.158,.01,1.842,.018,brush,32)
        for z in (.83,1.844):
            R(f*.158,.01,z-.004,f*.158,.01,z+.004,.0185,edge,32)
        if f > 0:
            c(.068,-.085,1.31,.089,.032,.324,iron,.006)
            c(.068,-.067,1.327,.081,.007,.265,brush,.002)
            stud(.068,-.064,1.255,.022,.012,edge,28)
            stud(.068,-.052,1.255,.015,.003,brush,28)
            c(.068,-.048,1.255,.003,.003,.018,seal,.0008)
            for dz in (-.108,.108):
                stud(.068,-.064,1.327+dz,.004,.002,steel,12)
            stud(.262,-.098,1.842,.017,.014,edge,24)
            stud(.262,-.084,1.842,.011,.003,seal,24)
