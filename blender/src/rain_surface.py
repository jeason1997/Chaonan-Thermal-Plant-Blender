"""给已生成的场景装配雨后材质。保留地块原有的测绘贴图、扫描纹理和天气驱动。"""
import bpy

def runoff():
    t=bpy.data.node_groups.new('雨后 · 路表蓄水与排水','ShaderNodeTree')
    for name,kind in [('干燥粗糙度','Float'),('路面法线','Vector'),('湿润','Float'),
                      ('持水能力','Float'),('轴向','Float'),('车辙','Float')]:
        t.interface.new_socket(name=name,in_out='INPUT',socket_type='NodeSocket'+kind)
    for name in ['润湿','基层粗糙度','基层反射','覆盖','表面粗糙度','水面法线']:
        t.interface.new_socket(name=name,in_out='OUTPUT',socket_type='NodeSocket'+('Vector' if name=='水面法线' else 'Float'))
    def node(kind,x,y,label=''):
        n=t.nodes.new(kind)
        n.location=(x,y)
        n.label=label
        return n
    link=t.links.new
    def push(a,b):
        if isinstance(a,(int,float,tuple)):b.default_value=a
        else:link(a,b)
    def calc(op,a,b,x,y,label='',clamp=False):
        n=node('ShaderNodeMath',x,y,label)
        n.operation=op
        n.use_clamp=clamp
        push(a,n.inputs[0]);push(b,n.inputs[1])
        return n.outputs[0]
    def blend(weight,dry,wet,x,y,label='',vector=False):
        n=node('ShaderNodeMix',x,y,label)
        n.data_type='VECTOR' if vector else 'FLOAT'
        push(weight,n.inputs[0])
        idx=4 if vector else 2
        push(dry,n.inputs[idx]);push(wet,n.inputs[idx+1])
        return n.outputs[1 if vector else 0]
    def noise(coord,scale,detail,x,y,label):
        n=node('ShaderNodeTexNoise',x,y,label)
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.623
        link(coord,n.inputs[0])
        return n.outputs['Fac']
    def ramp(a,v0,v1,x,y,label):
        n=node('ShaderNodeMapRange',x,y,label)
        n.interpolation_type='SMOOTHERSTEP'
        n.inputs[1].default_value=v0
        n.inputs[2].default_value=v1
        push(a,n.inputs[0])
        return n.outputs[0]
    inp=node('NodeGroupInput',-1990,114).outputs
    out=node('NodeGroupOutput',2270,165).inputs
    geo=node('ShaderNodeNewGeometry',-1980,813)
    pos=geo.outputs['Position']
    split=node('ShaderNodeSeparateXYZ',-1780,-528)
    link(geo.outputs['True Normal'],split.inputs[0])
    slope=calc('ABSOLUTE',split.outputs[2],0,-1570,-530)
    top=ramp(slope,.81,.995,-1370,-529,'陡坡排水')
    wet=calc('MULTIPLY',inp[2],top,-1110,-527,'天气控制')
    # 沿车道方向拉长径流，不改变扫描沥青和已有轮迹的尺寸。
    axis=blend(inp[4],(.37,1.,.61),(1.,.37,.61),-1740,458,'摊铺轴向',True)
    stretch=node('ShaderNodeVectorMath',-1510,450)
    stretch.operation='MULTIPLY'
    link(pos,stretch.inputs[0]);link(axis,stretch.inputs[1])
    drainage=noise(stretch.outputs[0],.63,5.7,-1280,806,'排水洼地')
    patch=noise(pos,2.15,4.2,-1280,428,'骨料起伏')
    grit=noise(pos,32.,3.1,-1260,24,'碎石与浅坑')
    irregular=blend(.28,drainage,patch,-980,740)
    irregular=blend(.15,irregular,grit,-760,703)
    rut=calc('MULTIPLY',inp[5],.025,-754,334,'轮胎槽')
    basin=calc('ADD',irregular,rut,-529,695)
    # 黏附在沥青上的水只改变底色和微表面，超过局部蓄水阈值后才出现水层。
    capacity=calc('MULTIPLY',wet,inp[3],-801,-448)
    level=calc('MULTIPLY',capacity,.173,-565,-261)
    depth=calc('ADD',level,basin,-344,586,'积水深度')
    pool=ramp(depth,.630,.735,-132,585,'局部积水')
    damp=ramp(basin,.326,.644,-294,219,'路肩干湿变化')
    damp=blend(damp,.29,1.,-50,184)
    humid=calc('MULTIPLY',damp,wet,196,142)
    link(humid,out[0])
    rough=calc('MAXIMUM',inp[0],.56,111,-88,'保留沥青颗粒')
    wetrough=calc('MULTIPLY',rough,.87,311,-103)
    rough=blend(humid,inp[0],wetrough,549,37,'吸水后的路面')
    link(rough,out[1])
    link(blend(humid,.5,.21,553,-250,'湿润时底层反射'),out[2])
    capillary=calc('MULTIPLY',capacity,capacity,31,1192)
    concentrated=calc('MULTIPLY',capillary,capillary,26,1386,'洼地供水')
    grain=blend(.45,patch,grit,-366,1553,'斑驳水迹')
    chips=ramp(grain,.42,.59,-115,1666,'骨料出露')
    residue=blend(chips,.15,1.08,62,1644,'不连续的附着水')
    sheen=calc('MULTIPLY',concentrated,residue,255,1192,'骨料缝隙残水')
    thin=calc('MULTIPLY',humid,sheen,480,1016,'薄水膜')
    standing=calc('MULTIPLY',capacity,pool,498,767,'低洼处水面')
    coat=calc('ADD',thin,standing,883,928,'水层权重',True)
    link(coat,out[3])
    texture=blend(chips,.216,.112,390,442,'断续的粗糙反光')
    cr=blend(pool,texture,.107,850,547,'水深越大表面越平')
    link(cr,out[4])
    # 细微水纹使用真实米制坐标。浅水继承下层凹凸，深水只保留很小的起伏。
    flow=noise(stretch.outputs[0],8.9,3.5,304,-625,'路面水纹')
    waviness=blend(.28,flow,grit,707,-530)
    bump=node('ShaderNodeBump',1011,-511,'水面涟漪')
    bump.inputs['Strength'].default_value=.65
    bump.inputs['Distance'].default_value=.0036
    link(waviness,bump.inputs['Height'])
    smooth=blend(pool,.79,.928,1054,134,'积水填平空隙')
    direction=blend(smooth,inp[1],bump.outputs[0],1464,-52,'水膜法线',True)
    normalize=node('ShaderNodeVectorMath',1821,-28)
    normalize.operation='NORMALIZE'
    link(direction,normalize.inputs[0]);link(normalize.outputs[0],out[5])
    return t

def install(sc):
    if sc.get('雨后材质版本'):return
    tree=runoff()
    count=0
    for original in list(bpy.data.materials):
        # 排除屋面和建筑构件。环厂道路与窗台共用原始材质，为道路单独建一个副本。
        m=original
        if m.name=='风化外墙与铺面 · 777573':
            slots=[slot for ob in sc.objects if ob.type=='MESH' and ob.name.startswith(('环厂道路','外围园区 · 街巷绿化'))
                   for slot in ob.material_slots if slot.material==original]
            if not slots:continue
            m=original.copy()
            m.name='环厂道路 · 777573'
            for slot in slots:slot.material=m
        elif not (m.name.startswith(('沥青','标线 ·','停车场 ·','堆场 ·','铺装 ·')) or
                  m.name in ('厂区混凝土','行政院 · 路面','厂房外围 · 水泥','混凝土 · 院落分仓','煤车接驳坪')):
            continue
        if not m.node_tree:continue
        t=m.node_tree
        p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not p or not p.inputs['Coat Weight'].is_linked:continue
        if abs(p.inputs['Coat Roughness'].default_value-.087)>.0001:continue
        amount=p.inputs['Coat Weight'].links[0].from_node
        base=p.inputs['Base Color'].links[0].from_node
        oldrough=p.inputs['Roughness'].links[0].from_node
        assert oldrough.type=='MIX_RGB' and base.type=='MIX_RGB' and amount.type=='MATH',m.name
        # 复用夜景组件建立的 m 驱动。旧的噪声分布被路表节点组替代。
        if amount.inputs[0].is_linked:t.links.remove(amount.inputs[0].links[0])
        amount.inputs[0].default_value=1.
        amount.label='雨量与残余湿度'
        g=t.nodes.new('ShaderNodeGroup')
        g.node_tree=tree
        g.width=210
        g.location=(27,-178)
        g.label='雨后 · '+m.name
        link=t.links.new
        if oldrough.inputs[1].is_linked:link(oldrough.inputs[1].links[0].from_socket,g.inputs[0])
        else:g.inputs[0].default_value=oldrough.inputs[1].default_value[0]
        if p.inputs['Normal'].is_linked:link(p.inputs['Normal'].links[0].from_socket,g.inputs[1])
        else:g.inputs[1].default_value=(0,0,1)
        link(amount.outputs[0],g.inputs[2])
        lane=m.name.startswith(('沥青 ·','标线 · 压磨'))
        paved=('沥青' in m.name or '标线' in m.name or m.name.endswith('777573'))
        g.inputs[3].default_value=1. if lane else .68 if paved else .57
        g.inputs[4].default_value=1. if lane else 0. if paved else .5
        g.inputs[5].default_value=float(m.name.endswith('车辙'))
        base.inputs[2].default_value=(.405,.412,.424,1.)
        link(g.outputs[0],base.inputs[0])
        for i,tag in enumerate(('Roughness','Specular IOR Level','Coat Weight','Coat Roughness','Coat Normal'),1):
            link(g.outputs[i],p.inputs[tag])
        p.inputs['Coat IOR'].default_value=1.333
        count+=1
    assert count>0
    sc['雨后材质版本']=2
    print('仅更新地面材质',count,flush=True)
