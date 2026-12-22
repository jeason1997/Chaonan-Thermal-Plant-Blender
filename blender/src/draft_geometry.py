"""只读提取实体预演几何。系统 Python 执行 python -B src/draft_geometry.py。"""
from pathlib import Path
from collections import defaultdict, Counter
import json
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '潮南热电厂.blend'
CACHE = ROOT / 'tmp/tour/long'


def launch():
    from master_queue import child_env, executable
    args = [str(executable()), '-b', '--factory-startup', '--disable-autoexec',
            str(SOURCE.relative_to(ROOT)), '--python-exit-code', '1',
            '--python', str(Path(__file__).resolve().relative_to(ROOT))]
    subprocess.run(args, cwd=ROOT, env=child_env(), check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)


def kind(name):
    name = name.split('.')[0]
    if name.startswith('海蓝云纹 · 外涂层'):
        return 8
    if name in ('色样 · cc5b30', '色样 · ffceaa', '色样 · f8ceb5', '照明 · 航标'):
        return 4
    if name.startswith(('灯具 · ', '照明 · ')):
        return 3 if name.split()[-1] in ('作业', '检修', '路口', '村道', '园区') else 2
    if name == '门厅 · 乳白灯罩':
        return 2
    if name == '采光 · 汽机间检修灯':
        return 3
    if name.startswith(('背漆玻璃', '车间烟灰玻璃', '透射 · 汽机间玻璃', '深色反光面',
                        '门楼 · 夹胶压花玻璃', '色样 · 556164', '色样 · 4d585c', '色样 · 515661')):
        return 5
    if name.startswith(('近岸海面', '向阳鱼塘', '水渠倒影', '鱼塘反光', '蓄水 · 青灰')):
        return 6
    if name.startswith(('林带 · 叶序', '草甸', '沿海小叶林', '稀疏林带蕨丛', '阔叶灌丛', '行政院 · 草坪', '庭院盆栽 · 长叶')):
        return 7
    if ('沥青' in name or name in ('厂区混凝土', '行政院 · 路面', '厂房外围 · 水泥',
            '混凝土 · 院落分仓', '混凝土 · 巷道', '煤车接驳坪', '色样 · 777573')):
        return 1
    return 0


def rgba(m):
    if not m:
        return (128, 128, 128, 0)
    def srgb(v):
        a = 12.92*v if v <= .0031308 else 1.055*v**(1/2.4)-.055
        return round(255*max(0., min(1., a)))
    return (*map(srgb, m.diffuse_color[:3]), kind(m.name))


def field(items, key, n=1, dtype='f'):
    a = np.empty(len(items)*n, dtype)
    items.foreach_get(key, a)
    return a.reshape(-1, n) if n > 1 else a


def vector(me, key):
    return field(me.attributes[key].data, 'vector', 3)


def lit_rooms(instances):
    # 玻璃面已经在原建筑里。将住户落点移至内收 115 毫米的玻璃中心，只匹配亮灯房间。
    from mathutils.kdtree import KDTree
    pts = []
    for ob, _ in instances:
        me = ob.data
        if '住户灯光' not in me.attributes:
            continue
        mask = field(me.attributes['住户灯光'].data, 'value') > 0
        p = field(me.vertices, 'co', 3)[mask]
        yaw = vector(me, '朝向')[mask, 2]
        p[:, 0] -= .115*np.sin(yaw)
        p[:, 1] += .115*np.cos(yaw)
        p[:, 2] += .5*vector(me, '开间尺寸')[mask, 2]
        pts.append(p)
    data = np.concatenate(pts)
    tree = KDTree(len(data))
    for i, point in enumerate(data):
        tree.insert(point, i)
    tree.balance()
    print('亮灯住户', len(data), flush=True)
    return tree


def original(ob, rooms=None):
    me = ob.data
    xyz = field(me.vertices, 'co', 3)
    if rooms is not None:
        mat = np.asarray(ob.matrix_world, 'f')
        xyz = xyz @ mat[:3, :3].T + mat[:3, 3]
    idx = field(me.loop_triangles, 'vertices', 3, 'i')
    poly = field(me.loop_triangles, 'polygon_index', dtype='i')
    slots = field(me.polygons, 'material_index', dtype='i')
    colors = np.array([rgba(m) for m in me.materials] or [rgba(None)], 'u1')[slots]
    if rooms is not None and np.any(colors[:, 3] == 5):
        # 原厂窗分间图集的行号 1 至 15 表示有人，0 和 16 以上是不亮的窗及侧边。
        uv = me.uv_layers.get('窗洞 · 室内分间')
        if uv:
            first = field(me.polygons, 'loop_start', dtype='i')
            row = np.floor(field(uv.uv, 'vector', 2)[first, 1]*24)
            colors[(colors[:, 3] == 5) & (row > 0) & (row < 16), 3] = 10
        home = np.asarray([bool(m and m.name.startswith('背漆玻璃 · 民居')) for m in me.materials])
        ids = np.flatnonzero(home[slots])
        if len(ids):
            loops = field(me.polygons, 'loop_start', dtype='i')[ids]
            vi = field(me.loops, 'vertex_index', dtype='i')
            centers = .5*(xyz[vi[loops]] + xyz[vi[loops+2]])
            lit = np.fromiter((rooms.find(c)[2] < .035 for c in centers), bool, len(ids))
            colors[ids[lit], 3] = 9
    return xyz[idx], colors[poly]


class Tiles:
    def __init__(self):
        self.tiles = defaultdict(list)
        self.stats = np.zeros(11, 'i8')

    def add(self, xyz, colors):
        if not len(xyz):
            return
        if not np.isfinite(xyz).all():
            raise ValueError('坐标无效')
        # 不拆三角面。核心区细分，郊野放宽，跨地块的大面独立分桶。
        xy = xyz[:, :, :2]
        mid = xy.mean(axis=1)
        radius = np.abs(mid).max(axis=1)
        scale = np.select([radius < 260, radius < 950], [48, 144], 448)
        scale[np.ptp(xy, axis=1).max(axis=1) > scale*1.45] = 2048
        x, y = np.floor(mid.T/scale).astype('i')
        code = scale*1000000 + x*1000 + y
        ix = np.argsort(code, kind='stable')
        cuts = np.flatnonzero(np.diff(code[ix]))+1
        # 每行 16 字节，颜色四字节和 XYZ 一一对应，无对齐填充。
        a = np.empty((len(xyz), 3, 4), '<f4')
        a[:, :, :3] = xyz[ix]
        a.view('u1')[:, :, 12:16] = colors[ix, None, :]
        self.stats += np.bincount(colors[:, 3], minlength=11)
        for start, end in zip(np.r_[0, cuts], np.r_[cuts, len(xyz)]):
            self.tiles[int(code[ix[start]])].append(a[start:end])

    def save(self):
        CACHE.mkdir(exist_ok=True, parents=True)
        binpath = CACHE/'mesh.bin.part'
        index = CACHE/'mesh.json.part'
        table = []
        with binpath.open('wb') as fp:
            for code in sorted(self.tiles):
                batch = np.concatenate(self.tiles.pop(code)).reshape(-1, 4)
                xyz = batch[:, :3]
                lo, hi = xyz.min(axis=0), xyz.max(axis=0)
                table.append([fp.tell()//16, len(batch), *lo.tolist(), *hi.tolist()])
                batch.tofile(fp)
        if binpath.stat().st_size != self.stats.sum()*48 or not self.stats.all():
            raise ValueError(f'缓存数量异常 {self.stats}')
        index.write_text(json.dumps(table, separators=(',', ':'), allow_nan=False), encoding='utf8')
        binpath.replace(CACHE/'mesh.bin')
        index.replace(CACHE/'mesh.json')
        print('批次', len(table), '三角面', self.stats.sum(), '按类', self.stats.tolist(), flush=True)


def crown(proto, level):
    """从每个真实树种的叶簇位置取分区包络，保留原型的偏冠方向和色阶。"""
    me = proto.data
    materials = np.array([rgba(m) for m in me.materials], 'u1')
    mi = field(me.polygons, 'material_index', dtype='i')
    loops = field(me.polygons, 'loop_start', dtype='i')
    vi = field(me.loops, 'vertex_index', dtype='i')[loops]
    leaves = field(me.vertices, 'co', 3)[vi[materials[mi, 3] == 7][::6]]
    shades = materials[materials[:, 3] == 7]
    shades = shades[np.argsort(shades[:, 1])]
    bark = materials[materials[:, 3] == 0][0]
    shrub = proto.name.startswith('灌木')
    xyz, colors = [], []
    # 各层先按冠幅分布切分，取包络内侧实测点，避免单片离群叶撑大整片林带。
    def envelope(samples, n):
        center = samples.mean(axis=0)
        around = samples-center
        top = samples[samples[:, 2].argmax()]
        bottom = samples[samples[:, 2].argmin()]
        ring = []
        for angle in np.arange(n)*2*np.pi/n:
            scores = around[:, 0]*np.cos(angle)+around[:, 1]*np.sin(angle)
            ids = np.argpartition(scores, -max(3, len(scores)//22))[-max(3, len(scores)//22):]
            ring.append(samples[ids].mean(axis=0))
        for i, p in enumerate(ring):
            q = ring[(i+1) % n]
            xyz.extend([[p, q, top], [q, p, bottom]])
            colors.extend([shades[min(len(shades)-1, 1+int(top[2]>.73))], shades[i % 2]])
    if level == 2:
        envelope(leaves, 7)
    else:
        lower = np.quantile(leaves[:, 2], .66)
        for above, n in ((False, 7 if level == 0 else 3), (True, 4 if level == 0 else 1)):
            pts = leaves[leaves[:, 2] >= lower-.09] if above else leaves[leaves[:, 2] < lower+.09]
            theta = np.arctan2(pts[:, 1], pts[:, 0])
            for i in range(n):
                q = pts[np.cos(theta-2*np.pi*i/n) >= np.cos(min(np.pi, 1.32*np.pi/n))]
                if len(q) > 10:
                    envelope(q, 7 if level == 0 else 5)
    if not shrub:
        side = 6 if level == 0 else 3
        a = np.arange(side)*2*np.pi/side
        base = np.column_stack((.018*np.cos(a), .018*np.sin(a), a*0))
        end = base*.58 + [0, 0, .69]
        for i in range(side):
            j = (i+1) % side
            xyz.extend([[base[i], base[j], end[j]], [base[i], end[j], end[i]]])
            colors.extend([bark, bark])
    return np.asarray(xyz, 'f'), np.asarray(colors, 'u1')


def detail(tag, xyz, colors, level):
    # 村庄玻璃和开洞墙体均由主网格提供，远处仅补两道窗格。
    if tag.startswith('窗') and level > 0:
        parts = []
        for x, z, w, h in ((-.012, .01, .024, .98), (-.48, .73, .96, .032)):
            rect = np.array([[x,.06,z], [x+w,.06,z], [x+w,.06,z+h], [x,.06,z+h]], 'f')
            parts.extend([rect[[0,1,2]], rect[[2,3,0]]])
        return np.asarray(parts), np.tile(colors[0], (len(parts), 1))
    # 剔除面积最小的螺丝、接缝等。保留原型最大面可使空调、雨篷和门洞仍在原处。
    limit = {'雨管': 12, '草甸': 13, '外机': 18, '阳台': 36, '水塔': 112, '棚檐': 22,
             '盆栽': 30, '表箱': 16}.get(tag, 92)
    if level == 0:
        limit = 430 if tag.startswith('厂窗') else 1500
    elif level == 1:
        limit *= 2
    if limit >= len(xyz):
        return xyz, colors
    cross = np.cross(xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0])
    area = np.sum(cross*cross, axis=1)
    ids = np.argpartition(area, -limit)[-limit:]
    return xyz[ids], colors[ids]


def instances(tiles, ob, proto):
    from mathutils import Euler
    me = ob.data
    tree = '冠幅和高度' in me.attributes
    centers = field(me.vertices, 'co', 3)
    size = vector(me, '冠幅和高度' if tree else '开间尺寸')
    angles = vector(me, '朝向')
    # 节点组直接采用 Object Info 的原始几何，样本摆放到地底的平移不进入实例。
    dist = np.abs(centers[:, :2]).max(axis=1)
    tiers = np.select([dist < 215, dist < 600], [0, 1], 2)
    if not tree:
        faces, colors = original(proto)
    for level in range(3):
        ids = np.flatnonzero(tiers == level)
        if not len(ids):
            continue
        if tree:
            face, color = crown(proto, level)
        else:
            face, color = detail(proto.name.split(' · ')[-1], faces, colors, level)
        step = max(1, 63000//len(face))
        for start in range(0, len(ids), step):
            k = ids[start:start+step]
            matrices = np.asarray([Euler(a, 'XYZ').to_matrix() for a in angles[k]], 'f')
            xyz = face.reshape(1,-1,3)*size[k,None,:] @ matrices.transpose(0,2,1)
            xyz += centers[k, None, :]
            tiles.add(xyz.reshape(-1,3,3), np.tile(color, (len(k),1)))
    return len(centers)


def main():
    if not bpy.app.background or Path(bpy.data.filepath).resolve() != SOURCE:
        raise RuntimeError('只在指定的后台工程中读取几何')
    scene = bpy.context.scene
    mesh = [o for o in scene.objects if o.type == 'MESH']
    # 实体预演不解析体积积分，不能将云层和烟羽的边界网格当作实心建筑。
    hidden = {o for o in mesh if o.hide_render or not o.visible_camera or not o.visible_get()
              or o.name in {'烟囱 · 凝结与卷吸','海风 · 层积云'}}
    groups = []
    for ob in mesh:
        if ob in hidden or not ob.modifiers:
            continue
        if len(ob.modifiers) != 1 or ob.modifiers[0].type != 'NODES':
            raise ValueError(f'出现未识别修改器 {ob.name}')
        graph = ob.modifiers[0].node_group
        proto, = [n.inputs['Object'].default_value for n in graph.nodes if n.type == 'OBJECT_INFO']
        if not any(n.type == 'INSTANCE_ON_POINTS' for n in graph.nodes):
            raise ValueError(f'出现未识别实例组 {ob.name}')
        groups.append((ob, proto))
    excluded = hidden | {item for pair in groups for item in pair}
    print('网格', len(mesh), '隐藏', len(hidden), '实例组', len(groups), flush=True)
    rooms = lit_rooms(groups)
    tiles = Tiles()
    for ob in mesh:
        if ob not in excluded and len(ob.data.polygons):
            tiles.add(*original(ob, rooms))
    print('原建筑、地形与玻璃', tiles.stats.tolist(), flush=True)
    info = Counter()
    for ob, proto in groups:
        label = '林木' if '冠幅和高度' in ob.data.attributes else '街巷'
        info[label] += instances(tiles, ob, proto)
    print('实例', dict(info), flush=True)
    tiles.save()


if __name__ == '__main__':
    if 'bpy' in sys.modules:
        import bpy
        import numpy as np
        main()
    else:
        launch()
