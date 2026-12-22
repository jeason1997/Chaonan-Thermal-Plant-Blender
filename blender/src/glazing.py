"""薄玻璃用两面菲涅耳近似，不弯折透射射线。室内受光属于窗内的实际构件。"""
from geo import node
from weather import setval

def thin_pane(m):
    t=m.node_tree
    link=t.links.new
    p=next(v for v in t.nodes if v.type=='BSDF_PRINCIPLED')
    end=p.outputs[0].links[0].to_socket
    source=p.inputs['Base Color']
    for old in list(source.links):t.links.remove(old)
    source.default_value=(.92,.95,.98,1)
    p.inputs['Metallic'].default_value=1
    p.inputs['Roughness'].default_value=.065
    # 微弱风化只影响反射的清晰程度，玻璃不套用墙体扫描贴图。
    uv=node(t,'NewGeometry',-1310,490)
    spots=node(t,'TexNoise',-1050,430)
    link(uv.outputs['Position'],spots.inputs[0])
    spots.inputs['Scale'].default_value=8.5
    spots.inputs['Detail'].default_value=5
    rough=node(t,'MapRange',-795,450)
    link(spots.outputs[0],rough.inputs[0])
    rough.inputs['To Min'].default_value=.019
    rough.inputs['To Max'].default_value=.122
    link(rough.outputs[0],p.inputs['Roughness'])
    fres=node(t,'Fresnel',-390,-350)
    fres.inputs['IOR'].default_value=1.51
    k=node(t,'Math',-130,-350,operation='MULTIPLY',use_clamp=True)
    link(fres.outputs[0],k.inputs[0])
    k.inputs[1].default_value=1.72
    clear=node(t,'BsdfTransparent',110,-575)
    rgb=m.diffuse_color
    clear.inputs[0].default_value=(.72+rgb[0],.76+rgb[1],.75+rgb[2],1)
    mix=node(t,'MixShader',575,-240)
    link(k.outputs[0],mix.inputs[0])
    link(clear.outputs[0],mix.inputs[1])
    link(p.outputs[0],mix.inputs[2])
    link(mix.outputs[0],end)
    m.diffuse_color=(.23,.32,.34,.21)
    m.metallic=0

def lamplight(m):
    # 避免把每一块窗帘和家具表面都加入显式光源采样表。路径追踪仍接收实际出射辐射。
    m.cycles.emission_sampling='NONE'
    t=m.node_tree;link=t.links.new
    p=next(v for v in t.nodes if v.type=='BSDF_PRINCIPLED')
    light=node(t,'Attribute',-630,-446,attribute_type='INSTANCER')
    light.attribute_name='住户灯光'
    strength=node(t,'Math',-230,-460,operation='MULTIPLY')
    link(light.outputs['Fac'],strength.inputs[0])
    # 窗外有深度遮挡，室内不同材质的明暗与颜色随房间灯光变化。
    lamp='灯罩' in m.name
    panel='吸顶灯' in m.name
    power=24 if panel else 4.3 if lamp else .36 if '后墙' in m.name else .27 if '布帘' in m.name else .13
    setval(strength.inputs[1],f'n*j*{power}')
    link(strength.outputs[0],p.inputs['Emission Strength'])
    warmth=node(t,'MixRGB',60,-675,blend_type='MULTIPLY')
    warmth.inputs[0].default_value=1
    warmth.inputs[2].default_value=(1,.92,.83,1) if panel else (1,.76,.54,1)
    link(p.inputs['Base Color'].links[0].from_socket,warmth.inputs[1])
    link(warmth.outputs[0],p.inputs['Emission Color'])

def sample_emitters():
    """天空雾色只作用于相机射线，禁止把所有带空气节点的三角面登记为独立灯源。"""
    import bpy
    direct=0
    for m in bpy.data.materials:
        t=m.node_tree
        if not t:continue
        source=False
        for p in t.nodes:
            if p.type=='EMISSION':
                source=True
            if p.type=='BSDF_PRINCIPLED':
                s=p.inputs['Emission Strength']
                if s.is_linked or s.default_value>0 or (t.animation_data and
                    any(d.data_path==s.path_from_id('default_value') for d in t.animation_data.drivers)):
                    source=True
        if '窗内 · 吸顶灯' in m.name:
            m.cycles.emission_sampling='FRONT'
            direct+=1
        elif not source or m.name.startswith('窗内 · '):
            m.cycles.emission_sampling='NONE'
        else:
            direct+=1
    print('保留显式光源采样的材质',direct,flush=True)
