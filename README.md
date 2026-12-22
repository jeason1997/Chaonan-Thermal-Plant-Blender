# 潮南热电厂 · 从清晨到入夜

[**在线漫游**](https://jeason1997.github.io/Chaonan-Thermal-Plant-Blender/) · [一键重建](#在新电脑上生成) · [修改场景并更新网页](docs/网页同步.md) · [制作 4K HDR10 视频](docs/漫游渲染.md)

从广东汕头潮南区的航拍画面重建热电厂、周边村庄、农田与海岸。可以在浏览器里从内街起飞，切换到村庄和海岸，或播放从清晨到夜晚的 150 秒航线。在 Blender 里可以编辑模型、时间、天气、灯光和镜头。

| 雨后清晨 | 蓝调时刻 |
|---|---|
| ![网页漫游清晨预览](https://jeason1997.github.io/Chaonan-Thermal-Plant-Blender/morning.jpg) | ![网页漫游蓝调预览](https://jeason1997.github.io/Chaonan-Thermal-Plant-Blender/blue.jpg) |

预览由发布流程在无窗口浏览器中截取，使用移动设备的 WebGL 2 兼容模式，图片为 SDR。在线版会依据浏览器实际能力选择渲染方式。

## 网页操作

- 电脑拖动鼠标转向，单击画面锁定指针，Esc 释放。WASD 飞行，Q 降低，E 升高，Shift 加速。空格播放或暂停，数字 1 至 5 切换机位。
- 触屏使用左侧摇杆和右侧升降按钮，单指划动转向，双指缩放。显示设置可调转向灵敏度。手机和电脑共享天气、时间、机位与显示菜单。
- 浏览器先加载中心区域，再按位置和朝向补充模型。可用时使用 WebGPU，无法初始化时切换到 WebGL 2。自动模式需要浏览器报告高动态范围并接受扩展浮点画布才会显示 HDR。省内存模式和 WebGL 2 使用 SDR。[操作与兼容性](web/使用说明.md)
- iPhone 请用新版 Safari 打开上面的 HTTPS 地址。若系统不允许网页全屏，可选沉浸模式，或用“分享 → 添加到主屏幕”从网页 App 打开。无需安装本地证书。

## 在新电脑上生成

使用 64 位 Windows，安装 [Blender 5.2.5](https://www.blender.org/download/release/Blender5.2/blender-5.2.5-windows-x64.zip/) 和 Git。首次运行需要联网安装固定版本的 Python 依赖。Blender 官方 Windows 包自带 Python。请完整克隆仓库。

```powershell
git clone https://github.com/jeason1997/Chaonan-Thermal-Plant-Blender.git
Set-Location Chaonan-Thermal-Plant-Blender
.\一键生成.cmd
```

双击根目录的 **一键生成.cmd** 也可以。命令会在项目内创建 Python 环境，重新计算材质，生成、回读两个可编辑工程，再从动画工程导出网页和离线包。它使用两张原片采样、原始扫描材质、天空贴图、已解算的相机轨迹和源代码。无需旧工程、原视频或历史缓存。修改过生成结果时请先另存，重建会更新标准输出。

| 位置 | 用途 |
|---|---|
| `blender/潮南热电厂.blend` | 4,903 帧航拍相机，编辑场景、步行机位、昼夜和天气 |
| `blender/潮南漫游_从清晨到入夜_4K30_HDR10_山海修订版.blend` | 4,500 帧动画，网页同步与正式渲染使用该工程 |
| `web/index.html` | 本地漫游。也可双击根目录的“启动网页.cmd” |
| `output/site/` | 可直接部署的静态文件 |
| `output/web/潮南热电厂_网页漫游.zip` | 完整解压后可离线打开的网页包 |
| `output/video/` | 单独渲染的 4K 正片。重建场景不会启动长视频渲染 |

**只需要 Blender** 时可运行 [blender/一键生成.cmd](blender/一键生成.cmd)。只更新已有模型的网页时可运行 [web/同步网页.cmd](web/同步网页.cmd)。非标准 Blender 安装位置可传 `-Blender` 参数或设置 `BLENDER` 环境变量。[构建选项与检查](docs/重建流程.md)

## 工程结构

| 目录 | 内容 |
|---|---|
| [blender](blender/) | 三维生成源码、场景原始材质、渲染队列和本地对照页 |
| [web](web/) | 浏览器端渲染器、统一操作界面、触屏手势、天气及分块加载 |
| [tools](tools/) | 一键构建、网页导出、本地服务、发布与测试工具 |
| [reference](reference/) | 必需的原片采样与本地参考视频说明 |
| [docs](docs/) | 复现步骤、创作依据、操作、渲染和发布说明 |
| `output/`、`tmp/`、`archive/` | 本机成品、缓存及历史版本。均不随 Git 分发 |

后续引擎工程可与 `blender/`、`web/` 并列，使用同一套来源与尺度。仓库目前提供 Blender 和网页实现。[GitHub Pages 自动构建流程](.github/workflows/pages.yml) 从主分支生成网页。大型模型、分块、压缩包和视频均不进入 Git。网页端为实时近似，材质节点、体积、玻璃、树木和反射与离线 Cycles 有差别。

## 资料与限度

参考 [Edinburgh Through the Lens](https://github.com/w1379/Edinburgh-Through-the-Lens) 的米制分区、相机解算和程序化表面处理。扫描纹理与环境贴图来自 Poly Haven，按 CC0 发布，见[来源和作者](blender/materials/credits.json)。原片 `BV1PLw3zfEMx` 的两张采样只用于恢复表面和原片对照。遮挡处、建筑背面、远景和夜间照明含有推测，模型不适合作为施工或测绘依据。
