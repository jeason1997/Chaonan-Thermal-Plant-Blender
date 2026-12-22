"""从厂区合并网格中抽出行政楼前的旗面和循环水泵房屋顶的四组叶轮。"""
import bmesh
import bpy
import numpy as np
from math import cos, sin, pi, sqrt
from mathutils import Vector
from motion_air import drive


def _faces(batch, pigment, center, radius, low, high, sizes):
    """先检查材质、空间范围和拓扑，防止误拆护栅或相邻批次。"""
    me = batch.data
    if me.users != 1 or me.shape_keys or batch.modifiers:
        raise ValueError(f'请检查 {batch.name} 的网格共享或修改器')
    slots = {i for i, mat in enumerate(me.materials)
             if mat and mat.name.split('.')[0] == '色样 · ' + pigment}
    faces = []
    transform = batch.matrix_world
    for p in me.polygons:
        if p.material_index not in slots:
            continue
        points = (transform @ me.vertices[i].co for i in p.vertices)
        if all(low <= z <= high and (x-center[0])**2 + (y-center[1])**2 < radius**2
               for x, y, z in points):
            faces.append(p)
    ids = {v for p in faces for v in p.vertices}
    if (len(faces), len(ids)) != sizes:
        raise ValueError(f'{batch.name} 内的 {pigment} 形状已改变，未移除原部件')
    return faces, ids


def _detach(batch, parts):
    # 保留原对象、已有材质槽、UV 及窗洞属性，只删除独立部件的顶点。
    me = batch.data
    ids = set.union(*(part[1] for part in parts))
    faces = {p.index for group, _ in parts for p in group}
    if any(p.index not in faces and ids.intersection(p.vertices) for p in me.polygons):
        raise ValueError('待分离的网格和静止部分共用了顶点')
    bm = bmesh.new()
    try:
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in sorted(ids)], context='VERTS')
        bm.to_mesh(me)
        me.update()
    finally:
        bm.free()


def _mesh(col, name, center, coords, faces, material):
    me = bpy.data.meshes.new(name)
    me.from_pydata(coords, [], faces)
    me.materials.append(material)
    me.update()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.location = center
    obj.cycles.use_motion_blur = True
    obj.cycles.motion_steps = 2
    return obj


def _finish(name, colors, metal, rough, scale=4., depth=.0016):
    """对象空间纹理随叶片一起转；大块积尘与镀层斑点分开采样。"""
    mat = bpy.data.materials.new('厂务 · '+name)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    def node(kind, x, y):
        n = nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        return n
    bs = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Metallic'].default_value = metal
    coord = node('TexCoord', -1320, 0)
    def noise(size, y):
        n = node('TexNoise', -1050, y)
        n.inputs['Scale'].default_value = size
        n.inputs['Detail'].default_value = 5
        n.inputs['Roughness'].default_value = .68
        link(coord.outputs['Object'], n.inputs['Vector'])
        return n.outputs[0]
    coarse, fine = noise(scale,310), noise(128,-130)
    mix = node('Math',-820,200)
    mix.operation = 'MULTIPLY_ADD'
    link(fine,mix.inputs[0])
    mix.inputs[1].default_value = .42
    link(coarse,mix.inputs[2])
    ramp = node('ValToRGB',-620,320)
    stops = ramp.color_ramp.elements
    stops.remove(stops[1])
    for i, rgb in enumerate(colors):
        e = stops.new((.63,.74,.94)[i-1]) if i else stops[0]
        if not i:e.position=.46
        e.color = (*rgb,1)
    mat.diffuse_color = (*colors[2],1)
    link(mix.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],bs.inputs['Base Color'])
    r = node('MapRange',-550,20)
    r.inputs['To Min'].default_value = min(1,rough+.32)
    r.inputs['To Max'].default_value = rough-.26
    link(coarse,r.inputs[0])
    link(r.outputs[0],bs.inputs['Roughness'])
    bump = node('Bump',-410,-250)
    bump.inputs['Distance'].default_value = depth
    bump.inputs['Strength'].default_value = .37
    link(fine,bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return mat


class _Parts:
    """同一转动状态的零件共用网格，按剖面环放样。"""
    def __init__(self):
        self.v, self.f, self.mat, self.smooth = [], [], [], []

    def strip(self, rows, m, smooth=True, caps=False):
        start, count = len(self.v), len(rows[0])
        def face(ids, sm):
            self.f.append(ids)
            self.mat.append(m)
            self.smooth.append(sm)
        for j,row in enumerate(rows):
            self.v.extend(row)
            if j:
                a = start + (j-1)*count
                for k in range(count):
                    i, h = a+k, a+(k+1)%count
                    face((i,h,h+count,i+count),smooth)
        if caps:
            face(tuple(reversed(range(start,start+count))),False)
            face(tuple(range(len(self.v)-count,len(self.v))),False)

    def tube(self, a, b, radius, m, n=10):
        axis = (Vector(b)-Vector(a)).normalized()
        u = axis.orthogonal().normalized()*radius
        v = axis.cross(u)
        ring = [cos(2*pi*j/n)*u + sin(2*pi*j/n)*v for j in range(n)]
        self.strip([[tuple(Vector(p)+d) for d in ring] for p in (a,b)],m,n!=6,True)

    def spin(self, profile, m, n=128, caps=False):
        self.strip([[(r*cos(j*2*pi/n),r*sin(j*2*pi/n),z)
                     for j in range(n)] for r,z in profile],m,False,caps)

    def stud(self, x, y, z, radius, steel):
        # 垫片、上下倒角的六角螺母和露出两扣的螺杆。共用风筒或压盖的局部坐标。
        def turned(section, material, sides):
            self.strip([[(x+radius*r*cos(j*2*pi/sides), y+radius*r*sin(j*2*pi/sides),
                          z+radius*h) for j in range(sides)] for r,h in section],
                       material,False,True)
        turned([(1.39,-.04),(1.39,.18),(1.29,.26)],2,16)
        turned([(.83,.26),(1.,.37),(1.,1.06),(.82,1.19)],steel,6)
        turned([(.54,1.19),(.54,1.52),(.43,1.62)],1,12)

    def build(self, col, name, center, mats):
        ob = _mesh(col,name,center,self.v,self.f,mats[0])
        for mat in mats[1:]:
            ob.data.materials.append(mat)
        ob.data.polygons.foreach_set('material_index',np.array(self.mat,dtype='i'))
        ob.data.polygons.foreach_set('use_smooth',np.array(self.smooth,dtype='?'))
        return ob


def _impeller():
    # 轮缘压盖、六支圆根套筒和渐扭翼面。保留静态轴，压盖随叶片转。
    g = _Parts()
    g.spin([(.388,-.102),(.425,-.092),(.425,.085),(.41,.106),(.38,.115),
            (.328,.115),(.316,.137),(.28,.149),(.158,.162)],1,72,True)
    g.spin([(.137,.16),(.137,.17),(.121,.181)],3,48,True)
    for j in range(12):
        a = pi*j/6
        x,y = .361*cos(a), .361*sin(a)
        g.stud(x,y,.115,.021,0)
    for k in range(6):
        a = k*pi/3
        def at(r,y,z):
            return (r*cos(a)-y*sin(a),r*sin(a)+y*cos(a),z)
        for r,s,w,m in ((.392,.532,.091,1),(.452,.49,.106,0),(.513,.553,.096,2)):
            g.tube(at(r,0,0),at(s,0,0),w,m,20)
        rows=[]
        for j in range(23):
            u = j/22
            theta = .56-.365*u
            width = .157+.39*sin(u*pi*.69)**.56+.082*u
            ring=[]
            for k2 in range(28):
                t = k2*pi/14
                f = cos(t)
                # 前缘圆钝，后缘收薄，翼尖后掠并收圆。
                y = width*f*.5
                z = width*.066*(1-f*f)+(.039-.023*u)*sin(t)*(1+.48*f)
                r = .531+1.816*u-.092*u**10*f**4
                ring.append(at(r,-.23*u**2+y*cos(theta)+z*sin(theta),
                               z*cos(theta)-y*sin(theta)))
            rows.append(ring)
        # 外段前缘的防蚀包条沿翼型弯曲，直接在原蒙皮分材质，避免重叠闪烁。
        start = len(g.f)
        g.strip(rows,4,True,True)
        for j in range(4,len(rows)-1):
            for side in (0,1,26,27):
                g.mat[start+j*len(rows[0])+side] = 6
        # 根部套筒的分体夹箍，锁紧耳板与扭转叶片一起转动。
        for sign in (-1,1):
            g.strip([[at(r,sign*.083,-.013),at(r,sign*.138,-.013),
                      at(r,sign*.138,.013),at(r,sign*.083,.013)][::sign]
                     for r in (.453,.49)],1,False,True)
            g.tube(at(.471,sign*.117,-.022),at(.471,sign*.117,.027),.009,3,8)
            g.tube(at(.471,sign*.117,.013),at(.471,sign*.117,.024),.014,0,6)
    return g


def _guard():
    g = _Parts()
    # 标高相对于旋转中心。风筒下口坐在原楼面上，内壁另有消光衬层。
    g.spin([(2.85,-.454),(2.85,-.417),(2.79,-.408),(2.64,-.408),
            (2.57,-.341),(2.51,-.22),(2.48,.225),(2.49,.256),(2.55,.271),
            (2.55,.317),(2.524,.336),(2.424,.336),(2.407,.319),
            (2.407,.293),(2.46,.26),(2.442,-.24),(2.41,-.35)],0)
    g.spin([(2.438,.257),(2.402,.203),(2.397,-.26),(2.32,-.332)],2)
    g.spin([(2.49,.318),(2.494,.358),(2.477,.366),(2.432,.366),
            (2.422,.356),(2.422,.323)],1)
    g.spin([(2.495,-.032),(2.511,-.021),(2.51,.001),(2.491,.009)],1)
    for j in range(36):
        t=j*pi/18
        def at(r,z):
            return (r*cos(t),r*sin(t),z)
        for r,z,s in ((2.735,-.407,.031),(2.461,.366,.019)):
            g.stud(*at(r,z),s,3)
        if j%3==0:
            g.tube(at(2.577,-.335),at(2.48,.253),.019,1)
            g.tube(at(2.73,-.408),at(2.5,-.147),.035,0)
    # 细网与原九道扁钢搭接，分两层错高，避免表面重合。
    for j in range(-20,21):
        x = j*.194*2.47/4
        d = sqrt(2.435**2-x*x)
        if j%4 or abs(j)==20:
            g.tube((x,-d,.326),(x,d,.326),.0057,1,8)
        g.tube((-d,x,.338),(d,x,.338),.0057,1,8)
    return g


def _fans(col, src, batch, centers):
    mats = [
        _finish('锌花风筒',[(.081,.054,.028),(.176,.189,.19),(.334,.367,.372),(.625,.647,.627)],.75,.45),
        _finish('护栏钝化层',[(.045,.026,.013),(.088,.092,.092),(.167,.187,.196),(.36,.37,.36)],.74,.49),
        _finish('风道内衬',[(.003,.003,.002),(.007,.009,.01),(.014,.016,.019),(.04,.042,.042)],.21,.66),
        _finish('旧紧固件',[(.043,.018,.007),(.177,.093,.047),(.224,.203,.156),(.41,.403,.378)],.72,.48),
        _finish('叶片旧铝漆',[(.082,.074,.061),(.177,.19,.184),(.289,.312,.301),(.444,.46,.46)],.48,.53,5.9),
        _finish('风机基础混凝土',[(.062,.04,.022),(.171,.15,.124),(.308,.292,.255),(.459,.439,.408)],.03,.86,1.05,.004),
        _finish('叶片前缘包条',[(.086,.057,.032),(.18,.17,.139),(.285,.278,.261),(.509,.52,.525)],.78,.39,13.,.0006),
    ]
    slots = len(batch.data.materials)
    for mat in mats:
        batch.data.materials.append(mat)
    deck = _faces(batch,'bdb7ab',(112,190),15,8.21,8.51,(26,24))
    for p in deck[0]:
        p.material_index = slots+5
    for i,(x,y,_) in enumerate(centers):
        center = x,y,8.95
        # 保留原九根护条及轴心，仅调整护条标高和轴长，轴下方还是原机座。
        supports, ids = _faces(batch,'aaa7a0',center,2.55,8.62,8.73,(248,240))
        for p in supports:
            p.material_index = slots+1
        for j in ids:
            v = batch.data.vertices[j]
            world = batch.matrix_world @ v.co
            if (world.x-x)**2+(world.y-y)**2 < .4**2:
                if world.z>8.67:world.z=8.86
            else:
                world.z += 9.271-8.703
            v.co = batch.matrix_world.inverted() @ world
        for p in _faces(batch,'444749',center,2.55,8.52,8.64,(26,48))[0]:
            p.material_index = slots+2
        if i==0:
            rotor = _impeller().build(col,'循环水泵房 · 叶轮 01',center,mats)
            guard = _guard().build(col,'循环水泵房 · 风筒护网 01',center,mats)
            ob=rotor
        else:
            for orig in (guard,rotor):
                ob = bpy.data.objects.new(orig.name[:-2]+f'{i+1:02}',orig.data)
                col.objects.link(ob)
                ob.location=center
        rpm = (66.7,73.2,70.3,63.9)[i]
        offset = (.08,.59,.33,.86)[i]
        ob.cycles.use_motion_blur=True
        ob.cycles.motion_steps=2
        ob.cycles.use_deform_motion=False
        drive(ob,'rotation_euler',f'{offset}+2*pi*{rpm}/60*((frame-1)/30)*rate',src,2)


def _fabric_uv(batch, me, faces, cols, rows):
    # 旗面沿原 17 段细分，面角分别插值，保留原有展开的接缝和印花位置。
    for layer in batch.data.uv_layers:
        # 窗洞合批会给所有无纹理面填同一个非零占位值，不能当成旗布的展开。
        sample = layer.data[faces[0].loop_start].uv.copy()
        if not any((layer.data[j].uv-sample).length > 1e-7 for p in faces for j in p.loop_indices):
            continue
        dst = me.uv_layers.new(name=layer.name)
        for p in me.polygons:
            start = p.index % cols
            seg = start * len(faces) // cols
            a, b, c, d = [layer.data[j].uv.copy() for j in faces[seg].loop_indices]
            for j in p.loop_indices:
                row, col = divmod(me.loops[j].vertex_index, cols + 1)
                u, v = col * len(faces)/cols - seg, row/rows
                dst.data[j].uv = a.lerp(d, u).lerp(b.lerp(c, u), v)
    if not me.uv_layers:
        uv = me.uv_layers.new(name='旗面')
        for j, loop in enumerate(me.loops):
            row, col = divmod(loop.vertex_index, cols+1)
            uv.data[j].uv = (col/cols, 1-row/rows)


def _cotton():
    """沿布料 UV 做经纬纱和包边，旗面变形时针脚保持在原位。"""
    mat = bpy.data.materials.new('厂务 · 红色涤纶与双折缝边')
    mat.use_nodes = True
    mat.diffuse_color = (.5,.02,.013,1)
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    def node(kind,x,y):
        n=nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    def math(op,a,b,x,y):
        n = node('Math',x,y)
        n.operation=op
        for j,val in enumerate((a,b)):
            if isinstance(val,(int,float)):
                n.inputs[j].default_value=val
            else:
                link(val,n.inputs[j])
        return n.outputs[0]
    uv=node('TexCoord',-2390,0).outputs['UV']
    split=node('SeparateXYZ',-2180,0)
    link(uv,split.inputs[0])
    yarn=[]
    distance=[]
    thread=[]
    for i,span in enumerate((2.19,1.14)):
        y=580-890*i
        f=split.outputs[i]
        d=math('MINIMUM',f,math('SUBTRACT',1,f,-1940,y),-1740,y)
        distance.append(math('MULTIPLY',span,d,-1530,y))
        # 纱线和针脚在纵横向的间距以米计。
        for j,(pitch,target) in enumerate(((.0027,yarn),(.014,thread))):
            row=y-245*(j+1)
            phase=math('MULTIPLY',f,2*pi*span/pitch,-1940,row)
            target.append(math('SINE',phase,0,-1740,row))
    d=math('MINIMUM',*distance,-1330,480)
    seam=math('LESS_THAN',d,.023,-1120,520)
    a=math('SUBTRACT',d,.017,-1120,310)
    line=math('LESS_THAN',math('ABSOLUTE',a,0,-930,325),.00155,-740,330)
    stitch=math('GREATER_THAN',math('ADD',*thread,-1330,-175),-.18,-1120,-175)
    # 受力的升旗边加厚，上下两角做三角补强。缝线仍沿展开图运动。
    root=math('MULTIPLY',split.outputs[0],2.19,-1500,930)
    corner=math('ADD',root,distance[1],-1300,1110)
    patch=math('LESS_THAN',corner,.175,-1090,1110)
    facing=math('LESS_THAN',root,.046,-1090,900)
    lap=math('MAXIMUM',patch,facing,-890,1030)
    seam=math('MAXIMUM',seam,lap,-665,935)
    for edge,offset,y in ((corner,.164,1520),(root,.039,1840)):
        diff=math('SUBTRACT',edge,offset,-1270,y)
        ridge=math('LESS_THAN',math('ABSOLUTE',diff,0,-1060,y),.0014,-840,y)
        line=math('MAXIMUM',line,ridge,-640,y)
    relief=math('MULTIPLY',line,stitch,-530,310)
    weave=math('ADD',*yarn,-1330,-410)
    relief2=math('ADD',relief,math('MULTIPLY',weave,.14,-1100,-420),-385,-305)
    bump=node('Bump',-168,-420)
    bump.inputs['Distance'].default_value=.0004
    bump.inputs['Strength'].default_value=.39
    link(relief2,bump.inputs['Height'])
    color=node('MixRGB',-400,600)
    color.inputs[1].default_value=(.501,.021,.019,1)
    color.inputs[2].default_value=(.315,.009,.006,1)
    link(seam,color.inputs[0])
    detail=node('MixRGB',-165,580)
    detail.inputs[2].default_value=(.77,.124,.086,1)
    link(relief,detail.inputs[0])
    link(color.outputs[0],detail.inputs[1])
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    bs.location=(80,80)
    bs.inputs['Sheen Weight'].default_value=.21
    bs.inputs['Roughness'].default_value=.77
    bs.inputs['Specular IOR Level'].default_value=.19
    link(detail.outputs[0],bs.inputs['Base Color'])
    link(bump.outputs[0],bs.inputs['Normal'])
    thin=node('BsdfTranslucent',85,340)
    link(detail.outputs[0],thin.inputs[0])
    mix=node('MixShader',410,320)
    # 双层布透光少，逆光时折边和补强区能读出厚度。
    link(math('SUBTRACT',.195,math('MULTIPLY',seam,.129,-380,1030),-120,1030),mix.inputs[0])
    link(bs.outputs[0],mix.inputs[1])
    link(thin.outputs[0],mix.inputs[2])
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    out.location=(650,320)
    link(mix.outputs[0],out.inputs['Surface'])
    return mat


def _ties(col, flag, drop):
    g = _Parts()
    for z in (-.044,drop+.044):
        g.spin([(.067,z-.025),(.081,z-.022),(.083,z-.015),(.083,z+.015),
                (.081,z+.022),(.067,z+.025)],0,40)
        for v in (-1,1):
            g.tube((.075,.013*v,z),(.109,.013*v,z),.009,0)
            g.tube((.109,.013*v,z-.028),(.109,.013*v,z+.028),.008,1)
        g.tube((.108,-.024,z),(.108,.024,z),.007,0)
    # 绳芯外包连续帆布套管，两端由压扣固定，避免旗布穿过杆心。
    g.tube((.108,0.,drop+.044),(.108,0.,-.044),.005,1)
    g.tube((.108,0.,drop+.067),(.108,0.,-.067),.008,1,16)
    for z in (-.044,drop+.044):
        for side in (-1,1):
            g.tube((.108,.021*side,z),(.108,.029*side,z),.012,0,6)
    metal=_finish('旗杆转环',[(.028,.021,.015),(.103,.083,.064),(.202,.18,.142),(.52,.5,.43)],.75,.37,30)
    cord=_finish('升旗绳',[(.185,.148,.094),(.32,.295,.22),(.51,.49,.41),(.67,.64,.55)],0.,.76,60)
    ties=g.build(col,'行政院 · 旗杆抱箍与绳扣',(0.,0.,0.),[metal,cord])
    ties.parent=flag


def _flag(col, src, batch, part):
    faces, _ = part
    faces.sort(key=lambda p: -(batch.matrix_world @ p.center).x)
    top, bottom = (batch.matrix_world @ batch.data.vertices[i].co for i in faces[0].vertices[:2])
    mat = batch.data.materials[faces[0].material_index]
    if mat.name.split('.')[0]=='色样 · bc2726' and not any(
            n.type=='TEX_IMAGE' for n in (mat.node_tree.nodes if mat.node_tree else [])):
        mat = _cotton()
    if mat.use_backface_culling:
        mat = mat.copy()
        mat.use_backface_culling = False
    cols, rows = 68, 22
    length = 2.19
    u, v = np.meshgrid(np.linspace(0, 1, cols+1), np.linspace(0, 1, rows+1))
    s = u[:, 1:] - .5 / cols
    t = v[:, 1:]
    # 用单位切向量逐段积分，从固定边到自由边的布料长度不随波峰任意伸缩。
    # 纵向相位略有错开，避免旗面像整片硬板来回摆动。
    def billow(phase):
        phi = 8.1*s - phase + .45*t - .24*np.sin(3.8*t + 1.6*s)
        # 绳扣之间略松，两角受拉形成斜褶，末端卷边向下游传播更短的波。
        diagonal = np.exp(-4.2*s)*np.sin(19*s-15*t)*np.cos(7*t)
        trailing = s**3*np.sin(5*phi+6*t)
        yaw = ((.31+.27*s)*np.sin(phi) + .17*np.sin(2*phi+2.6*t)
               + .076*np.sin(3*phi-3.8*t) + .24*diagonal + .18*trailing)
        dip = -.085 - .095*s + .125*np.sin(phi + t + 1.4) + .066*np.sin(2*phi - t)
        tangents = np.stack([np.cos(dip)*np.cos(yaw), np.cos(dip)*np.sin(yaw), np.sin(dip)], axis=2)
        field = np.zeros((*u.shape, 3))
        field[:, 1:] = np.cumsum(tangents, axis=1) * length / cols
        field[:, :, 0] += .108
        field[:, :, 2] += (bottom.z - top.z) * v
        return field

    # 压缩为少量行波形态键，时间由简单表达式连续推进，时间轴拖动和快门子帧均可求值。
    ns = 32
    modes = np.fft.rfft([billow(2*np.pi*j/ns) for j in range(ns)], axis=0) / ns
    mean = modes[0].real
    polys = [(k, k+cols+1, k+cols+2, k+1)
             for r in range(rows) for k in range(r*(cols+1), r*(cols+1)+cols)]
    ob = _mesh(col, '行政院 · 风中旗面', top, mean.reshape(-1, 3).tolist(), polys, mat)
    ob.cycles.use_deform_motion = True
    me = ob.data
    me.polygons.foreach_set('use_smooth', np.ones(len(polys), dtype='?'))
    _fabric_uv(batch, me, faces, cols, rows)
    _ties(col, ob, bottom.z-top.z)
    drive(ob, 'rotation_euler', 'heading*pi/180', src, 2)
    ob.shape_key_add(name='平均展开', from_mix=False)

    def key(name, coords, expression):
        block = ob.shape_key_add(name=name, from_mix=False)
        block.slider_min = -1.
        block.data.foreach_set('co', np.ascontiguousarray(coords, dtype='f').ravel())
        drive(block, 'value', expression, src)

    # 风止时布料沿杆自然垂落，升风时展开。与根部相交的整列顶点始终固定。
    fold = mean.copy()
    fold[:, :, 0] = .108 + .15*u + .055*np.sin(7.*u)
    fold[:, :, 1] = .125*u*np.sin(11*u+3.*v)
    down = mean.copy()
    down[:, :, 2] -= 1.89*u
    tilt = '(1.41*exp(-.67*speed))'
    key('软折', fold, '1-cos'+tilt)
    key('下垂', down, 'sin'+tilt)
    seconds = '((frame-1)/30*rate)'
    phase = f'((1.4+.88*speed)*{seconds}+.28*sin(.93*{seconds})+.13*sin(1.81*{seconds}))'
    for harmonic in range(1, 7):
        amp = 'min(1,speed*.48)'
        key(f'波纹 {harmonic} · 甲', mean+2*modes[harmonic].real, f'{amp}*cos({harmonic}*{phase})')
        key(f'波纹 {harmonic} · 乙', mean-2*modes[harmonic].imag, f'{amp}*sin({harmonic}*{phase})')


def install(sc, ctrl):
    """仅在从原始工程派生的动态副本上安装，重复调用不会重复添加。"""
    if sc.get('旗面与叶轮版本') == 1:
        return
    if bpy.context.scene == sc:
        bpy.context.view_layer.update()
    src = {'speed': (ctrl, '风速'), 'heading': (ctrl, '风向'), 'rate': (ctrl, '流速')}
    office = sc.objects['行政院 · 门廊、台阶及楼顶机房']
    pump = sc.objects['辅房 · 循环水泵房']
    flag = _faces(office, 'bc2726', (-88.68, 115.), 2.25, 8.32, 9.89, (17, 36))
    centers = [(101.5+7*i, 190., 8.648) for i in range(4)]
    rotors = [_faces(pump, '77787b', c, 2.55, 8.625, 8.67, (156, 144)) for c in centers]
    col = ctrl.users_collection[0] if ctrl.users_collection else sc.collection
    _flag(col, src, office, flag)
    _fans(col, src, pump, centers)
    _detach(office, [flag])
    _detach(pump, rotors)
    sc['旗面与叶轮版本'] = 1
