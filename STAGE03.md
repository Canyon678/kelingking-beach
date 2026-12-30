# 精灵坠崖 · 第三阶段正午材质与光照

第二阶段已验收。第三阶段第 28 版待验收。打开 [正午工程](Blender/Kelingking_Cliff_Stage03.blend)，场景为 `Kelingking | 03 • Noon`，默认只渲染完整画面。使用 Blender Lab 官方 MCP 检查路径和当前会话的未保存状态。工程内保存了全部网格、材质、世界环境和分层合成节点组。无需加载参考照片、脚本或 EXR 即可渲染主画面。

## 验收图

| 文件 | 建议查看位置 |
| --- | --- |
| [正午主机位](Previews/Stage03/Noon28_Main.png) | 1920 × 1080，16 位 RGB PNG。按原尺寸看水道和湿岩，再看沙湾及远岸 |
| [照片、第二阶段、第三阶段局部对照](Previews/Stage03/Noon28_Details.png) | 五组同一区域，渲染图为原尺寸裁切。横幅原图沿用已记录的等比变换 |
| [五层合成](Previews/Stage03/Noon28_Composite.png) · [局部差值](Previews/Stage03/Noon28_Layers.png) | 对比叶缘、崖脚反射、沙面阴影与海平线。差值列放大 8 倍 |
| [左移](Previews/Stage03/Noon28_Left.png) · [右移](Previews/Stage03/Noon28_Right.png) | 主相机两侧的完整 Cycles 渲染，检查崖缘、前景及遮挡 |
| [横幅原照](Reference/Kelingking_Original.jpg) · [竖幅原照](Reference/IMG_5974.jpeg) · [第二阶段记录](STAGE02.md) | 横幅为主要色彩和构图依据，竖幅辅助判断浅滩与海蚀位置 |

## 场景与光照

- **机位**　`CAM | Kelingking • locked`，位置 (0, 0, 168) 米，俯角 10.1758°，焦距 19.96875 毫米，传感器宽 36 毫米。保留第二阶段 47 个对象，新增一片水下地形和三组岩缝植被，共 51 个对象。
- **海水**　原海面网格保留。以沙岸、岩岸距离和两张照片估算 `Optical depth m`，范围 0.09 至 52 米。新海床有 541,896 个面，接入与沙滩共用的材质。水面按 1.333 折射率追踪水下与反射光线。深度色带近似往返光程的吸收和水体散射，远处反光按距离减弱。海床深度未经测绘。
- **浪花**　`Windward` 表示迎浪程度，`Crest coverage` 表示破碎浪头，`Entrained air` 表示卷入空气的回流。结合多尺度噪声和不规则泡沫网，孤岩背浪面露出断续湿岩。改变岸线后需先重建第二阶段的岸线距离，再重算第三阶段的海床和泡沫场。
- **岩壁与叶片**　按已有层理、裂隙、雨蚀、植被和潮间带属性调节颜色、凹凸与湿润粗糙度。叶材质分别控制角质层高光、脉络与透光。三组 `Crevice` 共 4,146 簇，依附孤岩、主崖和沙滩上方的岩缝。保留已有 1,140 个前景固定点。海床随机种子 35974，岩缝植被 35975，其余沿用第二阶段。
- **正午**　单个太阳灯，高度角 56.395°，能量 6.2，角直径 1.56°。天空渐变与云纹供相机和反射共用，漫反射使用柔和天光，按视距近似海面薄雾。光向按照片调校。云与泡沫采用静态程序化材质，未模拟体积云、海流或飞溅粒子的运动。
- **渲染**　Blender 5.3.1，Cycles，RTX 3060 Laptop GPU，渲染期间临时启用 OptiX，结束后恢复。第 1 帧，种子 5974，AgX 中高对比度，曝光 +0.047，OpenImageDenoise 降噪。3840 × 2160 的 50% 预览。主机位和各层上限 128 采样，噪声阈值 0.008，左右副本上限 48 采样，阈值 0.012。主输出前缀为 `//../Previews/Stage03/Study_`。默认无活动合成器，无文件输出节点。

## 分层复核

[第 28 版线性缓存](Cache/Stage03/Layers28/) 保存完整渲染 `00_Full.exr`、以下五张独立的半精度 RGBA OpenEXR 和 `Noon28_Composite.exr`。五层使用同一机位和同一帧。完整渲染只用于比较，不接入合成节点。

| 层 | 渲染方式 |
| --- | --- |
| 01_Foreground | 透明底。只看见近景，其他物体仍贡献间接光 |
| 02_Land、03_Coast、04_Ocean | 透明底。前景仅影响间接光，其余两层作为遮挡物。保留海岸交界的像素覆盖比例 |
| 05_Sky | 不透明天空。排除可见地形、植被与水体 |

在 Blender 合成器的 `S03 | Noon • recombine plates` 节点组中，先将陆地、远岸与海水的预乘颜色和覆盖率分别相加，再盖到天空上，最后叠加近景。预乘表示每层颜色已乘以相应的覆盖率。这样可以保留近景后方的背景，同时避免同一水线反复计算透明度。工程保留节点组，实际测试时临时连接五张 EXR，完成后恢复完整渲染。

第 28 版主机位合成与完整渲染的线性 RGB 平均绝对误差为 0.000751，均方根误差 0.003448。另按预乘公式核算合成节点输出，平均绝对误差 0.00000114。表中将两张 PNG 解码成 8 位显示值后逐通道比较，单位为 0 至 255 的色阶。P99 表示 99% 的通道差值不超过该值。

| 范围 | 平均绝对差 | P99 | 最大差 |
| --- | ---: | ---: | ---: |
| 全画面 | 0.2424 | 3 | 50 |
| 孤岩水道 | 0.4442 | 3 | 19 |
| 岸线和沙滩 | 0.2950 | 3 | 35 |
| 近景叶片 | 0.8688 | 9 | 50 |
| 远岸 | 0.1885 | 2 | 17 |
| 海面反射 | 0.1462 | 1 | 20 |

全图有 0.0918% 的像素在至少一个通道相差超过 10 级。局部差异集中在细叶与岸线的遮挡边缘。独立采样、降噪与透明边缘合成仍有差异。如需核对，请以完整渲染为准。

相机副本横移 ±0.32 米、升降 ±0.084 米、俯角改变 ∓0.052°。主、左、右机位的海平线分别在第 352、351、353 行，水道内最少可见海面分别为 26、25、27 像素。第 850、900、950、980 行的沙面宽度与第二阶段一致。新增岩缝植物最大水平和垂直偏移为 1.38、1.36 像素。完整机位检查未见穿帮。分层一致性只验证了主机位静帧，尚未验证独立拖动图层、动画或其他时段。

## 迭代依据

| 实际渲染 | 观察与调整 |
| --- | --- |
| [21 海床](Cache/Stage03/21_Shelf.png) · [22 折射](Cache/Stage03/22_Fresnel.png) | 初版水下有硬接缝且远海反光过亮。统一水下沙面材质，减弱远处反射，打散连续白浪 |
| [23 材质](Cache/Stage03/23_Karst.png) · [24 风纹](Cache/Stage03/24_Channels.png) | 调整潮间带、叶片透光与蚀痕，给中远海增加风区纹理 |
| [25 破浪](Cache/Stage03/25_Swell.png) · [26 浅滩](Previews/Stage03/Noon26_Main.png) | 削弱背浪区泡沫，区分破浪和回流，校准浅水颜色并首次对照五层合成 |
| [27 岩缝](Cache/Stage03/27_Crevices.png) · [28 定稿预览](Previews/Stage03/Noon28_Main.png) | 对照照片补足岩壁植物，缩小过密叶簇，保留白岩露面。重新渲染所有图层与机位 |

## 复查与重建

所有 Blender Python 操作仅通过官方 MCP 的 `execute_blender_code` 执行。打开工程后先调用 `get_blendfile_summary_path_info`、`get_objects_summary` 和 `get_blendfile_summary_missing_files`。以下只读检查会执行原 [第一阶段机位检查](Blender/Stage01_Verify.py)，并检查物体数量、固定根部、岩缝附着、水深范围、折射率、光照和图层。

```python
import bpy
from pathlib import Path
path = Path(bpy.path.abspath("//Stage03/Verify.py"))
assert path.is_file()
exec(compile(path.read_text(encoding="utf-8-sig"), str(path), "exec"))
```

- [检查脚本](Blender/Stage03/Verify.py) 可在交付工程中重复运行。打开工程不需要执行生成脚本。
- 如需复建，在同一文件夹内将第二阶段工程另存为未使用的 `Kelingking_Cliff_Stage03_*.blend`。依次通过 MCP 执行 [海床与浪区](Blender/Stage03/Shelf.py)、[水面与天空](Blender/Stage03/Ocean.py)、[陆地与植被](Blender/Stage03/Land.py)、[岩缝植物](Blender/Stage03/Pockets.py)、[分层](Blender/Stage03/Layers.py)。材质脚本共用 [节点工具](Blender/Stage03/Graph.py)。不需要第三方资产。
- 用 [渲染脚本](Blender/Stage03/Render.py) 复查时，在上方 MCP 代码中改用该脚本路径，在 `exec` 前设置 `job` 为项目相对新路径，`samples=128`、`threshold=0.008`、`layer=0`、`mode="PNG"`。目录需已存在。每次等待文件写完、渲染结束和输出路径复原。检查机位可用 `camera="Test | Left"` 或 `camera="Test | Right"`。
- 复建分层时，另建空缓存子目录，设置 `mode="OPEN_EXR"`，依次按上表层号 0 至 5 保存对应文件名。通过 MCP 执行 [合成与线性数值对照](Blender/Stage03/Composite.py)，设置 `layer_dir` 为新缓存子目录名和 `run_id` 为未用前缀。主图与合成图分别使用该前缀加 `_Main.png` 和 `_Composite.png`。在项目根目录用 PowerShell 执行 `& ./Blender/Stage03/Proofs.ps1 -RunId Noon28 -OutputId ReviewCopy`，可复核当前版本的显示差值与[对照图生成逻辑](Blender/Stage03/Proofs.ps1)。再次执行时需另取输出名。
- 交付文件为 `Kelingking_Cliff_Stage03.blend`，共 221,514,751 字节，SHA-256 为 `23C49327C31EDD469ADC3799BF2217DCC3F195EB8A9E14C09E0DF58B09F633B5`。`_Stage03_Work` 为起始副本，`_Stage03_Noon` 是第 26 版过程存档。
- 本次从本地第二阶段工程继续，SHA-256 为 `6946F84E81C938B01652B21685525E117009E3BB1E64246D10E9E42EA20F9EE9`。其 `.blend1` 备份与 [第二阶段记录](STAGE02.md) 的原始哈希一致。两份文件均未改动。
