"""潮南厂区物流。车辆以米为单位，前进方向是局部 +Y，轴距 4.12 米。
路面标高与弯道来自山海修订版，轮胎按各轮轨迹弧长滚动。只烘焙变换，不依赖播放回调。
"""
from math import pi, sin, cos, radians

import bpy
import numpy as np
from mathutils import Vector
from corners import chamfer


def _drive(owner, prop, variables, expression):
    d = owner.driver_add(prop).driver
    for key, obj, path in variables:
        var = d.variables.new()
        var.name = key
        var.type = 'SINGLE_PROP'
        var.targets[0].id = obj
        var.targets[0].data_path = '["' + path + '"]'
    d.expression = expression


def _paint(name, rgb, rough=.47, metal=.0, lamps=None):
    mat = bpy.data.materials.new('厂车 · ' + name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    nt = mat.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    put = lambda a, b: nt.links.new(a, b)
    bs.inputs['Base Color'].default_value = (*rgb, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if lamps:
        variables, strength = lamps
        bs.inputs['Emission Color'].default_value = (*rgb, 1)
        _drive(bs.inputs['Emission Strength'], 'default_value', variables, strength)
    elif rough >= .24:
        # 随车的细微积尘与粗糙度差异，使用物体坐标避免车身移动时纹理打滑。
        tc = nt.nodes.new('ShaderNodeTexCoord')
        tc.location = (-950, 160)
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.location = (-730, 160)
        noise.inputs['Scale'].default_value = 6.
        noise.inputs['Detail'].default_value = 6.
        put(tc.outputs['Object'], noise.inputs['Vector'])
        tint = nt.nodes.new('ShaderNodeMixRGB')
        tint.location = (-425, 270)
        tint.inputs[1].default_value = (*(v * .63 for v in rgb), 1)
        tint.inputs[2].default_value = (*(v * 1.17 + .018 for v in rgb), 1)
        put(noise.outputs[0], tint.inputs[0])
        put(tint.outputs[0], bs.inputs['Base Color'])
        ramp = nt.nodes.new('ShaderNodeMapRange')
        ramp.location = (-417, -25)
        ramp.inputs['To Min'].default_value = rough - .12
        ramp.inputs['To Max'].default_value = rough + .17
        put(noise.outputs[0], ramp.inputs['Value'])
        put(ramp.outputs[0], bs.inputs['Roughness'])
    return mat


def _glass():
    # 前挡有两层边界，每层混合透射和高光。保留反射与驾驶室剪影，避免夜间玻璃像一块黑漆。
    mat = _paint('夹层车窗', (.144,.247,.259), .073, .68)
    nt = mat.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    transmit = nt.nodes.new('ShaderNodeBsdfTransparent')
    transmit.inputs['Color'].default_value = (.79,.88,.87,1.)
    transmit.location = (-140,-393)
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.location = (250,180)
    out.location = (470,180)
    mix.inputs[0].default_value = .68
    nt.links.new(bs.outputs[0],mix.inputs[1])
    nt.links.new(transmit.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs['Surface'])
    return mat


def _materials():
    return {
        '红漆': _paint('赭红烤漆', (.665,.084,.029), .285, .18),
        '白漆': _paint('象牙白', (.71,.71,.63), .33, .24),
        '蓝漆': _paint('蓝绿漆', (.024,.174,.226), .34, .31),
        '灰漆': _paint('烟灰漆', (.17,.205,.212), .36, .54),
        '框': _paint('阳极氧化铝', (.34,.38,.4), .29, .77),
        '罐': _paint('拉丝不锈钢', (.48,.52,.51), .345, .82),
        '板': _paint('压花铝板', (.47,.51,.49), .48, .51),
        '钢': _paint('底盘大梁', (.052,.059,.062), .53, .63),
        '轮': _paint('轮胎橡胶', (.019,.017,.015), .73),
        '黑': _paint('密封条', (.009,.01,.011), .48),
        '窗': _glass(),
        '椅': _paint('座椅织物', (.064,.071,.074), .78),
        '肤': _paint('驾驶员', (.27,.142,.081), .58),
        '镜': _paint('后视镜', (.63,.68,.69), .075, .94),
        '黄': _paint('安全黄', (.71,.342,.035), .47),
        '反': _paint('红反光膜', (.62,.018,.012), .28),
    }


class _Parts:
    """车身和每个旋转车轮分别合批，保留材质槽。"""
    def __init__(self):
        self.v, self.f, self.colors, self.smooth = [], [], [], []

    def add(self, v, faces, color, smooth=False):
        n = len(self.v)
        self.v.extend(v)
        for face in faces:
            self.f.append(tuple(i+n for i in face))
            self.colors.append(color)
            self.smooth.append(smooth)

    def box(self, pos, dims, color, r=.009, tilt=0.):
        def add(v, f, c):
            if tilt:
                x, y, z = pos
                v = [(a,b-(d-z)*tilt,d) for a,b,d in v]
            self.add(v, f, c)
        chamfer(pos, dims, color, min(r, min(dims)*.38), 0., add)

    def lathe(self, center, axis, profile, color, n=32):
        x = Vector(axis).normalized()
        y = x.orthogonal().normalized()
        z = x.cross(y)
        base = Vector(center)
        dirs = [y*cos(a*2*pi/n) + z*sin(a*2*pi/n) for a in range(n)]
        v = [tuple(base+x*t+d*r) for t,r in profile for d in dirs]
        f = [(i+k,j+k,j+k+n,i+k+n) for k in range(0,len(v)-n,n)
             for i in range(n) for j in [(i+1)%n]]
        self.add(v, f, color, True)
        if profile[0] != profile[-1]:
            self.add(v[:n], [tuple(reversed(range(n)))], color)
            self.add(v[-n:], [tuple(range(n))], color)

    def rod(self, a, b, r, color, n=14):
        axis = Vector(b) - Vector(a)
        self.lathe(a, axis, [(0,r),(axis.length,r)], color, n)

    def link(self, col, name, mats, ctrl, parent=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v, [], self.f)
        ids = {}
        for c in dict.fromkeys(self.colors):
            ids[c] = len(ids)
            mesh.materials.append(mats[c])
        mesh.polygons.foreach_set('material_index', np.array([ids[c] for c in self.colors], dtype='i'))
        mesh.polygons.foreach_set('use_smooth', np.asarray(self.smooth, dtype='?'))
        mesh.update()
        return _link(col, name, mesh, ctrl, parent)


def _link(col, name, data, ctrl, parent):
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    ob.parent = parent
    for prop in ('hide_render','hide_viewport'):
        _drive(ob, prop, [('enabled',ctrl,'厂区车流')], '1-enabled')
    return ob


def _interior(p, driver=True):
    box, rod = p.box, p.rod
    # 仪表台、出风口、双座与略后倾的靠背。
    box((0,3.203,2.088),(1.98,.414,.131),'钢',.046)
    box((-.481,3.087,2.166),(.558,.224,.109),'黑',.044)
    for s in (-1,1):
        box((s*.482,2.111,2.188),(.495,.16,.601),'椅',.069,.19)
        box((s*.482,2.047,2.552),(.313,.144,.196),'椅',.051)
        box((s*.782,3.319,2.154),(.253,.084,.012),'黑')
        box((s*.586,3.265,2.817),(.597,.142,.066),'椅')
    # 左舵方向盘，司机和握轮双臂只在背光的驾驶室里隐约可见。
    rod((-.482,3.077,2.067),(-.482,2.84,2.205),.043,'钢')
    p.lathe((-.482,2.84,2.205),(0,-1,1),
            [(sin(a)*.017,.186+cos(a)*.017) for a in np.linspace(0,2*pi,13)],'黑',36)
    rod((-.662,2.84,2.205),(-.302,2.84,2.205),.022,'黑')
    if not driver:
        return
    p.lathe((-.482,2.369,2.046),(0,.088,1),
            [(0,.165),(.175,.186),(.252,.183),(.295,.145),(.321,.074)],'蓝漆')
    rod((-.482,2.394,2.323),(-.482,2.412,2.429),.061,'肤')
    p.lathe((-.482,2.42,2.377),(0,.058,1),
            [(0,.043),(.043,.081),(.105,.101),(.148,.104),(.194,.093),(.24,.057)],'肤')
    p.lathe((-.482,2.406,2.509),(0,.086,1),
            [(0,.102),(.039,.111),(.079,.104),(.116,.068),(.127,.038)],'黑')
    for s in (-1,1):
        rod((-.482+s*.143,2.404,2.301),(-.482+s*.214,2.527,2.105),.068,'蓝漆')
        rod((-.482+s*.214,2.527,2.105),(-.482+s*.18,2.835,2.213),.044,'肤')
        rod((-.482+s*.18,2.822,2.198),(-.482+s*.18,2.873,2.249),.043,'肤')
    rod((-.37,2.579,2.071),(-.684,2.51,2.362),.017,'黑')


def _plate(p, front, number):
    # 虚构的内部车辆编号，避免复刻任何实际牌照。字形沿车体表面压印。
    side = 1 if front else -1
    y,z = (3.63,.75) if front else (-3.631,.71)
    p.box((0,y,z),(.449,.031,.162),'黄')
    y += side*.017
    for sign in (-1,1):
        p.box((sign*.215,y,z),(.006,.004,.149),'黑')
        p.box((0,y,z+sign*.071),(.421,.004,.006),'黑')
        for k in (-1,1):
            p.rod((sign*.163,y,z+k*.061),(sign*.163,y+side*.004,z+k*.061),.006,'框',8)
    paths = {
        '厂': ('280800',), '区': ('28080020','0622','0226'),
        '0': ('0008282000',), '2': ('082824040020',), '3': ('08282000','0424'),
        '5': ('280804242000',), '6': ('280800202404',), '7': ('082810',), '8': ('0008282000','0424'),
    }
    for k,char in enumerate('厂区'+number):
        x = ((k-2.5)*.064 + (.006 if k>=2 else -.008))*(-side)
        for seq in paths[char]:
            points = [(x-(int(a)-1)*side*.02,y,z+(int(b)-4)*.0115) for a,b in zip(seq[::2],seq[1::2])]
            for a,b in zip(points,points[1:]):
                p.rod(a,b,.005,'黑',7)
    p.rod((.068*side,y,z),(.068*side,y+.003*side,z),.006,'黑',10)


def _cab(p, paint, driver=True):
    box, rod = p.box, p.rod
    box((0,2.56,1.525),(2.15,2.02,1.1),paint,.095)
    box((0,3.482,2.44),(2.076,.027,.831),'窗',.009,.15)
    box((0,3.424,2.853),(2.088,.057,.064),'黑',.013)
    box((0,3.113,2.797),(.279,.056,.089),'黑')
    rod((0,3.113,2.797),(0,3.185,2.91),.014,'钢')
    _interior(p,driver)
    box((0,1.63,2.446),(2.117,.247,.891),paint,.048)
    box((0,2.429,2.962),(2.17,1.955,.19),paint,.083)
    box((0,3.392,2.887),(2.16,.207,.063),'钢',.026)
    box((0,3.476,2.883),(2.1,.065,.043),paint)
    box((0,3.574,1.96),(2.04,.057,.092),'黑')
    box((0,3.595,1.415),(1.389,.115,.8),'黑',.042)
    for z in (1.15,1.238,1.326,1.414,1.502,1.59,1.678,1.766):
        box((0,3.653,z),(1.307,.053,.032),'钢' if z<1.55 else '框')
    box((0,3.679,1.599),(.299,.044,.121),paint)
    for s in (-1,1):
        rod((0,3.715,1.569),(.091*s,3.715,1.627),.009,'框')
        rod((0,3.715,1.606),(.071*s,3.715,1.631),.006,'框')
        box((s*.716,3.628,1.415),(.026,.029,.779),'框')
    box((0,3.632,1.817),(1.418,.032,.024),'框')
    box((0,3.223,.77),(2.166,.73,.494),paint,.072)
    box((0,3.375,.487),(2.13,.481,.16),'钢',.045)
    box((0,3.59,.738),(1.193,.052,.263),'黑')
    for s in (-1,1):
        box((s*1.052,2.543,2.444),(.027,1.735,.819),'窗',.009,.15)
        box((s*1.04,2.49,2.846),(.065,1.749,.072),'黑')
        box((s*.994,3.484,2.44),(.084,.061,.836),'黑',.022,.15)
        box((s*1.016,1.835,2.44),(.082,.306,.86),'黑',.016)
        box((s*1.037,3.356,2.45),(.096,.167,.87),paint,.036,.15)
        box((s*1.038,1.818,2.452),(.103,.101,.891),paint,.021,.15)
        box((s*1.074,2.936,2.446),(.025,.039,.772),'黑',.01,.15)
        box((s*1.078,2.608,1.546),(.011,1.605,.894),'钢')
        box((s*1.086,2.608,1.546),(.015,1.58,.868),paint)
        box((s*1.098,2,1.822),(.028,.245,.076),'黑')
        box((s*1.113,2,1.831),(.019,.178,.029),'框')
        box((s*1.105,3.191,.674),(.139,.522,.368),'钢')
        for z in (.542,.731):
            box((s*1.169,3.175,z),(.113,.491,.045),'框')
        # 外后视镜两点固定，雨刮臂贴合倾斜的前挡风玻璃。
        for z in (2.168,2.817):
            rod((s*1.016,3.369,z),(s*1.278,3.42,z),.022,'黑')
        rod((s*1.278,3.42,2.168),(s*1.278,3.42,2.817),.019,'钢')
        box((s*1.278,3.401,2.511),(.201,.131,.41),'黑',.045)
        box((s*1.278,3.33,2.511),(.172,.016,.364),'镜')
        box((s*1.278,3.393,2.202),(.194,.117,.147),'黑',.04)
        rod((s*.472+.298,3.599,1.96),(s*.472,3.555,2.164),.014,'钢')
        rod((s*.472-.37,3.547,2.195),(s*.472+.354,3.555,2.126),.017,'黑')
        box((s*.863,3.582,.793),(.423,.071,.289),'黑',.025)
        box((s*.853,3.614,.786),(.359,.035,.21),'框')
        for x,r in ((.767,.072),(.933,.058)):
            rod((s*x,3.629,.782),(s*x,3.651,.782),r+.012,'黑',28)
            rod((s*x,3.649,.782),(s*x,3.658,.782),r,'镜',28)
            rod((s*x,3.657,.782),(s*x,3.663,.782),r*.82,'光',28)
            rod((s*x,3.662,.782),(s*x,3.665,.782),r*.29,'框',20)
        box((s*.844,3.669,.881),(.323,.015,.014),'日')
        box((s*1.006,3.669,.82),(.013,.015,.129),'日')
        box((s*.977,3.637,.921),(.153,.035,.046),'示')
        box((s*.912,3.294,3.034),(.116,.092,.059),'示')
        box((s*1.083,3.165,1.32),(.039,.148,.07),'示')
        box((s*.864,3.58,1.248),(.258,.059,.114),'钢')
        for z in (1.48,1.559,1.638):
            box((s*.868,3.569,z),(.227,.04,.037),'钢')
        for x in (.226,.488,.75):
            box((s*x,2.368,3.058),(.047,1.335,.027),paint)



def _body(p, paint, tank):
    _cab(p, paint)
    for front in (False,True):
        _plate(p,front,{'红漆':'2056','白漆':'3078','蓝漆':'7025','灰漆':'6280'}[paint])
    box, rod = p.box, p.rod
    box((0,-1.06,1.066),(2.233,5.05,.154),'钢',.025)
    box((0,-3.54,.695),(2.121,.119,.237),'钢')
    box((0,-3.55,.407),(2.16,.135,.092),'框')
    for y in (-2.06,2.06):
        rod((-.95,y,.435),(.95,y,.435),.094,'钢')
    for s in (-1,1):
        box((s*.484,-.128,.827),(.16,6.49,.263),'钢')
        box((s*.917,-3.398,.673),(.081,.12,.585),'钢')
        box((s*.83,-3.619,.721),(.413,.066,.155),'黑')
        for i,c in enumerate(('尾','尾','示')):
            box((s*(.704+i*.13),-3.656,.721),(.111,.034,.104),c)
        for y in (-2.06,2.06):
            box((s*.921,y-.508,.539),(.431,.037,.716),'轮')
            arc = [(s*.904,y+.507*cos(a),.435+.507*sin(a)) for a in np.linspace(0,pi,19)]
            for a,b in zip(arc, arc[1:]):
                rod((s*1.115,a[1],a[2]),(s*1.115,b[1],b[2]),.034,'钢')
            box((s*.937,y,.95),(.431,1.046,.071),'钢')
        box((s*.747,-.104,.686),(.491,1.93,.532),'框' if s>0 else '钢',.088)
        for y in (-.717,.527):
            box((s*.747,y,.686),(.506,.056,.551),'钢' if s>0 else '框')
        for z in (.449,.661):
            box((s*1.057,-.055,z),(.081,2.726,.109),'框')
        for i in range(12):
            box((s*1.127,-3.32+i*.405,1.072),(.017,.374,.075),'反' if i%2==0 else '白漆')
        for y in (-3.437,-1.177,1.206):
            box((s*1.144,y,1.07),(.03,.101,.051),'示')
    if tank:
        shape = [(-2.49,.184),(-2.47,.462),(-2.425,.709),(-2.335,.889),(-2.244,.97),(-2.148,.992)]
        center = (0,-1.066,2.127)
        p.lathe(center,(0,1,0),shape+[(-a,b) for a,b in shape[::-1]],'罐',64)
        p.lathe(center,(0,1,0),[(-2.158,.99),(-2.15,1.),(2.15,1.),(2.158,.99)],'白漆',64)
        for y in (-3.152,-1.745,-.347,1.011):
            box((0,y,1.239),(1.604,.196,.256),'钢',.037)
            p.lathe((0,y,2.127),(0,1,0),[(-.049,.995),(-.037,1.017),(.037,1.017),(.049,.995)],'框',64)
        for y in (-2.51,-1.066,.376):
            rod((0,y,3.078),(0,y,3.222),.297,'钢',40)
            rod((0,y,3.222),(0,y,3.265),.332,'框',40)
        for s in (-1,1):
            box((s*.997,-1.067,2.127),(.019,4.26,.177),'蓝漆')
            box((s*.677,-1.041,2.926),(.317,4.37,.053),'框')
            for z in (3.08,3.246):
                rod((s*.791,-3.218,z),(s*.791,1.126,z),.018,'框')
            for y in np.linspace(-3.218,1.126,6):
                rod((s*.791,y,2.917),(s*.791,y,3.246),.019,'框')
            rod((s*.226,-3.641,1.068),(s*.226,-3.641,3.316),.024,'框')
            rod((s*.226,-3.641,3.316),(s*.226,-3.073,3.146),.024,'框')
            rod((s*1.049,-3.376,1.435),(s*1.049,1.18,1.435),.071,'钢')
            for y in (-3.279,-2.661,-1.32,.143,1.08):
                rod((s*1.049,y,1.435),(s*1.049,y+.063,1.435),.078,'框')
                rod((s*1.049,y,1.381),(s*1.049,y,1.14),.034,'框')
        for z in np.arange(1.266,3.26,.282):
            rod((-.231,-3.641,z),(.231,-3.641,z),.019,'框')
    else:
        box((0,-1.068,2.258),(2.171,4.982,2.24),'板',.036)
        box((0,-1.068,3.392),(2.234,5.034,.081),'框',.025)
        for s in (-1,1):
            for y in (-3.532,1.392):
                box((s*1.082,y,2.252),(.083,.106,2.211),'框')
            for y in np.arange(-3.411,1.338,.123):
                box((s*1.092,y,2.252),(.038,.053,2.17),'板',.014)
            for z in (1.232,3.278):
                box((s*1.112,-1.068,z),(.025,4.862,.064),'蓝漆')
            box((s*.537,-3.578,2.245),(1.027,.061,2.112),'白漆')
            for x in (.239,.793):
                rod((s*x,-3.654,1.162),(s*x,-3.654,3.342),.021,'框')
                for z in (1.224,1.747,2.614,3.306):
                    box((s*x,-3.646,z),(.092,.118,.089),'钢')
                box((s*(x-.076),-3.687,1.601),(.197,.032,.051),'框')
            for z in (1.421,2.141,3.095):
                box((s*.986,-3.646,z),(.225,.081,.086),'框')
            box((s*1.057,-3.597,3.357),(.114,.056,.073),'尾')


def _wheel(s, front):
    p = _Parts()
    center, axis = (0,0,0), (s,0,0)
    half = [(.001,.435),(.027,.435),(.031,.423),(.04,.423),(.044,.435),
            (.07,.435),(.073,.421),(.082,.421),(.087,.434),(.111,.427),
            (.127,.41),(.132,.373),(.137,.352),(.132,.343),(.126,.274),(.113,.238)]
    for x in ([0] if front else [0,-.268]):
        p.lathe((s*x,0,0),axis,[(-a,b) for a,b in half[::-1]]+half,'轮',64)
    p.lathe(center,axis,[(-.113,.242),(.126,.257),(.141,.263),(.148,.248),
                        (.119,.225),(.075,.207),(.076,.183),(.114,.159),(.122,.113)],'框',48)
    p.lathe(center,axis,[(.113,.112),(.159,.101),(.177,.09)],'钢',32)
    for a in np.arange(10)*pi/5:
        for x,r,rad,c,n in ((.127,.204,.022,'黑',12),(.153,.138,.015,'钢',6)):
            y,z = r*cos(a),r*sin(a)
            p.rod((s*(x-.045),y,z),(s*x,y,z),rad,c,n)
    return p



def _ease(u):
    u = np.clip(u,0,1)
    return u*u*(3-2*u)


def _route(t, i):
    # 西侧贯通道路选取实景两条相反车道，开始和结束都在山海修订版实际铺装范围内。
    if i >= 2:
        north = i == 2
        return (np.full_like(t, -171.15 if north else -176.85),
                -582+5.04*t if north else 164-4.87*t,
                np.full_like(t,-.075), np.full_like(t,0 if north else pi),
                np.ones_like(t), np.zeros_like(t))
    # 厂路以弧长计速，罐车向北靠边停车，厢货从南侧路肩出发。首尾不循环、不传送。
    y = np.arange(-82.,181.,.025)
    x = (-36.8+np.minimum(0,y)*1.2/81 + 11.5*_ease((y-53)/31)
         - 2.5*_ease((y-91)/28) + 2.42 + 1.18*_ease((y-128)/29)
         + .83*_ease((-45-y)/17))
    arc = np.r_[0.,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    speed = 4.65
    if i == 0:
        start, end = np.interp([-28.5,165.],y,arc)
        begin = (end-start)/speed-2.
        u = np.clip(t-begin,0,4)
        a = start + speed*(np.minimum(t,begin)+u-u*u/8)
        on = 1-_ease((t-begin-6)/.42)
        brake = _ease((t-begin)/.22)*(1-_ease((t-begin-4.45)/.55))
    else:
        u = np.clip(t-110.65,0,3)
        a = np.interp(-65.,y,arc) + speed*(u*u/6+np.maximum(t-113.65,0))
        on = _ease((t-108.45)/.35)
        brake = on*(1-_ease((t-110.42)/.28))
    # 后轴沿行车线，车体切向指向前轮，避免慢弯时后轮横滑。
    yaw = np.interp(a-2.06,arc,-np.arctan(np.gradient(x,y)))
    px = np.interp(a-2.06,arc,x)-2.06*np.sin(yaw)
    py = np.interp(a-2.06,arc,y)+2.06*np.cos(yaw)
    z = .052 + .014*_ease((py-97)/3) - .012*_ease((py-110)/3)
    return px,py,z,yaw,on,brake


def _keys(ob, frames, paths):
    for path in paths:
        ob.keyframe_insert(data_path=path, frame=1)
    anim = ob.animation_data
    bag = anim.action.layers[0].strips[0].channelbag(anim.action_slot)
    for fc in bag.fcurves:
        values = paths[fc.data_path][fc.array_index]
        if np.isscalar(values):
            fc.keyframe_points[0].co = 1,values
        else:
            points = fc.keyframe_points
            points.add(len(frames)-1)
            points.foreach_set('co', np.column_stack((frames,values)).astype('f').ravel())
            for point in points:
                point.interpolation = 'LINEAR'
        fc.update()


def _vehicle(sc, col, ctrl, mats, i, name, paint, tank):
    root = _link(col, name, None, ctrl, None)
    root.empty_display_size = .15
    root['点火'], root['制动'] = 1.,0.
    frames = np.unique(np.r_[np.arange(1,4501,3 if i<2 else 30),4500])
    t = (frames-1)/30
    x,y,z,yaw,on,brake = _route(t,i)
    _keys(root,frames,{'location':(x,y,z),'rotation_euler':(0.,0.,yaw),
                       '["点火"]':(on,), '["制动"]':(brake,)})
    variables = [('night',sc.objects['光照计算 · 只读'],'厂灯'),('run',root,'点火')]
    light = 'min(1,night)*run'
    m = mats.copy()
    m['光'] = _paint(name+' · 近光',(1,.811,.555),.13,.2,(variables,'86*'+light))
    m['日'] = _paint(name+' · 日行灯',(.91,.919,.954),.18,.1,(variables,'run*(2.7+6*min(1,night))'))
    m['示'] = _paint(name+' · 示廓',(1,.277,.029),.18,.21,(variables,'5*'+light))
    m['尾'] = _paint(name+' · 尾灯',(.63,.014,.005),.16,.21,
                    (variables+[('brake',root,'制动')],'8*'+light+'+19*brake'))
    body = _Parts()
    _body(body,paint,tank)
    body.link(col,name+' · 车厢',m,ctrl,root)
    for s in (-1,1):
        # 近光随车头切向转动，照亮湿路；默认关闭时不保留不可见光源。
        lamp = bpy.data.lights.new(name+' · 近光','SPOT')
        lamp.color = (1.,.799,.571)
        lamp.spot_size, lamp.spot_blend = radians(54),.85
        lamp.shadow_soft_size = .073
        _drive(lamp,'energy',variables+[('enabled',ctrl,'厂区车流')],'54*enabled*'+light)
        beam = _link(col,lamp.name,lamp,ctrl,root)
        beam.location = (s*.85,3.704,.787)
        beam.rotation_euler = Vector((s*.071,1,-.135)).to_track_quat('-Z','Y').to_euler()
        for front in (False,True):
            dx, dy = .946*s, 2.06 if front else -2.06
            wx = x + dx*np.cos(yaw) - dy*np.sin(yaw)
            wy = y + dx*np.sin(yaw) + dy*np.cos(yaw)
            roll = -np.r_[0.,np.cumsum(np.hypot(np.diff(wx),np.diff(wy)))]/.435
            swivel = 0.
            if front and i < 2:
                vx,vy = np.gradient(wx),np.gradient(wy)
                swivel = np.where(np.hypot(vx,vy)>1e-5, -np.arctan2(vx,vy)-yaw, 0.)
            wheel = _wheel(s,front).link(col,name+(' · 转向轮' if front else ' · 后双轮'),m,ctrl,root)
            wheel.location = (dx,dy,.435)
            _keys(wheel,frames,{'rotation_euler':(roll,0.,swivel)})


def install(sc, ctrl):
    ctrl['厂区车流'] = True
    ctrl.id_properties_ui('厂区车流').update(description='显示厂内和西侧公路的车辆及其随行灯光')
    # 前序模块可能已创建依赖图。先同步控制器，否则首次求值时读不到新属性会锁死显隐驱动。
    ctrl.update_tag()
    bpy.context.view_layer.update()
    col = bpy.data.collections.new('动态 · 厂区物流')
    sc.collection.children.link(col)
    shared = _materials()
    for i,(name,paint,tank) in enumerate((
        ('厂路 · 清晨罐车','红漆',True), ('厂路 · 晚班厢货','白漆',False),
        ('西路 · 北行厢货','蓝漆',False), ('西路 · 南行罐车','灰漆',True),
    )):
        _vehicle(sc,col,ctrl,shared,i,name,paint,tank)
    import coast,freight
    freight.install(sc,ctrl,shared,coast.freight_bays)
    return col
