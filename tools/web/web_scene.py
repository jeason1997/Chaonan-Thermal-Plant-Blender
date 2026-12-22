"""网页静态层。按原网格材质、活动 UV 和物体局部空间导出，不在浏览器猜测物体位置。"""
import json
from collections import Counter
from functools import lru_cache
from types import SimpleNamespace
import bpy
import numpy as np


def environment(sc):
    """先保存用户打开工程时的设置，再单独求值航线和夜灯。"""
    import weather_panel as ui
    wind=sc.objects.get(ui.WIND)
    weather=sc.objects.get(ui.NAME)
    air=sc.objects.get('烟囱 · 凝结与卷吸')
    origin=None
    if air and not air.hide_render and air.visible_camera:
        origin=[round(v,5) for v in air.matrix_world.translation]
    motion=None
    if wind:
        motion=dict(wind=wind['风速'],heading=wind['风向'],rate=wind['流速'],steam=wind['水汽浓度'],
                    clouds=wind['云层厚度'],trees=wind['树冠摆幅'],water=wind['水纹幅度'],
                    pulse=wind['航标脉冲'],traffic=bool(wind['厂区车流']),stack=origin)
    manual=None
    if (weather and (sc.get('统一工程版本') or sc.get('晴空时刻'))
        and not weather.get(ui.FOLLOW,False) and not weather.get(ui.AUTO,False)):
        manual=dict(hour=weather[ui.HOUR],cloud=weather[ui.CLOUD],haze=weather[ui.HAZE],
                    rain=weather[ui.RAIN],wet=weather[ui.WET])
    # 观察点取自同一工程的相机。在 Blender 里微调机位后，网页同步时跟随。
    from math import degrees,atan2,hypot
    from mathutils import Vector
    views={}
    for cam in sc.objects:
        if cam.type!='CAMERA' or not cam.name.startswith('观察 · '):continue
        world=cam.matrix_world
        dx,dy,dz=world.to_quaternion() @ Vector((0.,0.,-1.))
        pose=[*world.translation,degrees(atan2(dy,dx)),degrees(atan2(dz,hypot(dx,dy))),
              36.*cam.data.lens/cam.data.sensor_width]
        views[cam.name[5:]]=[round(v,6) for v in pose]
    return dict(motion=motion,manual=manual,views=views)


def export_scene(sc, cache, g, classify):
    import weather_panel as ui
    settings=environment(sc)
    weather=sc.objects.get(ui.NAME)
    wind=sc.objects.get(ui.WIND)
    unified=bool(sc.get('统一工程版本'))
    linked=bool(weather.get(ui.FOLLOW,False)) if weather else False
    frame,sub=sc.frame_current,sc.frame_subframe
    camera,end,base=sc.camera,sc.frame_end,sc.render.fps_base
    pulse=wind.get('航标脉冲') if wind else None
    # 在内存副本中读取夜间额定灯光。避免晴天导出灯具列表为空，或在航标暗相重复压暗光源。
    try:
        if unified:
            # 原片相机使用 29.97 fps。跟随主工程切回 30 fps，再以同一时基采样相机和天气。
            if not ui.select(sc,sc['原航线相机']):
                raise ValueError('工程中的原航线相机缺失，请确认相机名称。')
            ui.flight(sc,True)
        if pulse is not None:
            wind['航标脉冲']=0.
            wind.update_tag()
        sc.frame_set(min(sc.frame_end,3655))
        bpy.context.view_layer.update()
        return _extract(sc,cache,g,classify,settings)
    finally:
        if pulse is not None:
            wind['航标脉冲']=pulse
            wind.update_tag()
        if unified:
            sc.camera,sc.frame_end,sc.render.fps_base=camera,end,base
            ui.flight(sc,linked)
        sc.frame_set(frame,subframe=sub)
        bpy.context.view_layer.update()


def _extract(sc, cache, g, classify, settings):
    from web_camera import export_route
    export_route(sc,cache/'route.json')
    original_kind=g.kind
    g.kind=lambda name: classify(name,original_kind)
    g.CACHE=cache
    graph=bpy.context.evaluated_depsgraph_get()
    extra=[]
    known={}
    fallbacks=set()
    heights=Counter()
    roads=[]
    report=Counter()
    def dump(name,value):
        (cache/name).write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False),'utf8')
    def image_file(im,key):
        path=cache/(key+'.png')
        if im.packed_file and not im.is_dirty:
            path.write_bytes(bytes(im.packed_file.data))
        else:
            if not im.has_data and not im.size[0]:raise ValueError('缺少纹理 '+im.name)
            im.save(filepath=str(path),save_copy=True)
    # 原项目的两类圆筒。展开规则由材质和纹理决定，坐标在局部网格上计算。
    def identify(m):
        if not m or not m.node_tree:return None
        if m in known:return known[m]
        bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        known[m]=None
        if not bs:return None
        source=bs.inputs['Base Color']
        if not source.is_linked:return None
        tex=source.links[0].from_node
        if tex.type!='TEX_IMAGE' or not tex.image:
            if not g.kind(m.name):fallbacks.add(m.name)
            return None
        if m.name.startswith('海蓝云纹 · 外涂层'):key,tag='stack',8
        elif m.name.startswith('储灰仓 · 蓝底云纹'):key,tag='coating',23
        else:
            if tex.inputs['Vector'].is_linked and tex.inputs['Vector'].links[0].from_node.type!='UVMAP':
                fallbacks.add(m.name)
                return None
            if tex.image not in extra:extra.append(tex.image)
            if len(extra)>32:raise ValueError('额外独立图像超过 32 张，需扩充网页贴图数组')
            tag=32+extra.index(tex.image);key='uv'+str(tag-32)
        image_file(tex.image,key)
        known[m]=tag
        return tag

    def rgba(m):
        if not m:return (128,128,128,0)
        col=m.diffuse_color[:3]
        if m.node_tree:
            p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if p and not p.inputs['Base Color'].is_linked:col=p.inputs['Base Color'].default_value[:3]
        def byte(v):
            a=12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055
            return round(255*max(0.,min(1.,a)))
        k=g.kind(m.name)
        if k==8:k=0
        if '网页类型' in m:
            k=int(m['网页类型'])
            if k not in set(range(28))-{8,22,23}:raise ValueError('无效的网页类型 '+m.name)
        return (*map(byte,col),k)
    g.rgba=rgba

    class Tiles(g.Tiles):
        def __init__(self):
            super().__init__()
            self.stats=np.zeros(64,'i8')
        def add(self,xyz,colors):
            if not len(xyz):return
            totals=self.stats
            self.stats=np.zeros(max(11,int(colors[:,3].max())+1),'i8')
            super().add(xyz,colors)
            totals[:len(self.stats)]+=self.stats
            self.stats=totals
        def mapped(self,xyz,uv,k):
            # 以原颜色的 24 位存储每个角的两路 12 位 UV。按整张三角面折返，避免跨缝拉伸。
            uv=uv.copy()
            uv-=np.floor(uv.mean(1,keepdims=True))
            if np.max(np.abs(uv-.5))>1.499:
                report['UV跨越多次重复需检查']+=len(xyz)
            coord=np.rint((uv+1.)*1365.).clip(0,4095).astype('u4')
            # 对远处空白区域独立分块，提高量化精度。
            cell=np.floor(xyz.mean(1)[:,:2]/80).astype('i')
            code=cell[:,0]*100000+cell[:,1]
            bits=coord[:,:,0]+(coord[:,:,1]<<12)+(k<<24)
            a=np.empty((len(xyz),3,4),'<f4')
            a[:,:,:3]=xyz
            a.view('u4')[:,:,3]=bits
            for key in np.unique(code):
                self.tiles[7000000000+int(key)].append(a[code==key])
            self.stats[k]+=len(xyz)
        def save(self):
            table=[];count=0
            with (cache/'mesh.bin.part').open('wb') as fp:
                for code in sorted(self.tiles):
                    b=np.concatenate(self.tiles.pop(code)).reshape(-1,4)
                    if not np.isfinite(b[:,:3]).all():raise ValueError('非有限坐标')
                    table.append([count,len(b),*b[:,:3].min(0).tolist(),*b[:,:3].max(0).tolist()])
                    b.tofile(fp);count+=len(b)
            assert count==self.stats.sum()*3 and count>0
            dump('mesh.json',table)
            (cache/'mesh.bin.part').replace(cache/'mesh.bin')
            report['三角面']=count//3

    @lru_cache(None)
    def only_volume(m):
        # 云、烟羽等只连接体积输出的网格仅限定采样范围。绝不能把外壳当成不透明表面。
        if not m or not m.node_tree:return False
        output=m.node_tree.get_output_node('CYCLES')
        return bool(output and output.inputs['Volume'].is_linked and not output.inputs['Surface'].is_linked)

    mesh=[];groups=[];lights=[]
    for ob in sc.objects:
        if ob.hide_render:continue
        if ob.type=='LIGHT':
            if ob.data.type in ('AREA','POINT','SPOT') and ob.data.energy>0:
                lights.append([*ob.matrix_world.translation,*ob.data.color,ob.data.energy])
            continue
        if not ob.visible_camera or ob.type not in ('MESH','CURVE','SURFACE','FONT'):continue
        if ob.type=='MESH' and ('开间尺寸' in ob.data.attributes or '冠幅和高度' in ob.data.attributes):
            nodes=next((m.node_group for m in ob.modifiers if m.type=='NODES' and m.show_render),None)
            if not nodes:continue
            proto=[n.inputs['Object'].default_value for n in nodes.nodes if n.type=='OBJECT_INFO']
            if len(proto)==1 and proto[0]:
                groups.append((ob,proto[0]));continue
        mesh.append(ob)
    report['灯具']=len(lights)
    dump('lights.json',lights)
    excluded={p for _,p in groups}
    rooms=g.lit_rooms(groups) if any('住户灯光' in o.data.attributes for o,_ in groups) else SimpleNamespace(find=lambda pt:(None,None,100.))
    tiles=Tiles()
    for ob in mesh:
        if ob in excluded:continue
        ev=ob.evaluated_get(graph)
        convert=ob.type!='MESH' or bool(ob.modifiers)
        me=ev.to_mesh(preserve_all_data_layers=True,depsgraph=graph) if convert else ev.data
        try:
            if not me or not me.polygons:continue
            volume_slots=[i for i,m in enumerate(me.materials) if only_volume(m)]
            if volume_slots and len(volume_slots)==len(me.materials):
                report['纯体积边界']+=1
                continue
            proxy=SimpleNamespace(data=me,matrix_world=ev.matrix_world)
            xyz,colors=g.original(proxy,rooms)
            report['网格物体']+=1
            if convert:report['求值物体']+=1
            tags={i:identify(m) for i,m in enumerate(me.materials)}
            keep=np.ones(len(xyz),bool)
            if volume_slots or any(tags.values()):
                slots=g.field(me.loop_triangles,'material_index',dtype='i')
                if volume_slots:
                    keep &= ~np.isin(slots,volume_slots)
                    report['混合网格体积边界三角面']+=int(np.count_nonzero(~keep))
                for slot,k in tags.items():
                    if not k or slot in volume_slots:continue
                    ids=np.flatnonzero(slots==slot)
                    if not len(ids):continue
                    if k==23:
                        coord=g.field(me.vertices,'co',3)
                        p=coord[g.field(me.loop_triangles,'vertices',3,'i')[ids]]
                        st=(p-coord.min(0))/np.maximum(np.ptp(coord,axis=0),.00001)
                        theta=np.arctan2(st[:,:,1]-.5,st[:,:,0]-.5)/(2*np.pi)
                        theta=np.unwrap(theta,period=1,axis=1)
                        uv=np.stack([theta,st[:,:,2]],axis=2)
                    elif me.uv_layers.active:
                        loops=g.field(me.loop_triangles,'loops',3,'i')[ids]
                        uv=g.field(me.uv_layers.active.uv,'vector',2)[loops]
                    else:
                        fallbacks.add(me.materials[slot].name+' 缺少 UV')
                        continue
                    tiles.mapped(xyz[ids],uv,k)
                    keep[ids]=False
            # 用最常见的水平沥青面标高设定主反射平面，按面积累计。
            road=xyz[colors[:,3]==1]
            if len(road):
                road=road[np.ptp(road[:,:,2],axis=1)<.015]
                areas=np.linalg.norm(np.cross(road[:,1]-road[:,0],road[:,2]-road[:,0]),axis=1)
                for tri,a in zip(road,areas):
                    z=round(float(tri[:,2].mean()),3)
                    heights[z]+=float(a)
                    if a>2:roads.append([*tri[:,:2].min(0).tolist(),*tri[:,:2].max(0).tolist(),z])
            if keep.all():tiles.add(xyz,colors)
            else:tiles.add(xyz[keep],colors[keep])
        finally:
            if convert:ev.to_mesh_clear()
    for ob,proto in groups:
        tf=np.asarray(ob.matrix_world,'f')
        tree='冠幅和高度' in ob.data.attributes
        class Instance:
            def add(self,xyz,col):
                if tree:col[:,3]=22
                if not ob.matrix_world.is_identity:xyz=xyz@tf[:3,:3].T+tf[:3,3]
                tiles.add(xyz,col)
        report['林木' if tree else '街巷实例']+=g.instances(Instance(),ob,proto)
    tiles.save()
    keys=[v for v in known.values() if v]
    if 8 not in keys or 23 not in keys:
        from struct import pack
        import zlib
        def block(k,b):return pack('>I',len(b))+k+b+pack('>I',zlib.crc32(k+b))
        solid=bytes.fromhex('89504e470d0a1a0a')+block(b'IHDR',pack('>IIBBBBB',1,1,8,2,0,0,0))+block(b'IDAT',zlib.compress(bytes([0,128,128,128])))+block(b'IEND',b'')
        for k,name in [(8,'stack'),(23,'coating')]:
            if k not in keys:(cache/(name+'.png')).write_bytes(solid)
    road=heights.most_common(1)[0][0] if heights else 0
    settings.update(waterline=road,roads=np.asarray(roads).round(3).tolist(),images=len(extra),
                    source=bpy.path.display_name_from_filepath(bpy.data.filepath),report=dict(report),
                    fallbacks=sorted(fallbacks))
    dump('scene.json',settings)
    print('导出完成',report,'路面',road,'材质降级清单见 scene.json',len(fallbacks),flush=True)
