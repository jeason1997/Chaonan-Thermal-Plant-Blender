"""把实存玻璃和每个窗组实例的插入位置逐个配对，单位为米。"""
from math import sin,cos
from mathutils import Vector
from mathutils.kdtree import KDTree

def check_alignment(sc):
    items=[]
    for obj in sc.objects:
        if not (obj.name.startswith(('细部 · 窗','细部 · 厂窗')) and obj.name.endswith(' · 立面')):continue
        data=obj.data
        sizes=data.attributes['开间尺寸'].data
        angles=data.attributes['朝向'].data
        for j,point in enumerate(data.vertices):
            w,_,h=sizes[j].vector
            a=angles[j].vector.z
            normal=Vector((sin(a),-cos(a),0))
            center=obj.matrix_world @ point.co-normal*.115+Vector((0,0,h/2))
            items.append((center,normal,w*h,'厂窗' in obj.name))
    tree=KDTree(len(items))
    for i,(center,*_) in enumerate(items):tree.insert(center,i)
    tree.balance()
    visited=set()
    maxgap=0
    for obj in sc.objects:
        if obj.type!='MESH':continue
        materials={j:m.name for j,m in enumerate(obj.data.materials)
                   if m and m.name.startswith(('背漆玻璃 · 民居','透射 · 汽机间玻璃'))}
        if not materials:continue
        for face in obj.data.polygons:
            if face.material_index not in materials:continue
            center=obj.matrix_world @ face.center
            _,i,gap=tree.find(center)
            _,normal,area,factory=items[i]
            assert gap<.003 and i not in visited,(obj.name,i,gap,center)
            assert normal.dot(face.normal)>.999 and abs(area-face.area)<.005,(obj.name,i,area,face.area)
            assert factory==('汽机间' in materials[face.material_index]),(obj.name,i)
            visited.add(i)
            maxgap=max(maxgap,gap)
    assert len(visited)==len(items),(len(visited),len(items))
    print('窗组与玻璃中心、法线、面积逐一配对',len(items),'最大偏差毫米',round(maxgap*1000,3))
