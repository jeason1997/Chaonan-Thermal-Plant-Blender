"""移动的海风云层与烟囱水汽。所有形态都在三维材质内计算，不使用逐帧缓存。"""
import math
import re
import bpy


def property_value(ob, key, default, lo, hi, description):
    ob[key] = float(default)
    ob.id_properties_ui(key).update(min=float(lo), max=float(hi), default=float(default),
                                   description=description)


def sources(sc, ctrl):
    weather = sc.objects['00 · 时间与天气']
    calc = sc.objects['光照计算 · 只读']
    return {'speed': (ctrl, '风速'), 'heading': (ctrl, '风向'), 'rate': (ctrl, '流速'),
            'steam': (ctrl, '水汽浓度'), 'bank': (ctrl, '云层厚度'), 'flash': (ctrl, '航标脉冲'),
            'cov': (weather, '04 云量'), 'mist': (weather, '05 雾量'),
            'rain': (weather, '06 雨量'), 'wet': (weather, '07 路面湿度'),
            'daylight': (calc, '散射光'), 'dusk': (calc, '曙暮光'), 'lamps': (calc, '厂灯'),
            'alt': (calc, '太阳高度系数')}


def drive(target, attr, expr, src, i=-1):
    fc = target.driver_add(attr, i)
    d = fc.driver
    d.type = 'SCRIPTED'
    for k in sorted(set(re.findall(r'\b[a-z]+\b', expr)) & src.keys()):
        v = d.variables.new()
        v.name = k
        v.type = 'SINGLE_PROP'
        v.targets[0].id, name = src[k]
        v.targets[0].data_path = '["' + name + '"]'
    d.expression = expr
    assert d.is_simple_expression and len(expr) < 250, expr
    return fc


def domain(collection, label, limits, offset=(0., 0., 0.)):
    # 封闭空间仅界定积分范围，不会把盒子的表面渲染出来。
    x0, x1, y0, y1, z0, z1 = limits
    points = [(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(points, [], [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5),
                                  (2,3,7,6), (3,0,4,7)])
    ob = bpy.data.objects.new(label, mesh)
    collection.objects.link(ob)
    ob.location = offset
    ob.display_type = 'WIRE'
    ob.show_wire = False
    ob.hide_select = True
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    mesh.materials.append(mat)
    return ob, mat


class Field:
    """把形态、风场、气象及光学节点按数据流排布，方便在着色器编辑器内逐段修改。"""
    def __init__(self, mat, src):
        self.t = mat.node_tree
        self.src = src
        self.columns = {}

    def node(self, kind, label, *items, **kw):
        t = self.t
        n = t.nodes.new('ShaderNode' + kind)
        for k,v in kw.items():
            setattr(n, k, v)
        if label:
            n.label = label
        col = 0
        for i, item in enumerate(items):
            if item is None:
                continue
            if hasattr(item, 'node'):
                col = max(col, int(item.node.location.x / 260) + 1)
                t.links.new(item, n.inputs[i])
            else:
                n.inputs[i].default_value = item
        n.location = (col*260, -self.columns.get(col,0))
        self.columns[col] = self.columns.get(col,0) + (660 if kind.startswith('Tex') else 355)
        return n

    def val(self, expr, label):
        s = self.node('Value', label).outputs[0]
        drive(s, 'default_value', expr, self.src)
        return s

    def op(self, op, *args, label=''):
        return self.node('Math', label, *args, operation=op).outputs[0]

    def vector(self, op, a, b, label=''):
        return self.node('VectorMath', label, a,b,operation=op).outputs[0]

    def xyz(self,x,y,z,label=''):
        return self.node('CombineXYZ',label,x,y,z).outputs[0]

    def edge(self,v,a,b,label=''):
        n=self.node('MapRange',label,v,a,b,0.,1.,interpolation_type='SMOOTHSTEP')
        n.clamp=True
        return n.outputs[0]

    def mul(self,*items,label=''):
        out=items[0]
        for a in items[1:]:
            out=self.op('MULTIPLY',out,a)
        out.node.label=label
        return out

    def noise(self, pos, scale, detail, roughness, distortion, phase, label):
        n=self.node('TexNoise',label,pos,noise_dimensions='4D',normalize=True)
        for key,val in [('Scale',scale),('Detail',detail),('Roughness',roughness),
                        ('Distortion',distortion),('Lacunarity',2.1)]:
            n.inputs[key].default_value=val
        drive(n.inputs['W'],'default_value',phase,self.src)
        return n.outputs

    def volume(self, density, tint, anisotropy, label):
        n=self.node('VolumePrincipled',label,(*tint,1.),None,density)
        n.inputs['Density Attribute'].default_value=''
        n.inputs['Anisotropy'].default_value=anisotropy
        target=self.node('OutputMaterial','体积输出',None,n.outputs['Volume'])
        target.location.y=n.location.y
        return n


def plume(col, src):
    # 局部 X 指向下风，零高度对应烟囱压顶。内半径 2.57 米，起点位于内衬之内。
    ob, mat=domain(col,'烟囱 · 凝结与卷吸',(-28,176,-42,42,-.38,175),(0,0,102.12))
    drive(ob,'rotation_euler','heading*pi/180',src,2)
    mat.cycles.volume_step_rate=.65
    f=Field(mat,src)
    coord=f.node('TexCoord','以筒口为原点').outputs['Object']
    x,y,z=f.node('SeparateXYZ','顺风、横风、相对高度',coord).outputs
    # 沿气柱用高度与下风距离之和作参数，出口垂直，速度增加时弯折点前移。
    bend=f.val('speed*.0042','风致偏转')
    length=f.op('MAXIMUM',0.,f.op('ADD',z,x),label='中心线里程')
    dz=f.op('DIVIDE',length,f.op('MULTIPLY_ADD',length,bend,1.),label='浮升段')
    off=f.op('SUBTRACT',dz,z,label='与中心线的横向间隔')
    u=f.op('DIVIDE',1.,f.op('MULTIPLY_ADD',length,bend,1.))
    slope=f.mul(u,u)
    tangent=f.op('SQRT',f.op('ADD',f.mul(slope,slope),f.op('POWER',f.op('SUBTRACT',1.,slope),2.)))
    across=f.op('DIVIDE',off,tangent)
    radius=f.op('MULTIPLY_ADD',length,.163,1.99,label='卷吸扩张半径')
    # 沿中心线搬运噪声。大涡带着小尺度褶皱上升，额外的第四维只负责缓慢翻卷。
    drift=f.val('-(frame-1)/30*rate*(6.6+.22*speed)','排出气流')
    track=f.op('ADD',length,drift)
    space=f.xyz(across,y,f.mul(track,.82),'随流坐标')
    rolls=f.noise(space,.071,3.5,.53,.27,'(frame-1)*rate*.004','大尺度翻滚')
    small=f.noise(space,.25,2.6,.55,.17,'31+(frame-1)*rate*.007','气流破碎')
    growth=f.edge(length,.7,23.,'离开内筒逐渐卷吸')
    displacement=f.mul(radius,f.op('MULTIPLY_ADD',growth,3.55,.16))
    warp=f.vector('SUBTRACT',rolls['Color'],(.5,.5,.5))
    warp=f.node('VectorMath','卷吸位移',warp,None,None,displacement,operation='SCALE').outputs[0]
    ox,oy,_=f.node('SeparateXYZ','扰动',warp).outputs
    cx=f.op('ADD',across,ox)
    cy=f.op('ADD',y,oy)
    distance=f.op('SQRT',f.op('ADD',f.mul(cx,cx),f.mul(cy,cy)))
    d=f.op('DIVIDE',distance,radius)
    erosion=f.mul(f.op('SUBTRACT',small['Fac'],.5),growth,1.95)
    wall=f.edge(f.op('ADD',d,erosion),1.16,.48,'软边与消散')
    clump=f.op('MULTIPLY_ADD',f.edge(rolls['Fac'],.29,.665),1.37,.15,label='间歇气团')
    broken=f.op('MULTIPLY_ADD',f.edge(small['Fac'],.28,.68),.94,.45)
    condensate=f.edge(length,.42,4.55,'筒口上方凝结')
    wet=f.val('steam*(.151+.125*wet+.032*rain+.042*mist)','湿度与水汽浓度')
    dilute=f.op('DIVIDE',1.,f.op('MULTIPLY_ADD',length,.047,1.))
    end=f.val('80+wet*24+mist*30+rain*18','消散距离')
    fade=f.edge(length,end,f.mul(end,.39),'尾部混入空气')
    density=f.mul(condensate,wall,dilute,clump,broken,fade,wet,label='水汽密度')
    f.volume(density,(.961,.975,.99),.30,'细小水滴散射')
    return ob


def cumulus(col, src):
    # 单个连续三维密度场，不随镜头转动。云底凝结带和受日照的高耸云顶共享风场。
    ob,mat=domain(col,'海风 · 层积云',(-10200,10200,-10200,10200,425,1420))
    mat.cycles.volume_step_rate=.75
    f=Field(mat,src)
    pos=f.node('NewGeometry','场景中的米制位置').outputs['Position']
    x,y,z=f.node('SeparateXYZ','实际高度',pos).outputs
    drift=f.val('-(frame-1)/30*rate*speed*1.86','高空平流')
    dx=f.mul(drift,f.val('cos(heading*pi/180)','风向 X'))
    dy=f.mul(drift,f.val('sin(heading*pi/180)','风向 Y'))
    q=f.vector('ADD',pos,f.xyz(dx,dy,0.),'随风平移')
    horizontal=f.vector('MULTIPLY',q,(1.,1.,.22))
    broad=f.noise(horizontal,.00035,2.6,.42,.095,'17.3+(frame-1)*rate*.00016','大片云团分布')
    puff=f.noise(q,.00174,4.5,.56,.13,'7.1+(frame-1)*rate*.00041','上升积云胞')
    edge=f.noise(q,.0066,4.4,.62,.21,'2.5+(frame-1)*rate*.00074','碎云边缘')
    air=f.op('MULTIPLY_ADD',f.op('SUBTRACT',broad['Fac'],.5),-198.,616.)
    base=f.op('SUBTRACT',air,f.val('rain*66','雨层压低'))
    height=f.op('SUBTRACT',z,base)
    curls=f.op('SUBTRACT',edge['Fac'],.5)
    base_ripples=f.op('MULTIPLY_ADD',curls,178.,height)
    floor=f.edge(base_ripples,-4.,36.,'凝结高度')
    cap=f.edge(height,85.,690.,'随高度稀薄')
    # 热泡顶端以多个重叠的球冠为骨架，大小随局部上升气流变化。
    cells=f.node('TexVoronoi','平滑热泡',q,voronoi_dimensions='3D',feature='SMOOTH_F1')
    cells.inputs['Scale'].default_value=.00115
    cells.inputs['Smoothness'].default_value=.41
    cells.inputs['Detail'].default_value=1.5
    dome=f.op('SUBTRACT',.46,cells.outputs['Distance'])
    shape=f.op('MULTIPLY_ADD',broad['Fac'],.69,f.mul(puff['Fac'],.31))
    shape=f.op('MULTIPLY_ADD',dome,.187,shape)
    threshold=f.val('.568-.19*cov-.034*rain','天气云量')
    threshold=f.op('ADD',threshold,f.mul(cap,.235))
    # 小尺度湿气团在同一云团内部堆叠，避免均匀的棉球形状及过于平滑的云底。
    micro=f.node('TexVoronoi','热泡边缘翻卷',q,voronoi_dimensions='3D',feature='F1')
    micro.inputs['Scale'].default_value=.0074
    micro.inputs['Detail'].default_value=2.
    tiny=f.op('SUBTRACT',.48,micro.outputs['Distance'])
    noisy=f.op('MULTIPLY_ADD',curls,.241,f.op('MULTIPLY_ADD',tiny,.086,shape))
    fill=f.edge(f.op('SUBTRACT',noisy,threshold),-.006,.011,'凝结分界')
    ring=f.op('ADD',f.mul(x,x),f.mul(y,y))
    fade=f.edge(ring,95000000.,4400000.,'远端融入海雾')
    fade=f.mul(fade,fade,fade)
    bottom=f.edge(z,425.,482.)
    density=f.mul(fill,floor,fade,bottom,f.val('bank*(.041-.035*cov+.0013*rain)','云体光学密度'),label='三维云密度')
    phase=f.volume(density,(.971,.985,.998),.39,'云中多重散射')
    # 补偿有限反弹后遗漏的高阶散射，按高度和日照衰减，入夜或雨幕下关闭。
    soft=f.op('MULTIPLY_ADD',f.edge(height,0.,240.),.095,.009)
    fill_light=f.mul(density,soft,f.val('daylight*(1-cov)*(1-dusk)*(1-rain)','云顶照度'))
    phase.inputs['Emission Color'].default_value=(1.,.929,.829,1.)
    f.t.links.new(fill_light,phase.inputs['Emission Strength'])
    return ob


def high_sky(sc, src):
    # 原工程的旋转环境图包含一整片灰云。只在直视天空的日光分支透出晴空，
    # 避免叠成两层厚云。保留低空薄雾、日盘光晕和原来照亮地面的光照。
    t=sc.world.node_tree
    tint=t.nodes['天空分流'].inputs[2].links[0].from_node
    solar=tint.inputs[1].links[0].from_node
    shared=solar.inputs[1].links[0].from_node
    veil=shared.inputs[2].links[0].from_node
    assert solar.blend_type=='ADD' and veil.type=='MIX_RGB' and shared.label=='保留日盘与原环境照明'
    low=shared.inputs[1].links[0].from_node.node_tree
    haze=next(n for n in low.nodes if n.label=='近地层')
    # 远山、海面及地平线沿用同一散射节点组，避免单改世界着色器出现接缝。
    for idx,(a,b) in enumerate(zip((.171,.209,.274),(.282,.435,.623))):
        drive(haze.inputs[1],'default_value',f'{a}+{b-a}*bank/(.09+bank)*daylight*(1-cov)*(1-dusk)',src,idx)
    old=veil.inputs[1].links[0].from_socket
    zen=t.nodes['天顶高度'].outputs[2]
    f=Field(sc.world,src)
    before=set(t.nodes)
    # 天顶梯度。原环境图透出一部分作上层薄云，阴雨和夜间自动退回原天幕。
    h=f.edge(zen,.084,-.422,'从低空湿霾到高空')
    grad=f.node('MixRGB','晴空垂直梯度',h,(.159,.334,.631,1.),(.021,.115,.352,1.))
    amount=f.val('bank/(.042+bank)*(1-cov*cov)*daylight*(1-dusk)','日照与云量')
    overlay=f.node('MixRGB','高层薄云',amount,old,grad.outputs[0])
    t.links.new(overlay.outputs[0],veil.inputs[1])
    for n in set(t.nodes)-before:
        n.location.y+=5100


def beacons(sc,src):
    # 同一层四组障碍灯用同一电路。实际光源和灯罩自发光共享相位，白天仍由原天气关闭。
    lights={o.data for o in sc.objects if o.type=='LIGHT' and o.name.startswith('灯 · 航标')}
    covers=[bpy.data.materials.get('色样 · '+code) for code in ('cc5b30','ffceaa','f8ceb5')]
    curve='lamps*(1-flash*(.94-.94*pow(.5+.5*cos((frame-1)*rate*pi/20),3)))'
    for lamp in lights:
        lamp.driver_remove('energy')
        drive(lamp,'energy',curve+'*11',src)
    for mat in covers:
        if mat is None: continue
        p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        output=p.inputs['Emission Strength']
        output.driver_remove('default_value')
        drive(output,'default_value',curve+'*63',src)


def install(sc,ctrl,col):
    property_value(ctrl,'水汽浓度',1.,0.,3.,'模拟湿烟气出筒后的凝结。设为零可恢复无烟外观')
    property_value(ctrl,'云层厚度',1.,0.,2.5,'附加的三维积云层，覆盖率由原有天气云量控制')
    property_value(ctrl,'航标脉冲',1.,0.,1.,'烟囱航标灯的明暗起伏，零为恒亮')
    src=sources(sc,ctrl)
    plume(col,src)
    cumulus(col,src)
    high_sky(sc,src)
    beacons(sc,src)
