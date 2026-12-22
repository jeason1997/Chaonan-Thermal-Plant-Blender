"""原生几何节点与材质动画。保留每株树的原始落点、朝向和实例化关系。"""
import bpy


def connect(t, value, socket):
    if isinstance(value, bpy.types.NodeSocket):
        t.links.new(value, socket)
    else:
        socket.default_value = value


def drive(socket, expression, **params):
    d = socket.driver_add('default_value').driver
    d.type = 'SCRIPTED'
    for name, (ob, key) in params.items():
        var = d.variables.new()
        var.name = name
        var.type = 'SINGLE_PROP'
        var.targets[0].id = ob
        var.targets[0].data_path = '["' + key + '"]'
    d.expression = expression
    assert d.is_simple_expression, expression


class Graph:
    """共享的节点组。从输出反向排列节点，单独调节每层风和波。"""
    def __init__(self, name, kind, inputs, outputs):
        self.t = bpy.data.node_groups.new(name, kind + 'NodeTree')
        for side, items in [('INPUT', inputs), ('OUTPUT', outputs)]:
            for label, stype in items:
                self.t.interface.new_socket(name=label, in_out=side, socket_type='NodeSocket' + stype)
        if inputs:
            self.start = self.node('NodeGroupInput').outputs
        self.end = self.node('NodeGroupOutput')

    def node(self, kind, label='', **attrs):
        n = self.t.nodes.new(kind)
        n.label = label
        for k, v in attrs.items():
            setattr(n, k, v)
        return n

    def finish(self, *out):
        for s, value in zip(self.end.inputs, out):
            connect(self.t, value, s)
        # 一条链中有多个共享输入时，以最长的路径决定列号。
        levels = {}
        def visit(n, col):
            if levels.get(n, -1) >= col:
                return
            levels[n] = col
            for s in n.inputs:
                for link in s.links:
                    visit(link.from_node, col + 1)
        visit(self.end, 0)
        offsets = {}
        for n, col in levels.items():
            y = offsets.get(col, 0)
            n.location = (810 - 212 * col, y)
            offsets[col] = y - (460 if n.type in {'TEX_NOISE','TEX_VORONOI'} else 236)
        return self.t

    def val(self, label, expr, **params):
        s = self.node('ShaderNodeValue', label).outputs[0]
        drive(s, expr, **params)
        return s

    def seconds(self, ctrl):
        return self.val('动力时间 / 秒', '(frame-1)*rate/30', rate=(ctrl, '流速'))

    def calc(self, op, a, b=0., label=''):
        n = self.node('ShaderNodeMath', label, operation=op)
        connect(self.t, a, n.inputs[0])
        connect(self.t, b, n.inputs[1])
        return n.outputs[0]

    def add(self, a, b, label=''):
        return self.calc('ADD', a, b, label)

    def mul(self, a, b, label=''):
        return self.calc('MULTIPLY', a, b, label)

    def vec(self, op, a, b, label=''):
        n = self.node('ShaderNodeVectorMath', label, operation=op)
        connect(self.t, a, n.inputs[0])
        connect(self.t, b, n.inputs[3 if op=='SCALE' else 1])
        return n.outputs['Value' if op=='DOT_PRODUCT' else 'Vector']

    def xyz(self, x, y, z=0., label=''):
        n = self.node('ShaderNodeCombineXYZ', label)
        for s, v in zip(n.inputs, (x, y, z)):
            connect(self.t, v, s)
        return n.outputs[0]

    def smooth(self, x, start, end, low=0., high=1., label=''):
        n = self.node('ShaderNodeMapRange', label, interpolation_type='SMOOTHERSTEP')
        for i, value in enumerate((x, start, end, low, high)):
            connect(self.t, value, n.inputs[i])
        return n.outputs[0]

    def noise(self, coord, octave, w, label):
        n = self.node('ShaderNodeTexNoise', label, noise_dimensions='4D')
        connect(self.t, coord, n.inputs['Vector'])
        connect(self.t, w, n.inputs['W'])
        n.inputs['Scale'].default_value = 1.
        n.inputs['Detail'].default_value = octave
        n.inputs['Roughness'].default_value = .54
        return n.outputs[0]


def tree_field(ctrl):
    g = Graph('风动 · 林斑与单株摆幅', 'Geometry',
              [('原朝向','Rotation'), ('冠幅和高度','Vector')], [('朝向','Rotation')])
    pos = g.node('GeometryNodeInputPosition', '每株树根的场景坐标').outputs[0]
    sep = g.node('ShaderNodeSeparateXYZ', '单株高度')
    connect(g.t, g.start[1], sep.inputs[0])
    t = g.seconds(ctrl)
    speed = g.val('水平风速 / 米每秒', 'v', v=(ctrl, '风速'))
    angle = g.val('吹向 / 弧度', 'a*pi/180', a=(ctrl, '风向'))
    ca = g.calc('COSINE', angle)
    sa = g.calc('SINE', angle)
    along = g.xyz(ca, sa)
    axis = g.xyz(g.mul(sa, -1.), ca, label='垂直于风向的摇摆轴')
    # 相距十多米的植株会先后迎来同一阵风，阵风本身缓慢发展和消失。
    flow = g.vec('SCALE', along, g.mul(speed, t))
    adv = g.vec('SUBTRACT', pos, flow, '沿风向传播')
    gust = g.noise(g.vec('SCALE', adv, .061), 2.1, g.mul(t, .083), '阵风前沿')
    wake = g.noise(g.vec('SCALE', adv, .154), 1.2, g.mul(t, .16), '绕流与尾涡')
    phase = g.vec('DOT_PRODUCT', pos, (1.771, 2.381, 0), '单株错相')
    freq = g.smooth(sep.outputs['Z'], 0., 15., 5.45, 1.84, '高树慢摆，低灌较快')
    osc = g.add(g.mul(t, freq), phase)
    main = g.add(g.mul(gust, 3.7), -.96)
    main = g.add(main, g.mul(.28, g.calc('SINE', osc)))
    side = g.add(g.mul(g.add(wake, -.5), 1.53), g.mul(.18, g.calc('SINE', g.mul(osc, 1.48))))
    strength = g.mul(g.mul(speed, .0034), g.val('树冠摆幅', 's', s=(ctrl,'树冠摆幅')))
    out = g.start[0]
    for v, amount in [(axis, main), (along, side)]:
        delta = g.node('FunctionNodeAxisAngleToRotation')
        connect(g.t, v, delta.inputs[0])
        connect(g.t, g.mul(amount, strength), delta.inputs[1])
        rot = g.node('FunctionNodeRotateRotation', rotation_space='GLOBAL')
        connect(g.t, out, rot.inputs[0])
        connect(g.t, delta.outputs[0], rot.inputs[1])
        out = rot.outputs[0]
    return g.finish(out)


def branch_field(ctrl):
    # 细枝仅在 24 份原型上弯曲，随后才实例化；不把整片林地转为独立网格。
    g = Graph('风动 · 枝梢弹性', 'Geometry',
              [('树种原型','Geometry'), ('树种相位','Float')], [('树冠','Geometry')])
    t = g.seconds(ctrl)
    p = g.node('GeometryNodeInputPosition').outputs[0]
    sep = g.node('ShaderNodeSeparateXYZ', '根部固定')
    connect(g.t, p, sep.inputs[0])
    weight = g.smooth(sep.outputs['Z'], .045, 1., label='根到树梢的挠度')
    amp = g.val('局部枝梢挠度', 'v*s*.00125', v=(ctrl,'风速'), s=(ctrl,'树冠摆幅'))
    def wave(axis, freq):
        a = g.vec('DOT_PRODUCT', p, axis)
        phase = g.add(g.start[1], g.mul(t, freq))
        return g.calc('SINE', g.add(a, phase))
    x = wave((10.2,4.5,6.2), 5.45)
    y = wave((-5.1,13.7,8.7), 7.23)
    z = g.mul(wave((-14.2,-7.2,12.9), 9.73), .52)
    # 外伸枝梢更容易受风，小尺度颤动集中于冠缘，保持主枝和树干连贯。
    extent = g.vec('MULTIPLY', p, (1.,1.,0.))
    edge = g.smooth(g.vec('DOT_PRODUCT', extent, extent), .016, .19, label='树冠外缘')
    flutter = g.mul(edge, g.mul(.22, wave((23.9,-17.2,21.8), 12.8)))
    drift = g.vec('SCALE', g.xyz(g.add(x,flutter),y,g.add(z,flutter)),
                  g.mul(weight, amp), '叶簇连续弯曲')
    bent = g.node('GeometryNodeSetPosition')
    connect(g.t, g.start[0], bent.inputs['Geometry'])
    connect(g.t, drift, bent.inputs['Offset'])
    return g.finish(bent.outputs[0])


def attach_trees(ctrl):
    field = tree_field(ctrl)
    flex = branch_field(ctrl)
    count = 0
    for i, o in enumerate(sorted(bpy.data.collections['林带 · 乔灌木实例'].objects, key=lambda v:v.name)):
        t = o.modifiers['苗木实例'].node_group
        ins = next(n for n in t.nodes if n.bl_idname == 'GeometryNodeInstanceOnPoints')
        for n in t.nodes:
            if n.location.x < ins.location.x:
                n.location.x -= 295
        gust = t.nodes.new('GeometryNodeGroup')
        gust.node_tree = field
        gust.location = (-224,-210)
        branch = t.nodes.new('GeometryNodeGroup')
        branch.node_tree = flex
        branch.location = (-224,40)
        branch.inputs[1].default_value = i*2.399963
        link = t.links.new
        link(ins.inputs['Scale'].links[0].from_socket, gust.inputs[1])
        for sub, socket in ((gust,'Rotation'),(branch,'Instance')):
            link(ins.inputs[socket].links[0].from_socket, sub.inputs[0])
            link(sub.outputs[0], ins.inputs[socket])
        count += len(o.data.vertices)
    return count


def droplets(ctrl, weather):
    """每层在二维网格上分散落点，先扩散后消隐，互相交错的水环可相交。"""
    g = Graph('风动 · 水滴撞击', 'Shader',
              [('原法线','Vector')], [('水环法线','Vector')])
    t = g.seconds(ctrl)
    pos = g.node('ShaderNodeNewGeometry', '真实尺度 / 米').outputs['Position']
    rain = g.val('降雨量', 'r', r=(weather,'06 雨量'))
    span = g.node('ShaderNodeCameraData').outputs['View Distance']
    coverage = g.smooth(span, 4., 22., 1., 0., '远处渐隐，避免小水纹频闪')
    def rings(width, cycle, offset):
        # 随机偏移不超过网格 36%，半径在最近点切换边界前归零。
        site = g.node('ShaderNodeTexVoronoi','不同步的落点',voronoi_dimensions='2D')
        connect(g.t, g.vec('ADD', pos, offset), site.inputs['Vector'])
        site.inputs['Scale'].default_value = 1./width
        site.inputs['Randomness'].default_value = .34
        distance = site.outputs['Distance']
        seed = g.node('ShaderNodeSeparateXYZ')
        connect(g.t, site.outputs['Color'], seed.inputs[0])
        # 每个落点的相位和间隔都不同，避免整排雨圈同时重置。
        freq = g.add(cycle, g.mul(seed.outputs['Y'], .34))
        clock = g.add(g.mul(t, freq), seed.outputs['X'])
        age = g.calc('FRACT', clock)
        # 同一位置并非每个周期都有水滴，小雨稀疏且落点轮换，较大雨滴冲击更深。
        index = g.add(g.calc('FLOOR', clock), g.mul(seed.outputs['Z'], 97.))
        sample = g.calc('FRACT', g.mul(g.calc('SINE', index), 173.57))
        density = g.smooth(sample, .0, 1., .09, .98)
        hit = g.smooth(g.calc('SUBTRACT',rain,density), -.105, .105)
        mass = g.add(.68, g.mul(seed.outputs['Y'], .49))
        radius = g.mul(age, .66)
        lag = g.calc('SUBTRACT', radius, distance)
        wave = g.calc('SINE', g.mul(lag, 72.), label='主环和余波')
        edge = g.smooth(g.calc('ABSOLUTE', lag), .018, .103, 1., 0.)
        fade = g.smooth(distance, .06, .309, 1., 0.)
        active = g.mul(g.smooth(age, 0., .042), fade)
        return g.mul(g.mul(wave, g.mul(edge, active)), g.mul(hit, mass))
    layers = g.add(rings(.324, .91, (.16,.23,0.)), rings(.453, .72, (7.48,2.5,0.)))
    bump = g.node('ShaderNodeBump', '随雨强增加涟漪')
    bump.inputs['Distance'].default_value = .00060
    connect(g.t, g.mul(coverage, rain), bump.inputs['Strength'])
    connect(g.t, layers, bump.inputs['Height'])
    connect(g.t, g.start[0], bump.inputs['Normal'])
    return g.finish(bump.outputs[0])


def wave_field(ctrl, sea):
    kind = '近岸涌浪' if sea else '塘渠风纹'
    g = Graph('风动 · ' + kind, 'Shader', [],
              [('法线','Vector'), ('波光','Float'), ('波面权重','Float')])
    t = g.seconds(ctrl)
    wind = g.val('水平风速', 'v', v=(ctrl,'风速'))
    level = g.val('水纹幅度', 's', s=(ctrl,'水纹幅度'))
    gain = g.mul(g.calc('MINIMUM', g.mul(wind, 1./7.), 1.5), level, '波面权重')
    distance = g.node('ShaderNodeCameraData').outputs['View Distance']
    pos = g.node('ShaderNodeNewGeometry', '场景空间，跨过堤埂接续').outputs['Position']
    heading = g.val('转入顺风坐标系', '-a*pi/180', a=(ctrl,'风向'))
    rot = g.node('ShaderNodeVectorRotate', rotation_type='Z_AXIS')
    connect(g.t, heading, rot.inputs['Angle'])
    connect(g.t, pos, rot.inputs['Vector'])
    coord = rot.outputs[0]
    def layer(length, aspect, drift, cross, evol, label):
        # 波长越短，风浪相速度越慢。短波与长涌浪的传播方向略有差异。
        x = g.vec('DOT_PRODUCT', coord, (1.,cross,0.))
        y = g.vec('DOT_PRODUCT', coord, (-cross,1.,0.))
        speed = g.mul(drift, g.add(.73, g.mul(.049, wind)))
        x = g.calc('SUBTRACT', x, g.mul(speed, t))
        point = g.xyz(g.mul(x, 1./length), g.mul(y, 1./(length*aspect)))
        # 低频水色一直保留，法线扰动在波纹小于像素之前消失。
        a = g.noise(point, 1.5, g.mul(t, evol), label)
        intensity = g.smooth(distance, length*128., length*485., 1., 0.)
        centered = g.add(a, -.5)
        return centered, g.mul(centered, intensity)
    if sea:
        swell, long = layer(10.6, 3.1, 3.86, .07, .117, '背景涌浪')
        _, short = layer(1.25, 3.65, 1.22, -.27, .326, '折射波峰')
        _, ripples = layer(.225, 2.20, .46, .29, .67, '细碎短浪')
        height = g.add(g.mul(long,.352),g.add(g.mul(short,.083),g.mul(ripples,.012)))
    else:
        swell, long = layer(3.67, 2.03, 1.16, .09, .14, '顺风暗带')
        _, short = layer(.51, 3.18, .735, -.15, .33, '塘面切风')
        _, ripples = layer(.116, 2.4, .287, .12, .64, '近景毛细波')
        height = g.add(g.mul(long,.065),g.add(g.mul(short,.023),g.mul(ripples,.0038)))
    n = g.node('ShaderNodeBump','波面法线')
    connect(g.t, g.mul(.73, gain), n.inputs['Strength'])
    n.inputs['Distance'].default_value = 1.
    connect(g.t, height, n.inputs['Height'])
    light = g.add(1., g.mul(g.mul(swell, gain), .61 if sea else .33))
    return g.finish(n.outputs[0], light, gain)


def attach_water(sc, ctrl):
    drop = droplets(ctrl, sc.objects['00 · 时间与天气'])
    field = {s:wave_field(ctrl, s) for s in (False,True)}
    count = 0
    def group(t, data, xy):
        node = t.nodes.new('ShaderNodeGroup')
        node.node_tree = data
        node.location = xy
        return node
    for mat in bpy.data.materials:
        if not mat.name.startswith(('近岸海面','向阳鱼塘','水渠倒影','鱼塘反光','蓄水 · 青灰')):
            continue
        t = mat.node_tree
        p = next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
        sea = mat.name.startswith('近岸海面')
        wave = group(t, field[sea], (-169,-453))
        hit = group(t, drop, (67,-460))
        link = t.links.new
        link(wave.outputs[0], hit.inputs[0])
        link(hit.outputs[0], p.inputs['Normal'])
        # 不覆盖原色和反照驱动，仅对原有表面光色施加低频明暗变化。
        for n in list(t.nodes):
            if n.type not in {'BSDF_PRINCIPLED','EMISSION'}:
                continue
            inp = n.inputs[0]
            a = t.nodes.new('ShaderNodeVectorMath')
            a.operation='SCALE'
            a.label='动态波光'
            a.location=(n.location.x-244, n.location.y+86)
            connect(t, inp.links[0].from_socket if inp.is_linked else tuple(inp.default_value)[:3], a.inputs[0])
            link(wave.outputs[1], a.inputs['Scale'])
            link(a.outputs[0], inp)
        if sea:
            # 原场景用高粗糙度代替涌浪。现在仅在显式风纹生效时收窄高光。
            s = p.inputs['Roughness']
            r = t.nodes.new('ShaderNodeMath')
            r.operation='MULTIPLY_ADD'
            r.location=(266,-243)
            r.label='风纹与粗糙度联动'
            link(wave.outputs[2],r.inputs[0])
            r.inputs[1].default_value=-.088
            r.inputs[2].default_value=s.default_value
            link(r.outputs[0],s)
        count += 1
    # 只对已有透明水膜的法线施加水滴，保持干路和路面反射强度不变。
    wet = bpy.data.node_groups.get('雨后 · 路表蓄水与排水')
    if wet:
        out = next(n for n in wet.nodes if n.type=='GROUP_OUTPUT')
        ripple = group(wet, drop, (2031,-198))
        out.location.x = 2294
        s = out.inputs['水面法线']
        wet.links.new(s.links[0].from_socket, ripple.inputs[0])
        wet.links.new(ripple.outputs[0], s)
    return count


def install(sc,ctrl):
    if sc.get('林带水纹版本'):
        return
    for key, hint in [('树冠摆幅','乔木、灌木摆幅和枝梢弯曲倍率'),
                      ('水纹幅度','海面涌浪及塘渠风纹倍率，雨滴另随天气雨量联动')]:
        ctrl[key] = 1.
        ctrl.id_properties_ui(key).update(default=1.,min=0.,max=2.,description=hint)
    ctrl.update_tag()
    trees = attach_trees(ctrl)
    water = attach_water(sc,ctrl)
    sc['林带水纹版本'] = 1
    print('风动已装配',trees,'株树木',water,'份水面材质',flush=True)
    return trees,water
