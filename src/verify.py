"""独立重开工程，自检相机、网格、内嵌图像和几何节点。"""
import sys,bpy,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sc=bpy.context.scene
root=Path(__file__).resolve().parents[1]
flight=json.loads((root/'src/flight.json').read_text())
print(sc.name)
assert not bpy.data.libraries
assert sc.frame_start==1 and sc.frame_end==4903
assert len(flight)==83
for i in range(1,6):
 extra=next(x for x in sc.objects if x.type=='CAMERA' and x.name.startswith(f'D{i} '))
 assert extra.data.lens>0 and extra.data.clip_end>9000
assert sc.render.engine=='CYCLES'
assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(1920,1080,100)
assert sc.render.image_settings.color_depth=='16'
assert sc.cycles.samples==192 and sc.cycles.adaptive_threshold<.00801
assert len([im for im in bpy.data.images if im.packed_file])>=27
for k in ['实地 · ground','实地 · district','航拍 · 感光层','筒身展开 · 褪色漆与流挂']:
 assert k in bpy.data.images and bpy.data.images[k].packed_file,k
assert sc.compositing_node_group and len(sc.compositing_node_group.nodes)>8
print('已打包图像',sum(bool(i.packed_file) for i in bpy.data.images))
assert sc.camera and len(sc.timeline_markers)==11
assert len([o for o in sc.objects if o.type=='CAMERA'])==17
for im in bpy.data.images:
 if im.source=='FILE':
  print('内嵌',im.name,list(im.size),bool(im.packed_file))
  assert im.packed_file and im.size[0]
  if im.filepath:
   print('资源',im.filepath)
   assert im.filepath.startswith('//'),im.filepath
for m in bpy.data.meshes:
 a=np.empty(len(m.vertices)*3,'f')
 m.vertices.foreach_get('co',a)
 assert np.isfinite(a).all(),m.name
 assert not m.validate(verbose=False),m.name
for p in bpy.data.materials:
 assert p.node_tree and any(x.type=='OUTPUT_MATERIAL' and x.inputs[0].is_linked for x in p.node_tree.nodes)
print('网格数',len(bpy.data.meshes),'面数',sum(len(m.polygons) for m in bpy.data.meshes),'材质',len(bpy.data.materials))
print('几何节点',sum(o.type=='MESH' and len(o.modifiers)>0 for o in sc.objects))
# 在保存后重新核对相机曲线，以及对应图像坐标
marks={0:(529,197),17:(567,220),26:(553,222),38:(644,228),48:(632,229),58:(651,234),69:(665,246),75:(697,268),78:(765,253),80:(799,419)}
re=[]
for i,key in enumerate(flight):
 sc.frame_set(key['frame'])
 p=np.asarray(sc.camera.location)
 assert np.max(abs(p-key['pose'][:3]))<.001
 u=world_to_camera_view(sc,sc.camera,Vector((0,0,102.12)))
 assert u.z>0
 xy=np.array([u.x*1152,(1-u.y)*648])
 if i in marks:
  err=np.linalg.norm(marks[i]-xy)
  assert err<7
  re.append([i,key['frame'],*xy,*marks[i],err])
print('校准点误差（1152 × 648 分析图）',np.round(np.array(re)[:,-1],2))
np.savetxt(root/'logs/control.csv',re,fmt='%.3f',delimiter=',',header='shot,frame,projected_x,projected_y,annotated_x,annotated_y,error_px',comments='')
# 检查关键点间插值、可见标高、相邻取向及最大步长
previous=None
steps=[]
for f in list(range(1,4903,12))+[4903]:
 sc.frame_set(f)
 position=sc.camera.location.copy()
 assert position.z>113 and 20 < sc.camera.data.lens < 40
 if previous is not None:steps.append((position-previous).length)
 previous=position
assert max(steps)<15
print('每12帧位移最大值',round(max(steps),3))
print('工程验证通过')
