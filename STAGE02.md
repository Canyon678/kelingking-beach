# 精灵坠崖 · 第二阶段精细建模

**验收状态**　第一阶段已通过。第二阶段第 20 版等待验收。下一次打开 [Kelingking_Cliff_Stage02.blend](Blender/Kelingking_Cliff_Stage02.blend)，场景为 `Kelingking | 02 • Relief`。先通过官方 MCP 核对路径、未保存状态和对象列表。验收前保留本版。

## 预览与对照

| 画面 | 重点 |
| --- | --- |
| [正午主机位](Previews/Stage02/Relief20_Main.png) | 主崖外侧亮岩、孤岩斜裂隙、崖脚凹蚀、月牙沙湾 |
| [中性灰主机位](Previews/Stage02/Relief20_Clay_Main.png) | 临时统一材质，便于检查真实几何和阴影。彩色材质已恢复 |
| [左移](Previews/Stage02/Relief20_Left.png) · [右移](Previews/Stage02/Relief20_Right.png) | 检查水道、沙滩下端、右侧崖缘和前景枝梢 |
| [原有灰模](Previews/Stage01/Cliff12_Main.png) · [横幅原照](Reference/Kelingking_Original.jpg) · [竖幅原照](Reference/IMG_5974.jpeg) | 横幅用于构图，竖幅辅助判断层理、坡面和被遮挡的沙滩。未加入人工设施 |

[原工程](Blender/Kelingking_Cliff.blend) 与 [验收备份](Blender/Kelingking_Cliff_Stage01_Approved.blend) 的 SHA-256 都是 `2D2DE7C169BA294F255AB49342F96DA7D5E16D36FBA7594D20113776F24E9753`。第二阶段工程共 190,560,695 字节，SHA-256 为 `E457CAA39C8643CADF433595052E4927EE205AFB383873A49255B7168F65719D`。`_Stage02_Work` 和 `_Stage02_Land` 是两个过程存档。

## 这一版包含什么

沿用灰模机位、地形基底、前景枝干、沙湾和分层集合。场景共 47 个对象，含隐藏引导在内共 4,322,404 个顶点、4,009,101 个面。网格和节点保存在工程内，无新增第三方资产，不依赖缓存才能打开。地形比例及背坡仍按照片估计。

- **岩体**　细分 `Cape`、`Stack`、`Ridge`、`East` 和两段 `Far coast`。以不同倾角和厚度形成层面、软弱夹层、斜裂隙及径流沟。向内切出沙滩上方的海蚀凹口，另加 1,973 块有棱面的 `Ledge` 突岩。岩面保留 `Limestone dip`、`Seams`、`Runoff`、`Intertidal`、`Scrub cover` 与 `Karst` 属性，分别控制层面、裂缝、冲刷、潮间带、植被和底色。
- **植被**　6 组 `Scrub` 共 25,910 个灌丛冠体，3 组 `Heather` 共 19,100 簇低矮植物。4 组 `Thicket` 保留 `Root • pin`，1,140 个完全固定的顶点上 `Wind flex` 为零。叶形、叶侧和纵向位置分别记录在 `Habit`、`Leaf side`、`Leaf length`。512 根 `Twigs` 细枝与 3,846 片 `Shoots` 新叶按组用 `Parent twig` 编号对应。权重和编号可供风摆使用，尚未绑定运动。
- **海岸**　保留遮挡区后的完整沙滩，`Beach` 的 `Shore wash` 表示干湿区。在原 `Ocean` 对象内用近密远疏的网格承载浅滩和碎浪。按水面与崖体、沙滩的交线计算 `Rock distance` 和 `Swash distance`（米，分别在 104、199 米处截断）。`Foam potential`、`Break zone`、`Lagoon` 和 `Rest water level` 分别是泡沫权重、破浪区、浅水色区和静止水面高度。原 10 条 `Tide` 浪带已隐藏，留作后续引导。改动水线几何后需更新上述距离和遮罩。
- **分层**　默认只渲染 `00 • Relief | Full`，有深度、法线和对象遮罩（Cryptomatte）。保留前景、陆地、远岸、海水和天空五个独立视图层，前四层已启用深度通道。尚未验证透明底、遮挡补偿、反射和完整分层合成。

## 渲染与复查

Blender 5.3.1，官方 Blender Lab MCP，Cycles，RTX 3060 Laptop GPU。沿用 `Noon • modelling sun`，强度 4、角直径 10°。原世界漫射照明不变，彩色天空单独供相机观察。AgX 中高对比度，曝光 0，第 1 帧，随机种子 5974。画幅 3840 × 2160，50% 输出 1920 × 1080。彩色三张上限 64 采样、噪声阈值 0.012，中性灰 40 采样、阈值 0.016。使用 OpenImageDenoise 降噪，渲染时临时选择 OptiX，结束后恢复原偏好。输出目录为 `//../Previews/Stage02/`，工程前缀为 `Study_`，无合成器文件输出节点。复渲染请使用新文件名。

主相机 `CAM | Kelingking • locked` 位于 (0, 0, 168) 米，俯角 10.1758°，焦距 19.96875 毫米，传感器宽 36 毫米。左右副本分别横移 −0.32 / +0.32 米、升降 −0.084 / +0.084 米、俯角变化 +0.052° / −0.052°。以下为 1080p 像素，沙面按第 850、900、950、980 行从横坐标 611 到 830 统计。

| 机位 | 海平线行 | 水道最小间隔 | 其中最少可见海面 | 四行沙面宽度 |
| --- | ---: | ---: | ---: | --- |
| 主机位 | 352 | 30 | 26 | 92 / 90 / 101 / 116 |
| 左移 | 351 | 31 | 25 | 93 / 84 / 106 / 91 |
| 右移 | 353 | 30 | 27 | 91 / 93 / 113 / 134 |

两端相对主机位的最大投影位移（水平 / 垂直）为前景 31.37 / 8.79、主地形及附着物 4.30 / 2.17、沙滩 1.56 / 1.58、远岸岩体 0.52 / 1.08、中央海平线约 0 / 1 像素。保留灰模的水平 40、垂直 16 像素检查余量。这里只验证了相机副本和完整渲染，尚未测试浏览器独立挪动图层时的露边极限。

已通过官方 MCP 重新打开第二阶段工程。`get_blendfile_summary_missing_files` 返回 0 个外部依赖、0 个缺失。两张本地参考图另行验证存在。已查看三张彩色预览和中性灰预览。检查范围内未见水道闭合、崖缘漏空或画外露底。右移时原有检查点一度被新枝遮挡，缩短该枝后原检查通过。

在上述工程中，通过官方 MCP 的 `execute_blender_code` 运行下列只读检查。它会先执行未改动的 [第一阶段检查](Blender/Stage01_Verify.py)，再检查第二阶段网格、固定根部、海岸遮罩、图层与路径。返回的 `result` 包含机位和对象统计。

```python
import bpy
from pathlib import Path
path = Path(bpy.path.abspath("//Stage02/Verify.py"))
assert path.is_file()
exec(compile(path.read_text(encoding="utf-8-sig"), str(path), "exec"))
```

## 迭代记录与下一步

[建模操作摘录](Cache/Stage02/Modeling.md) 保留各步参数。各轮均实际渲染后查看。几何噪声基准种子 5974，层面 73，灌丛 2605974，矮丛 6661，突岩 140714，细枝 593800。前景使用原始各组种子加 403。

| 过程图 | 观察与调整 |
| --- | --- |
| [13 岩体](Cache/Stage02/13_Relief_Main.png) · [14 灌丛](Cache/Stage02/14_Brush_Main.png) | 打断连续层纹，增加孤岩斜裂隙与崖缘灌丛 |
| [15 前景](Cache/Stage02/15_Foliage_Main.png) · [16 岸线](Cache/Stage02/16_Shore_Main.png) | 加入叶形、脉络和卷曲。发现规则波列和远近网格交界横线 |
| [17 近岸](Cache/Stage02/17_Tide_Main.png) · [18 坡面](Cache/Stage02/18_Dunes_Main.png) | 改变波形衰减，缩窄白浪，降低远岸黑斑，补充地被 |
| [19 细枝](Cache/Stage02/19_Shoots_Main.png) · [20 对照](Cache/Stage02/20_Coast_Main.png) | 增加突岩与嫩梢，修正右侧遮挡，补足外海细纹 |

**当前边界**　这轮用于验收模型。海水色、天空、浪花与远岸雾色仍为正午观察用材质，海水尚未建立完整的水深、折射与反射关系。远岸和部分灌丛采用远景简化几何。后续先根据验收反馈处理模型，再校准正午材质和完整渲染与分层合成的一致性。未制作其余时段、正式 4K PNG / OpenEXR、循环、过渡或交互网页。
