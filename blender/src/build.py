"""用 Blender 后台模式生成无外部依赖的场景。"""
import bpy,sys,time,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0,str(root/'src'))
sys.dont_write_bytecode=True
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type="NONE"
import geo,lens,stack,boilers,shed,coast
now=time.monotonic()
geo.atmosphere()
import plant,industry,switchyard,operations,groundwork
parts=[stack,boilers,shed,coast,plant,industry,switchyard,operations,groundwork]
for part in parts:
 print('开始',part.__name__,round(time.monotonic()-now,2),flush=True)
 part.build();geo.flush()
import streets
streets.install()
import foliage
foliage.canopy()
import finishes
finishes.apply()
lens.setup()
import walk
walk.install(geo.sc)
import optics
optics.apply(geo.sc)
import weather
weather.install(geo.sc)
from glazing import sample_emitters
sample_emitters()
print('面数',sum(len(m.polygons) for m in bpy.data.meshes),flush=True)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'潮南热电厂.blend'),compress=True,relative_remap=True)
print('构建用时',time.monotonic()-now,flush=True)
