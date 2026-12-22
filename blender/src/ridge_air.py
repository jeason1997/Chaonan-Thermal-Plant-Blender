"""独立修正天际线。保留原相机和日照，仅改远距离空气、山体与低空的可见颜色。"""
import math
from pathlib import Path
import numpy as np
import bpy
import bmesh
from relief import ranges

class Network:
    def __init__(self,t,x=-1600,y=2800):
        self.t=t
        self.x=x
        self.y=y
        self.idx=0

    def node(self,kind,label='',**props):
        n=self.t.nodes.new('ShaderNode'+kind)
        n.location=(self.x+213*(self.idx%7),self.y-365*(self.idx//7))
        self.idx+=1
        n.label=label
        for k,v in props.items():setattr(n,k,v)
        return n

    def wire(self,value,target):
        if hasattr(value,'node'):self.t.links.new(value,target)
        else:target.default_value=value

    def math(self,op,a,b=0,label=''):
        n=self.node('Math',label,operation=op)
        self.wire(a,n.inputs[0])
        self.wire(b,n.inputs[1])
        return n.outputs[0]

    def smooth(self,value,lo,hi,label=''):
        n=self.node('MapRange',label,interpolation_type='SMOOTHERSTEP')
        self.wire(value,n.inputs[0])
        n.inputs[1].default_value=lo
        n.inputs[2].default_value=hi
        return n.outputs[0]

    def mix(self,k,a,b,label='',mode='MIX'):
        n=self.node('MixRGB',label,blend_type=mode)
        for v,s in zip((k,a,b),n.inputs):self.wire(v,s)
        return n.outputs[0]

def driver(socket,expression,index=-1):
    fc=socket.driver_add('default_value',index)
    d=fc.driver
    for name,key in [('b','太阳时角'),('k','阴云'),('d','散射光'),('g','曙暮光')]:
        if name not in expression:continue
        var=d.variables.new()
        var.name=name
        var.type='SINGLE_PROP'
        var.targets[0].id=bpy.data.objects['光照计算 · 只读']
        var.targets[0].data_path='["'+key+'"]'
    d.expression=expression
    assert d.is_simple_expression

def horizon():
    # 天空和地物共用相同的观察方向、日照方位、云量和曙暮光，色温在原天气节点中统一调制。
    t=bpy.data.node_groups.new('沿海低空 · 同向散射','ShaderNodeTree')
    t.interface.new_socket(name='指向镜头',in_out='INPUT',socket_type='NodeSocketVector')
    t.interface.new_socket(name='天际雾色',in_out='OUTPUT',socket_type='NodeSocketColor')
    n=Network(t,-1310,430)
    a=t.nodes.new('NodeGroupInput');a.location=(-1520,400)
    z=t.nodes.new('NodeGroupOutput');z.location=(365,0)
    dot=n.node('VectorMath','太阳在地平面上的朝向',operation='DOT_PRODUCT')
    n.wire(a.outputs[0],dot.inputs[0])
    for idx,expr in enumerate(['sin(b+.039*sin(b))','cos(b+.039*sin(b))']):
        driver(dot.inputs[1],expr,idx)
    forward=n.math('MAXIMUM',dot.outputs['Value'],0)
    curve=n.math('POWER',forward,1.55)
    strength=n.node('Math','厚云削弱顺向散射',operation='MULTIPLY')
    n.wire(curve,strength.inputs[0])
    driver(strength.inputs[1],'(.18+.64*d)*(1-.76*k)')
    blue=n.mix(strength.outputs[0],(.171,.209,.274,1),(.472,.487,.499,1),'近地层')
    grey=n.node('MixRGB','雨云下的天光')
    driver(grey.inputs[0],'.84*k')
    n.wire(blue,grey.inputs[1])
    grey.inputs[2].default_value=(.267,.329,.445,1.)
    warm=n.node('MixRGB','暮色地平线')
    driver(warm.inputs[0],'.49*g*(1-k)')
    n.wire(grey.outputs[0],warm.inputs[1])
    warm.inputs[2].default_value=(.32,.198,.141,1.)
    n.wire(warm.outputs[0],z.inputs[0])
    return t

def shared_air(sc):
    group=horizon()
    t=sc.world.node_tree
    n=Network(t,-1860,4030)
    direction=t.nodes['天顶高度'].inputs[0].links[0].from_socket
    solar=t.nodes['天空分流'].inputs[2].links[0].from_node.inputs[1].links[0].from_node
    assert solar.blend_type=='ADD'
    bg=solar.inputs[1].links[0].from_socket
    ray=n.node('Group','低空天光',node_tree=group)
    n.wire(direction,ray.inputs[0])
    h=n.math('MAXIMUM',0,n.math('MULTIPLY',t.nodes['天顶高度'].outputs[2],-1))
    fade=n.smooth(h,.020,.141,'低空散射至云底')
    n.wire(n.mix(fade,ray.outputs[0],bg,'保留日盘与原环境照明'),solar.inputs[1])
    # 同一雾层延伸到远景地物。近处道路、建材、路灯不经过这次混合。
    t=bpy.data.node_groups['潮湿空气 · 距离衰减']
    n=Network(t,-1500,2580)
    geo=n.node('NewGeometry')
    ray=n.node('Group','相同方位的天际雾色',node_tree=group)
    n.wire(geo.outputs['Incoming'],ray.inputs[0])
    s=t.nodes['空气散射'].inputs[0].links[0].from_node.inputs[1]
    old=s.links[0].from_socket
    d=n.node('CameraData').outputs['View Distance']
    weight=n.smooth(d,620,2220,'远景连续过渡')
    n.wire(n.mix(weight,old,ray.outputs[0],'由近地雾转至天际雾'),s)
    return t

def mountain_material(t):
    # 删除原来 89% 的山体自发光支路，改用真正参与日照和遮挡的粗糙漫反射。
    m=bpy.data.materials['山林 · 远岫']
    tree=m.node_tree
    n=Network(tree,-1400,-820)
    p=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    dest=next(n for n in tree.nodes if n.type=='GROUP' and n.node_tree==t)
    n.wire(p.outputs[0],dest.inputs[0])
    for ob in list(tree.nodes):
        if ob.type in ('EMISSION','MIX_SHADER'):
            if ob.type=='EMISSION':ob.inputs[1].driver_remove('default_value')
            tree.nodes.remove(ob)
    geo=n.node('NewGeometry')
    noise=n.node('TexNoise','山坡树群与山坳')
    n.wire(geo.outputs['Position'],noise.inputs[0])
    noise.inputs['Scale'].default_value=.010
    noise.inputs['Detail'].default_value=4.5
    col=p.inputs['Base Color'].links[0].from_socket
    tint=n.mix(n.smooth(noise.outputs[0],.235,.78),(.42,.52,.56,1),(1.36,1.53,1.09,1),'林相差异')
    n.wire(n.mix(1.,col,tint,'山林漫反射','MULTIPLY'),p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=.91
    p.inputs['Specular IOR Level'].default_value=.20
    sub=t.copy()
    sub.name='山地空气 · 谷雾和山脊'
    dest.node_tree=sub
    n=Network(sub,-1470,3760)
    pos=n.node('NewGeometry').outputs['Position']
    sep=n.node('SeparateXYZ')
    n.wire(pos,sep.inputs[0])
    # 山脚雾厚。山脊穿出低层雾，随真实距离平滑衰减，避免按固定半径突然变亮。
    high=n.math('SUBTRACT',1,n.math('EXPONENT',n.math('MULTIPLY',n.math('MAXIMUM',sep.outputs[2],0),-.017)))
    above=n.node('Math','湿空气主要聚在谷底',operation='MULTIPLY')
    n.wire(high,above.inputs[0])
    driver(above.inputs[1],'.33+.39*k')
    factor=n.math('SUBTRACT',1.,above.outputs[0])
    d=n.node('CameraData').outputs['View Distance']
    path=n.math('MULTIPLY',d,factor)
    mist=n.node('TexNoise','低云疏密')
    n.wire(pos,mist.inputs[0])
    mist.inputs['Scale'].default_value=.0032
    mist.inputs['Detail'].default_value=3.4
    mottled=n.math('ADD',.62,n.math('MULTIPLY',mist.outputs[0],.76))
    n.wire(n.math('MULTIPLY',path,mottled,'有效光程'),sub.nodes['空气密度'].inputs[0])
    return m

def refine(patch,layer):
    # 保留原片反投影的主脊和林线高度。加密沿坡采样，细化山嘴、冲沟和树冠剪影。
    rng=np.random.default_rng(7291+layer)
    cols=np.linspace(0,patch.shape[0]-1,5201)
    rows=np.linspace(0,8,25)
    def sample_axis(a,x):
        ids=np.minimum(x.astype(int),len(a)-2)
        k=(x-ids).reshape((-1,)+(1,)*(a.ndim-1))
        return a[ids]*(1-k)+a[ids+1]*k
    v=sample_axis(sample_axis(patch,cols).swapaxes(0,1),rows).swapaxes(0,1)
    f=rows/8
    dist=np.linalg.norm(v[:,:,:2],axis=2)
    strength=np.clip((v[:,:,2]+2)/55,0,1)
    drift=13*np.sin(cols*.045+layer)+6*np.sin(cols*.156-layer)
    field=cols[:,None]+drift[:,None]*(1-f)+2.4*np.sin(9*f[None,:]+cols[:,None]*.021)+1.18*np.sin(17*f[None,:]+cols[:,None]*.063)
    def band(freq,seed):
        x=np.arange(-100.,1410.,freq)
        return np.interp(seed,x,rng.uniform(-1,1,len(x)))
    wave=band(8.9,field)*16+band(3.9,field)*7.4+band(1.8,field)*3.9
    ripple=band(.68,field)*1.6+band(.30,field)*1.12
    trees=rng.normal(0,.56,dist.shape)
    v[:,:,2]+=strength*(wave*np.sin(np.pi*f)**.76+ripple+trees)
    v[:,:,:2]*=(1+strength*(wave*1.7+ripple)/dist)[:,:,None]
    return v

def replace_mesh(sc,m):
    # 老工程把山面与远村合批。只分离山材质对应的面，保留其余多边形和窗户数据。
    count=0
    for ob in list(sc.objects):
        if ob.type!='MESH' or not ob.name.startswith('远山与天际线') or m.name not in ob.data.materials:continue
        ix=ob.data.materials.find(m.name)
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        faces=[p for p in bm.faces if p.material_index==ix]
        count+=len(faces)
        bmesh.ops.delete(bm,geom=faces,context='FACES')
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
    assert count==41600,count
    coll=bpy.data.collections['远山与天际线']
    for j,patch in enumerate(ranges()):
        v=refine(patch,j)
        a,b=v.shape[:2]
        base=np.arange(a*b,dtype='i').reshape(a,b)[:-1,:-1].ravel()
        quads=base[:,None]+np.array([0,1,b+1,b],dtype='i')
        mesh=bpy.data.meshes.new('远山 · '+['前缘丘陵','林谷','主脊','后山'][j])
        mesh.vertices.add(a*b)
        mesh.vertices.foreach_set('co',np.asarray(v,'f').ravel())
        mesh.loops.add(quads.size)
        mesh.loops.foreach_set('vertex_index',quads.ravel())
        mesh.polygons.add(len(quads))
        mesh.polygons.foreach_set('loop_start',np.arange(len(quads),dtype='i')*4)
        mesh.polygons.foreach_set('use_smooth',np.ones(len(quads),dtype='?'))
        mesh.materials.append(m)
        mesh.update(calc_edges=True)
        ob=bpy.data.objects.new(mesh.name,mesh)
        coll.objects.link(ob)
    print('远山更新',count,'原面，四层单独可编辑',flush=True)

def install(sc):
    if sc.get('天际线版本')==3:return
    t=shared_air(sc)
    m=mountain_material(t)
    replace_mesh(sc,m)
    sc['天际线版本']=3
    sc.frame_set(sc.frame_current)
    bpy.context.view_layer.update()
