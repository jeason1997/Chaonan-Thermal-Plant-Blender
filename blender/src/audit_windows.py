"""无头检查民居窗后是否仍有覆盖玻璃的大平面。只读已生成的模型。"""
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tmp" / "window-audit"
GROUPS = (
    "西侧耕地 · 局部翻耕和机耕道", "村镇", "耕地与水网", "西线 · 杂木林与村道", "村界 · 荒坡草甸与灌木带",
    "山麓 · 村镇与远处住宅", "远山与天际线", "海岸防护林",
)
PANE_PREFIX = "背漆玻璃 · 民居"
MAX_GAP = 0.20


def inspect(group, writer):
    # 用同一集合内的世界坐标建树。分批合并的窗和墙可能在不同网格中。
    vertices, faces, solids, panes = [], [], [], []
    count = Counter()
    gaps = []
    for obj in group.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if obj.modifiers:
            raise RuntimeError(f"{obj.name} 需先支持求值网格，不能拿基础网格代替")
        mesh = obj.data
        transform = obj.matrix_world
        normal_matrix = transform.to_3x3().inverted().transposed()
        slots = [mat.name if mat else "" for mat in mesh.materials]
        for face in mesh.polygons:
            material = slots[face.material_index] if slots else ""
            glass = material.startswith(PANE_PREFIX)
            if glass:
                count["玻璃总面"] += 1
            normal = (normal_matrix @ face.normal).normalized()
            if abs(normal.z) > 0.02:
                continue
            coords = [transform @ mesh.vertices[i].co for i in face.vertices]
            p = coords[0]
            area = sum(((a-p).cross(b-p) for a, b in zip(coords[1:-1], coords[2:])),
                       Vector()).length * 0.5
            if glass:
                if len(coords) == 4 and area >= 0.1:
                    panes.append((obj.name, face.index, coords, normal, area))
            elif area >= 0.15 and "玻璃" not in material:
                first = len(vertices)
                vertices.extend(coords)
                faces.append(tuple(range(first, len(vertices))))
                solids.append((area, material, obj.name, face.index))

    tree = BVHTree.FromPolygons(vertices, faces) if faces else None
    wall_materials = Counter()
    for obj, index, coords, normal, area in panes:
        count["已测"] += 1
        center = sum(coords, Vector()) / 4
        points = [center] + [center.lerp(corner, 0.72) for corner in coords]
        # 仅记录五点都命中同一大面、两面近乎平行的情况。窗帘和遮挡物仍需人工复核。
        hits = []
        for point in points:
            if not tree:
                break
            _, hit_normal, face_id, gap = tree.ray_cast(point, -normal, MAX_GAP)
            if (face_id is None or gap < 0.001 or abs(normal.dot(hit_normal)) < 0.999
                    or solids[face_id][0] < area * 1.5):
                break
            hits.append((face_id, gap))
        hit = len(hits) == 5 and len({h[0] for h in hits}) == 1
        behind = ("", "", "", "")
        gap_mm = ""
        if hit:
            count["疑似整面封堵"] += 1
            behind = solids[hits[0][0]]
            gap_mm = round(hits[0][1] * 1000, 2)
            gaps.append(gap_mm)
            wall_materials[behind[1]] += 1
        writer.writerow([group.name, obj, index, *[round(v, 3) for v in center],
                         int(hit), gap_mm, behind[1], behind[2], behind[3]])
    count["未覆盖"] = count["玻璃总面"] - count["已测"]
    count["疑似整面封堵"] += 0
    return {**count, "命中间距中位数_mm": statistics.median(gaps) if gaps else None,
            "命中材质": dict(wall_materials.most_common())}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with bpy.data.libraries.load(str(ROOT / "潮南热电厂.blend"), link=False) as (src, dest):
        missing = set(GROUPS) - set(src.collections)
        if missing:
            raise ValueError(f"缺少集合 {sorted(missing)}，须核对采样范围")
        dest.collections = list(GROUPS)
    result = {}
    with (OUT / "窗后抽查.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["集合", "玻璃物体", "面序号", "X", "Y", "Z", "疑似封堵",
                         "间距毫米", "命中材质", "命中物体", "命中面序号"])
        for group in dest.collections:
            bpy.context.scene.collection.children.link(group)
        bpy.context.view_layer.update()
        for group in dest.collections:
            row = inspect(group, writer)
            result[group.name] = row
            print(group.name, {k: v for k, v in row.items() if k != "命中材质"}, flush=True)
    (OUT / "窗后汇总.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), "utf-8")
    if not all(row.get("已测") for row in result.values()):
        raise RuntimeError("存在未覆盖的街区，请复核玻璃材质名和几何类型")
    print("检测结束。未命中也须检查真实洞口、窗框、室内及光照。")


if __name__ == "__main__":
    main()
