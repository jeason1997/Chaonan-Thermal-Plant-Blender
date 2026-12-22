"""地面实景巡检。复制相机，保持原始航线不变。"""
from pathlib import Path
import sys,bpy
from mathutils import Vector
views={
 '取样间入口':((.7,107.7,1.65),(-3.45,114,1.85)),
 '化验室':((8,129,1.65),(18,133.5,1.84)),
 '车间':((19,154,1.65),(24,162,2.3)),
 '东侧主路':((148,61,1.69),(141,86,2.5)),
 '西侧厂道':((-149,12,1.69),(-142,-9,3.2)),
 '南侧路口':((-42,-85,1.69),(-17,-81,2.4)),
 '北侧管廊':((66,93,1.69),(41,90,2.5)),
 '田间院落':((-315.6,460.65,1.68),(-318.4,468,2.15)),
 '村巷':((-823.5,19.4,1.62),(-828,28,2.66)),
 '院落原机位':((-321,462,1.57),(-318,468,1.77)),
 '新楼街景':((-819.8,16,1.64),(-838,30,5.82)),
}
def install(sc):
 group=bpy.data.collections.new('步行 · 视点')
 sc.collection.children.link(group)
 for name,(p,q) in views.items():
  data=bpy.data.cameras.new(name)
  data.lens=26;data.clip_start=.035;data.clip_end=20000
  ob=bpy.data.objects.new('步行 · '+name,data);group.objects.link(ob)
  ob.location=p;ob.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
if __name__=='__main__':
 sc=bpy.context.scene
 if not bpy.data.objects.get('步行 · 取样间入口'):install(sc)
 sc.frame_set(1)
 pref=bpy.context.preferences.addons['cycles'].preferences
 sc.cycles.device='CPU'
 for tech in ['OPTIX','CUDA','METAL','HIP']:
  try:
   pref.compute_device_type=tech;pref.refresh_devices()
  except (TypeError,RuntimeError):continue
  for d in pref.devices:d.use=d.type==tech
  if any(d.use for d in pref.devices):
   sc.cycles.device='GPU';break
 sc.render.use_persistent_data=True
 args=sys.argv[sys.argv.index('--')+1:]
 for key in args:
  sc.camera=bpy.data.objects['步行 · '+list(views)[int(key)]]
  sc.render.filepath=str(Path(__file__).resolve().parents[1]/'images'/('walk_'+key+'.png'))
  bpy.ops.render.render(write_still=True)
