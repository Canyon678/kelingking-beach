# 精灵坠崖 · 第六阶段五时段动态对照

[打开同步验收页](Previews/Stage06/index.html) · [五时段工程](Blender/Kelingking_Cliff_Stage06.blend) · [正午验收基准](STAGE05.md)

本轮交付四段新增低成本预览和五时段本地对照页。五段均为 768 × 432、24 FPS、8 秒、无声 H.264。正午直接使用已验收视频和原始帧缓存。未做正式 1080P 批量渲染、延时摄影过渡和最终网页视差。

## 如何验收

在 Chrome 或 Edge 中直接打开 `Previews/Stage06/index.html`，无需服务器和网络。默认并排展示日出和日落。画面角落的菜单或缩略图下方的 A、B 按钮可以换景。点击缩略图进入单景，点击时段名称打开对应 MP4。分割模式可拖动分界线，黑白模式方便检查光向。

空格播放或暂停，左右键逐帧，数字 1 至 5 切换单景。进度条控制同一轮 8 秒内的播放位置。开启系统减少动态效果时，页面等待点击播放。移动文件时把 `Previews/Stage06/` 与 `Previews/Stage05/` 保持为相邻目录，保留正午单片链接。

| 可播放单片 | 采样 | 建议看点 |
| --- | ---: | --- |
| [黎明](Previews/Stage06/01_Dawn_1080p_Preview_768x432_LoopA.mp4) | 16 | 蓝灰天光、粉色薄云和低反差白浪 |
| [日出](Previews/Stage06/02_Sunrise_1080p_Preview_768x432_LoopA.mp4) | 16 | 左后方晨光扫过崖顶，海面映出浅金色天光，沙湾仍在阴影里 |
| [正午](Previews/Stage05/03_Noon_1080p_Preview_768x432_LoopB.mp4) | 16 | 对照浅滩水线、孤岩飞沫、山坡与近景叶片 |
| [日落](Previews/Stage06/04_Sunset_1080p_Preview_768x432_LoopA.mp4) | 24 | 暖色反光带在右侧外海随浪破碎，岬角背光 |
| [夜晚](Previews/Stage06/05_Night_1080p_Preview_768x432_LoopA.mp4) | 32 | 月光落在孤岩上方并穿过水道，固定星点随薄云遮掩 |

## 共用运动与独立光照

使用 Blender 5.3.1 和 Blender Lab 官方 MCP。确认 [第五阶段工程](Blender/Kelingking_Cliff_Stage05_Noon.blend) 未修改后另存 [工作副本](Blender/Kelingking_Cliff_Stage06_Work.blend)。[共享脚本](Blender/Stage06/Share.py) 将第五阶段四个动画集合链接到另外四个时段，五个场景均保留独立的世界、方向灯、视图层属性和曝光。正午仍是工程默认场景。五个场景均有保留标记。

- 共享 77 个非灯光对象，包括 24 组可弯曲植被、海面和 27 组飞沫。保留 [第五阶段运动](Blender/Stage05/Motion.py)、[浪花与云层](Blender/Stage05/Surf.py) 和 [飞沫](Blender/Stage05/Spray.py) 的原始形态键、材质与种子。没有重新生成波谱或复制五套网格。
- 五个场景的时间均为 `(帧号 − 1) / 24` 秒。输出第 1 至 192 帧。第 193 帧仅检查接缝。浪、叶和细波共用驱动。云体、云缘和云内明暗采用相同时间函数，保留第四阶段各自的云层空间偏移 −0.39、−0.21、0、0.29、0.53。后续过渡可保持运动时间连续并另行插值光向、云层位置及曝光。
- 主机位固定在 (0, 0, 168) 米，俯角 10.1758°，焦距 19.96875 毫米。保留 [第四阶段光向与环境参数](STAGE04.md)。按时段逐帧用 Cycles 重算受光、遮挡、反射、折射与云层。日出保留后方太阳，日落与月光沿灯光方向形成集中高光。夜空星点与月面不平移。沿用程序化天空与漫射环境光近似，未新增地面独立移动云影或体积云模拟。
- 工程保留 3840 × 2160、正式 50%、最高 128 采样、阈值 0.008、完整画面和前景、陆地、远岸、海水、天空五层。保留水平 40、垂直 16 像素的画外余量设置。预览只暂时使用完整画面层、20% 尺寸、OptiX、OpenImageDenoise、固定种子 5974 和持久数据缓存。
- 新增四组各 193 张 PNG，共 335,812,419 字节。未安装依赖，无新增外部资产。[队列日志](Cache/Stage06/LoopA/queue.jsonl) 中日落、夜晚、黎明各约 19 至 20 分钟。日出记录 8849.9 秒，含第 50 和 51 帧之间约 128 分钟的写盘间隔。恢复后原队列完成，[第 49 至 52 帧](Cache/Stage06/Resume.jpg) 内容连续，按帧号编码，没有把等待时间带入成片。

## 检查结果

[工程检查](Cache/Stage06/Verify.json) · [五景叠放](Cache/Stage06/Overlay.png) · [晨昏灰度对照](Cache/Stage06/LightPair.png) · [同步文件解码记录](Cache/Stage06/LoopA/Review_check.json)

重开最终文件后，官方 MCP 缺失资源检查为 0。核对了两条参考文件路径及原有五张 1920 × 1080、16 位 RGB PNG。五场景各有 351 条有效内置驱动。按每个场景每帧 5578 个位置采样，在第 0、1、2、65、97、150、192、193、194 帧逐项核对五时段的变形、云层和海面驱动值。对应帧位置相同，首尾位置差及中央差分速度差均为零。主、左、右机位射线检查中，水道最窄可见海面均为 27 像素，海平线分别在 352、351、353 行。

五段单片各连续解码三轮，每轮 192 个不同画面，对应帧一致。表中为 8 位 RGB 通道的平均绝对差，量程 0 到 255。第一列比较未编码的同一时刻。后两列比较编码后相邻画面，接缝保留了正常的运动量。

| 检查记录 | 第 1 与 193 帧 | 第 192 到 1 帧 | 全段相邻帧均值 |
| --- | ---: | ---: | ---: |
| [黎明](Cache/Stage06/LoopA/01_Dawn_check.json) | 0.000043 | 0.689 | 0.668 |
| [日出](Cache/Stage06/LoopA/02_Sunrise_check.json) | 0.000060 | 1.177 | 1.162 |
| [正午](Cache/Stage06/LoopA/03_Noon_check.json) | 0.000056 | 1.812 | 1.788 |
| [日落](Cache/Stage06/LoopA/04_Sunset_check.json) | 0.000048 | 1.283 | 1.273 |
| [夜晚](Cache/Stage06/LoopA/05_Night_check.json) | 0.000031 | 0.443 | 0.437 |

同帧把五景按时间顺序横排编码成 `Review_LoopA.mp4`。3840 × 432 仅表示横排五个 768 × 432 画面。页面用一个视频时钟，从同一解码帧裁出主画面和五张动态缩略图。全部 960 个视图均对照过对应原始帧。按第四阶段取样区等比例缩放，日出上部岩壁平均亮度 83.5，日落为 26.3。日落反光区平均亮度 244.2，日出为 91.9。夜间月光带为 164.4，普通外海为 21.2。

[Chrome 159.0.8154.113](Cache/Stage06/Chrome/report.json) 与 [Edge 159.0.4402.78](Cache/Stage06/Edge/report.json) 在本机通过 Playwright 直接打开本地文件，各完成三轮，均报告 576 帧、0 掉帧、0 页面错误。检查了交换、单景、分割拖动、黑白、全屏、循环开关、倍速、首尾逐帧、快速正反定位及 [390 像素窄屏布局](Cache/Stage06/Chrome/mobile.jpg)。渲染期间用临时素材并行测网页曾出现掉帧，正式复测在渲染结束后进行。未实测手机硬件、正式 1080P 循环、过渡或最终网页交互。

## 复查与重建

所有 Blender 操作仅通过官方 MCP。重开第六阶段工程、确认场景和保存状态后，以下代码运行 [只读复查](Blender/Stage06/Verify.py)。

```python
import bpy
from pathlib import Path
p = Path(bpy.path.abspath('//Stage06/Verify.py'))
scope = {}
exec(compile(p.read_text(encoding='utf-8-sig'), str(p), 'exec'), scope)
result = scope['result']
```

若需重建工程，从已验收正午工程另存未使用的 `Kelingking_Cliff_Stage06_*.blend`，执行一次 Share.py，再另存新文件。重建小样时运行 [预览队列](Blender/Stage06/Preview.py)，使用未用过的 `dict(run_id='LoopB', periods=[4,5,2,1])` 作为 scope。查看对应目录的 queue.jsonl 或 `bpy.app.driver_namespace.get('S06log')`。待完成后，在项目根目录用已有 FFmpeg、NVENC、Python、NumPy、Pillow 运行 [编码](Blender/Stage06/Encode.ps1) 与 [逐帧检查](Blender/Stage06/Check.py)。编码需要完整的 `Cache/Stage05/LoopB/` 正午 PNG 缓存。更换版本时，在独立验收页副本中同步更新文件名。

```powershell
& ./Blender/Stage06/Encode.ps1 -Ffmpeg $ff -RunId LoopB
& $py ./Blender/Stage06/Check.py $ff LoopB Review
node ./Blender/Stage06/ReviewTest.cjs ChromeRecheck
```

最后一条命令对当前验收页执行 [浏览器检查](Blender/Stage06/ReviewTest.cjs)，需要本机 Node 可解析已有 Playwright，且结果目录名未使用。第五阶段工程和正午 MP4 的 SHA-256 与验收前一致。第六阶段最终工程 SHA-256 为 `C01FE43365E7934892FA8D0B9C91D7EB57A13E13E2F7588AB02E4A1842DE72EB`。
