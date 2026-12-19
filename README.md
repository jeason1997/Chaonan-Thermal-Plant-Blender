# 潮南热电厂 · Blender 航拍场景重建

用 Python 在 Blender 里重建广东汕头潮南区一座热电厂及周边园区。运行脚本会生成可编辑的厂房、设备、道路、树木、农田、海岸和远山，以及带曝光变化的连续航拍相机。

**只用这个仓库就能重建三维场景。** 需要先安装 Blender 和 Python 依赖。仓库收录程序、机位解算、原始材质与两张纹理采样图。构建过程在本机完成，无需下载预制场景，也无需完整航拍视频。

| 航拍参考帧 · 筒口与料棚 | 航拍参考帧 · 北院与输煤廊桥 |
|---|---|
| ![筒口与料棚的原视频画面](review/ref/CN_78.jpg) | ![北院与廊桥的原视频画面](review/ref/CN_82.jpg) |

以上两图来自视频，用于提取局部表面纹理。对应的 Cycles 渲染图由下方命令生成，分别写入 `images/CN_78.png` 和 `images/CN_82.png`。

## 在新电脑上构建

在 Windows 上使用 Git、PowerShell、**Blender 5.2.5 LTS** 和 **64 位 Python 3.13** 测试。请先安装这几个工具，再运行下列命令。Python 虚拟环境只建在项目目录内。

```powershell
git clone https://github.com/jeason1997/Chaonan-Thermal-Plant-Blender.git
Set-Location Chaonan-Thermal-Plant-Blender
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\rebuild.ps1 -Task build
```

首次构建会自动运行 `src/recover.py`，在 `surface/onsite.npz` 中生成材质数据，再用 Blender 后台模式构建并重新打开工程自检。成功后可直接打开根目录的 **潮南热电厂.blend**，27 张图像已经内嵌。

- 脚本会查找 Blender 5.2 的常用安装位置和系统命令路径。也可通过 `-Blender` 指定可执行文件。Python 优先使用项目的 `.venv`，也可用 `-Python` 指定解释器。
- 修改纹理采样或道路生成逻辑后，运行 `.\rebuild.ps1 -Task build -Rebake`。重建前会将同名工程备份至 `tmp`。为保留手动建模的改动，请另存工程或只使用 `-Task render`。
- 完整交付包如果已经有 `surface/onsite.npz`，可直接使用 Blender 和 PowerShell 重建。Git 仓库不含这个可再生缓存。

## 查看渲染效果

```powershell
# 从上面生成的工程渲染筒口、北院及化验室近景
.\rebuild.ps1 -Task render -Shots 78,82,"D1"

# 生成 16 个航拍角度和 5 个补充视角
.\rebuild.ps1 -Task render
.\.venv\Scripts\python.exe -B src/review.py

# 只检查已有工程
.\rebuild.ps1 -Task check
```

直接运行 `.\rebuild.ps1` 会顺序完成构建、自检和 21 张成图。渲染器为 Cycles，正式图使用 1920 × 1080、16 位 RGB PNG、自适应采样上限 192、最低 24 样本及 0.008 阈值。优先使用可用 GPU，无可用 GPU 时回退到 CPU。不同硬件或驱动的采样、降噪结果可能有细微差异。

在本地打开 [原片与渲染.html](原片与渲染.html) 浏览已有成图。点击画面放大，滚轮缩放，拖动平移。对应的原片或上版图存在时，可以用空格在两版间切换。生成文件留在工作区，Git 忽略工程、成图、预览、缓存、压缩包和日志。

## 场景结构

| 视角或区域 | 可编辑内容 |
|---|---|
| 00、09、17 | 山脊、鱼塘、田埂、输电线、海雾和逆光 |
| 26、31、38、48 | 锅炉房、吸收塔、圆转方接头、烟道、钢架、海侧林带 |
| 53、58、64、69 | 白色厂房、办公院、村镇、林地、荒地与堆场 |
| 75、78、79、80、82 | 烟囱内衬、云纹和流挂、料棚压型板、车辙、路口接缝与低层泵房 |
| D1 至 D5 | 化水院、南区水池、北区园区、烟道钢构、行政院的补充近景 |

主相机有 83 组关键位置，覆盖 4,903 帧，帧率为 30000/1001。另有 11 个固定相机和 5 个补充相机。时间轴可连续播放相机运动，默认只输出静帧。场景使用米制，烟囱轴心为原点，正 X 轴朝锅炉和海岸，正 Y 轴朝行政院。编辑模式下用 L 选择连通构件，按 P 可拆为单独对象。树冠和枝叶使用几何节点实例。

| 代码 | 用途 |
|---|---|
| `build.py`、`verify.py`、`render.py` | 批量生成、网格和资源自检、后台渲染 |
| `recover.py`、`traffic.py`、`wear.py` | 展开采样图，计算板面风化、磨损和车辆轨迹 |
| `geo.py`、`corners.py`、`finishes.py`、`lens.py`、`optics.py` | 几何工具、材质、空气透视、光照、相机与合成 |
| `boilers.py`、`plant.py`、`fans.py`、`storage.py`、`stack.py` | 机组、烟气设备、灰仓和烟囱 |
| `annex.py`、`shed.py`、`yards.py`、`sitework.py`、`operations.py` | 辅房、办公院、料棚、道路、阀组和检修设备 |
| `coast.py`、`industry.py`、`switchyard.py`、`parktrim.py`、`foliage.py`、`groundwork.py`、`relief.py` | 地形、园区、配电设施、植被、堆场和远山 |

## 可选的原片核验

场景构建和渲染只需要上面的基础依赖。若持有原视频 `BV1PLw3zfEMx.mp4`，可将文件置于仓库外并按实际位置修改下列视频参数。安装 PyAV 后运行以下命令生成完整的原片对照。需先渲染 21 张正式图。

```powershell
$py = ".\.venv\Scripts\python.exe"
$video = "..\BV1PLw3zfEMx.mp4"
& $py -m pip install av
& $py -B src/reference.py $video
& $py -B src/review.py
& $py -B src/compare.py
& $py -B src/closeup.py
& $py -B src/frames.py $video
.\rebuild.ps1 -Task audit
& $py -B src/route_check.py
& $py -B src/route_gallery.py $video
```

- [航线核验.html](航线核验.html)展示 83 个位置的原片和快速预览。预览尺寸为 576 × 324，4 样本，用于检查航线和构图。
- 上一版成图是独立的历史资料。如有相应文件，将其按 `review/v1/CN_00.jpg` 等文件名放入对照目录。缺少上版时，`compare.py` 输出原片与当前渲染两栏。
- [相机数据](src/flight.json)已随仓库提供。若需重新解算，应在单独工作副本中安装 OpenCV，依次运行 `frames.py`、`tracks.py`、`solve.py`。重新解算可能改变构图。

## 参考与限制

参考 [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens) 的米制分区、相机独立解算和程序化表面处理方法。扫描材质和环境贴图来自 Poly Haven，按 CC0 发布。作者、来源和校验值见[素材清单](materials/credits.json)。仓库中的两张航拍参考帧来自原视频，单独用于表面取样和画面对照，未将整帧作为场景背景。

场景为航拍视角下的美术重建。山体距离、设备用途、背立面、遮挡处的管路、墙面标语、车辙和场地陈设含有推测。适合视觉还原与编辑，缺少施工和测绘所需的实测依据。
