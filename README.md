# 潮南热电厂 · 航拍重建与昼夜模拟

用 Python 在 Blender 里重建广东汕头潮南区一座热电厂及周边园区。运行脚本会生成可编辑的厂房、设备、道路、树木、农田、海岸和远山，以及带曝光变化的连续航拍相机。

**本版新增可调时间、天气和夜间照明。** 打开 [调节时间与天气](调节时间与天气.md) 查看操作和导出方法。生成预览图后，在本地打开 [时间与天气](时间与天气.html)。

**只用这个项目文件夹就能重建三维场景。** Windows 官方版 Blender 已带 Python，脚本会准备其余依赖。仓库收录程序、机位解算、原始材质与两张纹理采样图。构建过程在本机完成，无需下载预制场景，也无需完整航拍视频。

| 航拍参考帧 · 筒口与料棚 | 航拍参考帧 · 北院与输煤廊桥 |
|---|---|
| ![筒口与料棚的原视频画面](review/ref/CN_78.jpg) | ![北院与廊桥的原视频画面](review/ref/CN_82.jpg) |

以上两图来自视频，用于提取局部表面纹理。对应的 Cycles 渲染图由下方命令生成，分别写入 `images/CN_78.png` 和 `images/CN_82.png`。

## 在新电脑上构建

Windows 64 位电脑安装 Git 和 **Blender 5.2.5 LTS 官方版**。首次运行需要联网下载 NumPy、Pillow 和 SciPy。拉取后双击 **一键生成.cmd**，或在 PowerShell 中运行以下命令。

```powershell
git clone https://github.com/jeason1997/Chaonan-Thermal-Plant-Blender.git
Set-Location Chaonan-Thermal-Plant-Blender
.\一键生成.cmd
```

生成的 **潮南热电厂.blend** 位于项目根目录。它已经包含 30 张内嵌图像、4,903 帧相机动画、昼夜循环、12 组环境预设以及可独立调节的楼窗、村巷和道路灯光。第一次打开时选择 **00 · 时间与天气**，在物体的自定义属性里调节。预设面板的用法见下文。

- 一键入口对应 `rebuild.ps1 -Task build -Setup -Rebake`。它使用 Blender 自带的 Python 3.13，在仓库内的 `tmp/scene-venv` 创建隔离环境，按 `requirements.txt` 安装固定版本，再从两张采样图生成纹理。无需更改系统或 Blender 的 Python 环境。重复构建会先备份同名工程至 `tmp`。
- Blender 安装在其他位置时，可设置 `BLENDER` 环境变量，或调用 `.\rebuild.ps1 -Blender $exe -Task build -Setup -Rebake`，其中 `$exe` 是本机的 Blender 可执行文件路径。
- 需要离线生成时，先准备已安装 `requirements.txt` 的 64 位 Python 3.13，然后运行 `.\rebuild.ps1 -Task build -Python $py -Rebake`，其中 `$py` 为该解释器路径。已有同版本的 `surface/onsite.npz` 时，`-Task build` 会复用缓存。升级源码后请重新生成。
- **需要同时导出全部成图时**，可从新检出的目录直接运行下方命令。它会重建工程、自检、渲染 21 张常规图、24 张环境图和 6 张补充日夜图，再生成预览。全部使用正式画质，耗时取决于硬件。只需可编辑场景时，运行一键入口即可。

```powershell
.\rebuild.ps1 -Task full
```

## 调整天气和时刻

在渲染视图中选择 **00 · 时间与天气**，从物体的自定义属性修改时刻、昼夜循环、云量、雾量、雨量、路面湿度、夜灯总亮度、园区窗光、村镇灯光和外围道路照明。需要预设时，在 Blender 文本编辑器中运行内嵌的 **潮南 · 天气面板.py**，再到三维视图按 N 选择“潮南”。操作面板与插件安装二选一。手动调节不需要运行脚本。

```powershell
.\rebuild.ps1 -Task weather -View 38
.\rebuild.ps1 -Task weather -View 58
.\tmp\scene-venv\Scripts\python.exe -B src/weather_review.py
```

环境图写入 `images/weather/`。两组机位生成完毕即可打开离线预览和总览图。原片只展示日间光照，夜间与天气为模拟效果。两套补充视角生成后，还可用 [夜景对照](夜景对照.html) 比较中景楼房与远村照明。缺少旧版图片时自动切换到日光与夜景对比。

## 查看渲染效果

```powershell
# 从上面生成的工程渲染筒口、北院及化验室近景
.\rebuild.ps1 -Task render -Shots 78,82,"D1"

# 生成 16 个航拍角度和 5 个补充视角
.\rebuild.ps1 -Task render
.\tmp\scene-venv\Scripts\python.exe -B src/review.py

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
| `weather.py`、`nightshift.py`、`interiors.py`、`townlight.py`、`weather_panel.py`、`weather_review.py`、`night_compare.py` | 时间和天气驱动、灯光、可选面板和预览图 |
| `build.py`、`verify.py`、`render.py` | 批量生成、网格和资源自检、后台渲染 |
| `recover.py`、`traffic.py`、`wear.py` | 展开采样图，计算板面风化、磨损和车辆轨迹 |
| `geo.py`、`corners.py`、`finishes.py`、`lens.py`、`optics.py` | 几何工具、材质、空气透视、光照、相机与合成 |
| `boilers.py`、`plant.py`、`fans.py`、`storage.py`、`stack.py` | 机组、烟气设备、灰仓和烟囱 |
| `annex.py`、`shed.py`、`yards.py`、`sitework.py`、`operations.py` | 辅房、办公院、料棚、道路、阀组和检修设备 |
| `coast.py`、`industry.py`、`switchyard.py`、`parktrim.py`、`foliage.py`、`groundwork.py`、`relief.py` | 地形、园区、配电设施、植被、堆场和远山 |

## 可选的原片核验

场景构建和渲染只需要上面的基础依赖。若持有原视频 `BV1PLw3zfEMx.mp4`，可将文件置于仓库外并按实际位置修改下列视频参数。安装 PyAV 后运行以下命令生成完整的原片对照。需先渲染 21 张正式图。

```powershell
$py = ".\tmp\scene-venv\Scripts\python.exe"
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
