"""网页静态层。按原网格材质、活动 UV 和物体局部空间导出，不在浏览器猜测物体位置。"""
import json
from collections import Counter
from types import SimpleNamespace
import bpy
import numpy as np


def export_scene(sc, cache, g, classify):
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
            if k not in set(range(22))-{8}:raise ValueError('无效的网页类型 '+m.name)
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
            proxy=SimpleNamespace(data=me,matrix_world=ev.matrix_world)
            xyz,colors=g.original(proxy,rooms)
            report['网格物体']+=1
            if convert:report['求值物体']+=1
            tags={i:identify(m) for i,m in enumerate(me.materials)}
            keep=np.ones(len(xyz),bool)
            if any(tags.values()):
                slots=g.field(me.loop_triangles,'material_index',dtype='i')
                for slot,k in tags.items():
                    if not k:continue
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
    settings={'waterline':road,'roads':np.asarray(roads).round(3).tolist(),'images':len(extra),'source':bpy.path.display_name_from_filepath(bpy.data.filepath),'report':dict(report),
              'fallbacks':sorted(fallbacks)}
    dump('scene.json',settings)
    print('导出完成',report,'路面',road,'材质降级清单见 scene.json',len(fallbacks),flush=True)
